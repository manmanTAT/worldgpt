"""Disused quartermaster depot: concrete stores and a connected medical annex."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset();bpy.context.preferences.filepaths.save_version=0;bpy.context.preferences.filepaths.file_preview_type='NONE';rng=random.Random(841);s.view_settings.exposure=.65
s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=16
s.render.image_settings.file_format='PNG';s.render.film_transparent=False
s.render.use_persistent_data=True
concrete=pbr('Concrete046',2.1,tint=(.63,.65,.60),bump=.22)
floor=pbr('Concrete046',2.5,tint=(.48,.47,.42),bump=.25)
paint=pbr('Concrete048',2.0,tint=(.25,.29,.23),bump=.17)
steel=pbr('Metal046B',1.1,tint=(.53,.57,.46),rough=.75,bump=.18)
wood=pbr('Planks023A',1.8,tint=(.42,.36,.25),bump=.25)
rust=pbr('Metal063',.8,tint=(.42,.35,.26),rough=.82,bump=.2)
dark=flat('blackened iron',(.047,.055,.049),.8,.45)
rubber=flat('old rubber',(.035,.032,.024),.95)
canvas=pbr('Fabric085',.65,tint=(.30,.29,.18),bump=.2)
cream=flat('aged bandage',(.53,.50,.39),.93)
# Ground-in uneven grime modulates the scanned floor, without shiny wet patches.
nt=floor.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
old=bs.inputs['Base Color'].links[0].from_socket
noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1.25;noise.inputs['Detail'].default_value=5
coord=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(coord.outputs['Object'],noise.inputs['Vector'])
ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.23;ramp.color_ramp.elements[0].color=(.22,.19,.14,1)
ramp.color_ramp.elements[1].position=.76;ramp.color_ramp.elements[1].color=(1,1,1,1);nt.links.new(noise.outputs['Fac'],ramp.inputs[0])
mx=nt.nodes.new('ShaderNodeMixRGB');mx.blend_type='MULTIPLY';mx.inputs[0].default_value=.7
nt.links.new(old,mx.inputs[1]);nt.links.new(ramp.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],bs.inputs['Base Color'])
# Uneven dry staining on exposed concrete, at a separate scale from the scan.
nt=concrete.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
old=bs.inputs['Base Color'].links[0].from_socket
coord=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise')
noise.inputs['Scale'].default_value=1.8;noise.inputs['Detail'].default_value=6;noise.inputs['Roughness'].default_value=.78
nt.links.new(coord.outputs['Object'],noise.inputs['Vector'])
ramp=nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position=.26;ramp.color_ramp.elements[0].color=(.20,.19,.16,1)
ramp.color_ramp.elements[1].position=.72;ramp.color_ramp.elements[1].color=(.9,.87,.80,1)
nt.links.new(noise.outputs['Fac'],ramp.inputs[0])
mx=nt.nodes.new('ShaderNodeMixRGB');mx.blend_type='MULTIPLY';mx.inputs[0].default_value=.85
nt.links.new(old,mx.inputs[1]);nt.links.new(ramp.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],bs.inputs['Base Color'])
# Main hall and lower annex make an L-shaped footprint.
box('main concrete floor',(0,0,-.17),(8,8,0),floor)
box('annex concrete floor',(8,3,-.17),(12,8,0),floor)
box('main slab',(0,0,3.85),(8,8,4.05),concrete)
box('annex slab',(8,3,2.95),(12,8,3.14),concrete)
wall('south',(0,0),(8,0),3.85,.26,concrete,[(.85,2.65,2.05,3.25),(4.05,6.35,2.05,3.25)],base=paint,frame=steel)
wall('west',(0,0),(0,8),3.85,.26,concrete,base=paint)
wall('north',(0,8),(12,8),3.85,.26,concrete,base=paint)
wall('east hall',(8,0),(8,8),3.85,.25,concrete,[(4.45,6.45,0,2.55)],base=paint,frame=steel)
wall('annex south',(8,3),(12,3),2.95,.25,concrete,[(1.0,3.2,1.55,2.55)],base=paint,frame=steel)
wall('annex east',(12,3),(12,8),2.95,.25,concrete,base=paint)
# Faded lower protective paint, construction joints and substantial concrete ribs.
for a,b in [((.14,.14,.15),(.16,7.86,1.25)),((.14,7.84,.15),(11.85,7.86,1.25)),((7.84,.14,.15),(7.86,4.38,1.25)),((7.84,6.52,.15),(7.86,7.86,1.25)),((11.84,3.14,.15),(11.86,7.84,1.25)),((8.14,3.14,.15),(11.84,3.16,1.25)),((.14,.14,.15),(7.84,.16,1.25))]:box('faded dado',a,b,paint)
for y in (2.55,5.50):
 box('concrete beam',(.14,y-.15,3.42),(7.86,y+.15,3.85),concrete)
 for x in (.14,7.51):
  py=6.85 if x>7 and y>5 else y
  box('pier',(x,py-.20,0),(x+.35,py+.20,3.43),concrete)
for x in (1.6,3.2,4.8,6.4):box('slab seam',(x,.15,3.842),(x+.012,7.85,3.85),dark)
for a,b in ((.85,2.65),(4.05,6.35)):
 mullions('barred daylight',(a,0),(b,0),2.05,3.25,steel,6,2,.025,.065)
 light('AREA',((a+b)/2,.03,2.65),1,size=(b-a,1.2),rot=(90,0,0),portal=True)
mullions('annex window',(9,3),(11.2,3),1.55,2.55,steel,6,2,.025,.06)
light('AREA',(10.1,3.03,2.05),1,size=(2.2,1),rot=(90,0,0),portal=True)
world_hdri('abandoned_tank_farm_04',2.4,145)
# World-coordinate geometry for rotated details.
def cub(n,c,dim,mat,yaw=0,bevel=.005):
 o=box(n,tuple(c[i]-dim[i]/2 for i in range(3)),tuple(c[i]+dim[i]/2 for i in range(3)),mat,bevel)
 if yaw:
  M=Matrix.Translation(c)@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation(tuple(-v for v in c))
  o.data.transform(M)
 return o

def rod(n,a,b,r,mat,vertices=10):
 d=Vector(b)-Vector(a);q=d.to_track_quat('Z','Y');pts=[]
 for p in (Vector(a),Vector(b)):
  pts += [p+q@Vector((r*math.cos(i*2*math.pi/vertices),r*math.sin(i*2*math.pi/vertices),0)) for i in range(vertices)]
 faces=[tuple(reversed(range(vertices))),tuple(range(vertices,vertices*2))]+[(i,(i+1)%vertices,(i+1)%vertices+vertices,i+vertices) for i in range(vertices)]
 me=bpy.data.meshes.new(n);me.from_pydata(pts,[],faces);me.materials.append(mat);o=bpy.data.objects.new(n,me);s.collection.objects.link(o);return o

def loc(x,y,u,v,yaw):
 a=math.radians(yaw);return x+u*math.cos(a)-v*math.sin(a), y+u*math.sin(a)+v*math.cos(a)

# Welded racks with irregular stock; spacing retains 1.5-2 m circulation.
def rack(name,x,y,yaw=0,width=1.9,levels=(.16,.77,1.38,2.0)):
 def b(n,u,v,z,dx,dy,dz,ma):
  xx,yy=loc(x,y,u,v,yaw);cub(name+' '+n,(xx,yy,z),(dx,dy,dz),ma,yaw)
 for u in (-width/2,width/2):
  for v in (-.32,.32):
   b('upright',u,v,1.16,.045,.045,2.32,steel)
   b('footplate',u,v,.018,.11,.11,.036,rust)
   for z in (.35,.95,1.55,2.17):b('bolt',u,v-.026,z,.016,.009,.016,dark)
 for z in levels:
  b('board',0,0,z-.022,width,.66,.044,wood)
  for v in (-.32,.32):b('cross rail',0,v,z-.065,width,.035,.07,steel)
 return levels

def stock(a,x,y,z,yaw=0,scale=1,name='stock'):
 return place(a,x,y,z=z,yaw=yaw,scale=scale,name=name)

def hung_respirator(x,y,z,yaw,name,bend):
 # The 1.126 m scan includes a filter, straight hose and facepiece.
 # Keep the canister on the board, bend the hose, and support the facepiece
 # with a visible webbing loop on a peg. Bake edits in world coordinates.
 objs=place('old_gas_mask',0,0,0,name=name)
 for o in objs:
  mesh=o.data.copy();mesh.transform(o.matrix_world);o.data=mesh;o.matrix_world=Matrix.Identity(4)
  for v in mesh.vertices:
   zz=v.co.z;t=max(0.,min(1.,(zz-.30)/.50))
   dx=bend*math.sin(math.pi*t)
   xx,yy=loc(x,y,v.co.x+dx,v.co.y,yaw)
   v.co=(xx,yy,z+zz-.22*t)
  mesh.update()
 for side in (-1,1):
  a=loc(x,y,side*.055,.11,yaw);b=loc(x,y,0,.10,yaw)
  rod(name+' head strap',(*a,z+.81),(*b,z+.975),.013,canvas,8)
 a=loc(x,y,0,.30,yaw);b=loc(x,y,0,.075,yaw)
 rod(name+' support peg',(*a,z+.98),(*b,z+.98),.016,steel)
 rod(name+' peg lip',(*b,z+.98),(*b,z+1.02),.016,steel)

# Shelves against west wall face east. North racks face south.
racks=[('fuel_rack',.56,1.45,90),('ammo_rack',.56,4.0,90),('kit_rack',.56,6.57,90),('north_crates',2.25,7.46,0),('north_ammo',4.45,7.46,0),('respirator_rack',6.62,7.46,0)]
for k,(n,x,y,yaw) in enumerate(racks):
 levels=rack(n,x,y,yaw,levels=(.16,.77,1.38,2.0) if k!=5 else (.16,.87,2.20))
 for li,z in enumerate(levels):
  if k==5:
   if li==1:
    for j,u in enumerate((-.55,0,.55)):
     xx,yy=loc(x,y,u,0,yaw);hung_respirator(xx,yy,z,yaw,n+' mask '+str(j),(.14,-.18,.17)[j])
    cub(n+' peg rail',(x,y+.30,z+.98),(1.85,.05,.15),wood)
   elif li==0:
    for u in (-.55,.12,.65):
     xx,yy=loc(x,y,u,0,yaw);stock('medical_box',xx,yy,z,yaw+rng.uniform(-6,6),.9,n+' kit')
   continue
  if k==0:
   for j,u in enumerate((-.65,-.23,.23,.66)):
    xx,yy=loc(x,y,u,rng.uniform(-.04,.04),yaw);stock('metal_jerrycan_green' if j!=1 else 'metal_jerrycan',xx,yy,z,yaw+rng.uniform(-7,7),1,n+' can')
  elif (k==3 or (k==2 and li<2)):
   xx,yy=loc(x,y,rng.uniform(-.10,.10),0,yaw);stock('wooden_military_crate',xx,yy,z,yaw+rng.uniform(-3,3),1,n+' crate')
  elif k in (1,4):
   for j in range(5):
    xx,yy=loc(x,y,-.74+j*.365,rng.uniform(-.08,.08),yaw)
    stock('ammo_box',xx,yy,z,yaw+90+rng.uniform(-5,5),1.3,n+' tin')
    if (j+li)%3==0:stock('ammo_box',xx,yy,z+top('ammo_box',1.3),yaw+90+rng.uniform(-4,4),1.3,n+' tin stack')
  # Upper kit shelves receive helmets below.

# Opaque pressed-steel helmets with rolled rims, worn paint, and resting straps.
def helmet(x,y,z,yaw=0,name='helmet'):
 verts=[];faces=[];N=32;R=12
 for j in range(R+1):
  t=(math.pi/2)*j/R
  for i in range(N):
   a=2*math.pi*i/N;verts.append((x+.145*math.sin(t)*math.cos(a),y+.176*math.sin(t)*math.sin(a),z+.15*math.cos(t)+.012))
 for j in range(R):
  for i in range(N):faces.append((j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i))
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(steel);o=bpy.data.objects.new(name,me);s.collection.objects.link(o)
 sol=o.modifiers.new('rolled shell thickness','SOLIDIFY');sol.thickness=.003
 for p in me.polygons:p.use_smooth=True
 for i in range(N):
  a=i*2*math.pi/N;b=(i+1)*2*math.pi/N
  rod('helmet rolled rim',(x+.145*math.cos(a),y+.176*math.sin(a),z+.012),(x+.145*math.cos(b),y+.176*math.sin(b),z+.012),.005,dark,6)
 cub('helmet chin webbing',(x,y,z+.004),(.22,.022,.008),canvas,yaw)
for li,z in enumerate((1.38,2.0)):
 for u in (-.66,-.24,.20,.67):
  xx,yy=loc(.56,6.57,u,-.03,90);helmet(xx,yy,z,rng.uniform(-20,20))
for u in (-.65,-.15,.57):helmet(6.62+u,7.43,2.2,rng.uniform(-15,15))
# Central pallet stack provides a real occluder without closing off the aisles.
def pallet(x,y,w=1.5,d=1.05):
 for u in (-w*.36,0,w*.36):cub('pallet bearer',(x+u,y,.055),(.10,d,.11),wood)
 for j in range(6):cub('pallet slat',(x,y-d/2+.09+j*(d-.18)/5,.135),(w,.13,.05),wood)
for x,y,h in ((3.65,4.55,3),(5.08,4.6,2)):
 pallet(x,y)
 for j in range(h):stock('wooden_military_crate',x+rng.uniform(-.045,.045),y+rng.uniform(-.06,.06),.16+j*top('wooden_military_crate'),rng.uniform(-4,4),1,'island_crates')
stock('ammo_box',3.45,4.5,.16+3*top('wooden_military_crate'),86,1.2,'island loose tin')
# The aisle beside the respirators remains clear for access.
# South inspection bench, deliberately left with cases and equipment.
cub('inspection bench top',(4.6,.65,.88),(2.8,.78,.09),wood)
for x in (3.35,5.85):
 for y in (.35,.95):cub('inspection bench leg',(x,y,.42),(.08,.08,.84),steel)
cub('inspection bench stretcher',(4.6,.65,.24),(2.6,.055,.10),steel)
stock('medical_box',3.68,.63,.925,-8,1,'bench medical kit');stock('ammo_box',4.47,.60,.925,86,1.3,'bench ammunition');helmet(5.05,.65,.925)
stock('portable_searchlight',5.55,.62,.925,-15,1,'bench searchlight')
stock('metal_stool_02',5.95,1.5,0,17,1,'inspection stool')
stock('wooden_military_crate',4.2,.7,0,0,1,'under bench crate')
# Tall metal lockers on the east wall, fronts face west.
def locker(name,x,y,yaw):
 def b(n,u,v,z,d,ma):
  xx,yy=loc(x,y,u,v,yaw);cub(name+' '+n,(xx,yy,z),d,ma,yaw)
 b('cabinet',0,0,1.02,(.63,.52,1.94),steel)
 b('door',0,-.275,1.04,(.585,.035,1.84),steel)
 for z in (.2,1.86):
  for i in range(5):b('vent',0,-.297,z+i*.025,(.30,.006,.009),dark)
 b('latch',.20,-.31,1.01,(.035,.025,.11),rust)
 b('handle',.19,-.342,1.03,(.015,.045,.075),dark)
 for z in (.35,1.65):b('hinge',-.285,-.30,z,(.027,.025,.10),rust)
 for u in (-.23,.23):
  for v in (-.19,.19):b('foot',u,v,.035,(.07,.07,.07),dark)
for i,y in enumerate((.75,1.45,2.18,2.88,3.58)):locker('locker_'+str(i),7.49,y,-90)
# Medical annex: packed supplies, a work counter, lockers and a lower ceiling.
for x in (9.25,11.30):
 n='medical_shelf_'+str(x);levels=rack(n,x,7.43,0,width=1.7,levels=(.18,.72,1.25,1.82,2.38))
 for li,z in enumerate(levels):
  for j,u in enumerate((-.55,.03,.58)):
   xx=x+u;yy=7.42+rng.uniform(-.035,.035)
   if (li+j)%4==0:
    for dz in (0,.12):
     cub('canvas dressing parcel',(xx,yy,z+.06+dz),(.43,.30,.12),canvas,rng.uniform(-5,5),.025)
     cub('parcel binding',(xx,yy,z+.123+dz),(.035,.31,.006),cream)
   else:stock('medical_box',xx,yy,z,rng.uniform(-7,7),.9,n+' case')
   if (li+j)%4==2:stock('medical_box',xx+.015,yy,z+top('medical_box',.9),rng.uniform(-6,6),.9,n+' stacked case')
cub('medical_counter top',(11.43,5.15,.91),(.78,2.6,.08),wood)
for y in (4.0,6.3):
 for x in (11.15,11.7):cub('medical_counter legs',(x,y,.44),(.07,.07,.88),steel)
for j,y in enumerate((4.25,5.2,6.10)):
 stock('medical_box',11.38,y,.95,90+rng.uniform(-7,7),1,'medical_counter case')
 for i in range(4):stock('medical_tape',11.15+rng.uniform(-.06,.06),y+.25+rng.uniform(-.04,.04),.95+i*.03,0,1,'bandage rolls')
stock('folding_wooden_stool',10.5,4.2,0,12,1,'medical stool')
for j,y in enumerate((3.8,4.51)):locker('annex_locker_'+str(j),8.48,y,90)
# Supply ledge and opened bundles above the medical work counter.
cub('medical wall ledge',(11.67,5.25,1.75),(.36,1.85,.045),wood)
for yy in (4.45,6.05):
 cub('ledge bracket',(11.72,yy,1.61),(.24,.04,.25),steel)
for j in range(5):
 yy=4.5+j*.31+rng.uniform(-.035,.035)
 for dz in range(1+(j%2)):
  rod('rolled field dressing',(11.55,yy,1.82+dz*.09),(11.78,yy,1.82+dz*.09),.044,cream,18)
stock('signal_flashlight',11.35,5.68,.95,15,1,'medic signal torch')
stock('vintage_flashlight',4.79,.40,.925,75,1,'inspection flashlight')
for j in range(3):cub('folded dressing',(11.42,4.72,.96+j*.024),(.30,.20,.024),canvas,-4+j*3,.008)
stock('plastic_bottle_gallon',11.56,5.55,0,4,1,'discarded bottle')
# Loose steel packing straps lie against the pallet edge.
for xx,yy in ((3.1,3.83),(4.8,3.86)):
 for i in range(32):
  a=i*2*math.pi/32;b=(i+1)*2*math.pi/32
  rod('loose packing strap',(xx+.19*math.cos(a),yy+.12*math.sin(a),.009),(xx+.19*math.cos(b),yy+.12*math.sin(b),.009),.006,rust,6)
# Crates awaiting return, fuel tray and small floor disorder kept at edges.
pallet(1.70,.68,1.25,.8)
stock('wooden_military_crate',1.7,.68,.16,-5,.85,'return_crates')
stock('wooden_military_crate',1.72,.70,.16+top('wooden_military_crate',.85),2,.85,'return_crates')
cub('fuel drip tray',(6.83,.65,.035),(.65,.95,.07),rust)
for y in (.4,.83):stock('metal_jerrycan_green',6.83,y,.07,90,1,'reserve cans')
stock('wooden_crate_02',9.10,6.9,0,-4,.8,'annex_floor_crate')
for i in range(8):
 x=1.5+rng.random()*4.9;y=.21+rng.random()*.12
 cub('fallen packing batten',(x,y,.015),(rng.uniform(.15,.38),.025,.024),wood,rng.uniform(-25,25))
# Visible conduit, junction boxes and shaded practical fittings.
for y in (1.1,6.55):
 rod('ceiling conduit',(.2,y,3.68),(7.8,y,3.68),.022,dark)
 for x in (1,3,5,7):cub('conduit bracket',(x,y,3.73),(.05,.08,.20),steel)
for x,y in ((2.3,2.1),(5.9,6.1)):
 stock('hanging_industrial_lamp',x,y,3.85-top('hanging_industrial_lamp'),0,1,'hall pendant')
 light('POINT',(x,y,2.40),270,col=(1,.77,.48),size=.18)
stock('hanging_industrial_lamp',2.0,4.25,3.85-top('hanging_industrial_lamp',.72),0,.72,'aisle pendant')
light('POINT',(2.0,4.25,2.79),145,col=(1,.85,.65),size=.18)
# Cool, dusty fluorescent batten in the annex, attached directly to the ceiling.
em=flat('old fluorescent tube',(.68,.77,.67),.6,emit=(.72,.84,.77),strength=2)
cub('annex fluorescent housing',(10.05,5.5,2.90),(.22,1.35,.1),steel)
for x in (9.99,10.11):rod('annex light tube',(x,4.89,2.83),(x,6.11,2.83),.023,em,12)
light('AREA',(10.05,5.5,2.78),130,col=(.76,.88,1),size=(.3,1.2))
# Broad task fill from suspended, visibly modelled depot strip fixtures.
# Aim the emitters at the fronts so eye-level shelves keep readable detail.
for n,x,y,axis,target,power in (
 ('locker fill',5.8,2.3,'y',(7.49,2.3,1.1),180),
 ('north stock fill',4.9,5.9,'x',(5.0,7.45,1.25),145),
 ('west stock fill',2.1,4.3,'y',(.56,4.3,1.25),140)):
 dx,dy=(1.35,.22) if axis=='x' else (.22,1.35)
 cub(n+' housing',(x,y,3.27),(dx,dy,.10),steel)
 for side in (-1,1):
  sx=x+side*dx*.38;sy=y+side*dy*.38
  rod(n+' suspension',(sx,sy,3.32),(sx,sy,3.85),.009,dark)
 for off in (-.055,.055):
  if axis=='x':a,b=(x-.61,y+off,3.20),(x+.61,y+off,3.20)
  else:a,b=(x+off,y-.61,3.20),(x+off,y+.61,3.20)
  rod(n+' tube',a,b,.024,em,12)
 lamp=light('AREA',(x,y,3.15),power,col=(.85,.91,1),size=(dx,dy),name=n)
 lamp.rotation_euler=(Vector(target)-lamp.location).to_track_quat('-Z','Y').to_euler()
stock('power_box_01',7.82,6.9,1.35,-90,1,'electrical_panel')
rod('panel supply',(7.78,6.9,1.86),(7.78,6.9,3.68),.018,dark)
# Fine debris at the baseboards: kept out of the connected camera routes.
for i in range(36):
 x=rng.uniform(.4,7.4);y=rng.choice((rng.uniform(.17,.25),rng.uniform(7.72,7.79)))
 cub('plaster chip',(x,y,.006),(rng.uniform(.02,.07),rng.uniform(.015,.05),.012),concrete,rng.uniform(0,180),0)
# Opaque treatment for any small asset lenses and practical lamp shades.
for m in bpy.data.materials:
 if m.use_nodes:
  for node in m.node_tree.nodes:
   if node.type=='BSDF_PRINCIPLED':
    if 'Transmission Weight' in node.inputs:node.inputs['Transmission Weight'].default_value=0
    node.inputs['Roughness'].default_value=max(.3,node.inputs['Roughness'].default_value)
anchors=['fuel_rack','ammo_rack','kit_rack','north_crates','north_ammo','respirator_rack','island_crates','locker_','medical_shelf_','medical_counter','annex_locker_']
print('SCENE_MESHES',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'military_depot.blend',anchors,[.35,.35,11.65,7.65],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'military_depot',[
 ((6.5,2.0,1.5),(2.8,5.5,1.35)),
 ((2.1,6.0,1.5),(6.8,1.6,1.4)),
 ((6.4,5.5,1.5),(10.5,6.2,1.3)),
 ((9.6,6.1,1.5),(11.35,4.7,1.25)),
 ((2.1,4.0,1.5),(.56,4.0,1.35)),
 ((6.55,5.9,1.5),(6.6,7.45,1.5)),
 ((10.0,5.8,1.5),(10.25,7.45,1.45)),
 ((2.12,6.35,1.5),(.56,6.57,1.55)),
 ((5.75,2.0,1.5),(7.49,2.0,1.35)),
 ((2.2,1.6,1.5),(.56,1.45,1.35)),
],samples=48,threads=16)
