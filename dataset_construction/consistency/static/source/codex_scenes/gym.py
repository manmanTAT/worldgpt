"""A used basement boxing club and its adjoining changing room. CC0 surfaces/props."""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *

s=reset(); rng=random.Random(284); H_=2.92
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
s.view_settings.exposure=.45
s.render.resolution_x=768; s.render.resolution_y=432
s.render.image_settings.file_format='PNG'; s.render.film_transparent=False
bpy.context.preferences.filepaths.save_version=0
concrete=pbr('Concrete036',2.1,tint=(.66,.65,.57),bump=.22)
paint=pbr('Plaster004',2.2,tint=(.24,.34,.29),bump=.18)
brick=pbr('Bricks109B',1.65,tint=(.64,.58,.48),bump=.3)
steel=pbr('Metal049A',1.1,tint=(.29,.32,.31),rough=.56,bump=.17)
ochre=pbr('Metal049A',1.4,tint=(.62,.34,.085),rough=.53,bump=.12)
lockerpaint=pbr('Metal048A',1.15,tint=(.28,.38,.34),rough=.62,bump=.15)
wood=pbr('Wood058',1.8,tint=(.53,.39,.24),bump=.2)
leather=pbr('Leather030',.65,tint=(.14,.13,.11),rough=.65,bump=.2)
redleather=pbr('Leather037',.8,tint=(.38,.075,.045),rough=.61,bump=.21)
tanleather=pbr('Leather026',.8,tint=(.5,.3,.12),rough=.64,bump=.2)
towelmat=pbr('Fabric030',.35,tint=(.65,.67,.56),rough=.95,bump=.22)
towelblue=pbr('Fabric030',.35,tint=(.18,.28,.32),rough=.95,bump=.22)
tile=pbr('Tiles043',1.6,tint=(.66,.66,.57),bump=.12)
black=flat('black enamel',(.024,.029,.028),.55,.35)
chrome=flat('brushed bar steel',(.33,.36,.36),.32,.8)
rubber=flat('worn rubber',(.028,.033,.033),.88)
# World-space grain and tiny EPDM flecks; no oversize bump or painted-on grid.
nt=rubber.node_tree; bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
tc=nt.nodes.new('ShaderNodeTexCoord'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=175
nt.links.new(tc.outputs['Object'],n.inputs['Vector']); ramp=nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position=.35; ramp.color_ramp.elements[0].color=(.018,.022,.023,1)
ramp.color_ramp.elements[1].position=.78; ramp.color_ramp.elements[1].color=(.085,.095,.092,1)
nt.links.new(n.outputs['Fac'],ramp.inputs[0]); nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=.22; bump.inputs['Distance'].default_value=.002
nt.links.new(n.outputs['Fac'],bump.inputs['Height']); nt.links.new(bump.outputs[0],bs.inputs['Normal'])
white=flat('aged ivory fittings',(.66,.65,.56),.67)
seam=flat('leather piping',(.065,.052,.039),.8)
lampmat=flat('warm fluorescent',(.8,.79,.65),.5,emit=(1,.88,.66),strength=3)

def bake(o,mat):
 o.data.transform(o.matrix_world); o.matrix_world=Matrix.Identity(4); o.data.materials.append(mat)
 return o
def cyl(name,a,b,r,mat,verts=32,bev=.003):
 a,b=Vector(a),Vector(b); d=b-a
 bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=d.length,location=(a+b)/2)
 o=bpy.context.object; o.name=name; o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); bake(o,mat)
 for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
 if bev:
  mod=o.modifiers.new('edge wear','BEVEL'); mod.width=bev; mod.segments=2
 return o
def tor(name,p,major,minor,mat,axis='Z'):
 bpy.ops.mesh.primitive_torus_add(major_segments=40,minor_segments=8,location=p,major_radius=major,minor_radius=minor)
 o=bpy.context.object;o.name=name
 if axis=='X':o.rotation_euler[1]=math.pi/2
 if axis=='Y':o.rotation_euler[0]=math.pi/2
 bake(o,mat)
 for f in o.data.polygons:f.use_smooth=True
 return o
