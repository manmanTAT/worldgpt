"""An old hydronic basement plant and adjoining maintenance bay; deterministic CC0 scene."""
import sys, math, random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(182); s.view_settings.exposure=.65
s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=16
bpy.context.preferences.filepaths.save_version=0
floor=pbr('Concrete042A',2.3,tint=(.50,.48,.42),bump=.28)
wallmat=pbr('Concrete044D',2.1,tint=(.62,.65,.59),bump=.18)
ceiling=pbr('Concrete042A',2.4,tint=(.58,.57,.51),bump=.18)
rust=pbr('Metal055A',.65,tint=(.35,.27,.18),bump=.22)
paint=pbr('Metal032',1.2,tint=(.18,.29,.27),rough=.7,bump=.16)
iron=flat('blackened cast iron',(.045,.052,.048),.63,.65)
steel=flat('dull zinc',(.23,.25,.25),.5,.75)
red=flat('oxide valve paint',(.27,.055,.025),.65,.4)
cream=flat('aged gauge face',(.65,.62,.48),.8)
black=flat('rubber and dial marks',(.012,.016,.014),.85)

def bake(o,name,mat):
 bpy.context.view_layer.update();o.name=name;o.data.transform(o.matrix_world);o.matrix_world=Matrix.Identity(4);o.data.materials.append(mat)
 for p in o.data.polygons:p.use_smooth=True
 return o

def cyl(name,a,b,r,mat,vertices=32):
 a,b=Vector(a),Vector(b);d=b-a
 bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=d.length,location=(a+b)/2)
 o=bpy.context.object;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();return bake(o,name,mat)

def ring(name,c,r,t,mat,axis='Y'):
 bpy.ops.mesh.primitive_torus_add(major_segments=40,minor_segments=8,location=c,major_radius=r,minor_radius=t)
 o=bpy.context.object
 if axis=='Y':o.rotation_euler[0]=math.pi/2
 if axis=='X':o.rotation_euler[1]=math.pi/2
 return bake(o,name,mat)

def pipe(name,pts,r,mat):
 cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=12;cu.bevel_depth=r;cu.bevel_resolution=3
 sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
 for p,v in zip(sp.points,pts):p.co=(*v,1)
 o=bpy.data.objects.new(name,cu);s.collection.objects.link(o);cu.materials.append(mat)
 bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.convert(target='MESH');o.select_set(False)
 return o

def flange(name,x,y,z,axis='Z',r=.11):
 v=Vector({'X':(1,0,0),'Y':(0,1,0),'Z':(0,0,1)}[axis]);c=Vector((x,y,z))
 cyl(name,c-v*.022,c+v*.022,r,iron)
 u=Vector((1,0,0)) if axis!='X' else Vector((0,1,0));w=v.cross(u)
 for i in range(8):
  p=c+(u*math.cos(i*math.pi/4)+w*math.sin(i*math.pi/4))*r*.78
  cyl(name+'_bolt',p-v*.032,p+v*.032,.012,steel,6)

def valve(name,x,y,z,r=.15):
 cyl(name+'_stem',(x,y,z),(x,y-.23,z),.022,steel)
 ring(name+'_wheel',(x,y-.25,z),r,.017,red)
 for ang in (0,math.pi/2):
  dx,dz=r*math.cos(ang),r*math.sin(ang)
  cyl(name+'_spoke',(x-dx,y-.25,z-dz),(x+dx,y-.25,z+dz),.009,red)
 cyl(name+'_hub',(x,y-.28,z),(x,y-.23,z),.035,red)

def gauge(name,x,y,z):
 cyl(name+'_case',(x,y,z),(x,y-.065,z),.105,steel)
 cyl(name+'_face',(x,y-.066,z),(x,y-.071,z),.091,cream)
 for i in range(13):
  a=math.radians(-40+i*22)
  cyl(name+'_tick',(x+.072*math.cos(a),y-.074,z+.072*math.sin(a)),(x+.084*math.cos(a),y-.074,z+.084*math.sin(a)),.0028,black,8)
 cyl(name+'_needle',(x,y-.077,z),(x-.04,y-.077,z+.049),.003,black,8)

