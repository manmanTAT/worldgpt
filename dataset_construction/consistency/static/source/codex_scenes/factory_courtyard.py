"""An enclosed, working factory maintenance yard. CC0 models, static CPU scene."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(7714)
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
s.render.resolution_x=768; s.render.resolution_y=432
s.view_settings.exposure=.55
# Prevent .blend1 backups: only the requested delivery paths are written.
bpy.context.preferences.filepaths.save_version=0
if hasattr(bpy.context.preferences.filepaths,'file_preview_type'):bpy.context.preferences.filepaths.file_preview_type='NONE'
brick=pbr('Bricks109B',.85,tint=(.62,.47,.34),bump=.22)
brick2=pbr('Bricks109B',.85,tint=(.52,.53,.47),bump=.22)
asphalt=pbr('Asphalt031',2.8,tint=(.63,.65,.65),bump=.25)
wood=pbr('WoodFloor070',1.7,tint=(.44,.37,.27),bump=.22)
soil=pbr('Ground109',1.2,tint=(.5,.48,.36),bump=.2)

def weather(name,c1,c2,scale=3,metal=0,bump=.15):
 m=flat(name,c1,.83,metal); nt=m.node_tree; b=nt.nodes.get('Principled BSDF')
 tc=nt.nodes.new('ShaderNodeTexCoord'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=4
 nt.links.new(tc.outputs['Object'],n.inputs['Vector'])
 ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.2;ramp.color_ramp.elements[0].color=(*c1,1);ramp.color_ramp.elements[1].position=.8;ramp.color_ramp.elements[1].color=(*c2,1)
 nt.links.new(n.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],b.inputs['Base Color'])
 bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=.018
 nt.links.new(n.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs[0],b.inputs['Normal']);return m
cement=weather('aged cast concrete',(.13,.14,.13),(.38,.37,.31),5)
steel=weather('weathered dark iron',(.035,.043,.042),(.14,.12,.09),7,.65)
paint=weather('faded sage machine paint',(.09,.15,.12),(.29,.34,.25),4,.3)
rust=weather('oxidised pipe iron',(.12,.048,.018),(.32,.18,.075),9,.45)
doorpaint=weather('old blue grey doors',(.055,.09,.1),(.21,.28,.28),5,.35)
black=flat('unlit cavity',(.012,.016,.017),.95)
bolt=flat('galvanized bolt',(.27,.28,.27),.6,.7)
cream=weather('old putty painted frames',(.21,.22,.19),(.42,.43,.35),9,.2)

# Cylinders and swept pipe meshes are baked in world coordinates.
def cyl(name,a,b,r,mat,n=20):
 a,b=Vector(a),Vector(b); d=b-a
 bm=bmesh.new();ret=bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=n,radius1=r,radius2=r,depth=d.length)
 M=Matrix.Translation((a+b)/2)@d.to_track_quat('Z','Y').to_matrix().to_4x4()
 bmesh.ops.transform(bm,matrix=M,verts=bm.verts)
 me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();me.materials.append(mat)
 o=bpy.data.objects.new(name,me);s.collection.objects.link(o)
 for p in me.polygons:p.use_smooth=len(p.vertices)==4
 return o

def pipe(name,pts,r=.065,mat=rust):
 for a,b in zip(pts,pts[1:]):cyl(name,a,b,r,mat)

def flange(name,x,y,z,r=.12):
 cyl(name,(x-.035,y,z),(x+.035,y,z),r,rust)
 for j in range(6):
  a=j*math.tau/6;cyl(name+'_bolt',(x-.047,y+math.cos(a)*r*.78,z+math.sin(a)*r*.78),(x+.047,y+math.cos(a)*r*.78,z+math.sin(a)*r*.78),.012,bolt,8)

def pallet(name,x,y,z=0,yaw=0):
 obs=[]
 for xx in (-.43,0,.43):obs.append(box(name,(x+xx-.055,y-.4,z),(x+xx+.055,y+.4,z+.11),wood,.008))
 for yy in (-.34,0,.34):obs.append(box(name,(x-.56,y+yy-.055,z),(x+.56,y+yy+.055,z+.035),wood,.006))
 for yy in (-.34,-.17,0,.17,.34):obs.append(box(name,(x-.57,y+yy-.066,z+.11),(x+.57,y+yy+.066,z+.145),wood,.006))
 M=Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation((-x,-y,0))
 for o in obs:o.data.transform(M)
 return z+.145

# Open sky, a deep main court, and an offset annex which creates a sheltered service bay.
box('yard asphalt',(-7.4,-6.4,-.16),(7.4,6.4,0),asphalt)
# Broad subtle grime variation interrupts the base texture repeat.
nt=asphalt.node_tree;bs=nt.nodes.get('Principled BSDF');old=bs.inputs['Base Color'].links[0].from_socket
tex=nt.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=.38;tex.inputs['Detail'].default_value=3
coord=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(coord.outputs['Object'],tex.inputs['Vector'])
ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.09,.105,.095,1);ramp.color_ramp.elements[1].color=(.8,.8,.76,1)
nt.links.new(tex.outputs['Fac'],ramp.inputs[0]);mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.95;nt.links.new(old,mix.inputs[1]);nt.links.new(ramp.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
# Upper windows are real unglazed openings with thick reveals and dark rooms behind.
winN=[(.7,2.6,3.5,5.5),(3.6,5.5,3.5,5.5),(6.8,8.7,3.5,5.5),(10,12.3,4.1,6.1)]
wall('north mill',(-7,6),(7,6),7.2,.42,brick,winN,frame=cream)
winW=[(.8,2.5,3.0,4.8),(4,5.7,3.0,4.8),(7.5,9.3,3.0,4.8)]
wall('west workshop',(-7,-6),(-7,6),5.8,.4,brick2,winW,frame=cream)
wall('east factory',(7,-6),(7,6),5.4,.4,brick,[(.8,2.6,3,4.6),(4.3,6.2,3,4.6),(8,10.3,3,4.6)],frame=steel)
wall('south boundary',(-7,-6),(7,-6),3.4,.35,brick2,[(5,9,0,2.9)],frame=steel)
for name,lo,hi in [('north inner',(-7.2,7.0,0),(7.2,7.2,7.3)),('west inner',(-8.1,-6,0),(-7.9,6,6)),('east inner',(7.9,-6,0),(8.1,6,5.6))]:box(name,lo,hi,black)
# Deep window cavities have side returns, roof and floor, never glass.
for side,ops in [('n',winN),('w',winW),('e',[(.8,2.6,3,4.6),(4.3,6.2,3,4.6),(8,10.3,3,4.6)])]:
 for i,(a,b,z0,z1) in enumerate(ops):
  if side=='n':
   a-=7;b-=7;mullions('north steel window',(a,5.98),(b,5.98),z0,z1,cream,4,3,.032,.07)
   for x in (a,b):box('window return',(x-.04,6,z0),(x+.04,7.02,z1),brick)
   for z in (z0,z1):box('window reveal',(a,6,z),(b,7.02,z+.04),cement)
   light('AREA',((a+b)/2,6.21,(z0+z1)/2),1,size=(b-a,z1-z0),rot=(90,0,0),portal=True,name='north window portal')
  else:
   a-=6;b-=6;x=-7 if side=='w' else 7
   mullions(side+' steel window',(x,a),(x,b),z0,z1,cream,4,3,.032,.07)
   for y in (a,b):box('window return',(x-1 if side=='w' else x,y-.04,z0),(x if side=='w' else x+1,y+.04,z1),brick2)
   for z in (z0,z1):box('window reveal',(x-1 if side=='w' else x,a,z),(x if side=='w' else x+1,b,z+.04),cement)
   light('AREA',(x,a+(b-a)/2,(z0+z1)/2),1,size=(b-a,z1-z0),rot=(90,0,90 if side=='w' else -90),portal=True,name='side window portal')
# Coping, masonry piers, foundation courses, rainwater pipes.
for x in (-6.75,-3.9,-.75,2.65,6.7):
 box('north pier',(x-.16,5.68,0),(x+.16,6.3,7.3),brick,.015)
 box('pier cap',(x-.24,5.59,7.25),(x+.24,6.35,7.38),cement,.01)
box('north coping',(-7.3,5.7,7.1),(7.3,6.3,7.3),cement,.025)
for x in (-7,7):
 for y in (-5.7,-2.9,.4,3.5,5.7):box('side pier',(x-.25,y-.13,0),(x+.25,y+.13,5.55 if x>0 else 5.9),brick if x>0 else brick2,.012)
 box('side coping',(x-.3,-6.2,5.35 if x>0 else 5.75),(x+.3,6.2,5.55 if x>0 else 5.95),cement,.02)
for name,lo,hi in [('n footing',(-6.8,5.72,0),(6.8,5.83,.28)),('w footing',(-6.82,-5.8,0),(-6.7,5.8,.25)),('e footing',(6.7,-5.8,0),(6.82,5.8,.28)),('s footing',(-6.8,-5.83,0),(-2.05,-5.7,.2)),('s footing2',(2.05,-5.83,0),(6.8,-5.7,.2))]:box(name,lo,hi,cement)
# Opaque closed gate with individual riveted corrugations, pedestrian latch.
box('yard gate backing',(-1.98,-6.01,.03),(1.98,-5.9,2.9),doorpaint,.015)
for i in range(39):
 x=-1.91+i*.1;box('gate rib',(x,-5.87,.06),(x+.027,-5.84,2.84),doorpaint,.008)
for z in (.2,1.5,2.65):
 box('gate rail',(-1.98,-5.82,z),(1.98,-5.76,z+.06),steel)
 for x in (-1.8,-.1,.1,1.8):cyl('gate rivet',(x,-5.75,z+.03),(x,-5.73,z+.03),.016,bolt,8)
box('gate middle',(-.04,-5.79,.05),(.04,-5.72,2.9),steel)
box('gate latch',(.02,-5.68,1.22),(.44,-5.64,1.27),rust,.01)
# Projecting pump-house, a true solid occluder; enclosed rooftop inaccessible to camera.
box('pump house',(3.3,1.8,0),(6.85,5.8,3.35),brick2)
box('pump roof',(3.12,1.62,3.35),(6.95,5.85,3.52),cement,.025)
box('pump foundation',(3.22,1.72,0),(6.9,5.83,.22),cement)
# Service doors made from many worn metal panels, useful eye-level anchors.
def door(name,x,y,w=1.35,h=2.4):
 box(name+'_recess',(x-w/2-.08,y-.02,0),(x+w/2+.08,y+.04,h+.1),black)
 box(name+'_leaf',(x-w/2,y-.08,.035),(x+w/2,y-.025,h),doorpaint,.018)
 for xx in (x-w/2-.055,x+w/2+.055):box(name+'_jamb',(xx-.035,y-.12,0),(xx+.035,y+.08,h+.09),steel)
 box(name+'_header',(x-w/2-.09,y-.12,h),(x+w/2+.09,y+.08,h+.09),steel)
 for xx in (x-w*.36,x+w*.36):
  for z in (.4,1.95):cyl(name+'_rivet',(xx,y-.09,z),(xx,y-.105,z),.017,bolt,10)
 for z in (1.75,1.86,1.97,2.08):box(name+'_vent',(x-w*.28,y-.112,z),(x+w*.28,y-.08,z+.043),steel,.006)
 cyl(name+'_handle',(x+w*.32,y-.16,.99),(x+w*.32,y-.16,1.18),.018,bolt)
 box(name+'_threshold',(x-w/2-.1,y-.3,0),(x+w/2+.1,y+.08,.055),cement,.01)
door('north service door',-2.25,5.72)
door('pump service door',4.02,1.78,1.12,2.45)
# West loading shutter mounted on workshop masonry.
box('shutter frame',(-6.71,-2.45,.02),(-6.54,.25,2.8),steel,.02)
for i in range(34):box('loading shutter',(-6.53,-2.36,.06+i*.078),(-6.48,.16,.12+i*.078),doorpaint,.012)
box('shutter canopy',(-6.85,-2.6,2.85),(-5.7,.4,2.97),steel,.02)
for y in (-2.4,.2):pipe('canopy strut',[(-6.6,y,2.1),(-5.78,y,2.85)],.025,steel)
# Wall plumbing, supported by straps; pipe junctions and flange bolts break repetition.
for z in (2.45,2.75):
 pipe('north pipework',[(-6.6,5.39,z),(2.7,5.39,z)],.065,rust)
 for x in (-6.2,-4.8,-3.6,-.6,.9,2.4):flange('north pipework',x,5.39,z)
 for x in (-5.8,-3.4,-.2,2.1):
  box('pipe bracket',(x-.04,5.38,z-.15),(x+.04,5.8,z-.09),steel)
  cyl('pipe collar',(x-.025,5.39,z),(x+.025,5.39,z),.083,steel)
for x in (-5.5,1.8):
 pipe('pipe riser',[(x,5.39,.15),(x,5.39,2.75)],.065)
 for z in (.5,1.35,2.05):box('riser strap',(x-.11,5.35,z),(x+.11,5.8,z+.045),steel)
for y in (-4.8,4.5):
 pipe('west downpipe',[(-6.54,y,.08),(-6.54,y,5.7)],.07,steel)
 for z in (.5,2.2,4.1):box('downpipe fixing',(-6.81,y-.105,z),(-6.49,y+.105,z+.045),rust)
# East pipe rack above sheltered generator area.
for z in (2.4,2.7):
 pipe('east pipework',[(6.53,-5.6,z),(6.53,1.5,z)],.07)
 for y in (-5,-3,-1,1):box('east bracket',(6.5,y-.04,z-.14),(6.84,y+.04,z-.07),steel)
# Two roof-mounted extractors: catalog dimensions 1.80 x .37 x .93 are two variants.
place('exterior_aircon_unit',3.19,4.4,z=2.18,yaw=90,exact=['exterior_aircon_unit_rusted'],name='pump extractor')
for y in (4.12,4.65):box('extractor support',(3.02,y-.035,2.1),(3.4,y+.035,2.18),steel)
# Standby generator: low plinth, steel skid, vented cabinet, lifting eyes and exhaust.
box('generator plinth',(4.25,-3.8,0),(6.45,-2.55,.12),cement,.04)
for y in (-3.55,-2.78):box('generator skid',(4.48,y,.12),(6.25,y+.08,.23),steel)
box('standby generator body',(4.45,-3.6,.23),(6.25,-2.73,1.53),paint,.05)
box('standby generator dark vent',(4.6,-3.644,.49),(5.45,-3.61,1.36),black)
for z in [ .51+i*.07 for i in range(12)]:box('standby generator louver',(4.59,-3.68,z),(5.46,-3.64,z+.036),paint,.008)
box('standby generator access',(5.55,-3.643,.4),(6.09,-3.61,1.38),paint,.01)
for z in (.54,1.15):box('standby generator hinge',(5.58,-3.67,z),(5.63,-3.64,z+.09),steel,.006)
box('standby generator handle',(5.97,-3.69,.83),(6.01,-3.64,1.0),steel,.01)
pipe('standby exhaust',[(6,-2.92,1.53),(6,-2.92,2.03),(6.55,-2.92,2.03),(6.55,-2.92,3.7)],.048,steel)
# Portable generators on a concrete service bench, open below.
for x in (4.35,6.1):box('service bench pier',(x-.13,-.9,0),(x+.13,-.14,.62),brick2)
box('service bench top',(4.15,-1,.62),(6.35,-.05,.73),cement,.025)
place('portable_generator',4.75,-.53,z=.73,yaw=5,name='portable generator A')
place('portable_generator',5.78,-.5,z=.73,yaw=-9,name='portable generator B')
place('metal_jerrycan_green',4.55,-.48,z=0,yaw=-12,name='bench fuel can')
place('metal_jerrycan',5.22,-.42,z=0,yaw=7,name='bench spare can')
place('plastic_jerrycan',5.73,-.48,z=0,yaw=22,name='bench plastic can')
# Electrical cabinet at head height, mounted on a sturdy concrete footing.
box('electrical footing',(-6.5,1.15,0),(-5.85,3.38,.18),cement,.02)
place('utility_box_02',-6.13,1.9,z=.18,yaw=90,name='electrical cabinet')
place('utility_box_01',-6.12,2.88,z=.18,yaw=90,name='electrical small')
place('power_box_01',-6.65,3.75,z=1.2,yaw=90,name='wall breaker')
pipe('electrical conduit',[(-6.6,1.8,1.3),(-6.6,1.8,2.4),(-6.6,3.75,2.4),(-6.6,3.75,1.65)],.018,steel)
# Barrel stores, uneven pallets, returned empty drums.
pallet('north pallet',-4.85,4.82,yaw=-4)
for i,(x,y,a) in enumerate([(-5.16,4.7,'Barrel_01'),(-4.48,4.85,'barrel_03'),(-5.14,5.35,'Barrel_02')]):place(a,x,y,z=0 if i==2 else .145,yaw=rng.uniform(-25,25),name='north drum '+str(i))
pallet('south pallet',3.45,-5.0,yaw=5)
place('barrel_03',3.11,-4.95,z=.145,yaw=-15,name='south blue drum')
place('Barrel_01',3.76,-4.99,z=.145,yaw=34,name='south red drum')
place('Barrel_02',4.35,-5.25,z=0,yaw=10,name='empty drum')
place('Barrel_01',-5.75,-3.35,yaw=13,name='workshop oil drum')
place('Barrel_02',-6.32,-3.62,yaw=-8,name='workshop plastic drum')
# Tanks rest in a low steel storage cradle beside the pump house.
box('gas rack tray',(5.03,.55,0),(6.48,1.48,.09),steel,.018)
for x in (5.1,6.4):
 cyl('gas rack post',(x,1.4,.09),(x,1.4,1.25),.033,steel)
pipe('gas rack rail',[(5.1,1.4,1.12),(6.4,1.4,1.12)],.025,steel)
for i,(x,y) in enumerate(((5.34,.8),(6.04,.8),(5.34,1.27),(6.04,1.27))):
 place('small_lpg_tank' if i%2 else 'propane_tank',x,y,z=.09,yaw=rng.uniform(-40,40),name='gas bottle')
place('portable_welding_cart',2.74,2.8,yaw=95,name='welding trolley')
# A rolling stores bin creates another nearer occluder, loaded with real parts.
place('industrial_storage_cart',-.6,3.15,yaw=-8,name='stores trolley')
# Box content sits on the cart floor, safely below its rim.
place('plastic_crate_03',-.75,3.18,z=.42,yaw=-12,scale=.85,name='cart crate')
place('metal_jerrycan',-.15,3.2,z=.42,yaw=15,name='cart can')
place('hand_truck',-3.8,-4.9,yaw=165,name='hand trolley')
place('wooden_crate_02',-4.8,-5.18,yaw=4,name='shipping crate base')
place('wooden_crate_02',-4.82,-5.18,z=top('wooden_crate_02'),yaw=1,name='shipping crate upper')
place('tool_cart',-5.88,.65,yaw=90,name='maintenance trolley')
# Ray-derived table surface avoids burying toolboxes in raised cart lips.
bpy.context.view_layer.update()
levels=shelf_levels(-5.88,.65,1.2,minz=.5,gap=.08)
carttop=max(levels) if levels else .96
place('metal_toolbox',-5.87,.66,z=carttop+.002,yaw=81,scale=.8,name='maintenance toolbox')
# Ladder tilted as a group, with its feet exactly on asphalt and top at masonry.
lad=place('ladder_sectioned_01',.8,5.15,scale=1.35,name='leaning ladder')
M=Matrix.Translation((.8,5.15,0))@Matrix.Rotation(math.radians(-12),4,'X')@Matrix.Translation((-.8,-5.15,0))
for o in lad:o.matrix_world=M@o.matrix_world
bpy.context.view_layer.update();pts=[o.matrix_world@v.co for o in lad for v in o.data.vertices];low=min(p.z for p in pts);highy=max(p.y for p in pts)
for o in lad:o.location.z-=low;o.location.y+=5.79-highy
# Extra pallet stack and loose boards occupy wall edges, leaving the center open.
for z in (0,.145,.29):pallet('empty pallet stack',-6.0,4.3,z,yaw=3)
pallet('returned pallet',1.1,-5.1,yaw=-7)
for i in range(5):
 x=-6.2+i*.12;box('offcut boards',(x,-4.7,.018),(x+.09,-3.95,.052+i*.006),wood,.006)
# Drainage trench, cast bars, corner dirt and small masonry fragments.
box('drain channel',(-2.8,-4.1,.001),(2.4,-3.89,.018),black)
for i in range(65):
 x=-2.77+i*.079;box('drain iron bar',(x,-4.09,.018),(x+.026,-3.9,.033),steel,.004)
for x in (-2.8,2.37):box('drain end',(x,-4.12,0),(x+.035,-3.87,.04),steel)
for x,y in ((-6.35,-4.6),(6.25,4.9),(-6.25,5.4),(6.3,-5.2),(-3.1,-5.7)):
 for i in range(6):
  xx=x+rng.uniform(-.25,.25);yy=y+rng.uniform(-.18,.18)
  box('fallen masonry',(xx,yy,0),(xx+rng.uniform(.04,.14),yy+rng.uniform(.03,.1),rng.uniform(.018,.07)),brick2,.012)
# Uneven ground deposits have organic edges, without floating rectangular patches.
def soilpatch(x,y,r):
 verts=[(x,y,.001)]
 for i in range(24):
  a=i*math.tau/24;rr=r*rng.uniform(.6,1.15);verts.append((x+math.cos(a)*rr,y+math.sin(a)*rr*.7,.001))
 me=bpy.data.meshes.new('irregular grit');me.from_pydata(verts,[],[(0,i+1,(i+1)%24+1) for i in range(24)]);me.materials.append(soil)
 ob=bpy.data.objects.new('edge grit',me);s.collection.objects.link(ob)
grassm=[flat('dry grass',(.2,.18,.085),.95),flat('green weed',(.12,.17,.055),.9),flat('straw tips',(.3,.28,.15),.95)]
def grassclump(x,y):
 vs=[];fs=[]
 for i in range(rng.randint(11,20)):
  a=rng.uniform(0,math.tau);w=rng.uniform(.004,.01);h=rng.uniform(.08,.3);lean=rng.uniform(.03,.15)
  xx=x+rng.uniform(-.06,.06);yy=y+rng.uniform(-.06,.06);q=len(vs)
  dx,dy=math.cos(a)*lean,math.sin(a)*lean
  vs.extend([(xx-w,yy,.002),(xx+w,yy,.002),(xx+dx*.6+w*.3,yy+dy*.6,h*.6),(xx+dx*.6-w*.3,yy+dy*.6,h*.6),(xx+dx,yy+dy,h)])
  fs.extend([(q,q+1,q+2,q+3),(q+3,q+2,q+4)])
 me=bpy.data.meshes.new('grass blades');me.from_pydata(vs,[],fs)
 for m in grassm:me.materials.append(m)
 for f in me.polygons:f.material_index=rng.randrange(3)
 ob=bpy.data.objects.new('wild grass tuft',me);s.collection.objects.link(ob)
# Weeds grow in accumulated dirt seams; each is a selected botanical variant.
for side in ('west','east','north','south'):
 for i in range(18):
  if side in ('west','east'):
   x=(-6.62 if side=='west' else 6.63)+rng.uniform(-.055,.055);y=rng.uniform(-5.65,5.6)
   if side=='east' and y>1.5:continue
  else:
   x=rng.uniform(-6.55,6.5);y=5.6 if side=='north' else -5.64
   if side=='north' and x>3.1:continue
   if side=='south' and abs(x)<2.15:continue
  soilpatch(x,y,rng.uniform(.16,.31))
  grassclump(x,y)
  variant=rng.choice(['a','b','c','d'])
  place('shrub_03',x,y,z=.002,exact=['shrub_03_'+variant+'_LOD0'],scale=rng.uniform(.65,1.3),yaw=rng.uniform(0,360),name='wall weed')
  for j in range(2):
   place('shrub_sorrel_01',x+rng.uniform(-.1,.1),y+rng.uniform(-.07,.07),z=.002,exact=['shrub_sorrel_01_'+rng.choice('abcdefghijk')],scale=rng.uniform(1,1.7),yaw=rng.uniform(0,360),name='seam sorrel')
# More weed colonies in the neglected back corner, outside walking routes.
for i in range(18):
 x=rng.uniform(-6.5,-5.8);y=rng.uniform(4.8,5.6)
 if x>-5.9:continue
 grassclump(x,y)
# Settled grime and hairline cracking along patched asphalt, all opaque and dry.
crackmat=flat('cracked asphalt interior',(.026,.029,.025),.98)
for x,y in [(-3.2,-2.7),(.7,.6),(-4.2,2),(2.1,-4.8),(5.9,-1.8)]:
 pts=[(x,y,.002)]
 heading=rng.uniform(0,math.tau)
 for j in range(11):
  heading+=rng.uniform(-.65,.65);x+=math.cos(heading)*rng.uniform(.08,.2);y+=math.sin(heading)*rng.uniform(.08,.2)
  pts.append((x,y,.002))
 pipe('asphalt fissure',pts,.003,crackmat)
# Rusted pipe offcuts stacked on sleepers by the gate.
for x in (5.15,6.25):box('pipe stack sleeper',(x-.08,-5.65,0),(x+.08,-5.25,.075),wood,.01)
for i in range(4):pipe('spare steel stock',[(4.95,-5.6+i*.09,.112),(6.43+rng.uniform(-.08,.08),-5.6+i*.09,.112)],.037,rust)
# Small fastening details help the generator read as a serviceable machine.
for x in (4.5,5.5,6.19):
 for z in (.3,1.45):cyl('standby generator fastener',(x,-3.66,z),(x,-3.69,z),.015,bolt,8)
for x in (4.7,5.9):
 box('standby generator lifting plate',(x-.08,-3.27,1.53),(x+.08,-3.04,1.56),steel,.01)
 cyl('standby generator lift bolt',(x,-3.15,1.54),(x,-3.15,1.62),.028,steel)
# North pipe runs return into masonry instead of ending in space.
for z in (2.45,2.75):pipe('north pipework',[(2.7,5.39,z),(2.95,5.39,z),(2.95,5.78,z)],.065,rust)
# Wall practicals have visible fixtures and opaque small diffusers.
world_hdri('abandoned_slipway',.85,65)
for x,y,z,yaw in [(-2.25,5.59,2.85,0),(4.02,1.6,2.86,0),(-6.55,-1.1,3.05,90)]:
 place('industrial_wall_lamp',x,y,z=z,yaw=yaw,name='wall bulkhead')
 light('POINT',(x+.15 if yaw else x,y if yaw else y-.19,z+.2),32,col=(1,.68,.36),size=.16,name='warm bulkhead light')
# All loaded asset surfaces remain opaque; small lamps can be luminous, never glass.
for m in bpy.data.materials:
 if m.use_nodes:
  for n in m.node_tree.nodes:
   if n.type=='BSDF_PRINCIPLED':
    n.inputs['Transmission Weight'].default_value=0
    if n.inputs['Transmission Weight'].is_linked:
     for link in list(n.inputs['Transmission Weight'].links):m.node_tree.links.remove(link)
anchors=['north service door','pump service door','loading shutter','standby generator','portable generator A','electrical cabinet','electrical small','welding trolley','stores trolley','leaning ladder','gate']
meshcount=sum(o.type=='MESH' for o in s.objects)
print('SCENE_STATS',json.dumps({'mesh_objects':meshcount,'anchors':anchors}),flush=True)
finish(ROOT/'out'/'factory_courtyard.blend',anchors,[-6.35,-5.45,6.4,5.35],dict(kind='outdoor',floor_max=.12))
preview(ROOT/'previews'/'factory_courtyard',[
 ((-2.5,-3.2,1.5),(1.0,3.5,2.0)),
 ((1.2,4.7,1.5),(-4.1,-1.6,1.8)),
 ((2.0,-1.9,1.5),(5.9,-.1,1.55)),
 ((1.0,-1.0,1.5),(-1,-5.8,1.65)),
 ((-3.8,3.0,1.5),(-4.7,5.1,1.2)),
 ((4.85,-5.05,1.5),(5.15,-3.05,1.03)),
 ((-4.65,.4,1.5),(-6.15,1.3,1.1))
],samples=48,threads=16)