def ball(name,p,r,mat):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=r,location=p)
 o=bpy.context.object;o.name=name;bake(o,mat)
 for f in o.data.polygons:f.use_smooth=True
 return o
def localbox(name,c,lo,hi,mat,yaw=0,bevel=.01):
 o=box(name,lo,hi,mat,bevel)
 o.data.transform(Matrix.Translation(c)@Matrix.Rotation(math.radians(yaw),4,'Z'));return o
def folded(x,y,z,count=3,blue=False,yaw=0):
 for j in range(count):
  xx=x+rng.uniform(-.025,.025); yy=y+rng.uniform(-.02,.02); zz=z+j*.047
  localbox('folded towel',(xx,yy,zz),(-.22,-.15,0),(.22,.15,.045),towelblue if blue else towelmat,yaw+rng.uniform(-4,4),.017)
  localbox('towel folded hem',(xx,yy,zz),(-.2,-.153,.011),(.2,-.149,.017),towelblue if blue else towelmat,yaw,.002)
def bottle(x,y,z,col=ochre):
 cyl('opaque sports bottle',(x,y,z+.008),(x,y,z+.19),.038,col)
 cyl('bottle shoulder',(x,y,z+.19),(x,y,z+.215),.029,col)
 cyl('bottle cap',(x,y,z+.215),(x,y,z+.24),.026,black)

# An L-shaped basement, high street-level openings, a low side room and a deep beam.
box('main slab',(-5.65,-.15,-.15),(3.15,7.65,-.025),concrete)
box('changing floor',(3,-.15,-.12),(6.95,5.35,0),tile)
for i in range(9):
 for j in range(8):
  x=-5.5+i; y=j
  box('rubber flooring',(x+.002,y+.002,-.025),(min(x+.998,3),min(y+.998,7.5),0),rubber,.003) if x<3 and y<7.5 else None
wall('front',(-5.5,0),(6.8,0),H_,.25,concrete,base=black)
wall('rear',(-5.5,7.5),(3,7.5),H_,.25,brick,[(.6,2.15,2.12,2.74),(3.4,4.9,2.12,2.74),(6.1,7.7,2.12,2.74)],frame=steel,base=black)
wall('west',(-5.5,0),(-5.5,7.5),H_,.25,concrete,[(2,3.7,2.1,2.73)],base=black,frame=steel)
wall('partition',(3,0),(3,7.5),H_,.22,paint,[(1.25,3.15,0,2.25)],base=black,frame=ochre)
wall('changing east',(6.8,0),(6.8,5.2),2.63,.23,concrete,[(2.1,3.6,1.98,2.43)],base=black,frame=steel)
wall('changing rear',(3,5.2),(6.8,5.2),2.63,.23,paint,base=black)
box('ceiling main',(-5.65,-.15,H_),(3.15,7.65,H_+.16),concrete)
box('ceiling changing',(3,-.15,2.63),(6.95,5.35,2.78),concrete)
box('green west dado',(-5.369,.13,.14),(-5.351,7.37,1.28),paint)
box('green front dado',(-5.36,.128,.14),(2.87,.15,1.28),paint)
for y in (1.9,4.8):
 box('concrete ceiling beam',(-5.35,y-.13,2.56),(2.87,y+.13,H_),concrete,.018)
box('structural pier',(-1.31,4.63,0),(-.97,4.97,2.58),concrete,.018)
box('pier impact padding',(-1.34,4.60,.16),(-.94,5.0,1.45),redleather,.045)
for y in (1.9,4.8):
 box('wall pilaster',(-5.35,y-.16,0),(-5.16,y+.16,2.58),paint,.008)
for x0,x1 in ((-4.9,-3.35),(-2.1,-.6),(.6,2.2)):
 mullions('street window',(x0,7.5),(x1,7.5),2.12,2.74,steel,nx=3,nz=1)
 light('AREA',((x0+x1)/2,7.40,2.43),1,size=(x1-x0,.62),rot=(-90,0,0),portal=True,name='north daylight portal')
