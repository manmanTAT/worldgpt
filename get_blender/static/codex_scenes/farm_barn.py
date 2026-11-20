"""A working timber livestock barn, with empty stalls and a rear feed store."""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *

s=reset(); rng=random.Random(427)
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.filepaths.file_preview_type='NONE'
s.view_settings.exposure=1.1
wood=pbr('WoodFloor044',2.0,tint=(.32,.29,.24),rough=.86,bump=.25)
timber=pbr('WoodFloor062',1.8,tint=(.27,.22,.16),rough=.9,bump=.3)
lightwood=pbr('WoodFloor044',1.8,tint=(.63,.53,.36),rough=.85,bump=.25)
earth=pbr('Ground106',1.6,tint=(.85,.73,.49),rough=.95,bump=.35)
iron=flat('forged iron',(.065,.072,.067),.75,.65)
twine=flat('hemp twine',(.28,.22,.105),.95)
straw=[flat('straw_%d'%i,c,.97) for i,c in enumerate(((.31,.22,.08),(.47,.34,.13),(.62,.47,.21),(.39,.29,.11),(.56,.40,.15)))]
hay=flat('compressed hay',(.43,.31,.12),.95)
nt=hay.node_tree; bs=nt.nodes.get('Principled BSDF'); noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=95
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.6;bp.inputs['Distance'].default_value=.035;nt.links.new(noise.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs[0],bs.inputs['Normal'])
cr=nt.nodes.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].color=(.18,.11,.025,1);cr.color_ramp.elements[1].color=(.63,.47,.19,1)
nt.links.new(noise.outputs['Fac'],cr.inputs[0]);nt.links.new(cr.outputs[0],bs.inputs['Base Color'])
for mat in (wood,timber,lightwood):
 nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');old=bs.inputs['Base Color'].links[0].from_socket
 tex=nt.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=3.8;tex.inputs['Detail'].default_value=5
 coords=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(coords.outputs['Object'],tex.inputs[0])
 ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.25;ramp.color_ramp.elements[0].color=(.18,.17,.145,1);ramp.color_ramp.elements[1].position=.72;ramp.color_ramp.elements[1].color=(1,1,.95,1)
 mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.52
 nt.links.new(tex.outputs['Fac'],ramp.inputs[0]);nt.links.new(old,mix.inputs[1]);nt.links.new(ramp.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])

def beam(name,a,b,w,d,mat=timber):
 a,b=Vector(a),Vector(b); v=b-a
 o=box(name,(-w/2,-d/2,-v.length/2),(w/2,d/2,v.length/2),mat,.006)
 vz=v.normalized(); ref=Vector((0,1,0)) if abs(vz.y)<.99 else Vector((0,0,1))
 vx=ref.cross(vz).normalized();vy=vz.cross(vx)
 R=Matrix((vx,vy,vz)).transposed().to_4x4()
 M=Matrix.Translation((a+b)/2)@R
 o.data.transform(M); return o

def rod(name,a,b,r,mat=iron,vertices=10):
 a,b=Vector(a),Vector(b);v=b-a
 bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=v.length,location=(a+b)/2)
 o=bpy.context.object;o.name=name;o.data.materials.append(mat)
 M=Matrix.Translation((a+b)/2)@v.to_track_quat('Z','Y').to_matrix().to_4x4()
 o.data.transform(M);o.matrix_world=Matrix.Identity(4);return o

def strips(name,segments):
 vs=[];fs=[];mi=[]
 for a,b,w,matidx in segments:
  a,b=Vector(a),Vector(b);v=(b-a).normalized();side=v.cross(Vector((0,0,1)))
  if side.length<.1:side=v.cross(Vector((0,1,0)))
  side.normalize();side*=w/2;j=len(vs);vs.extend((a-side,a+side,b+side,b-side));fs.append((j,j+1,j+2,j+3));mi.append(matidx)
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs)
 for m in straw:me.materials.append(m)
 for p,i in zip(me.polygons,mi):p.material_index=i
 o=bpy.data.objects.new(name,me);s.collection.objects.link(o)