# 70 square metres, with a wide connecting doorway and heavy downstand beams.
box('stained slab',(-5.2,-.2,-.15),(5.2,7.2,0),floor)
box('low concrete ceiling',(-5.2,-.2,2.72),(5.2,7.2,2.92),ceiling)
wall('north',(-5,7),(5,7),2.72,.25,wallmat,base=iron)
wall('west',(-5,0),(-5,7),2.72,.25,wallmat,[(1,2.7,1.95,2.55),(4.4,6,1.95,2.55)],frame=steel,base=iron)
wall('south',(-5,0),(5,0),2.72,.25,wallmat,base=iron)
wall('east',(5,0),(5,7),2.72,.25,wallmat,[(4.4,6.2,1.95,2.55)],frame=steel,base=iron)
wall('dividing masonry',(1.1,0),(1.1,7),2.72,.22,wallmat,[(1.45,3.45,0,2.23)],frame=iron,base=iron)
for y in (1.1,4.0,6.7):
 box('ceiling beam',(-4.9,y-.12,2.45),(4.9,y+.12,2.72),ceiling)
for x,y in ((-4.8,4),(1.05,4),(4.8,4)):
 box('structural pier',(x-.14,y-.18,0),(x+.14,y+.18,2.5),wallmat)
for y0,y1 in ((1,2.7),(4.4,6)):
 mullions('west window bars',(-5,y0),(-5,y1),1.95,2.55,iron,5,1)
 light('AREA',(-4.96,(y0+y1)/2,2.25),1,size=(y1-y0,.6),rot=(90,0,90),portal=True)
mullions('east window bars',(5,4.4),(5,6.2),1.95,2.55,iron,5,1)
light('AREA',(4.96,5.3,2.25),1,size=(1.8,.6),rot=(90,0,-90),portal=True)
# Sunken light wells hide the street panorama but admit sky through their open tops.
for yy0,yy1 in ((1,2.7),(4.4,6)):
 box('west lightwell back',(-5.9,yy0-.12,1.86),(-5.77,yy1+.12,3.15),wallmat)
 for yy in (yy0-.10,yy1+.10):box('west lightwell return',(-5.9,yy-.06,1.86),(-5.05,yy+.06,3.15),wallmat)
 box('west lightwell sill',(-5.9,yy0-.12,1.8),(-5.05,yy1+.12,1.94),ceiling)