mullions('west window',(-5.5,2),(-5.5,3.7),2.1,2.73,steel,nx=4,nz=1)
light('AREA',(-5.39,2.85,2.42),1,size=(1.7,.63),rot=(90,0,90),portal=True)
mullions('changing window',(6.8,2.1),(6.8,3.6),1.98,2.43,steel,nx=3,nz=1)
light('AREA',(6.68,2.85,2.205),1,size=(1.5,.45),rot=(90,0,-90),portal=True)
world_hdri('abandoned_pathway',.7,45)

# Overhead services with union collars, hangers, wall drops and shut-off wheels.
for j,x in enumerate((-4.8,-4.55,2.48)):
 z=2.65 if j<2 else 2.74; radius=.045 if j==1 else .07
 cyl('ceiling heating pipe',(x,.2,z),(x,7.32,z),radius,ochre if j==0 else steel)
 for y in (.6,1.8,3.4,4.7,6.2,7.1):
  cyl('pipe union',(x,y-.045,z),(x,y+.045,z),radius+.014,steel)
  cyl('pipe suspension',(x,y,z+radius),(x,y,2.92),.009,chrome,12)
 cyl('pipe wall drop',(x,7.25,.25),(x,7.25,z),radius,steel)
 tor('valve wheel',(x,7.13,1.14),.09,.012,ochre,'Y')
 cyl('valve spindle',(x,7.10,1.14),(x,7.25,1.14),.016,chrome)
for x,y,ceiling in ((-3,2.1,2.92),(.8,2.25,2.92),(-3,5.15,2.92),(.75,6.1,2.92),(4.9,2.45,2.63)):
 for dx in (-.48,.48):cyl('fixture hanger',(x+dx,y,ceiling-.22),(x+dx,y,ceiling),.009,steel,12)
 box('fluorescent housing',(x-.72,y-.14,ceiling-.25),(x+.72,y+.14,ceiling-.18),white,.016)
 for dy in (-.075,.075):cyl('visible fluorescent tube',(x-.65,y+dy,ceiling-.28),(x+.65,y+dy,ceiling-.28),.024,lampmat,20)
 light('AREA',(x,y,ceiling-.32),130 if x<3 else 95,col=(.86,.94,1) if x<0 else (1,.86,.67),size=(1.35,.26),name='fluorescent practical')

# Heavy bags, stitched leather, reinforced cuffs and four suspension chains.
def heavybag(name,x,y,mat):
 cyl(name,(x,y,.48),(x,y,1.85),.235,mat,64,.065)
 for z in (.55,1.76):tor(name+' seam',(x,y,z),.234,.006,seam)
 for a in (0,math.pi/2,math.pi,3*math.pi/2):
  xx=x+.16*math.cos(a); yy=y+.16*math.sin(a)
  cyl(name+' strap',(xx,yy,1.79),(xx,yy,1.99),.022,black,12)
  for k in range(11):
   t=k/10; p=Vector((xx,yy,1.99)).lerp(Vector((x,y,2.51)),t)
   tor('bag chain',p,.018,.004,chrome,'Y' if k%2 else 'X')
 cyl('bag hook',(x,y,2.51),(x,y,2.78),.015,chrome)
 box('bag mount',(x-.12,y-.12,2.78),(x+.12,y+.12,2.92),steel,.008)
 # Small dark patch and laces are geometric detail, without printed branding.
 box(name+' patch',(x-.075,y-.239,1.42),(x+.075,y-.232,1.54),black,.006)
 for z in [1.58+i*.024 for i in range(7)]:cyl('bag stitch',(x-.045,y-.238,z),(x+.045,y-.238,z+.009),.0025,white,8,0)
heavybag('red heavy bag',-3.95,6.18,redleather)
heavybag('tan heavy bag',-2.15,6.48,tanleather)
for x in (-4.7,-4.05,-3.4,-2.75):
 box('boxing wall pad',(x,7.29,.35),(x+.59,7.365,1.91),leather,.035)
 for z in (.43,1.83):cyl('pad fixing',(x+.04,7.275,z),(x+.04,7.295,z),.013,chrome,12)