def bale(name,x,y,z,yaw=0):
 # Small rectangular bales: 0.96 x 0.52 x 0.45 m, tied twice.
 M=Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(yaw),4,'Z')
 o=box(name,(-.48,-.26,0),(.48,.26,.45),hay,.045);o.data.transform(M)
 seg=[]
 for i in range(1100):
  face=rng.randrange(3);u=rng.uniform(-.46,.46);v=rng.uniform(-.245,.245);h=rng.uniform(.015,.435);l=rng.uniform(.025,.13)
  if face==0:a=(u,v,.456+rng.uniform(0,.006));b=(max(-.48,min(.48,u+l)),v+rng.uniform(-.018,.018),a[2])
  elif face==1:a=(u,-.264,h);b=(max(-.48,min(.48,u+l)),-.267,h+rng.uniform(-.012,.012))
  else:a=(.484,v,h);b=(.487,max(-.26,min(.26,v+l)),h+rng.uniform(-.01,.01))
  seg.append((M@Vector(a),M@Vector(b),rng.uniform(.0015,.004),rng.randrange(5)))
 strips(name+'_fibres',seg)
 for u in (-.28,.28):
  pts=[(u,-.268,.01),(u,-.268,.46),(u,.268,.46),(u,.268,.01),(u,-.268,.01)]
  for a,b in zip(pts,pts[1:]):rod(name+'_tie',M@Vector(a),M@Vector(b),.006,twine,6)

# Earth continues beyond the open doors; the camera bounds remain inside.
box('packed dirt',(-70,-80,-.18),(70,40,0),earth)
for x in range(-12,13,3):
 box('yard fence post',(x-.065,-10.1,0),(x+.065,-9.95,1.25),timber)
for z in (.45,.95):box('yard fence rail',(-12,-10.12,z),(12,-10.03,z+.12),timber)
# Individual horizontal boards, with windows cut into the east wall.
for side in (-5,5):
 for j in range(18):
  z=.2*j
  spans=[(0,12)]
  if side==5 and 1.2<=z<2.6:spans=[(0,2.2),(4.5,6.5),(8,9.8),(11.4,12)]
  for k,(a,b) in enumerate(spans):box('weatherboard', (side-.065,a,z),(side+.065,b,z+.193),wood,.003)
for y in (0,12):
 for j in range(18):
  z=.2*j; spans=[(-5,-1.7),(1.7,5)] if y==0 and z<3.2 else [(-5,5)]
  for a,b in spans:box('end boards',(a,y-.07,z),(b,y+.07,z+.195),wood,.003)
 # Triangular gable boards following the roof pitch.
 for j in range(10):
  z=3.6+j*.2;w=5*(1-(z-3.6)/2)
  box('gable boards',(-w,y-.07,z),(w,y+.07,z+.195),wood)
# Roof panels, rafters, king posts, and diagonal bracing.
for side in (-1,1):
 beam('roof sheathing',(side*5.2,6,3.52),(0,6,5.6),.12,12.6,wood)
for y in (.25,3.1,6.2,9.1,11.75):
 for x in (-4.82,4.82):
  box('main posts',(x-.12,y-.13,0),(x+.12,y+.13,3.7),timber,.012)
  beam('knee brace',(x,y,2.65),(x-math.copysign(.85,x),y,3.6),.15,.16)
 beam('tie beam',(-4.95,y,3.55),(4.95,y,3.55),.24,.25)
 beam('king post',(0,y,3.55),(0,y,5.57),.19,.19)
 for side in (-1,1):
  beam('principal rafter',(side*5.12,y,3.55),(0,y,5.65),.21,.22)
  beam('roof strut',(side*2.8,y,3.6),(side*.6,y,5.3),.13,.14)
for x in (-3.4,-1.7,1.7,3.4):beam('purlin',(x,-.2,5.6-abs(x)*.4),(x,12.2,5.6-abs(x)*.4),.13,.15)
for y in (2.2,4.5,6.5,8,9.8,11.4):box('window jamb',(4.87,y-.055,1.13),(5.12,y+.055,2.68),timber)
for a,b in ((2.2,4.5),(6.5,8),(9.8,11.4)):
 for z in (1.15,2.6):box('window frame',(4.86,a-.06,z),(5.14,b+.06,z+.07),timber)
 mullions('window bars',(5,a),(5,b),1.2,2.6,iron,4,1,.018)
 light('AREA',(4.96,(a+b)/2,1.9),1,size=(b-a,1.4),rot=(90,0,-90),portal=True,name='window portal')
 light('AREA',(4.84,(a+b)/2,2.05),260,col=(.81,.89,1),size=(b-a,1.25),rot=(90,0,90),name='window daylight')
