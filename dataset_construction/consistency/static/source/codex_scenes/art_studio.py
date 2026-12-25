"""A working painter's atelier and its connected pigment / canvas store. CC0 assets."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(408); s.view_settings.exposure=.65
s.render.threads_mode='FIXED';s.render.threads=16;s.cycles.device='CPU'
bpy.context.preferences.filepaths.save_version=0
wood=pbr('Wood096',1.8,bump=.22)
floor=pbr('WoodFloor051',2.0,tint=(.59,.49,.38),bump=.24)
plaster=pbr('Concrete030',2.0,tint=(.73,.65,.52),bump=.15)
storewall=pbr('Concrete032',2.1,tint=(.38,.48,.44),bump=.14)
linen=flat('unbleached linen',(.48,.43,.33),.95)
iron=pbr('Metal049A',1.0,tint=(.22,.25,.25),bump=.2)
cream=flat('warm painted trim',(.48,.45,.36),.76)
slate=flat('rubbed charcoal board',(.035,.052,.048),.93)
paper=flat('warm drawing paper',(.69,.65,.51),.9)
black=flat('black iron',(.035,.041,.04),.65,.55)
clay=flat('clay ceramic',(.30,.17,.1),.7)
colors=[(.17,.24,.25),(.42,.16,.08),(.62,.46,.19),(.14,.22,.15),(.63,.58,.45),(.18,.13,.15),(.33,.39,.43),(.43,.32,.24)]
paints=[flat('dry pigment '+str(i),c,.87) for i,c in enumerate(colors)]
# Add fine irregularity to opaque paint, avoiding glossy or transparent areas.
for m in paints+[slate,paper,linen]:
 nt=m.node_tree;b=nt.nodes.get('Principled BSDF');n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=85
 bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.15;bp.inputs['Distance'].default_value=.002;nt.links.new(n.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs[0],b.inputs['Normal'])

for mat,low,high in [(plaster,(.36,.32,.255,1),(.63,.59,.49,1)),(storewall,(.13,.19,.165,1),(.29,.36,.31,1))]:
 nt=mat.node_tree;b=nt.nodes.get('Principled BSDF');old=b.inputs['Base Color'].links[0].from_socket
 ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.12;ramp.color_ramp.elements[0].color=low;ramp.color_ramp.elements[1].position=.75;ramp.color_ramp.elements[1].color=high
 nt.links.new(old,ramp.inputs[0]);nt.links.new(ramp.outputs[0],b.inputs['Base Color'])

for i,mat in enumerate(paints):
 nt=mat.node_tree;b=nt.nodes.get('Principled BSDF');n=next(k for k in nt.nodes if k.type=='TEX_NOISE')
 cr=nt.nodes.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].position=.62;cr.color_ramp.elements[0].color=(*colors[i],1);cr.color_ramp.elements[1].position=.77;cr.color_ramp.elements[1].color=(.53,.49,.40,1)
 nt.links.new(n.outputs['Fac'],cr.inputs[0]);nt.links.new(cr.outputs[0],b.inputs['Base Color'])

def mesh(name,verts,faces,mat):
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(mat);o=bpy.data.objects.new(name,me);s.collection.objects.link(o);return o

def rod(name,a,b,r,mat,r2=None,n=12):
 a,b=Vector(a),Vector(b);v=b-a;u=v.normalized().cross(Vector((0,0,1)))
 if u.length<.01:u=Vector((1,0,0))
 u.normalize();w=v.normalized().cross(u);vs=[]
 for p,rr in ((a,r),(b,r if r2 is None else r2)):
  vs += [tuple(p+rr*(math.cos(i*2*math.pi/n)*u+math.sin(i*2*math.pi/n)*w)) for i in range(n)]
 fs=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 return mesh(name,vs,fs,mat)

def disc(name,x,y,z,rx,ry,mat,n=15):
 vs=[(x,y,z)]+[(x+rx*math.cos(i*2*math.pi/n)*rng.uniform(.72,1.16),y+ry*math.sin(i*2*math.pi/n)*rng.uniform(.72,1.16),z) for i in range(n)]
 o=mesh(name,vs,[(0,i+1,(i+1)%n+1) for i in range(n)],mat)
 if name=='mixing palette':
  solid=o.modifiers.new('palette thickness','SOLIDIFY');solid.thickness=.007
 return o

def transform(objs,x,y,z,yaw=0,tilt=0):
 M=Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Rotation(math.radians(tilt),4,'X')
 for o in objs:o.data.transform(M)

def group_start():return set(s.objects)
def group_end(old):return [o for o in s.objects if o not in old and o.type=='MESH']

def frame(name,x,y,z,w,h,yaw=0,tilt=0,art=False,empty=False):
 old=group_start();t=.046
 for lo,hi in [((-w/2,-.025,0),(-w/2+t,.035,h)),((w/2-t,-.025,0),(w/2,.035,h)),((-w/2+t,-.025,0),(w/2-t,.035,t)),((-w/2+t,-.025,h-t),(w/2-t,.035,h))]:box(name+'_frame',lo,hi,wood,.004)
 if not empty:
  box(name+'_canvas',(-w/2+t,-.018,t),(w/2-t,.028,h-t),linen,.002)
  if art:
   # Opaque oil studies: irregular rolling fields, a pale sky, foreground brushwork.
   pal=[flat('oil sky',(.51,.56,.52),.93),flat('oil distant hills',(.25,.34,.34),.94),flat('oil green field',(.24,.28,.17),.95),flat('oil ochre field',(.44,.33,.17),.94),flat('oil shadows',(.13,.18,.14),.95)]
   left,right=-w*.44,w*.44;bottom,upper=h*.07,h*.93
   mesh(name+'_sky',[(left,-.019,bottom),(right,-.019,bottom),(right,-.019,upper),(left,-.019,upper)],[(0,1,2,3)],pal[0])
   for layer,(height,mt) in enumerate([(.55,pal[1]),(.39,pal[2]),(.22,pal[3])]):
    toppts=[(left+(right-left)*i/18,-.020-layer*.0006,h*(height+.045*math.sin(i*.38+layer)+rng.uniform(-.012,.012))) for i in range(19)]
    verts=[(left,-.020-layer*.0006,bottom),(right,-.020-layer*.0006,bottom)]+list(reversed(toppts))
    mesh(name+'_painted field',verts,[tuple(range(len(verts)))],mt)
   for j in range(80):
    xx=rng.uniform(left+.01,right-.06);zz=rng.uniform(bottom+.02,h*.52);ww=rng.uniform(.018,.085)*w;hh=rng.uniform(.003,.012)*h
    xx=min(xx,right-ww)
    mat=pal[rng.choice([1,2,3,3,4])]
    vs=[(xx,-.023-j*.000004,zz),(xx+ww,-.023-j*.000004,zz+hh*.12),(xx+ww*.94,-.023-j*.000004,zz+hh),(xx+ww*.08,-.023-j*.000004,zz+hh*.9)]
    mesh(name+'_brushwork',vs,[(0,1,2,3)],mat)
   # A loose dark hedgerow is distinctive enough for a revisit surface.
   for k in range(5):
    xx=left+w*.11+k*w*.12+rng.uniform(-.02,.02)*w;zz=h*(.44+.06*math.sin(k))
    mesh(name+'_hedgerow',[(xx,-.024,zz),(xx+w*.07,-.024,zz+.015),(xx+w*.06,-.024,zz+h*.13),(xx+w*.028,-.024,zz+h*.18),(xx,-.024,zz+h*.12)],[(0,1,2,3,4)],pal[4])
   if name in ('easel_blue','wall_study_1','supply_wall_study','bench_reference_small'):
    # Repaint these panels with a still life of ceramic forms, not another landscape.
    yy=-.027
    mesh(name+'_stilllife ground',[(left,yy,bottom),(right,yy,bottom),(right,yy,upper),(left,yy,upper)],[(0,1,2,3)],paints[7])
    mesh(name+'_table in painting',[(left,yy-.001,bottom),(right,yy-.001,bottom),(right,yy-.001,h*.30),(left,yy-.001,h*.37)],[(0,1,2,3)],paints[2])
    for cx,ww,hh,mt in [(-w*.18,w*.12,h*.54,paints[4]),(w*.17,w*.13,h*.35,paints[0])]:
     base=h*.28
     outline=[(-.72,0),(-1,.17),(-1,.44),(-.85,.62),(-.37,.78),(-.38,1),(.38,1),(.37,.78),(.85,.62),(1,.44),(1,.17),(.72,0)]
     mesh(name+'_painted vase',[(cx+u*ww,yy-.003,base+v*hh) for u,v in outline],[tuple(range(len(outline)))],mt)
     for k in range(14):
      zz=base+hh*rng.uniform(.15,.68);xx=cx-ww*.6+rng.uniform(0,ww*.3)
      mesh(name+'_vase brushmark',[(xx,yy-.004,zz),(xx+ww*.27,yy-.004,zz+.01),(xx+ww*.30,yy-.004,zz+.025),(xx,yy-.004,zz+.018)],[(0,1,2,3)],paints[6])
 transform(group_end(old),x,y,z,yaw,tilt)

def easel(name,x,y,yaw,w,h):
 old=group_start()
 for xx in (-.42,.42):
  foot=rod(name+'_upright',(xx,-.28,.006),(xx,.02,2.08),.035,wood,n=4)
  dz=.005-min(v.co.z for v in foot.data.vertices)
  for v in foot.data.vertices:v.co.z+=dz
 foot=rod(name+'_rearleg',(0,.72,.006),(0,.05,1.93),.038,wood,n=4)
 dz=.005-min(v.co.z for v in foot.data.vertices)
 for v in foot.data.vertices:v.co.z+=dz
 box(name+'_crossbrace',(-.46,-.19,.60),(.46,-.10,.68),wood,.007)
 box(name+'_tray',(-.61,-.37,.79),(.61,-.05,.85),wood,.008)
 box(name+'_mast',(-.04,-.01,.36),(.04,.07,2.36),wood,.006)
 frame(name,0,-.18,.85,w,h,tilt=-5,art=True)
 box(name+'_clamp',(-.13,-.14,.85+h),(.13,.07,.92+h),wood,.006)
 rod(name+'_clampscrew',(0,-.18,.885+h),(0,-.27,.885+h),.021,black)
 transform(group_end(old),x,y,0,yaw)

def jar(name,x,y,z,r=.055,h=.16,idx=0,brushes=False):
 # Thick opaque pottery / pigment tins with a recessed dark opening.
 rod(name,(x,y,z),(x,y,z+h),r,paints[idx%8],n=24)
 rod(name+'_rim',(x,y,z+h-.006),(x,y,z+h+.006),r*1.06,cream,n=24)
 rod(name+'_inside',(x,y,z+h+.0065),(x,y,z+h+.007),r*.83,slate,n=24)
 if brushes:
  for k in range(rng.randint(4,7)):
   px=x+rng.uniform(-r*.5,r*.5);py=y+rng.uniform(-r*.5,r*.5);end=(px+rng.uniform(-.05,.05),py+rng.uniform(-.04,.04),z+h+rng.uniform(.14,.26))
   rod('brush handle',(px,py,z+h*.4),end,.0035,wood,n=6)
   tip=Vector(end)+Vector((0,0,.028));rod('brush ferrule',end,tip,.005,iron,n=6);rod('brush bristles',tip,tip+Vector((0,0,.025)),.007,paints[k%8],r2=.004,n=6)
 else:rod(name+'_lid',(x,y,z+h+.008),(x,y,z+h+.014),r*1.06,iron,n=24)

def bottle(x,y,z,idx):
 r=.038+rng.random()*.01;h=rng.uniform(.14,.21)
 rod('opaque medium bottle',(x,y,z),(x,y,z+h),r,paints[idx%8],n=20)
 rod('bottle shoulder',(x,y,z+h),(x,y,z+h+.035),r,paints[idx%8],r2=r*.4,n=20)
 rod('bottle neck',(x,y,z+h+.035),(x,y,z+h+.065),r*.4,paints[idx%8],n=16)
 rod('bottle cap',(x,y,z+h+.058),(x,y,z+h+.078),r*.48,cream,n=16)

# Architecture: high atelier, lower store, deep wall reveals and substantial lintels.
box('worn studio floor',(-5.4,0,-.16),(5.4,7.6,0),floor)
wall('west',(-5.4,0),(-5.4,7.6),4.1,.25,plaster,base=cream)
wall('south',(-5.4,0),(5.4,0),4.1,.25,plaster,base=cream)
wall('east',(5.4,0),(5.4,7.6),4.1,.25,storewall,base=cream)
wall('north',(-5.4,7.6),(5.4,7.6),4.1,.28,plaster,[(.6,3.35,1.12,3.8),(3.65,6.55,1.12,3.8),(7.9,10.2,1.15,2.85)],base=cream,frame=cream)
wall('partition',(1.8,0),(1.8,7.6),3.18,.18,storewall,[(2.6,4.65,0,2.75)],base=cream,frame=wood)
box('store ceiling',(1.8,-.1,3.18),(5.5,7.7,3.3),storewall)
box('upper atelier side wall',(1.71,0,3.18),(1.89,7.6,4.12),plaster)
# Shallow pitched ceiling and rafters; mesh vertices remain in world coordinates.
mesh('sloping atelier ceiling',[(-5.55,-.15,4.1),(-1.8,-.15,4.65),(1.85,-.15,4.1),(-5.55,7.75,4.1),(-1.8,7.75,4.65),(1.85,7.75,4.1)],[(0,1,4,3),(1,2,5,4)],plaster)
for yy in (0,7.6):
 mesh('closed gable',[(-5.4,yy,4.08),(-1.8,yy,4.65),(1.8,yy,4.08)],[(0,1,2)],plaster)
for yy in (.28,2.55,5.,7.32):
 rod('roof beam left',(-5.28,yy,3.98),(-1.8,yy,4.49),.1,wood,n=4)
 rod('roof beam right',(-1.8,yy,4.49),(1.75,yy,3.98),.1,wood,n=4)
rod('ridge timber',(-1.8,.12,4.46),(-1.8,7.48,4.46),.1,wood,n=4)
for a,b,zh in [(-4.8,-2.05,3.8),(-1.75,1.15,3.8),(2.5,4.8,2.85)]:
 mullions('north light',(a,7.6),(b,7.6),1.12,zh,cream,nx=3,nz=3,w=.045)
 light('AREA',((a+b)/2,7.53,(1.12+zh)/2),1,size=(b-a,zh-1.12),rot=(-90,0,0),portal=True,name='north window portal')
world_hdri('binnenalster',1.6,110)
# Entry door, panel mouldings and latch, no signage.
box('entry_door',(-.65,.13,.02),(.60,.21,2.55),wood,.014)
for zz in (.25,1.30):
 for xx in (-.52,.06):box('entry_door_panel',(xx,.211,zz),(xx+.44,.23,zz+.94),cream,.012)
for xx in (-.74,.63):box('door casing',(xx,.1,0),(xx+.09,.27,2.65),cream,.007)
box('door head',(-.74,.1,2.55),(.72,.27,2.65),cream)
rod('entry lever',(.43,.28,1.08),(.30,.28,1.08),.018,iron)
# West workbench: 3.5 m long, objects on the exact top at .91 m.
box('mixing_bench_top',(-5.15,2.05,.84),(-4.28,5.65,.91),wood,.012)
for yy in (2.22,5.43):
 for xx in (-5.02,-4.42):box('mixing_bench_leg',(xx-.05,yy-.05,0),(xx+.05,yy+.05,.84),wood,.008)
box('mixing_bench_low',(-5.05,2.17,.21),(-4.37,5.5,.26),wood,.008)
for i in range(23):
 yy=2.25+i*.141+rng.uniform(-.034,.034);xx=rng.uniform(-4.99,-4.65)
 if i%3==0:bottle(xx,yy,.91,i)
 else:jar('mixing jar',xx,yy,.91,rng.uniform(.044,.066),rng.uniform(.10,.20),i,brushes=(i%5==0))
for i in range(18):
 x=rng.uniform(-4.6,-4.38);y=rng.uniform(2.24,5.4)
 rod('flattened paint tube',(x,y,.925),(x+.075,y+.02,.925),.011,paints[i%8],r2=.008,n=8)
 rod('tube cap',(x+.075,y+.02,.925),(x+.089,y+.024,.925),.009,cream,n=8)
for x,y in [(-4.58,2.68),(-4.6,4.55)]:
 disc('mixing palette',x,y,.917,.18,.25,wood)
 for k in range(8):disc('palette dried paint',x+rng.uniform(-.13,.13),y+rng.uniform(-.19,.19),.919,.018,.023,paints[k])
place('desk_lamp_arm_01',-4.81,5.23,z=.91,yaw=-70,scale=.75,name='tasklamp')
light('POINT',(-4.56,5.14,1.52),22,col=(1,.72,.44),size=.08,name='bench task bulb')
for i,yy in enumerate([2.36,3.30,4.07,4.90]):
 place('can_rusted',-4.58,yy,z=.91,scale=.8+rng.random()*.18,yaw=rng.uniform(-50,50),name='used pigment tin')
# Hanging tools and pinned works give the upper wall a used working function.
box('tool hanging rail',(-5.255,2.19,1.87),(-5.19,5.40,1.94),wood,.005)
for i in range(13):
 yy=2.3+i*.235+rng.uniform(-.04,.04)
 rod('rail hook',(-5.19,yy,1.90),(-5.09,yy,1.90),.007,iron)
 rod('hanging brush handle',(-5.09,yy,1.90),(-5.09,yy,1.64),.009,wood,n=8)
 rod('hanging brush ferrule',(-5.09,yy,1.64),(-5.09,yy,1.60),.018,iron,n=8)
 box('hanging broad brush',(-5.11,yy-.025,1.54),(-5.07,yy+.025,1.60),paints[i%8],.003)
frame('bench_reference',-5.245,3.65,2.10,.72,.55,yaw=90,art=True)
frame('bench_reference_small',-5.245,4.64,2.18,.61,.44,yaw=90,art=True)
# Supplies below bench, spaced to avoid table legs.
for yy in (2.55,3.15,4.95):place('cardboard_box_01',-4.72,yy,z=.26,yaw=rng.uniform(-7,7),scale=.8,name='bench carton')
place('wooden_bucket_02',-4.75,4.04,z=.26,scale=.65,name='brush bucket')
# South flat-file cabinet and wall studies.
box('flatfiles_plinth',(-4.86,.26,0),(-2.39,.85,.10),wood,.006)
box('flatfiles_body',(-4.95,.19,.08),(-2.3,.92,1.14),wood,.015)
box('flatfiles_top',(-5.0,.14,1.14),(-2.25,.97,1.20),wood,.008)
for k in range(7):
 zz=.17+k*.137
 for xx in (-4.87,-3.61):
  box('flatfiles_drawer',(xx,.924,zz),(xx+1.18,.953,zz+.118),cream,.005)
  for dx in (.23,.83):rod('flatfiles_handle',(xx+dx,1.0,zz+.06),(xx+dx+.15,1.0,zz+.06),.009,iron)
for i in range(12):
 box('stacked paper',(-4.75+i*.003,.31,1.2+i*.006),(-3.94+i*.003,.82,1.205+i*.006),paper)
place('ceramic_vase_02',-2.68,.57,z=1.20,scale=.8,name='still life vase')
for i in range(3):jar('flatfile pigment',-3.55+i*.19,.57,1.20,.058,.14,i)
for i,(x,z,w,h) in enumerate([(-4.45,1.53,.7,.94),(-3.46,1.66,.72,.65),(-2.59,1.56,.65,.89)]):frame('wall_study_'+str(i),x,.15,z,w,h,yaw=180,art=True)
for k in range(5):
 frame('entry_stacked_frames',-1.51+k*.035,.43+k*.075,0,.92-k*.08,1.28-k*.11,yaw=180+rng.uniform(-5,5),tilt=-7,empty=k in (1,4),art=k==3)
# Two workstations on floor cloths, with narrow brush rests built into the easel trays.
for x,y,w,h in [(-2.8,5.63,1.45,1.85),(-.15,5.7,1.65,1.60)]:
 box('canvas floor cloth',(x-w/2,y-.65,.001),(x+w/2,y+.90,.005),linen)

easel('easel_ochre',-2.8,5.68,-8,1.04,1.22)
easel('easel_blue',-.12,5.78,13,1.15,.98)
place('painted_wooden_stool',-2.62,4.42,yaw=16,name='painters stool')
place('folding_wooden_stool',.24,4.65,yaw=-15,name='folding stool')
place('wooden_table_02',-4.40,6.65,yaw=0,scale=.85,name='still_life_table')
st=.85*top('wooden_table_02')
place('antique_ceramic_vase_01',-4.6,6.72,z=st,scale=.8,name='still life urn')
place('ceramic_vase_04',-4.2,6.65,z=st,scale=.7,name='still life vessel')
jar('still life bowl',-4.40,6.42,st,.085,.085,4)
# Low north ledge with stacked empty stretcher frames, beneath the window sill.
box('north ledge',(-1.45,7.03,.5),(1.33,7.4,.56),wood,.008)
for x in (-1.33,1.21):box('north ledge leg',(x-.04,7.07,0),(x+.04,7.35,.5),wood)
for k in range(5):frame('north stored frame',-.8+k*.43,7.19,.56,.37,.43+rng.random()*.13,yaw=rng.uniform(-7,7),tilt=-5,empty=k%2==0)
# Plasterboard nib beside the opening, used as a pinned drawing and chalk area.
old=group_start()
box('chalkboard_surface',(-.67,-.03,.72),(.67,.03,1.91),slate,.008)
for xx in (-.73,.67):box('chalkboard_frame',(xx,-.055,.66),(xx+.06,.055,1.97),wood,.004)
for zz in (.66,1.91):box('chalkboard_frame',(-.67,-.055,zz),(.67,.055,zz+.06),wood,.004)
box('chalkboard_tray',(-.68,-.13,.65),(.68,.05,.70),wood,.004)
# Chalk is an unlabelled still-life construction sketch: ellipse, pot, lines, no text.
chalk=flat('chalk dust',(.40,.44,.36),.95)
for zz,rx,rz in [(1.13,.30,.09),(1.57,.17,.055)]:
 for k in range(30):
  a=k*2*math.pi/30;b=(k+1)*2*math.pi/30
  rod('chalkboard_sketch',(rx*math.cos(a),-.031,zz+rz*math.sin(a)),(rx*math.cos(b),-.031,zz+rz*math.sin(b)),.0015,chalk,n=5)
for aa,bb in [((-.3,-.031,1.13),(-.17,-.031,1.57)),((.3,-.031,1.13),(.17,-.031,1.57)),((-.48,-.031,.99),(.45,-.031,.99))]:rod('chalkboard_sketch',aa,bb,.0015,chalk,n=5)
transform(group_end(old),1.69,1.43,0,-90)
# Main-side partition holds two framed colour studies and a stack of resting frames.
frame('partition_study',1.695,5.68,1.34,.90,1.05,yaw=-90,art=True)
for k in range(8):
 frame('stacked_picture_frames',1.40-k*.075,6.3+k*.06,0,.65+rng.uniform(-.08,.15),.84+rng.uniform(-.12,.42),yaw=-90+rng.uniform(-3,3),tilt=-7,empty=k%3==0,art=k in (5,7))
# Supply room: a long pigment rack, canvas storage and a small paper workbench.
# The rack is deliberately not a repeated identical bookcase.
for name,x,y,w in [('pigment_rack',4.93,1.53,2.30),('supply_rack',4.93,5.66,2.74)]:
 old=group_start()
 for xx in (-w/2,w/2):
  for yy in (-.25,.25):box(name+'_upright',(xx-.025,yy-.025,0),(xx+.025,yy+.025,2.25),iron,.004)
 for level in (.14,.63,1.13,1.62,2.12):
  box(name+'_shelf',(-w/2,-.28,level-.04),(w/2,.28,level),wood,.005)
  count=int(w/.205)
  for j in range(count):
   xx=-w/2+.14+j*.205+rng.uniform(-.032,.032)
   if (level<.2 and j%3) or (j in (3,4) and level in (.63,1.62)):continue
   if j%4==0:bottle(xx,rng.uniform(-.12,.12),level,j)
   else:jar(name+'_pigment',xx,rng.uniform(-.12,.12),level,rng.uniform(.047,.068),rng.uniform(.11,.24),j+int(level*10))
 transform(group_end(old),x,y,0,-90)
# South supply bench and rolls of paper on the shelf below.
box('paper_bench', (2.23,.20,.82),(4.42,1.0,.89),wood,.008)
for x in (2.35,4.3):
 for y in (.32,.87):box('paper_bench_leg',(x-.045,y-.045,0),(x+.045,y+.045,.82),wood)
box('paper_bench_shelf',(2.28,.28,.22),(4.37,.91,.26),wood)
for i in range(7):rod('paper roll',(2.5+i*.24,.37,.32),(2.5+i*.24,.83,.32),.055,paper,n=20)
for k in range(8):box('paper cutting stack',(2.52+k*.006,.38,.89+k*.005),(3.20+k*.006,.87,.894+k*.005),paper)
for j in range(6):jar('paper bench pots',3.48+j*.13,.46,.89,.045,.12,j,brushes=j==4)
place('spray_paint_bottles',4.13,.76,z=.89,exact=['spray_paint_bottles_dirty'],name='spray can')
place('spray_paint_bottles_02',3.85,.77,z=.89,exact=['spray_paint_bottles_02_dented'],name='dented can')
frame('supply_wall_study',3.28,.15,1.45,1.10,.93,yaw=180,art=True)
# Upright slotted picture rack against the north wall, floor based.
box('canvas_rack_base',(2.08,6.80,.05),(4.37,7.37,.13),wood,.008)
for x in (2.13,4.3):box('canvas_rack_post',(x-.035,6.83,0),(x+.035,7.31,1.48),wood)
box('canvas_rack_rear',(2.1,7.27,1.35),(4.33,7.35,1.43),wood)
for i in range(11):
 x=2.22+i*.195;h=rng.uniform(.78,1.44)
 # Side-on frames fit individual slots and bottom edges sit on the base.
 frame('canvas_rack_stretchers',x,7.08,.13,.47,h,yaw=90,empty=i%4==0)
# Wall-mounted strips of pinned paint trials above the paper bench and by the entry.
for x,y,yaw in [(-5.245,1.24,90),(1.93,5.47,90)]:
 old=group_start()
 box('pinboard_back',(-.42,-.022,1.18),(.42,.025,2.12),wood)
 for i in range(12):
  xx=-.32+(i%3)*.23+rng.uniform(-.015,.015);zz=1.25+(i//3)*.21
  box('pinned colour card',(xx,-.029,zz),(xx+.17,-.024,zz+.15),paper)
  box('paint swatch',(xx+.02,-.030,zz+.04),(xx+.14,-.0295,zz+.11),paints[i%8])
 transform(group_end(old),x,y,0,yaw)
# Practical clutter rests in wall zones, not the connecting aisle.
place('wooden_crate_02',2.50,5.30,scale=.6,skip=['lid'],name='open rag crate')
place('cardboard_box_01',2.37,6.06,yaw=-8,name='canvas carton')
place('cardboard_box_01',2.37,6.06,z=top('cardboard_box_01'),yaw=4,scale=.75,name='small carton')
place('wooden_broom',5.12,3.78,yaw=-90,name='broom')
place('can_rusted',4.0,.6,z=.26,scale=1.2,name='rusted tin')
place('painted_wooden_stool',3.5,1.45,yaw=17,name='store stool')
# Floor stains: irregular small pigment spatters concentrated at the workstations.
for i in range(135):
 cx,cy=rng.choice([(-2.8,5.45),(-.12,5.60),(-4.45,3.70)])
 x=cx+rng.gauss(0,.55);y=cy+rng.gauss(0,.65)
 if -5.15<x<1.45 and .3<y<7.3:
  oncloth=(-3.525<x<-2.075 and 4.98<y<6.31) or (-.975<x<.675 and 5.05<y<6.38)
  disc('dried floor paint',x,y,.0055 if oncloth else .0005,.009+rng.random()*.047,.006+rng.random()*.032,paints[rng.randrange(8)])
# Larger old rubbed pigment marks sit close to the easel feet and wall side of the bench.
for i in range(45):
 x=rng.uniform(-4.22,-3.85);y=rng.uniform(2.10,5.5)
 disc('old paint smudge',x,y,.0004,rng.uniform(.018,.082),rng.uniform(.015,.055),paints[rng.choice([2,4,7,7])])
for x,y in [(-3.37,5.88),(-.61,6.12)]:
 jar('floor pigment pot',x,y,.005,.085,.17,2)
 place('can_rusted',x+.20,y+.08,z=.005,scale=1.2,name='easel paint tin')
# Used cloths made as low rippled meshes, all supported by table or floor.
for cx,cy,z,sc in [(-4.49,3.65,.914,.28),(-3.10,5.15,.008,.35)]:
 vs=[];fs=[];nn=9
 for j in range(nn):
  for i in range(nn):vs.append((cx+(i/(nn-1)-.5)*sc,cy+(j/(nn-1)-.5)*sc*.8,z+.013*math.sin(i*1.7+j*.9)**2))
 for j in range(nn-1):
  for i in range(nn-1):q=j*nn+i;fs.append((q,q+1,q+nn+1,q+nn))
 mesh('crumpled linen rag',vs,fs,linen)
# Visible lamps suspended from beams, and warm low-ceiling store fixtures.
for x,y,ceiling in [(-1.8,2.55,4.46),(-1.8,5.0,4.46),(3.54,2.35,3.18),(3.54,5.50,3.18)]:
 place('modern_ceiling_lamp_01',x,y,z=ceiling-top('modern_ceiling_lamp_01'),name='pendant fixture')
 light('POINT',(x,y,ceiling-.89),85 if x<0 else 65,col=(1,.80,.59),size=.13,name='pendant bulb')
# Opaque asset materials are kept rough; transparent glass is excluded from placement.
anchors=['easel_ochre','easel_blue','flatfiles','chalkboard','partition_study','pigment_rack','supply_rack','canvas_rack','supply_wall_study','entry_door']
print('ART_STUDIO_MESHES',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'art_studio.blend',anchors,[-5.05,.33,5.04,7.25],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'art_studio',[
 ((-.35,1.65,1.5),(-2.45,5.63,1.55)),
 ((-3.53,4.45,1.5),(.9,1.35,1.40)),
 ((.12,3.75,1.5),(-4.50,2.65,1.40)),
 ((2.75,3.7,1.5),(4.50,5.70,1.30)),
 ((3.65,5.0,1.5),(3.3,.65,1.3)),
 ((-3.16,3.35,1.5),(-4.68,3.65,1.08)),
 ((3.15,1.98,1.5),(4.95,1.45,1.30)),
 ((-2.9,3.95,1.5),(-2.8,5.7,1.38)),
 ],samples=48,threads=16)