box('east lightwell back',(5.77,4.28,1.86),(5.9,6.32,3.15),wallmat)
for yy in (4.3,6.3):box('east lightwell return',(5.05,yy-.06,1.86),(5.9,yy+.06,3.15),wallmat)
box('east lightwell sill',(5.05,4.28,1.8),(5.9,6.32,1.94),ceiling)
world_hdri('overcast_soil_puresky',1.1,45)
# Drain channel, construction joints and dry oil marks integrated into the slab material.
for y in (2.1,4.9):box('slab expansion seam',(-4.85,y,0),(4.85,y+.009,.0015),black)
box('drain recess',(-4.35,4.2,.001),(-3.95,6.4,.008),black)
for i in range(39):box('drain grate',(-4.34,4.23+i*.055,.009),(-3.96,4.249+i*.055,.022),iron,.005)
# Large dry stains modulate the real concrete, with a noise-distorted shape.
nt=floor.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');orig=bs.inputs['Base Color'].links[0].from_socket
tex=nt.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=.8;tex.inputs['Detail'].default_value=4
coord=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(coord.outputs['Object'],tex.inputs['Vector'])
ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.27;ramp.color_ramp.elements[0].color=(.19,.15,.10,1);ramp.color_ramp.elements[1].position=.64
nt.links.new(tex.outputs['Fac'],ramp.inputs[0]);mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.7;nt.links.new(orig,mix.inputs[1]);nt.links.new(ramp.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
# Boiler jacket on a raised concrete housekeeping pad, flue and service panels.
box('boiler pad',(-3.8,5.35,0),(-1.7,6.72,.10),ceiling,.04)
box('boiler body',(-3.62,5.52,.10),(-1.9,6.52,1.75),paint,.075)
for x in (-3.48,-2.94,-2.40):
 box('boiler service panel',(x,5.48,.38),(x+.46,5.52,1.57),iron,.022)
 for z in (.48,1.47):
  for xx in (x+.045,x+.415):cyl('boiler panel screw',(xx,5.466,z),(xx,5.485,z),.012,steel,6)
 for z in (.71,.78,.85,.92):box('boiler ventilation slot',(x+.06,5.455,z),(x+.40,5.469,z+.018),black,.006)
 box('boiler panel latch',(x+.35,5.42,1.08),(x+.39,5.48,1.2),steel,.007)
cyl('boiler smoke flue',(-3.05,6.1,1.75),(-3.05,6.1,2.72),.17,iron)
for z in (1.8,2.1,2.4,2.68):ring('flue seam',(-3.05,6.1,z),.17,.013,steel,axis='Z')
gauge('boiler pressure',-2.73,5.44,1.43)
# A smaller old barrel stove is retained as backup heat.
place('barrel_stove',-4.37,.71,scale=1.25,yaw=15,name='backup stove')
cyl('backup flue',(-4.37,.87,1.04),(-4.37,.87,2.72),.09,iron)
# North-wall hydronic manifold; repeated bolts, joints and individual valve handwheels.
for z in (.55,1.95):
 cyl('manifold header',(-1.55,6.68,z),(.63,6.68,z),.075,rust)
 for x in (-1.5,-.6,.55):flange('manifold flange',x,6.68,z,'X')
for i,x in enumerate((-1.35,-.86,-.37,.12,.59)):
 cyl('manifold riser',(x,6.68,.55),(x,6.68,2.38),.042,rust)
 for z in (.77,1.75,2.2):flange('manifold union',x,6.68,z,r=.073)
 valve('manifold valve',x,6.68,1.2+(i%2)*.17,.12)
 gauge('manifold dial',x,6.52,1.65)
 pipe('manifold overhead',[(x,6.68,2.38),(x,6.6,2.48),(x,4.3,2.48),(x,4.22,2.56),(x,4.22,2.72)],.042,rust)
 box('manifold mounting plate',(x-.09,6.82,.72),(x+.09,6.88,2.23),iron)
 for z in (.9,1.9):cyl('manifold standoff',(x,6.68,z),(x,6.86,z),.019,steel)
# Flow and return connect the header to the boiler jacket.
pipe('boiler flow connection',[(-1.55,6.68,1.95),(-2.1,6.68,1.95),(-2.1,6.3,1.95),(-2.1,6.3,1.75)],.065,rust)
pipe('boiler return connection',[(-1.55,6.68,.55),(-1.73,6.68,.55),(-1.73,6.3,.55),(-1.9,6.3,.55)],.065,rust)
# Main flow and return run along the west wall and then across the ceiling.
for j,z in enumerate((.48,.76,1.62)):
 cyl('west service pipe',(-4.72,.35,z),(-4.72,6.75,z),.055 if j<2 else .043,rust)
 for y in (.6,1.8,3.1,4.6,6.2):
  flange('west pipe coupling',-4.72,y,z,'Y',.082)
  box('pipe wall bracket',(-4.88,y-.025,z-.10),(-4.67,y+.025,z-.065),steel)
for x in (-3.75,-3.45):
 cyl('overhead distribution',(x,.15,2.36),(x,6.8,2.36),.067,rust)
 for y in (.5,2.5,4.8,6.5):flange('overhead union',x,y,2.36,'Y',.096)
for y in (.5,2.7,5.2):
 cyl('overhead support',(-3.96,y,2.23),(-3.22,y,2.23),.02,steel)
 for x in (-3.94,-3.24):cyl('hanger rod',(x,y,2.23),(x,y,2.72),.008,steel)
# South-wall switchgear and steel service door; both substantial revisit targets.
box('service door frame',(-2.75,.13,0),(-1.5,.23,2.17),iron,.018)
box('service door',(-2.67,.235,.025),(-1.58,.28,2.09),paint,.018)
for z in (.25,1,1.8):box('service door hinge',(-2.68,.28,z),(-2.63,.32,z+.12),steel,.008)
cyl('service door handle',(-1.75,.30,.96),(-1.92,.30,.96),.014,steel)
for x in (-.85,-.12):
 place('power_box_01',x,.22,z=1.05,yaw=180,scale=1.4,name='switchgear')
 for dx in (-.11,.11):cyl('electrical conduit',(x+dx,.20,1.75),(x+dx,.20,2.61),.014,steel)
box('switchgear trunk',(-1.15,.14,2.55),(.8,.22,2.65),steel,.012)
# Maintenance bay: cabinets, workbench, bins and a stocked rack.
for x in (2.13,3.25):
 box('tool cabinet feet',(x-.45,6.34,0),(x+.45,6.84,.1),iron)
 box('tool cabinet',(x-.5,6.3,.1),(x+.5,6.88,1.91),paint,.025)
 for xx in (x-.47,x+.015):
  box('tool cabinet door',(xx,6.265,.15),(xx+.45,6.30,1.86),paint,.012)
  box('tool cabinet handle',(xx+.35,6.22,.88),(xx+.38,6.26,1.09),steel,.006)
  for z in (1.55,1.6,1.65):box('cabinet louver',(xx+.065,6.25,z),(xx+.38,6.264,z+.012),black)
place('steel_frame_shelves_02',4.48,6.44,name='spares rack')
for z in shelf_levels(4.48,6.44,2.3):
 for j in range(2):
  place('plastic_crate_01',4.48+(j-.5)*.25,6.44,z=z,scale=.59,yaw=rng.uniform(-6,6),name='rack stock')
box('workbench top',(3.9,1.0,.91),(4.83,3.7,.99),rust,.016)
for y in (1.12,3.55):
 for x in (4.02,4.72):box('bench legs',(x-.035,y-.035,0),(x+.035,y+.035,.91),iron)
box('bench lower shelf',(3.99,1.1,.18),(4.75,3.6,.23),paint,.009)
place('metal_toolbox',4.4,1.42,z=.99,yaw=-75,name='bench toolbox')
place('Drill_01',4.3,2.14,z=.99,yaw=35,name='drill')
place('combination_wrench',4.28,2.7,z=.99,yaw=29,name='loose wrench')
place('metal_tool_chest',4.37,3.14,z=.99,yaw=-90,scale=.65,skip=['hinge'],name='bench chest')
for y in (1.5,2.3,3.2):place('plastic_crate_01',4.36,y,z=.23,yaw=90+rng.uniform(-7,7),name='underbench stock')
# Tool board with individual hooks, suspended tools and a tray of small fittings.
box('toolboard',(4.84,1.05,1.17),(4.88,3.62,2.07),paint,.01)
for iy in range(18):
 for iz in range(6):
  y=1.14+iy*.137;z=1.26+iz*.135
  cyl('pegboard perforation',(4.833,y,z),(4.84,y,z),.006,black,8)
for i,aid in enumerate(('pipe_wrench','adjustable_wrench','cross_pein_hammer','ratchet_wrench','wooden_hammer_01')):
 y=1.27+i*.46
 place(aid,4.79,y,z=1.42,yaw=-90,name='hanging tool')
 cyl('tool hook',(4.79,y,1.42+top(aid)-.03),(4.86,y,1.42+top(aid)-.03),.008,steel)
# Separate movable cart and floor clutter kept to the perimeter.
place('tool_cart',2.08,.72,yaw=3,scale=.8,name='maintenance cart')
place('metal_toolbox',2.03,.70,z=top('tool_cart',.8),scale=.75,yaw=12,name='cart toolbox')
place('barrel_03',1.6,5.38,name='chemical drum')
place('metal_stool_02',3.51,3.34,yaw=18,name='mechanic stool')
for x,y,sc in ((2.05,4.76,.9),(2.48,5.08,.8)):
 place('plastic_crate_01',x,y,scale=sc,yaw=rng.uniform(-14,14),name='floor spares')
# Spares stacked on cabinet tops, irregular bench nuts and loose metal fittings.
for x in (1.91,2.35,3.22):place('plastic_crate_01',x,6.59,z=1.91,scale=.55,yaw=rng.uniform(-9,9),name='cabinet stock')
for i in range(18):
 x=rng.uniform(4.04,4.63);y=rng.uniform(2.28,2.55)
 ring('bench washer',(x,y,.997),rng.uniform(.012,.025),.004,steel,axis='Z')
for i in range(7):
 y=4.7+i*.19+rng.uniform(-.04,.04)
 cyl('spare pipe on floor',(.52,y,.045),(.52+rng.uniform(-.035,.035),y+.13,.045),.043,rust)
# Visible caged practicals: opaque luminous opal cores, iron ribs and guard rings.
em=flat('warm porcelain bulb',(.8,.66,.39),.5,emit=(1,.67,.33),strength=3)
for i,(x,y) in enumerate(((-2.4,2.1),(-1.6,4.7),(3.05,2.4),(3.15,5.3))):
 cyl('lamp ceiling mount',(x,y,2.64),(x,y,2.72),.13,iron)
 cyl('lamp housing',(x,y,2.46),(x,y,2.65),.105,iron)
 cyl('opaque lamp core',(x,y,2.26),(x,y,2.47),.068,em)
 for z in (2.25,2.36,2.48):ring('lamp cage ring',(x,y,z),.106,.008,iron,axis='Z')
 for j in range(8):
  a=j*math.pi/4;dx=.106*math.cos(a);dy=.106*math.sin(a)
  cyl('lamp cage rib',(x+dx,y+dy,2.25),(x+dx,y+dy,2.5),.006,iron)
 light('POINT',(x,y,2.23),95 if i<2 else 80,col=(1,.76,.48) if i<2 else (.80,.88,1),size=.14,name='caged practical')
# Surface conduits and junction boxes connect the lamps back to the distribution trunk.
for x in (-2.4,3.05):
 cyl('ceiling electrical conduit',(x,.2,2.68),(x,6.3,2.68),.016,steel)
 for y in (1.5,3.2,5.6):box('electrical saddle',(x-.045,y-.028,2.65),(x+.045,y+.028,2.72),iron,.004)
for y in (1.4,4.5):
 box('junction box',(.88,y,1.4),(.99,y+.24,1.65),steel,.015)
 cyl('partition conduit',(.92,y+.12,1.65),(.92,y+.12,2.64),.014,steel)
anchors=['boiler','manifold','tool cabinet','spares rack','switchgear','service door','bench chest','chemical drum','backup stove']
# Shallow parts shelves above the cart, with imperfect groupings of tins and fittings.
for z in (1.42,1.94):
 box('parts shelf',(1.7,.15,z),(4.25,.48,z+.035),paint,.008)
 for x in (1.83,3.95):
  box('shelf bracket',(x,.15,z-.18),(x+.03,.19,z),iron)
  box('shelf bracket arm',(x,.15,z-.025),(x+.03,.46,z),iron)
 for i,xx in enumerate((1.85,2.03,2.23,2.68,2.88,3.08,3.65,3.88)):
  x=xx+rng.uniform(-.02,.02);y=.31+rng.uniform(-.035,.035);h=rng.uniform(.12,.24)
  cyl('maintenance tin',(x,y,z+.035),(x,y,z+.035+h),.068,paint if i%3 else rust)
  ring('tin rim',(x,y,z+.035+h),.068,.005,steel,axis='Z')
# Conduits follow the maintenance wall, mounted above the bench and around the beam.
for z in (2.17,2.24):
 cyl('maintenance wall conduit',(4.82,.25,z),(4.82,3.75,z),.013,steel)
 for y in (.65,1.85,3.1):box('conduit saddle',(4.81,y-.025,z-.035),(4.88,y+.025,z+.035),iron,.004)
# Coiled spare cable hangs on a peg on the west face of the partition.
cyl('cable hook',(.85,4.65,1.68),(.99,4.65,1.68),.014,steel)
for j in range(5):ring('coiled service cable',(.84-j*.016,4.65,1.36),.30+j*.006,.014,black,axis='X')
pipe('loose cable tail',[(.82,4.93,1.3),(.81,4.98,.85),(.80,4.92,.6)],.014,black)
mesh_count=sum(o.type=='MESH' for o in s.objects)
print('MESH_COUNT',mesh_count,flush=True)
finish(ROOT/'out'/'boiler_basement.blend',anchors,[-4.55,.4,4.55,6.6],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'boiler_basement',[
 ((-3.4,1.75,1.5),(-1.8,5.9,1.25)),
 ((-.1,4.6,1.5),(-3.3,.65,1.25)),
 ((2.15,2.4,1.5),(3.25,6.3,1.25)),
 ((3.05,5.6,1.5),(4.35,1.6,1.3)),
 ((-2.7,3.98,1.5),(-2.75,5.55,1.15)),
 ((2.94,2.15,1.5),(4.48,2.25,1.32)),
],samples=48,threads=16)