# Two massive sliding doors sit on their tracks beside the open entrance.
for a,b,n in ((-4.75,-1.78,'door_left'),(1.78,4.75,'door_right')):
 for i in range(15):
  x=a+(b-a)*i/15;box(n,(x,-.17,.035),(x+(b-a)/15-.008,-.075,3.16),lightwood,.004)
 for z in (.35,2.8):box(n+'_rail',(a,-.23,z),(b,-.17,z+.15),timber)
 beam(n+'_brace',(a+.1,-.24,.5),(b-.1,-.24,2.8),.13,.09)
 for x in (a+.2,b-.2):rod('door roller',(x,-.12,3.1),(x,-.12,3.42),.035)
 box('door pull',((a+b)/2-.04,-.29,1.25),((a+b)/2+.04,-.22,1.55),iron,.02)
box('door track',(-4.95,-.15,3.34),(4.95,-.07,3.42),iron)
light('AREA',(0,.01,1.6),1,size=(3.4,3.2),rot=(90,0,0),portal=True,name='big door portal')
light('AREA',(0,.05,2),420,col=(.88,.94,1),size=(3.25,2.9),rot=(90,0,0),name='door daylight')

# Stall partitions and gates, solid lower panels and spaced upper rails.
def partition(name,a,b,height=1.65):
 a,b=Vector(a),Vector(b);length=(b-a).length;n=int(length/.19)
 for i in range(n):
  u=a.lerp(b,(i+.5)/n);beam(name,(u.x,u.y,.12),(u.x,u.y,1.18),length/n-.009,.075,lightwood)
 for z in (.13,1.16,height):beam(name+'_rail',(a.x,a.y,z),(b.x,b.y,z),.12,.11)
 for t in (0,1):
  u=a.lerp(b,t);box(name+'_post',(u.x-.08,u.y-.08,0),(u.x+.08,u.y+.08,height+.1),timber,.009)
 for i in range(1,n,3):
  u=a.lerp(b,i/n);rod(name+'_peg',(u.x,u.y,1.18),(u.x,u.y,height),.018)
for y in (2.2,5.45,8.7):partition('stall_divider',(-4.85,y,0),(-1.65,y,0),1.82)
partition('stall_gate_a',(-1.65,2.2,0),(-1.65,4.0,0),1.58)
partition('stall_gate_b',(-1.65,5.45,0),(-1.65,7.25,0),1.58)
for y in (3.1,6.35):
 for z in (.35,1.02):box('gate hinge',(-1.56,y-.48,z),(-1.52,y+.48,z+.055),iron)
 # Low manger mounted against the outer wall.
 box('manger floor',(-4.76,y-.7,.37),(-4.10,y+.7,.43),lightwood)
 for x in (-4.76,-4.12):box('manger lip',(x-.035,y-.7,.43),(x+.035,y+.7,.72),lightwood)
 for yy in (y-.7,y+.7):box('manger end',(-4.76,yy-.03,.36),(-4.08,yy+.03,.72),lightwood)
 for yy in (y-.55,y+.55):box('manger leg',(-4.7,yy-.05,0),(-4.16,yy+.05,.37),timber)
 bale('manger hay',-4.43,y,.43,90)

# Tall partition creates a feed room with a 1.6 m doorway and return wall.
wall('feed partition',(.4,9),(5,9),2.65,.12,wood,[(.8,2.4,0,2.3)],frame=timber)
partition('feed_return',(.4,9,0),(.4,11.85,0),2.1)
for x in (.45,1.2,2.8,4.85):box('feed post',(x-.06,8.87,0),(x+.06,9.13,2.68),timber)
for x in (3.05,3.35,3.65,3.95,4.25,4.55,4.8):box('feed panel battens',(x-.02,8.91,.05),(x+.02,8.93,2.62),lightwood)

# Stored bales on an uneven loading stack in the rear left bay.
for row in range(3):
 for col in range(3):
  for tier in range(2 if col==2 else 3):bale('hay_stack',-4.12+col*1.02,9.5+row*.59,tier*.46,rng.uniform(-2,2))
place('wooden_ladder_02',-1.5,10.8,yaw=12,name='loft_ladder')
place('wooden_ladder',3.95,1.25,yaw=-18,name='step_ladder')
for x,y,yw,n in ((3.85,6.6,12,'barrel_a'),(4.45,7.55,-15,'barrel_b'),(3.25,7.5,41,'barrel_c'),(.85,11.3,0,'feed_barrel')):
 place('wine_barrel_01',x,y,yaw=yw,name=n)