# Commercial power rack, bolted feet and adjustment holes. Bar rests in J cups.
for x in (.0,1.42):
 for y in (5.64,6.95):
  box('power rack foot',(x-.14,y-.18,0),(x+.14,y+.18,.045),black,.01)
  box('power rack upright',(x-.04,y-.04,.045),(x+.04,y+.04,2.3),ochre,.008)
  for z in [.4+i*.105 for i in range(16)]:
   cyl('rack adjustment hole',(x,y-.043,z),(x,y-.049,z),.012,black,12,0)
  for dx in (-.09,.09):cyl('rack base bolt',(x+dx,y,.045),(x+dx,y,.061),.017,chrome,6)
 box('power rack top rail',(x-.04,5.6,2.25),(x+.04,7.,2.33),ochre,.008)
 box('power rack safety',(x-.045,5.6,.71),(x+.045,7.,.78),steel,.005)
box('power rack rear crossmember',(-.04,6.91,.14),(1.46,6.99,.23),ochre,.005)
cyl('power rack pullup',(.0,5.64,2.26),(1.42,5.64,2.26),.017,black)
for x in (0,1.42):
 box('power rack J cup',(x-.065,5.48,1.35),(x+.065,5.67,1.4),black,.008)
 box('power rack J lip',(x-.065,5.46,1.35),(x+.065,5.49,1.45),black,.005)
cyl('barbell',(-.45,5.55,1.425),(1.87,5.55,1.425),.025,chrome)
def plate(name,x,y,z,r=.205,axis='X',thick=.055):
 # Annular plate leaves the actual bar bore open.
 vs=[];fs=[]; n=48
 for depth,rad in ((-thick/2,r),(thick/2,r),(-thick/2,.028),(thick/2,.028)):
  for i in range(n):
   a=2*math.pi*i/n; v=(depth,rad*math.cos(a),rad*math.sin(a))
   if axis=='Z':v=(v[1],v[2],v[0])
   vs.append((x+v[0],y+v[1],z+v[2]))
 for i in range(n):
  k=(i+1)%n
  fs.extend([(i,k,n+k,n+i),(2*n+i,3*n+i,3*n+k,2*n+k),(i,2*n+i,2*n+k,k),(n+i,n+k,3*n+k,3*n+i)])
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(rubber);o=bpy.data.objects.new(name,me);s.collection.objects.link(o)
 mod=o.modifiers.new('cast rounded rim','BEVEL');mod.width=.004;mod.segments=2
 tor(name+' raised rim',(x,y,z),r-.016,.006,black,axis)
for x in (-.18,-.25,1.60,1.67):plate('loaded weight',x,5.55,1.425)
for x in (-.34,1.76):cyl('barbell collar',(x-.018,5.55,1.425),(x+.018,5.55,1.425),.04,chrome)

def bench(name,x,y,yaw=0):
 for yy in (-.49,.49):
  localbox(name+' foot',(x,y,0),(-.34,yy-.065,0),(.34,yy+.065,.065),black,yaw)
  localbox(name+' leg',(x,y,0),(-.045,yy-.04,.05),(.045,yy+.04,.39),steel,yaw)
 localbox(name+' frame',(x,y,0),(-.045,-.65,.32),(.045,.65,.39),ochre,yaw)
 localbox(name+' pad',(x,y,0),(-.16,-.68,.39),(.16,.68,.48),leather,yaw,.04)
bench('rack bench',.71,6.12)
bench('free bench',-.25,3.65,-13)

# Two-tier dumbbell stand against west wall, with a varied, incomplete set.
for y in (2.45,4.35):
 box('dumbbell rack foot',(-5.15,y-.12,0),(-4.45,y+.12,.055),black,.012)
 box('dumbbell rack leg',(-4.87,y-.04,.03),(-4.79,y+.04,1.03),steel,.009)
for z,x in ((.63,-4.72),(1.02,-4.92)):
 box('dumbbell rack shelf',(x-.21,2.25,z-.045),(x+.21,4.55,z),steel,.008)
 box('dumbbell rack lip',(x+.19,2.25,z),(x+.22,4.55,z+.035),black,.003)
 for i in range(7):
  if z<.7 and i==4:continue
  y=2.43+i*.31+rng.uniform(-.018,.018);r=.08+.006*i
  cyl('dumbbell grip',(x-.13,y,z+r),(x+.13,y,z+r),.016,chrome)
  for dx in (-.15,.15):
   cyl('dumbbell hex head',(x+dx-.045,y,z+r),(x+dx+.045,y,z+r),r,rubber,6,.008)
   cyl('dumbbell end inset',(x+dx-.048,y,z+r),(x+dx+.048,y,z+r),.032,steel,24)
