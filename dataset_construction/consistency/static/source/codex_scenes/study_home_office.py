"""A working historian's study and adjoining Chinese reading room. Seed 47."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(47)
bpy.context.preferences.filepaths.save_version=0
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
s.view_settings.exposure=.6
wood=pbr('Planks037A',2.1,tint=(.68,.52,.34),bump=.18)
floor=pbr('WoodFloor039',2.2,bump=.2)
wallmat=pbr('Wallpaper001C',1.2,tint=(.53,.65,.59),bump=.12)
wall2=pbr('Wallpaper002C',1.3,tint=(.68,.61,.43),bump=.12)
ceiling=flat('warm chalk ceiling',(.57,.55,.48),.9)
trim=pbr('Planks037A',1.8,tint=(.22,.18,.13),bump=.12)
paper=pbr('Paper006',.6,tint=(.83,.77,.61),bump=.12)
leather=pbr('Leather030',.65,tint=(.16,.24,.20),bump=.17)
rug=pbr('Fabric084',1.4,tint=(.42,.19,.13),bump=.18)
rug2=pbr('Fabric061',1.7,tint=(.22,.28,.24),bump=.2)
brass=flat('aged satin brass',(.32,.22,.08),.38,.73)
black=flat('ebony',(.022,.026,.022),.43)
ivory=flat('aged cream',(.63,.57,.40),.8)
ink=flat('faded graphite',(.12,.15,.13),.87)
bookm=[flat('binding_'+str(i),c,.75) for i,c in enumerate(((.17,.08,.045),(.10,.15,.11),(.30,.20,.10),(.15,.08,.075),(.12,.16,.19)))]

def baked(o):
 o.data.transform(o.matrix_world);o.matrix_world=Matrix.Identity(4);return o

def block(n,c,dim,m,yaw=0,bevel=.006):
 o=box(n,tuple(c[i]-dim[i]/2 for i in range(3)),tuple(c[i]+dim[i]/2 for i in range(3)),m,bevel)
 if yaw:
  o.data.transform(Matrix.Translation(c)@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation(-Vector(c)))
 return o

def cylinder(n,a,b,r,m):
 a,b=Vector(a),Vector(b);d=(b-a).normalized()
 u=d.cross(Vector((0,0,1))) if abs(d.z)<.9 else d.cross(Vector((0,1,0)))
 u.normalize();v=d.cross(u);vs=[]
 for p in (a,b):
  for i in range(20):vs.append(tuple(p+r*(u*math.cos(i*math.tau/20)+v*math.sin(i*math.tau/20))))
 fs=[tuple(reversed(range(20))),tuple(range(20,40))]
 fs += [(i,(i+1)%20,(i+1)%20+20,i+20) for i in range(20)]
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.materials.append(m)
 o=bpy.data.objects.new(n,me);s.collection.objects.link(o);return o

def ring(n,c,r,thick,m,rot=(0,0,0)):
 bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=thick,major_segments=64,minor_segments=8,location=c,rotation=rot)
 o=bpy.context.object;o.name=n;o.data.materials.append(m);return baked(o)

def papers(x,y,z,n=16,w=.28,d=.21,yaw=0):
 for k in range(n):
  block('loose research paper',(x+rng.uniform(-.018,.018),y+rng.uniform(-.012,.012),z+.0015+k*.0017),(w,d,.0015),paper,yaw+rng.uniform(-5,5),0)
 return z+n*.0017

def folio(x,y,z,w=.28,d=.20,h=.05,yaw=0):
 m=rng.choice(bookm)
 block('folio leaves',(x,y,z+h/2),(w-.012,d-.01,h-.008),paper,yaw)
 for zz in (z+.003,z+h-.003):block('folio cover',(x,y,zz),(w,d,.006),m,yaw)
 # spine is rotated with the complete folio around its center
 o=block('folio spine',(x,y+d/2-.004,z+h/2),(w,.012,h),m)
 if yaw:o.data.transform(Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation((-x,-y,0)))
 return z+h

# Asymmetric ceiling heights and deep timber doorway separate two distinct rooms.
box('continuous worn oak floor',(-6.1,-.1,-.12),(4.9,6.9,0),floor)
wall('study_south',(-6,0),(0,0),3.65,.2,wallmat,[(.9,3.65,.84,2.9)],base=trim,frame=wood)
wall('reading_south',(0,0),(4.8,0),3.05,.2,wall2,[(1.,3.9,.85,2.65)],base=trim,frame=wood)
wall('west',(-6,0),(-6,6.8),3.65,.2,wallmat,[(1.45,3.15,.9,2.85)],base=trim,frame=wood)
wall('north_study',(-6,6.8),(0,6.8),3.65,.2,wallmat,base=trim)
wall('north_reading',(0,6.8),(4.8,6.8),3.05,.2,wall2,base=trim)
wall('east',(4.8,0),(4.8,6.8),3.05,.2,wall2,base=trim)
wall('thick_partition',(0,0),(0,6.8),3.65,.28,wallmat,[(2.1,4.15,0,2.65)],base=trim,frame=wood)
box('study ceiling',(-6.15,-.15,3.65),(.14,6.95,3.81),ceiling)
box('reading ceiling',(.14,-.15,3.05),(4.95,6.95,3.21),ceiling)
for x in (-5.7,-3.4,-.55):box('study ceiling beam',(x-.075,.1,3.44),(x+.075,6.7,3.65),trim,.015)
for y in (1.1,4.55):box('reading ceiling beam',(.15,y-.06,2.9),(4.7,y+.06,3.05),wood,.012)
for x0,x1,z in ((-5.9,-.15,3.48),(.15,4.7,2.91)):
 for y in (.15,6.64):box('crown molding',(x0,y-.035,z),(x1,y+.035,z+.09),wood,.015)
for x,y0,y1 in ((-5.88,.15,1.39),(-5.88,3.22,6.65),(-.17,.15,2.02),(-.17,4.23,6.65),(4.67,.15,6.65)):
 box('panel dado',(x-.025,y0,.15),(x+.025,y1,.73),wood)
 box('dado cap',(x-.04,y0,.73),(x+.04,y1,.78),trim,.01)
for a,b,yy,z0,z1 in ((-5.1,-2.35,0,.84,2.9),(1.,3.9,0,.85,2.65)):
 mullions('tall sash',(a,yy),(b,yy),z0,z1,wood,3,3,.035,.05)
 light('AREA',((a+b)/2,.02,(z0+z1)/2),1,size=(b-a,z1-z0),rot=(90,0,0),portal=True,name='daylight portal')
mullions('west sash',(-6,1.45),(-6,3.15),.9,2.85,wood,2,3)
light('AREA',(-5.98,2.3,1.875),1,size=(1.7,1.95),rot=(90,0,90),portal=True,name='west portal')
world_hdri('autumn_field',1.15,75)

# Bookcases are built to the ceilings, with cupboards, stiles, unevenly filled shelves.
anchors=[]
def shelf(n,x,y,yaw,height,width=1.3):
 a=math.radians(yaw)
 def pt(u,v,z):return (x+u*math.cos(a)-v*math.sin(a),y+u*math.sin(a)+v*math.cos(a),z)
 def b(suffix,c,d,m=wood):return block(n+'_'+suffix,pt(*c),d,m,yaw,.008)
 b('back',(0,.203,height/2),(width,.04,height),trim)
 for u in (-width/2+.035,width/2-.035):b('stile',(u,0,height/2),(.07,.45,height))
 b('plinth',(0,0,.065),(width,.48,.13))
 for u in (-width/4,width/4):
  b('lower cupboard',(u,-.196,.37),(width/2-.045,.055,.49))
  b('raised door panel',(u,-.23,.37),(width/2-.15,.018,.36),trim)
  pp=pt(u+.13,-.26,.43);cylinder(n+'_knob',pp,(pp[0],pp[1]-.022,pp[2]),.018,brass)
 levels=[];z=.64
 while z+.31<height:
  b('shelf',(0,0,z-.022),(width-.09,.43,.044));levels.append(z);z+=.365
 b('cornice',(0,0,height-.045),(width+.035,.49,.09))
 for j,z in enumerate(levels):
  if rng.random()<.36:
   side=rng.choice((-1,1))
   px,py,_=pt(-.19*side,-.035,z)
   place('book_encyclopedia_set_01',px,py,z=z,yaw=yaw,scale=rng.uniform(.97,1.06),name=n+'_volumes')
   px,py,_=pt(.40*side,-.01,z)
   if rng.random()<.45:place(rng.choice(['antique_ceramic_vase_01','ceramic_vase_02','brass_vase_04']),px,py,z=z,scale=.62,yaw=rng.uniform(-30,30),name=n+'_ceramic')
   else:book_row(px,py,z,yaw,.17,rng,name=n+'_books')
  else:
   # a measured row, kept away from the side boards
   px,py,_=pt(rng.uniform(-.04,.04),-.04,z)
   book_row(px,py,z+.001,yaw,rng.uniform(.87,1.02),rng,name=n+'_books')
 anchors.append(n)
for i,x in enumerate((-5.17,-3.81,-2.45,-1.09)):shelf('study_case_'+str(i),x,6.44,0,3.56)
for i,y in enumerate((4.14,5.51)):shelf('west_case_'+str(i),-5.64,y,90,3.56)
for i,x in enumerate((.89,2.25,3.61)):shelf('reading_case_'+str(i),x,6.44,0,2.97)
for i,y in enumerate((1.08,2.45,3.82,5.19)):shelf('east_case_'+str(i),4.44,y,-90,2.97)

# Worn woven rugs with narrow contrasting bindings and individual fringe threads.
def carpet(n,x0,y0,x1,y1,mat):
 box(n,(x0,y0,.001),(x1,y1,.012),mat,.008)
 for xx in (x0+.06,x1-.06):box(n+' border',(xx-.022,y0+.03,.012),(xx+.022,y1-.03,.014),rug2)
 for yy in (y0+.06,y1-.06):box(n+' border',(x0+.03,yy-.022,.012),(x1-.03,yy+.022,.014),rug2)
 for i in range(int((x1-x0)/.022)):
  x=x0+.015+i*.022
  for y,sg in ((y0,-1),(y1,1)):cylinder(n+' fringe',(x,y,.009),(x+rng.uniform(-.008,.008),y+sg*rng.uniform(.025,.055),.006),.0018,ivory)
carpet('study rust rug',-4.95,1.6,-1.2,4.7,rug)
carpet('reading moss rug',.65,3.72,3.55,5.82,rug2)

# Broad partner's desk, leather writing inset, drawers and visible hardware.
dx,dy=-3.0,2.65
block('scholar_desk_top',(dx,dy,.79),(2.55,1.13,.09),wood,bevel=.025)
block('desk leather writing inset',(dx,dy,.838),(1.38,.79,.006),leather,bevel=.015)
for x in (dx-.94,dx+.94):
 block('scholar_desk_pedestal',(x,dy,.385),(.49,.93,.74),wood)
 for yy in (dy-.48,dy+.48):
  for z in (.19,.39,.59):
   block('scholar_desk_drawer',(x,yy,z),(.43,.035,.18),trim)
   cylinder('drawer brass pull',(x-.065,yy+(-.035 if yy<dy else .035),z),(x+.065,yy+(-.035 if yy<dy else .035),z),.009,brass)
 for xx in (x-.18,x+.18):
  for yy in (dy-.35,dy+.35):block('desk bun feet',(xx,yy,.06),(.12,.12,.12),trim)
place('gallinera_chair',-3.03,3.72,z=.014,yaw=-7,name='desk_chair')
# papers are layered from the actual top, not sunk into the leather inset.
papers(-3.72,2.5,.841,28,w=.31,d=.24,yaw=-8)
papers(-2.7,2.72,.842,12,w=.34,d=.25,yaw=11)
papers(-3.07,2.35,.842,3,w=.31,d=.23,yaw=-5)
place('binder_notebook',-3.15,2.86,z=.842,exact=['binder_notebook'],yaw=-14,name='open_field_journal')
place('vintage_microscope',-2.04,2.85,z=.837,yaw=-25,name='brass_microscope')
place('seadogs_compass',-2.65,2.30,z=.841,yaw=15,name='navigation_compass')
place('Camera_01',-3.88,2.96,z=.837,exact=['Camera_01'],yaw=15,name='field_camera')
for x,y,num in ((-2.55,3.04,3),(-3.53,3.03,2)):
 z=.837
 for k in range(num):z=folio(x,y,z,.28,.21,.04,rng.uniform(-9,9))
# Short nonlinguistic ruled strokes on a few exposed notes, plus a survey diagram.
for i in range(12):
 x=-3.79+rng.uniform(-.01,.01);y=2.43+i*.012
 cylinder('pencilled notes',(x,y,.891),(x+rng.uniform(.08,.20),y+.005,.891),.00065,ink)
for r in (.032,.063):ring('survey circles',(-3.07,2.35,.848),r,.0007,ink)
cylinder('survey cross',(-3.16,2.35,.848),(-2.98,2.35,.848),.0007,ink)
place('brass_vase_03',-2.03,2.30,z=.837,name='pencil_cup')
for i in range(7):
 x=-2.03+rng.uniform(-.02,.02);y=2.3+rng.uniform(-.02,.02)
 cylinder('drawing pencil',(x,y,.94),(x+rng.uniform(-.025,.025),y+rng.uniform(-.025,.025),1.15+rng.uniform(-.02,.025)),.0035,trim)
for i in range(3):cylinder('pencil left out',(-3.39+i*.019,2.40,.853),(-3.35+i*.019,2.57,.853),.003,trim)
# A shaded task lamp constructed with opaque enamel and a visible warm underside.
cylinder('desk lamp base',(-3.82,2.24,.837),(-3.82,2.24,.86),.10,brass)
cylinder('desk lamp stem',(-3.82,2.24,.86),(-3.82,2.24,1.25),.014,brass)
bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=.15,radius2=.055,depth=.16,location=(-3.82,2.24,1.26))
o=bpy.context.object;o.name='desk lamp opaque green shade';o.data.materials.append(leather);baked(o)
light('AREA',(-3.82,2.24,1.17),13,col=(1,.69,.38),size=.22,name='desk warm light')

# Globe-like celestial teaching instruments: patinated spheres, engraved meridians,
# brass equators and support rings, all opaque and resting on turned bases.
globe=flat('patinated celestial globe',(.16,.25,.20),.66,.22)
nt=globe.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=5;noise.inputs['Detail'].default_value=4
ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.36;ramp.color_ramp.elements[0].color=(.035,.10,.09,1);ramp.color_ramp.elements[1].position=.62;ramp.color_ramp.elements[1].color=(.42,.31,.13,1);nt.links.new(noise.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],b.inputs['Base Color'])
def celestial(n,x,y,z,r):
 cylinder(n+'_base',(x,y,z),(x,y,z+.045),r*.65,wood)
 cylinder(n+'_stem',(x,y,z+.045),(x,y,z+r*.8),r*.09,brass)
 c=(x,y,z+r*1.75)
 bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=r,location=c)
 o=bpy.context.object;o.name=n+'_sphere';o.data.materials.append(globe)
 for p in o.data.polygons:p.use_smooth=True
 baked(o)
 for lat in (-60,-30,0,30,60):
  a=math.radians(lat);ring(n+'_latitude',(x,y,c[2]+r*math.sin(a)),r*math.cos(a)+.001,.0018,brass)
 for a in (0,math.pi/3,2*math.pi/3):ring(n+'_meridian',c,r+.002,.0018,brass,(math.pi/2,0,a))
 ring(n+'_gimbal',c,r*1.14,.012,brass,(math.pi/2,math.radians(18),0))
 ring(n+'_horizon',c,r*1.19,.011,brass)
 cylinder(n+'_support',(x,y,z+.05),(x,y,c[2]-r*1.14),r*.07,brass)
place('chinese_console_table',-3.8,.37,scale=1.15,yaw=180,name='window_console')
ct=top('chinese_console_table',1.15)
celestial('large_celestial_globe',-4.14,.37,ct,.265)
zz=ct
for k in range(3):zz=folio(-3.25,.37,zz,w=.29,d=.25,h=.045,yaw=-5+k*3)
place('chinese_cabinet',-.46,1.01,yaw=-90,scale=.85,name='lacquer_cabinet')
fill_shelf(-.46,1.01,-90,.68,2.40,rng,extras=('ceramic_vase_02',),name='cabinet_references')
anchors.append('lacquer_cabinet')
place('chinese_screen_panels',-1.10,5.12,scale=1.15,yaw=9,name='study_screen')
anchors.append('study_screen')
place('wooden_ladder',-4.86,5.34,yaw=-12,scale=.84,name='library_steps')
# Floor disorder stays near furniture, leaving the doorway and main aisle open.
for x,y,num in ((-1.98,3.38,5),(-5.31,3.54,4),(.55,5.92,3)):
 z=0
 for k in range(num):z=folio(x+rng.uniform(-.025,.025),y,z,.31,.24,rng.uniform(.035,.06),rng.uniform(-14,14))

# Reading room: Chinese daybed, tea table, scientific reference cabinet.
place('chinese_sofa',1.0,4.95,yaw=90,scale=.85,z=.014,name='reading_daybed')
place('chinese_tea_table',2.40,4.92,z=.014,scale=.95,yaw=5,name='reading_table')
tt=top('chinese_tea_table',.95)+.014
papers(2.32,4.79,tt,8,.24,.19,13)
place('antique_ceramic_vase_01',2.53,5.08,z=tt,scale=.56,name='reading_vase')
place('seadogs_compass',2.55,4.70,z=tt,yaw=-30,name='reading_compass')
place('chinese_stool',1.93,3.81,scale=.72,yaw=-14,z=.014,name='reading_stool')
place('vintage_wooden_drawer_01',1.70,.66,scale=.78,yaw=180,name='specimen_drawers')
vt=top('vintage_wooden_drawer_01',.78)
celestial('small_celestial_globe',1.39,.65,vt,.17)
papers(2.04,.65,vt,23,.25,.20,-5)
place('mantel_clock_01',2.09,.65,z=vt+.0391,skip=['glass'],scale=.72,yaw=180,name='little_clock')
anchors.append('specimen_drawers')
# An opaque inset entrance door and paintings occupy the otherwise bare wall sections.
block('entry_door',(.163,5.18,1.15),(.055,1.05,2.3),wood)
for y in (4.87,5.49):
 for z in (.66,1.57):block('entry_door inset',(.20,y,z),(.035,.46,.68),trim)
cylinder('entry brass handle',(.24,4.80,1.08),(.24,4.94,1.08),.013,brass)
anchors.append('entry_door')
place('fancy_picture_frame_02',-.18,4.66,z=1.45,yaw=-90,scale=.8,name='small_painting')
place('hanging_picture_frame_02',-1.22,.13,z=1.53,yaw=180,name='study_landscape')
place('potted_plant_02',-5.41,.52,scale=.75,name='window_plant')
# ceiling practicals: tops meet ceilings, with visible fixtures around warm light sources.
for x,y,h,pow in ((-3.0,4.62,3.65,185),(2.45,3.15,3.05,140)):
 place('chinese_chandelier',x,y,z=h-top('chinese_chandelier')*.85,scale=.85,name='pendant')
 light('POINT',(x,y,h-.84),pow,col=(1,.77,.47),size=.17,name='lantern light')
# Small framed art, side-table stacks and a second screen bring human scale to the room.
place('chinese_screen_panels',.54,1.30,yaw=90,scale=.8,name='reading_screen')
anchors.append('reading_screen')
# Freeze imported library animation/drivers at the assembled pose.
for ob in list(s.objects):
 mw=ob.matrix_world.copy()
 ob.animation_data_clear()
 ob.matrix_world=mw
 if ob.data and hasattr(ob.data,'animation_data_clear'):ob.data.animation_data_clear()
 if ob.type=='MESH' and ob.data.shape_keys:ob.data.shape_keys.animation_data_clear()
for mat in bpy.data.materials:
 mat.animation_data_clear()
 if mat.node_tree:mat.node_tree.animation_data_clear()
# Saved scene contains only static geometry, CPU settings and the walkable bounds.
s['study_mesh_count']=sum(o.type=='MESH' for o in s.objects)
print('STATIC_AUDIT',s['study_mesh_count'],'meshes',sum(bool(o.animation_data) for o in s.objects),'animated objects',s.cycles.device,s.render.threads,flush=True)
s['study_materials']=json.dumps(['Planks037A','WoodFloor039','Wallpaper001C','Wallpaper002C','Planks037A','Paper006','Leather030','Fabric084','Fabric061'])
finish(ROOT/'out'/'study_home_office.blend',anchors,[-5.70,.22,4.55,6.40],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'study_home_office',[
 ((-1.0,1.65,1.5),(-4.1,4.65,1.6)),
 ((-4.75,4.45,1.5),(-.15,2.65,1.45)),
 ((.85,2.65,1.5),(3.25,5.55,1.5)),
 ((3.55,5.75,1.5),(.75,1.65,1.35)),
 ((-2.95,1.10,1.5),(-2.95,2.7,.95)),
 ((-3.4,4.86,1.5),(-3.8,6.42,1.52)),
 ],samples=48,threads=16)