place('wooden_bucket_02',3.55,5.65,yaw=20,name='tub')
for x,y in ((-2.3,4.65),(-2.25,7.85),(3.1,10.95),(2.9,1.7)):
 place('wooden_bucket_01',x,y,yaw=rng.uniform(-35,35),name='feed_bucket')
place('wooden_broom',4.7,5.2,yaw=-75,name='broom')

# Heavy potting / repair bench, with a tool backboard and genuinely supported props.
box('bench top',(3.95,2.35,.88),(4.8,4.55,.98),lightwood,.015)
for x in (4.02,4.69):
 for y in (2.45,4.45):box('bench leg',(x-.06,y-.06,0),(x+.06,y+.06,.88),timber,.01)
box('bench shelf',(4,2.4,.25),(4.74,4.5,.31),wood)
for i in range(7):box('tool_board',(4.83,2.38+i*.3,1.0),(4.89,2.67+i*.3,2.05),lightwood,.005)
for aid,y in (('wooden_axe',2.7),('wooden_axe_02',3.2),('sledgehammer_01',3.75)):
 place(aid,4.75,y,z=1.05,yaw=90,name='wall_tool')
 hookz=1.05+top(aid)-.08
 rod('tool peg',(4.86,y,hookz),(4.68,y,hookz),.015)
place('metal_toolbox',4.32,4.18,z=.98,yaw=-90,name='bench_toolbox')
place('handsaw_wood',4.35,3.1,z=.98,yaw=-8,name='saw')
place('wooden_bowl_01',4.33,3.65,z=.98,name='nail bowl')
mallet=place('wooden_hammer_01',4.12,2.6,z=.98,yaw=20,name='mallet')
bpy.context.view_layer.update()
M=Matrix.Translation((4.12,2.6,.98))@Matrix.Rotation(math.pi/2,4,'Y')@Matrix.Translation((-4.12,-2.6,-.98))
for o in mallet:o.matrix_world=M@o.matrix_world
bpy.context.view_layer.update()
minz=min((o.matrix_world@Vector(v)).z for o in mallet for v in o.bound_box)
for o in mallet:o.location.z+=.98-minz
place('wooden_crate_01',4.35,2.95,z=.31,yaw=90,scale=.85,name='bench crate')
place('wooden_crate_01',4.35,3.9,z=.31,yaw=90,scale=.85,name='bench crate')
place('folding_wooden_stool',3.35,3.8,yaw=12,name='work stool')

# Feed room: large cabinet, full shelves, and crate stacks.
place('painted_wooden_cabinet_02',4.38,11.35,scale=.88,name='feed_cabinet')
bpy.context.view_layer.update()
for i,lv in enumerate(shelf_levels(4.38,11.12,2.25)):
 if lv>2.05:continue
 place('wooden_bowl_01' if i%2 else 'wooden_bucket_01',4.38,11.12,z=lv,scale=.65,name='cabinet stock')
for z in (.12,.7,1.3,1.9):box('feed_shelf',(1.6,11.35,z),(3.65,11.85,z+.055),lightwood,.005)
for x in (1.62,3.6):box('shelf upright',(x-.045,11.35,0),(x+.045,11.85,2.2),timber)
for z in (.175,.755,1.355):
 for x in (2.0,2.95):
  place('wooden_crate_01',x,11.59,z=z,scale=.8,yaw=rng.uniform(-3,3),name='feed_stock')
for x in (1.94,2.65,3.35):place('wooden_bucket_01',x,11.59,z=1.955,scale=.72,name='shelf_bucket')
for x,y in ((3.7,9.65),(4.4,9.8)):
 place('wooden_crate_02',x,y,yaw=90,scale=.65,name='feed_crates')
 place('wooden_crate_02',x+.025,y,z=top('wooden_crate_02',.65),yaw=88,scale=.65,name='feed_crates')