# Floor dumbbell is near the stand, out of the principal route.
for x in (-4.78,-4.49):cyl('left out dumbbell',(x-.04,1.95,.105),(x+.04,1.95,.105),.105,rubber,6)
cyl('left out dumbbell grip',(-4.78,1.95,.105),(-4.49,1.95,.105),.017,chrome)

# Plate tree with discrete pegs, spare plates, and a low stack.
box('plate tree base',(1.97,6.25,0),(2.65,6.9,.055),black,.012)
box('plate tree mast',(2.29,6.48,.05),(2.36,6.57,1.45),steel,.008)
for z in (.48,1.12):
 cyl('plate tree peg',(1.99,6.525,z),(2.67,6.525,z),.023,chrome)
 for x in (2.05,2.12,2.52,2.59):plate('stored plates',x,6.525,z,.19 if z<.6 else .145)
for j in range(4):plate('floor plate stack',2.25,5.55,.03+j*.06,.205,'Z')

# Equipment shelves and coach's work surface along the entrance wall.
for name,x in (('equipment shelf A',-4.55),('equipment shelf B',-3.18)):
 place('steel_frame_shelves_01',x,.47,yaw=180,name=name)
 levels=sorted(shelf_levels(x,.47,2.2))
 for i,z in enumerate(levels):
  if i<2:
   for dx in (-.27,.27):
    place('plastic_crate_03',x+dx,.47,z=z,yaw=180+rng.uniform(-3,3),scale=.9,name='equipment crate')
    # small training balls sit on the bottoms of open crates.
    for dd in (-.095,.095):ball('training ball',(x+dx+dd,.47,z+.14),.086,redleather if i==0 else leather)
  elif i==2:
   folded(x-.25,.47,z,3,blue=True);bottle(x+.17,.44,z);bottle(x+.34,.47,z,white)
  else:
   for dx in (-.3,0,.3):
    ball('medicine ball',(x+dx,.47,z+.13),.13,tanleather)
    tor('medicine ball seam',(x+dx,.47,z+.13),.13,.003,seam)
box('coach counter top',(-1.83,.22,.84),(.25,.85,.9),wood,.025)
for x in (-1.72,.14):box('coach counter leg',(x,.28,0),(x+.07,.78,.84),steel,.01)
box('coach counter shelf',(-1.72,.28,.2),(.21,.78,.24),wood,.01)
place('plastic_crate_02',-1.35,.54,z=.24,name='counter crate')
folded(-.55,.48,.24,4,True)
place('binder_notebook',-1.1,.55,z=.9,only=['closed'],yaw=17,name='coach notebook')
bottle(-.35,.5,.9);place('multi_cleaner_bottle',.04,.53,z=.9,name='counter spray')
place('metal_stool_02',-1.1,1.18,name='coach stool')
folded(-1.6,.52,.9,2)
place('wall_clock',-.7,.16,z=2.0,yaw=180,scale=1.25,name='gym clock')
# Solid entrance door, kickplate, hinges and handle.
box('entrance door',(1.25,.13,0),(2.33,.20,2.19),wood,.008)
for x in (1.2,2.33):box('door frame',(x,.12,0),(x+.05,.24,2.25),ochre,.006)
box('door lintel',(1.2,.12,2.19),(2.38,.24,2.25),ochre,.006)
box('door kickplate',(1.3,.204,.08),(2.28,.216,.42),steel,.003)
cyl('door handle',(1.41,.235,1.0),(1.57,.235,1.0),.016,chrome)
cyl('handle mount',(1.43,.20,1.0),(1.43,.25,1.0),.019,chrome)
place('power_box_01',2.83,4.05,z=1.13,yaw=-90,name='electrical cabinet')
cyl('electrical conduit',(2.81,4.05,1.63),(2.81,4.05,2.85),.013,steel)
place('industrial_wall_lamp',2.78,3.6,z=2.03,yaw=-90,name='doorway sconce')
light('POINT',(2.58,3.6,2.22),24,col=(1,.62,.3),size=.1)

