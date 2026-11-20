"""A working cloth-cutting atelier and adjoining fitting / stock room. CC0 library assets."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(431); s.view_settings.exposure=.35
s.render.resolution_x=768; s.render.resolution_y=432
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
bpy.context.preferences.filepaths.save_version=0
if hasattr(bpy.context.preferences.filepaths,'file_preview_type'):bpy.context.preferences.filepaths.file_preview_type='NONE'
floor=pbr('WoodFloor039',2.1,tint=(.72,.66,.56),rough=.8,bump=.22)
plaster=pbr('Plaster007',2.0,tint=(.70,.58,.40),bump=.16)
rose=pbr('Plaster002',2.0,tint=(.47,.32,.30),bump=.14)
ceiling=pbr('Plaster002',2.5,tint=(.75,.72,.63),bump=.12)
wood=pbr('Wood051',1.8,tint=(.75,.65,.5),rough=.72,bump=.2)
paint=pbr('PaintedPlaster006',1.5,tint=(.18,.24,.23),rough=.75,bump=.15)
iron=flat('blackened iron',(.045,.05,.047),.6,.7)
brass=flat('aged brass',(.3,.21,.08),.53,.72)
core=pbr('Paper006',.45,tint=(.5,.36,.20),bump=.12)
paper=pbr('Paper006',.7,tint=(.76,.69,.48),bump=.12)
chalk=flat('tailors chalk',(.73,.71,.61),.9)
fabrics=[]
for i,c in enumerate([(.16,.23,.28),(.38,.20,.12),(.28,.33,.22),(.62,.54,.38),(.20,.17,.20),(.43,.38,.33),(.55,.35,.22),(.12,.20,.18)]):
 fabrics.append(pbr(['Fabric066','Fabric061','Fabric082A'][i%3],.65,tint=c,rough=.92,bump=.18,name='cloth_%02d'%i))
cream=pbr('Fabric023',.65,tint=(.64,.59,.47),rough=.95,bump=.17)
nt=cream.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');src=bs.inputs['Base Color'].links[0].from_socket
mx=nt.nodes.new('ShaderNodeMixRGB');mx.inputs[0].default_value=.84;mx.inputs[2].default_value=(.64,.59,.47,1)
nt.links.new(src,mx.inputs[1]);nt.links.new(mx.outputs[0],bs.inputs['Base Color'])

def mesh(name,verts,faces,mat):
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(mat);me.update()
 ob=bpy.data.objects.new(name,me);s.collection.objects.link(ob);return ob

def bake(o):
 bpy.context.view_layer.update()
 o.data.transform(o.matrix_world);o.matrix_world=Matrix.Identity(4);return o

def cyl(name,a,b,r,mat,vertices=32,r2=None):
 a,b=Vector(a),Vector(b);d=b-a
 bpy.ops.mesh.primitive_cone_add(vertices=vertices,radius1=r,radius2=r if r2 is None else r2,depth=d.length,location=(a+b)/2)
 o=bpy.context.object;o.name=name;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat);bake(o)
 for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
 return o

def line(name,pts,r,mat):
 cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=2
 sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
 for p,co in zip(sp.points,pts):p.co=(*co,1)
 ob=bpy.data.objects.new(name,cu);s.collection.objects.link(ob);cu.materials.append(mat)
 bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.convert(target='MESH');ob.select_set(False);return ob

def obox(name,c,d,mat,yaw=0,bev=.01):
 x,y,z=c;w,h,t=d
 o=box(name,(x-w/2,y-h/2,z),(x+w/2,y+h/2,z+t),mat,bev)
 if yaw:o.data.transform(Matrix.Translation((x,y,z))@Matrix.Rotation(yaw,4,'Z')@Matrix.Translation((-x,-y,-z)))
 return o

def folded(name,x,y,z,w=.43,d=.35,h=.065,mat=None,ang=None):
 mat=mat or rng.choice(fabrics);a=ang if ang is not None else rng.uniform(-.06,.06)
 o=obox(name,(x,y,z),(w,d,h),mat,a,min(.022,h*.3))
 # A fine lip at the folded edge; it follows the actual upper fabric surface.
 R=Matrix.Rotation(a,3,'Z')
 pts=[Vector((x,y,z))+R@Vector((u,-d/2+.004,h*.47)) for u in [-w*.45,-w*.23,0,w*.23,w*.45]]
 line(name+'_fold',pts,.0035,mat)
 return o

def roll(name,x,y,z,length,r,mat,axis='y'):
 v=Vector((1,0,0)) if axis=='x' else Vector((0,1,0));c=Vector((x,y,z+r))
 cyl(name,c-v*length/2,c+v*length/2,r,mat,48)
 cyl(name+'_core',c-v*(length/2+.012),c+v*(length/2+.012),r*.23,core)
 # Visible concentric winding at the end, slightly irregular to break machined uniformity.
 for sg in (-1,1):
  C=c+v*sg*(length/2+.002)
  u=Vector((0,1,0)) if axis=='x' else Vector((1,0,0));w=Vector((0,0,1))
  pts=[]
  for i in range(160):
   a=i/159*math.pi*7;rr=r*(.26+.73*i/159);p=C+rr*(math.cos(a)*u+math.sin(a)*w);pts.append(p)
  line(name+'_winding',pts,.0018,cream)

def spool(name,x,y,z,r=.025,h=.07,mat=None):
 cyl(name+'_base',(x,y,z),(x,y,z+.008),r*1.2,wood)
 cyl(name,(x,y,z+.008),(x,y,z+h-.008),r,mat or rng.choice(fabrics))
 cyl(name+'_cap',(x,y,z+h-.008),(x,y,z+h),r*1.2,wood)

def carton(name,x,y,z,w=.45,d=.37,h=.23):
 a=rng.uniform(-.05,.05);obox(name,(x,y,z),(w,d,h),core,a,.008)
 obox(name+'_lid',(x,y,z+h),(w+.018,d+.018,.025),core,a,.006)
 obox(name+'_cloth_band',(x,y,z+h+.026),(.025,d+.014,.003),cream,a,.002)

# A former street-level shop: high timber ceiling, deep window reveals and lower fitting annex.
box('floor',(-5.5,0,-.12),(5.5,8,0),floor)
wall('west',(-5.5,0),(-5.5,8),3.65,.24,plaster,[(.8,2.7,1.04,3.1),(3.5,5.7,1.04,3.1)],base=wood,frame=wood)
wall('south',(-5.5,0),(5.5,0),3.65,.24,plaster,[(7.5,9.8,1.1,2.7)],base=wood,frame=wood)
wall('north',(-5.5,8),(5.5,8),3.65,.24,plaster,base=wood)
wall('east',(5.5,0),(5.5,8),3.65,.24,rose,base=wood)
wall('partition',(1.5,0),(1.5,8),3.15,.18,rose,[(2.55,4.65,0,2.55)],base=wood,frame=wood)
box('partition_upper',(1.41,0,3.15),(1.59,8,3.65),rose)
box('main_ceiling',(-5.6,-.1,3.65),(1.5,8.1,3.8),ceiling)
box('annex_ceiling',(1.5,-.1,3.15),(5.6,8.1,3.3),ceiling)
for y in [.25,2.8,5.45,7.8]:
 box('old_oak_beam',(-5.4,y-.1,3.38),(1.5,y+.1,3.65),wood,.025)
 for x in [-5.3,1.3]:box('beam_corbel',(x-.1,y-.13,3.13),(x+.1,y+.13,3.5),wood,.025)
for y in [1.4,4.,6.6]:box('annex_joist',(1.55,y-.05,3.02),(5.4,y+.05,3.16),wood,.014)
for a,b in [(.8,2.7),(3.5,5.7)]:
 mullions('west_open_window',(-5.5,a),(-5.5,b),1.04,3.1,wood,3,2,.045)
 light('AREA',(-5.46,(a+b)/2,2.07),1,size=(b-a,2.06),rot=(90,0,90),portal=True,name='daylight_portal')
mullions('annex_open_window',(2,0),(4.3,0),1.1,2.7,wood,3,2)
light('AREA',(3.15,.04,1.9),1,size=(2.3,1.6),rot=(90,0,0),portal=True,name='annex_portal')
world_hdri('bloem_hill_03',1.7,105)
# Architectural dado boards and service conduit.
for x0,x1,y in [(-5.35,1.36,7.86),(-5.35,1.36,.14)]:
 box('dado',(x0,y-.02,.15),(x1,y+.02,.84),paint)
 box('dado_top',(x0,y-.04,.84),(x1,y+.04,.88),wood,.009)
line('electrical_conduit',[(-5.32,7.79,2.85),(1.28,7.79,2.85),(1.28,5.2,2.85),(1.28,5.2,1.25)],.012,iron)
obox('switchplate',(1.37,5.2,1.15),(.035,.12,.18),iron)
# Storage wall. Each separate cupboard is an eye-level revisit anchor.
anchors=[]
for i,x in enumerate([-4.42,-2.86,-1.3]):
 name='cloth_shelf_%d'%i;anchors.append(name)
 place('wooden_bookshelf_worn',x,7.55,name=name)
 levels=sorted(shelf_levels(x,7.48,2.09));print('SHELF',i,levels,flush=True)
 for j,z in enumerate(levels):
  if z>1.95:continue
  for k in range(2):
   xx=x+(k-.5)*.59; yy=7.48+rng.uniform(-.025,.025)
   if (i+j+k)%4==0:
    carton(name+'_stockbox',xx,yy,z+.003,w=.47,d=.39,h=.18)
   elif (i+j)%3==0:
    for t in range(3):roll(name+'_bolt',xx+(t-1)*.16,yy,z+.004,.41,.071,rng.choice(fabrics))
   else:
    zz=z+.002
    for t in range(rng.randint(3,5)):
     h=rng.uniform(.045,.066);folded(name+'_cloth',xx+rng.uniform(-.018,.018),yy,zz,w=.48,d=.39,h=h);zz+=h
 for j in range(2):carton(name+'_topbox',x+(j-.5)*.6,7.53,2.065,w=.48,d=.4,h=.2+.05*j)
place('drawer_cabinet',.55,7.57,name='notions_cabinet');anchors.append('notions_cabinet')
for x in [.2,.55,.87]:carton('cabinet_topbox',x,7.57,1.885,w=.28,d=.31,h=.18)
# Cutting tables at standing height with lower storage, mortised aprons and metal corner hardware.
def table(name,x,y,w,d,h):
 obox(name+'_top',(x,y,h-.075),(w,d,.075),wood,bev=.018)
 for xx in [x-w/2+.14,x+w/2-.14]:
  for yy in [y-d/2+.12,y+d/2-.12]:
   obox(name+'_leg',(xx,yy,0),(.105,.105,h-.075),paint)
   for z in [h-.18,h-.1]:cyl(name+'_bolt',(xx,yy-.057,z),(xx,yy-.064,z),.012,iron)
 for yy in [y-d/2+.09,y+d/2-.09]:obox(name+'_apron',(x,yy,h-.25),(w-.15,.07,.18),paint)
 obox(name+'_lower_board',(x,y,.19),(w-.2,d-.16,.045),wood)
 return h
h=table('central_cutting',-1.95,4.1,3.05,1.5,.94)
table('window_cutting',-2.5,.72,3.25,.94,.91)
# Laid out cloth follows the table, then turns over the near edge in a soft hanging curve.
verts=[];faces=[]
rows=[(3.62,.946),(3.8,.949),(4.05,.95),(4.3,.951),(4.55,.951),(4.8,.947),(4.86,.90),(4.88,.75),(4.87,.57),(4.86,.45)]
for j,(y,z) in enumerate(rows):
 for i in range(25):
  x=-2.92+i*1.47/24;verts.append((x,y,z+(.004 if j<6 else .025)*math.sin(i*.85+j*.4)))
for j in range(len(rows)-1):
 for i in range(24):a=j*25+i;faces.append((a,a+1,a+26,a+25))
mesh('indigo_cloth_drape',verts,faces,fabrics[0])
roll('table_rust_roll',-1.12,4.52,.94,.98,.105,fabrics[1],axis='x')
roll('table_oat_roll',-2.45,.64,.91,1.5,.11,cream,axis='x')
for i,(x,y,z) in enumerate([(-.83,3.75,.94),(-1.0,.62,.91),(-3.65,.65,.91)]):
 for t in range(3):folded('work_in_progress',x,y,z+t*.048,w=.40,d=.33,h=.048)
# Paper pattern pieces, weighted corners, chalk and a wooden yardstick with unlettered marks.
mesh('cutting_pattern',[(-2.81,3.73,.959),(-2.67,4.1,.959),(-2.47,4.2,.959),(-2.29,4.12,.959),(-2.03,4.16,.959),(-1.9,3.76,.959)],[(0,1,2,3,4,5)],paper)
for x,y in [(-2.69,3.8),(-2.4,4.13),(-2.05,3.85)]:cyl('pattern_weight',(x,y,.963),(x,y,.98),.033,iron)
obox('yardstick',(-1.85,3.51,.946),(1.24,.038,.01),wood,.035,.002)
for i in range(41):obox('ruler_tick',(-2.44+i*.03,3.511+i*.00105,.957),(.002,.02 if i%5==0 else .01,.001),iron,bev=0)
obox('chalk',(-1.35,3.68,.942),(.045,.027,.009),chalk,.25,.004)
# Tailor shears lie flat: paired blades and two elliptical finger loops.
mesh('shears_blades',[(-1.48,3.91,.954),(-1.24,3.83,.954),(-1.42,3.95,.954),(-1.21,4.0,.954),(-1.49,3.96,.954)],[(0,1,2),(2,3,4)],brass)
for x,y in [(-1.54,3.91),(-1.53,3.98)]:line('shears_handle',[(x+.051*math.cos(t*math.tau/32),y+.024*math.sin(t*math.tau/32),.957) for t in range(33)],.006,iron)
for x,y,z in [(-3,4.1,.235),(-1.9,4.15,.235),(-3.4,.7,.235),(-2.4,.7,.235)]:
 carton('under_table_box',x,y,z,w=.66,d=.52,h=.30)
for x,y,asset,yaw in [(-3.86,4.37,'painted_wooden_stool',12),(-.18,4.12,'wooden_stool_01',-14),(-1.2,1.48,'painted_wooden_stool',-9),(4.52,6.95,'folding_wooden_stool',20)]:place(asset,x,y,yaw=yaw,name='work_stool')
# Spinning corner by the broad daylight opening.
place('spinning_wheel_01',-4.72,5.9,yaw=65,exact=['spinning_wheel_01'],name='spinning_wheel')
place('wooden_stool_01',-4.52,6.92,yaw=10,name='spinner_stool')
place('wicker_basket_01',-4.75,5.02,scale=1.4,name='wool_basket')
for i in range(7):
 x=-4.75+rng.uniform(-.13,.13);y=5.02+rng.uniform(-.08,.08)
 bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,radius=.066,location=(x,y,.12+rng.uniform(0,.045)))
 o=bpy.context.object;o.name='wool_ball';o.data.materials.append(cream);bake(o)
# Wall-mounted spool ledges above the south cutting bench.
for z in [1.45,1.76,2.07]:
 obox('thread_ledge',(-2.65,.22,z),(2.8,.22,.035),wood)
 for i in range(20):spool('thread_spool',-3.94+i*.132+rng.uniform(-.008,.008),.23,z+.035,r=.035,h=rng.uniform(.10,.18))
for x in [-3.95,-1.37]:obox('thread_ledge_upright',(x,.16,1.21),(.055,.05,1.0),wood)
# Pinboards of cloth samples, supported on walls and named individually.
def swatchboard(name,x,y,w=1.15,h=1.1,side='north'):
 sg=-1 if side=='north' else 1
 obox(name+'_frame',(x,y,1.02),(w,.06,h),wood)
 obox(name+'_back',(x,y+sg*.034,1.06),(w-.08,.018,h-.08),core)
 for j in range(3):
  for i in range(5):
   xx=x-w*.39+i*w*.195;zz=1.18+j*.28+rng.uniform(-.02,.02)
   obox(name+'_sample',(xx,y+sg*.055,zz),(.16,.009,.23),rng.choice(fabrics),bev=.004)
   cyl(name+'_pin',(xx,y+sg*.061,zz+.215),(xx,y+sg*.068,zz+.215),.009,brass)
 anchors.append(name)
swatchboard('swatch_board',-.15,.17,1.05,side='south')
# Annex stock and mending bench occupy the sunlit front end.
place('wooden_table_02',3.52,.62,name='mending_table')
place('wicker_basket_02',4.35,.43,z=0,name='mending_basket')
place('fishermans_hat',4.52,6.95,z=.44,name='hat_repair')
# Black enamel sewing machine, with a continuous cast gooseneck, flywheel and needle assembly.
enamel=flat('sewing_machine_enamel',(.025,.035,.034),.28,.3)
obox('sewing_machine_base',(3.50,.61,.802),(.59,.31,.055),wood,bev=.017)
obox('sewing_machine_bed',(3.50,.61,.858),(.52,.25,.026),enamel,bev=.015)
# The cross-section outline is extruded so the horizontal arm and pillar form a single casting.
outline=[(-.24,.15),(-.24,.34),(-.19,.39),(.15,.39),(.23,.34),(.24,.03),(.11,.03),(.10,.27),(-.10,.28),(-.14,.24),(-.14,.15)]
vs=[(3.5+xx,.61+yy,.884+zz) for yy in [-.065,.065] for xx,zz in outline];nn=len(outline)
fs=[tuple(reversed(range(nn))),tuple(range(nn,2*nn))]+[(i,(i+1)%nn,(i+1)%nn+nn,i+nn) for i in range(nn)]
ob=mesh('sewing_machine_casting',vs,fs,enamel);be=ob.modifiers.new('rounded cast metal','BEVEL');be.width=.026;be.segments=3
cyl('sewing_machine_flywheel',(3.77,.61,1.15),(3.81,.61,1.15),.125,iron,48)
cyl('sewing_machine_flywheel_hub',(3.81,.61,1.15),(3.83,.61,1.15),.04,brass)
cyl('machine_needle',(3.31,.61,.89),(3.31,.61,1.075),.004,brass)
obox('presser_foot',(3.31,.61,.89),(.035,.055,.006),brass,bev=.003)
cyl('machine_spool_pin',(3.62,.61,1.27),(3.62,.61,1.38),.004,brass)
spool('machine_thread',3.62,.61,1.28,r=.02,h=.07,mat=cream)
line('thread_to_needle',[(3.62,.59,1.32),(3.36,.57,1.25),(3.31,.58,.93)],.001,cream)
folded('mending_work',3.23,.68,.885,w=.24,d=.20,h=.022,mat=fabrics[5])

place('folding_wooden_stool',3.63,1.44,yaw=9,name='mending_stool')
for x in [2.2,4.8]:
 name='annex_stock_'+str(x);anchors.append(name)
 place('wooden_display_shelves_01',x,2.05,yaw=0,name=name)
 for z in sorted(shelf_levels(x,2.03,1.6)):
  if z>1.55:continue
  for i in range(2):
   for j in range(3):folded(name+'_cloth',x+(i-.5)*.43,2.03,z+j*.048+.002,w=.36,d=.28,h=.048)
 for i in range(2):carton(name+'_box',x+(i-.5)*.46,2.05,1.565,w=.38,d=.3,h=.19)
# Fitting mirror's full-height timber frame has a fixed opaque linen dust cover.
# The covered surface has no mirror or transparent shader.
for x in [2.13,3.34]:obox('covered_mirror_frame',(x,7.78,.12),(.09,.12,2.35),wood,bev=.02)
for z in [.12,2.38]:obox('covered_mirror_frame',(2.735,7.78,z),(1.3,.12,.09),wood,bev=.018)
verts=[];faces=[]
for j in range(23):
 for i in range(31):verts.append((2.19+i*1.09/30,7.711-.021*math.sin(i*.7),.22+j*2.15/22))
for j in range(22):
 for i in range(30):a=j*31+i;faces.append((a,a+1,a+32,a+31))
mesh('covered_mirror_linen',verts,faces,cream);anchors.append('covered_mirror')
# Freestanding rail. Hangers hang from hooked wire over the rail, with a few unfinished garments.
for y in [4.97,6.75]:
 cyl('garment_rail',(4.95,y,.06),(4.95,y,2.18),.025,iron)
 cyl('garment_rail_foot',(4.55,y,.035),(5.25,y,.035),.035,iron)
cyl('garment_rail',(4.95,4.97,2.18),(4.95,6.75,2.18),.025,iron)
for i in range(10):
 y=5.08+i*.16+rng.uniform(-.015,.015);x=4.95
 pts=[(x+.05*math.cos(t),y,2.18+.05*math.sin(t)) for t in [j*math.pi/14 for j in range(19)]]+[(x,y,2.00)]
 line('hanger_hook',pts,.006,iron)
 line('wood_hanger',[(x,y,2.02),(x-.24,y,1.86),(x+.24,y,1.86),(x,y,2.02)],.012,wood)
 if i%3!=1:
  vs=[];fs=[]
  for j in range(13):
   z=1.86-j*.073; width=.24+(.025 if j>2 else -.035)
   for k in range(17):
    u=(k/16-.5)*2;vs.append((x+u*width,y-.018-.021*math.sin(k*1.1+j*.25),z+.012*math.sin(k*.9)))
  for j in range(12):
   for k in range(16):a=j*17+k;fs.append((a,a+1,a+18,a+17))
  mesh('hanging_garment',vs,fs,fabrics[i%8])
# Canvas dress form on an iron stand, firmly planted beside the covered mirror.
x,y=2.35,6.5
for dx,dy in [(.32,.25),(-.32,.25),(0,-.34)]:cyl('dress_form_tripod',(x,y,.25),(x+dx,y+dy,.025),.018,iron)
cyl('dress_form_stem',(x,y,.12),(x,y,1.02),.022,iron)
profile=[(.83,.20,.14),(.96,.24,.16),(1.12,.17,.12),(1.25,.18,.13),(1.43,.24,.16),(1.55,.25,.13),(1.62,.095,.08),(1.74,.085,.075)]
vs=[];fs=[]
for z,rx,ry in profile:
 for i in range(48):a=i*math.tau/48;vs.append((x+rx*math.cos(a),y+ry*math.sin(a),z))
for j in range(len(profile)-1):
 for i in range(48):a=j*48+i;b=j*48+(i+1)%48;fs.append((a,b,b+48,a+48))
fs.extend([tuple(reversed(range(48))),tuple(range((len(profile)-1)*48,len(profile)*48))])
ob=mesh('canvas_dress_form',vs,fs,cream)
for p in ob.data.polygons:p.use_smooth=True
anchors.append('canvas_dress_form')
for sg in [-1,1]:line('dress_form_seam',[(x+sg*rx*.62,y-ry*.79-.002,z) for z,rx,ry in profile],.0025,fabrics[1])
cyl('dress_form_cap',(x,y,1.74),(x,y,1.79),.045,wood)
# Fitting curtain partially drawn along the back of the partition: grounded, softly rippled fabric.
cyl('curtain_rod',(1.74,5.05,2.69),(3.8,5.05,2.69),.018,iron)
for xx in [1.74,3.8]:line('curtain_bracket',[(xx,5.05,2.69),(xx,5.05,3.15)],.012,iron)
vs=[];fs=[]
for j in range(25):
 for i in range(31):vs.append((1.72+i*.028,5.05+.065*math.sin(i*.88),.035+j*2.60/24))
for j in range(24):
 for i in range(30):a=j*31+i;fs.append((a,a+1,a+32,a+31))
mesh('fitting_curtain',vs,fs,fabrics[1]);anchors.append('fitting_curtain')
for i in range(11):
 xx=1.72+i*.084;line('curtain_ring',[(xx,5.05+.035*math.cos(a*math.tau/24),2.665+.045*math.sin(a*math.tau/24)) for a in range(25)],.004,brass)
# Additional used stock, offcuts and haberdashery at the edges of circulation.
for x,y in [(-4.85,.43),(.65,6.5),(4.94,7.53)]:
 carton('floor_delivery',x,y,0,w=.49,d=.45,h=.3)
 folded('delivery_cloth',x,y,.325,w=.44,d=.4,h=.10)
for i in range(8):
 x=-3.2+rng.random()*1.0;y=4.9+rng.random()*.25
 obox('floor_offcut',(x,y,.003),(rng.uniform(.06,.17),rng.uniform(.06,.15),.003),rng.choice(fabrics),rng.uniform(-1,1),.002)
# A tall vertical bolt bin, fixed to the partition, makes an additional textured eye-level anchor.
obox('bolt_bin',(1.1,1.25,.02),(.4,1.45,.25),wood)
for i in range(8):
 yy=.68+i*.16;hh=rng.uniform(1.25,1.68)
 cyl('standing_fabric_bolts',(1.1,yy,.27),(1.1,yy,hh),.072,fabrics[i])
 cyl('standing_fabric_bolts_core',(1.1,yy,hh),(1.1,yy,hh+.025),.023,core)
anchors.append('standing_fabric_bolts')
# Practical fixtures, all attached to the ceiling or a table.
for x,y,z,p in [(-2.0,4.25,3.65,135),(-2.4,1.1,3.65,90),(3.65,5.9,3.15,95),(3.5,1.5,3.15,65)]:
 sc=.65;place('hanging_industrial_lamp',x,y,z=z-top('hanging_industrial_lamp',sc),scale=sc,name='pendant')
 light('POINT',(x,y,z-.90),p,col=(1,.78,.52),size=.13,name='pendant_bulb')
cyl('task_lamp_base',(-3.8,.7,.91),(-3.8,.7,.944),.105,iron)
for a,b in [((-3.8,.7,.944),(-3.83,.7,1.20)),((-3.83,.7,1.20),(-3.52,.84,1.48))]:cyl('task_lamp_arm',a,b,.018,iron)
cyl('task_lamp_elbow',(-3.83,.675,1.20),(-3.83,.725,1.20),.037,brass)
cyl('task_lamp_shade',(-3.52,.84,1.35),(-3.52,.84,1.48),.105,paint,r2=.035)
cyl('task_lamp_diffuser',(-3.52,.84,1.347),(-3.52,.84,1.35),.096,flat('task_lamp_opaque_diffuser',(.9,.83,.65),.4,emit=(1,.87,.65),strength=1.4))
light('AREA',(-3.52,.84,1.342),18,col=(1,.88,.68),size=.18,name='task_light')
# A narrow trim cabinet on the fitting wall, with more fabric samples at eye height.
swatchboard('fitting_samples',4.45,7.79,1.05)
# Imported assets must not carry animation or transparent/mirror materials into this static world.
for ob in s.objects:
 ob.animation_data_clear()
 if ob.type=='MESH':
  for mat in ob.data.materials:
   if not mat or not mat.use_nodes:continue
   for nd in mat.node_tree.nodes:
    if nd.type=='BSDF_PRINCIPLED':
     nd.inputs['Transmission Weight'].default_value=0
     if 'Alpha' in nd.inputs:nd.inputs['Alpha'].default_value=1
s['scene_mesh_count']=sum(o.type=='MESH' for o in s.objects)
s['build_round']=5
print('MESH_COUNT',s['scene_mesh_count'],flush=True)
finish(ROOT/'out'/'tailor_workshop.blend',anchors,[-5.12,.32,5.12,7.68],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'tailor_workshop',[
 ((-4.55,2.65,1.5),(-1.0,6.25,1.25)),
 ((.45,6.1,1.5),(-3.05,2.45,1.2)),
 ((3.45,3.55,1.5),(3.65,6.95,1.35)),
 ((4.95,4.05,1.5),(2.9,.7,1.18)),
 ((-2.4,5.72,1.5),(-2.05,4.05,.92)),
 ((-2.65,6.0,1.5),(-2.85,7.56,1.25)),
 ((3.5,5.6,1.5),(4.9,6.1,1.55)),
 ((-2.8,5.55,1.5),(-4.7,6.05,.78))
],samples=48,threads=16)