# Coarse tied feed sacks slouch on the dirt, clustered off the route.
sacking=flat('unbleached jute',(.39,.31,.19),.98)
nt=sacking.node_tree;bs=nt.nodes.get('Principled BSDF');tex=nt.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=150
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.45;bp.inputs['Distance'].default_value=.018;nt.links.new(tex.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs[0],bs.inputs['Normal'])
for x,y,h in ((-4.45,1.15,.62),(-3.95,1.45,.53),(3.85,10.5,.6),(4.4,10.6,.7)):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12)
 o=bpy.context.object;o.name='feed sack';o.data.materials.append(sacking)
 for v in o.data.vertices:
  q=v.co.copy();v.co=(x+q.x*.23*(1+.08*math.sin(q.z*17)),y+q.y*.21,max(.0,(q.z+1)*h/2-.015))
 for p in o.data.polygons:p.use_smooth=True
 rod('sack neck',(x,y,h-.035),(x+.025,y,h+.065),.055,sacking)
 rod('sack tie',(x-.06,y,h),(x+.07,y,h),.008,twine)
# Low storage by the entrance, and a resting long-handled fork/rake.
place('wooden_crate_02',-3.6,.65,name='entrance_crates')
place('wooden_crate_01',-3.65,.65,z=top('wooden_crate_02'),yaw=4,name='entrance_crates')
place('wooden_bucket_02',-2.65,1.0,yaw=15,name='entrance_tub')
for i,y in enumerate((1.15,1.55)):
 rod('implement handle',(-4.55,y,.22),(-4.77,y,1.95),.025,lightwood)
 rod('implement head',(-4.55,y-.18,.22),(-4.55,y+.18,.22),.024)
 for j in range(5):rod('implement tines',(-4.55,y-.16+j*.08,.22),(-4.45,y-.16+j*.08,.015),.009)
# Rope coils on hooks, made from actual opaque rope strands.
for x,y,z in ((4.75,8.5,1.5),(.55,10,1.55),(-4.75,8,1.5)):
 rod('rope hook',(x,y,z+.2),(x-.12,y,z+.2),.018)
 for j in range(5):
  pts=[(x-.10-j*.008,y+.18*math.cos(t*math.tau/40),z+.30*math.sin(t*math.tau/40)) for t in range(41)]
  for a,b in zip(pts,pts[1:]):rod('rope coil',a,b,.012,twine,6)
# Nail heads, bolt plates and repaired timber patches add construction detail.
for y in (.25,3.1,6.2,9.1,11.75):
 for x in (-4.82,4.82):
  for z in (.25,1.4,3.35):
   box('post strap',(x-.125,y-.145,z),(x+.125,y-.13,z+.075),iron)
   for dx in (-.075,.075):rod('bolt',(x+dx,y-.16,z+.037),(x+dx,y-.13,z+.037),.013)
# Scattered loose straw: dense in stalls, thinning along the worn central aisle.
for patch in range(62):
 cx=rng.uniform(-4.65,4.6) if patch<28 else rng.uniform(-4.7,-1.9);cy=rng.uniform(.3,11.7);seg=[]
 for i in range(800 if cx<-1.8 else 180):
  x=cx+rng.uniform(-.5,.5);y=cy+rng.uniform(-.5,.5)
  if not(-4.85<x<4.85 and .05<y<11.9):continue
  a=rng.random()*math.tau;l=rng.uniform(.045,.2)
  seg.append(((x,y,.006),(x+math.cos(a)*l,y+math.sin(a)*l,.008),rng.uniform(.003,.007),rng.randrange(5)))
 strips('loose straw',seg)

world_hdri('qwantani_afternoon_puresky',3.0,125)
for x,y in ((0,3.1),(0,6.2),(2.9,9.1)):
 place('hanging_industrial_lamp',x,y,z=3.48-top('hanging_industrial_lamp',.6),scale=.6,name='barn lamp')
 light('POINT',(x,y,2.72),180,col=(1,.78,.51),size=.12,name='warm barn bulb')
anchors=['stall_gate_a','stall_gate_b','feed partition','tool_board','barrel_a','barrel_b','feed_cabinet','feed_shelf','door_left','door_right','hay_stack','entrance_crates']
print('MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'farm_barn.blend',anchors,[-4.65,.35,4.65,11.65],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'farm_barn',[
 ((.25,1.1,1.5),(-.4,7.4,1.8)),
 ((.15,8.3,1.5),(.6,.6,1.65)),
 ((-2.65,4.65,1.5),(-3.65,2.8,1.0)),
 ((1.6,6.05,1.5),(4.35,3.6,1.15)),
 ((2.1,9.65,1.5),(3.15,11.6,1.35)),
 ((2.85,3.5,1.5),(4.45,3.5,1.3)),
 ((1.95,7.6,1.5),(3.85,7.0,.85)),
 ((-.2,9.2,1.5),(-3.0,10.25,1.05)),
],samples=48,threads=16)