# Changing room: vented steel locker banks on both ends, and a timber slat bench.
def locker(name,x,y,front=1):
 # front=1 faces -Y, front=-1 faces +Y.
 box(name+' shell',(x-.235,y-.25,.09),(x+.235,y+.25,1.93),lockerpaint,.012)
 face=y-.26*front
 for z in (.13,.97):
  box(name+' door',(x-.217,min(face,face-.018*front),z),(x+.217,max(face,face-.018*front),z+.81),lockerpaint,.006)
  for h in (z+.08,z+.59):
   for j in range(4):
    box(name+' vent',(x-.145,min(face-.02*front,face-.023*front),h+j*.028),(x+.145,max(face-.02*front,face-.023*front),h+j*.028+.008),black,.002)
  cyl(name+' lock',(x+.155,face,z+.4),(x+.155,face-.025*front,z+.4),.019,chrome)
  box(name+' pull',(x+.12,min(face-.045*front,face-.028*front),z+.32),(x+.14,max(face-.045*front,face-.028*front),z+.44),black,.006)
 for dx in (-.17,.17):box(name+' foot',(x+dx-.02,y-.18,0),(x+dx+.02,y+.18,.1),black,.004)
for i in range(6):locker('north lockers',3.72+i*.49,4.78)
for i in range(5):locker('south lockers',4.1+i*.49,.48,-1)
for x in (4.0,5.7):
 box('changing bench leg',(x-.055,2.5,0),(x+.055,3.0,.39),steel,.01)
for j in range(4):box('changing bench slat',(3.78,2.48+j*.135,.39),(6.0,2.59+j*.135,.435),wood,.018)
folded(4.2,2.7,.435,3);folded(5.68,2.71,.435,2,True,yaw=8);bottle(5.15,2.68,.435,white)
place('plastic_crate_02',5.57,2.72,z=0,name='underbench crate')
folded(5.56,2.72,.08,3)
place('plastic_container',3.65,3.92,scale=.65,name='laundry bin')
folded(3.65,3.92,.24,2)
for x in (4.15,5.3,6.0):
 place('plastic_crate_03',x,4.78,z=1.93,scale=.8,name='locker top kit crate')
 folded(x,4.78,1.98,2,True)
box('changing wall rail',(6.59,.9,1.5),(6.67,1.7,1.59),wood,.005)
for y in (1.04,1.3,1.56):
 cyl('coat hook',(6.61,y,1.54),(6.50,y,1.54),.012,chrome)
 ball('coat hook end',(6.50,y,1.56),.018,chrome)
place('metal_trash_can',6.25,3.95,only=['rust'],scale=.62,name='changing bin')
place('bleach_bottle',6.48,4.34,z=0,name='cleaning bottle')
# A shallow wall shelf dresses the partition's changing-room face.
box('towel shelf',(3.14,3.55,1.28),(3.52,4.5,1.33),wood,.009)
for y in (3.65,4.35):box('shelf bracket',(3.14,y,1.04),(3.19,y+.04,1.3),steel,.004)
folded(3.32,3.87,1.33,4,True,yaw=90)

anchors=['red heavy bag','tan heavy bag','boxing wall pad','power rack','dumbbell rack','equipment shelf A','equipment shelf B','north lockers','south lockers','entrance door','electrical cabinet']
print('MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'gym.blend',anchors,[-5.05,.95,6.4,7.08],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'gym',[
 ((1.7,1.5,1.5),(-2.0,5.7,1.32)),
 ((-3.15,4.35,1.5),(.7,5.9,1.2)),
 ((-2.5,3.3,1.5),(-2.4,.45,1.15)),
 ((3.65,1.65,1.5),(5.35,4.3,1.2)),
 ((-3.18,3.3,1.5),(-4.92,3.35,.92)),
 ((4.65,3.25,1.5),(4.85,4.8,1.15)),
 ((-3.92,4.62,1.5),(-3.95,6.18,1.35)),
 ],samples=48,threads=16)
