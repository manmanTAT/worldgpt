"""A working timber quay at low tide. All geometry is static and opaque."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(381); s.view_settings.exposure=.15
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
s.render.image_settings.file_format='PNG'; s.render.use_file_extension=True
bpy.context.preferences.filepaths.save_version=0
deck=pbr('WoodFloor061',2.0,tint=(.52,.49,.43),bump=.25)
timber=pbr('WoodFloor039',1.8,tint=(.34,.29,.22),bump=.25)
stone=pbr('Rock063',.65,tint=(.64,.66,.61),bump=.3)
mortar=flat('weathered lime mortar',(.23,.24,.21),.95)
blue=pbr('WoodFloor041',1.7,tint=(.13,.28,.29),bump=.2)
red=pbr('WoodFloor064',1.8,tint=(.35,.14,.09),bump=.2)
roof=flat('aged galvanized roofing',(.17,.19,.18),.83,.25)
mud=pbr('Ground109',1.8,tint=(.29,.30,.25),bump=.4)
iron=flat('oxidized iron',(.075,.069,.055),.85,.45)
rope=flat('hemp base',(.29,.23,.145),.95)
ochre=flat('ochre floats',(.65,.30,.055),.8)
chalk=flat('aged ivory',(.6,.57,.43),.83)
coal=flat('tar',(.035,.043,.041),.9)
glow=flat('lantern glow',(.6,.24,.055),.4,emit=(1,.37,.08),strength=3)
# Salt and weather bleach the timber and mute the moss in the rock scan.
for material,saturation in ((deck,.12),(timber,.18),(stone,.12)):
 nt=material.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 old=b.inputs['Base Color'].links[0].from_socket
 hue=nt.nodes.new('ShaderNodeHueSaturation');hue.inputs['Saturation'].default_value=saturation
 nt.links.new(old,hue.inputs['Color']);nt.links.new(hue.outputs['Color'],b.inputs['Base Color'])
 if material==deck:
  noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.8;noise.inputs['Detail'].default_value=4
  tc=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(tc.outputs['Object'],noise.inputs['Vector'])
  mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[2].default_value=(.35,.40,.40,1)
  nt.links.new(noise.outputs['Fac'],mix.inputs[0]);nt.links.new(hue.outputs['Color'],mix.inputs[1]);nt.links.new(mix.outputs[0],b.inputs['Base Color'])
rope=flat('sun faded hemp',(.29,.23,.145),.95)
nt=rope.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
no=nt.nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=140
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.4;bp.inputs['Distance'].default_value=.004
nt.links.new(no.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])

def mesh(name,verts,faces,mat):
 me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.materials.append(mat)
 ob=bpy.data.objects.new(name,me); s.collection.objects.link(ob); return ob

def tube(name,pts,r,mat):
 cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.resolution_u=1; cu.bevel_depth=r; cu.resolution_u=2; cu.bevel_resolution=2
 sp=cu.splines.new('POLY'); sp.points.add(len(pts)-1)
 for p,v in zip(sp.points,pts):p.co=(*v,1)
 ob=bpy.data.objects.new(name,cu);s.collection.objects.link(ob);cu.materials.append(mat)
 return ob

def cyl(name,x,y,z,r,h,mat,n=16):
 verts=[(x+r*math.cos(i*2*math.pi/n),y+r*math.sin(i*2*math.pi/n),zz) for zz in (z,z+h) for i in range(n)]
 faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 return mesh(name,verts,faces,mat)

def beam(name,a,b,width,mat):
 a,b=Vector(a),Vector(b);v=(b-a).normalized();u=v.cross(Vector((0,0,1)))
 if u.length<.1:u=Vector((1,0,0))
 u.normalize();w=v.cross(u).normalized();verts=[tuple(p+u*i*width/2+w*j*width/2) for p in (a,b) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
 return mesh(name,verts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)

def coil(x,y,z,r=.3,turns=5):
 pts=[]
 for i in range(turns*90):
  t=i/90*2*math.pi;rr=r-.035*i/90
  pts.append((x+rr*math.cos(t),y+rr*.85*math.sin(t),z+.014+.002*math.sin(t*3)))
 tube('laid hemp coil',pts,.013,rope)
 tube('loose rope end',[(x+r,y,z+.014),(x+r+.12,y-.06,z+.014),(x+r+.2,y+.03,z+.014)],.013,rope)

def stonewall(name,x0,x1,y,z,h):
 box(name+' mortar',(x0,y,z),(x1,y+.35,z+h),mortar)
 for row in range(math.ceil(h/.18)):
  zz=z+row*.18;xx=x0
  while xx<x1-.02:
   ww=min(rng.uniform(.22,.38),x1-xx)
   box(name+' stone',(xx+.006,y-rng.uniform(.025,.065),zz+.007),(xx+ww-.006,y+.06,min(zz+.168,z+h)),stone,.009)
   xx+=ww

# Tight board seams and staggered ends; the solid substrate prevents false floor holes.
box('quay substrate',(-10.5,-6,-.22),(10.5,6,-.085),timber)
for j in range(53):
 y=-5.98+j*.225;x=-10.5
 while x<10.49:
  length=min(rng.uniform(1.8,3.4),10.5-x)
  box('weathered quay board',(x+.007,y,-.085),(x+length-.007,y+.216,0),deck,.006)
  if j%2==0:
   for xx in (x+.065,x+length-.065):
    for yy in (y+.045,y+.17):cyl('recessed iron nail',xx,yy,.001,.011,.002,iron,8)
  x+=length
stonewall('quay sea face',-10.7,10.7,-6.03,-2.0,1.75)
box('exposed tidal basin',(-50,-60,-2.25),(50,10,-2.03),mud)
# Opposite harbor wall gives the basin an architectural horizon.
stonewall('opposite seawall',-34,34,-24,-2.05,2.9)
box('distant yard',(-34,-35,.85),(34,-24,.98),mortar)
for x in (-27,-18,-8,2,14,25):
 h=3.7+rng.uniform(0,.7)
 box('distant storehouse',(x,-33,.95),(x+7,-27,h),mortar)
 mesh('distant pitched roof',[(x-.2,-33.2,h),(x+7.2,-33.2,h),(x+7.2,-30,h+1.2),(x-.2,-30,h+1.2),(x-.2,-26.8,h),(x+7.2,-26.8,h)],[(0,1,2,3),(3,2,5,4)],roof)
 mesh('distant gables',[(x,-33,h),(x,-30,h+1.2),(x,-27,h),(x+7,-33,h),(x+7,-30,h+1.2),(x+7,-27,h)],[(0,1,2),(3,5,4)],mortar)
 for i in range(31):
  xx=x+i*.225;box('distant timber cladding',(xx,-27.04,.95),(xx+.213,-26.98,h),blue if x%2 else red)
 for xx in (x+1.0,x+4.8):
  box('distant shutter',(xx,-26.92,2.4),(xx+1.1,-26.85,3.3),timber)
  for zz in (2.37,3.3):box('distant shutter trim',(xx-.05,-26.96,zz),(xx+1.15,-26.80,zz+.06),chalk)

# Three deliberately different fronts, with a deep open cargo recess on the left.
stonewall('west store lower',-10.5,-8.5,3.65,0,3.6)
stonewall('west store right',-5.8,-3.1,3.65,0,3.6)
stonewall('west store lintel',-8.5,-5.8,3.65,2.65,.95)
box('west back wall',(-10.5,6,0),(-3.1,6.25,3.7),stone)
box('west side',(-10.55,3.65,0),(-10.3,6.25,3.8),stone)
box('recess inner side',(-5.85,3.7,0),(-5.65,6,3.7),stone)
for x in (-8.53,-5.78):box('cargo door jamb',(x-.085,3.42,0),(x+.085,3.84,2.8),timber)
box('cargo lintel',(-8.65,3.4,2.65),(-5.65,3.86,2.84),timber)
for i in range(12):
 x=-10.27+i*.14;box('sliding_door_west',(x,3.34,.12),(x+.133,3.46,2.59),blue,.005)
for z in (.48,2.16):box('sliding_door_west strap',(-10.3,3.30,z),(-8.58,3.34,z+.06),iron)
box('door sliding track',(-10.4,3.24,2.94),(-5.7,3.31,3.01),iron)
for x in (-9.8,-6.1):cyl('track wheel',x,3.3,2.84,.07,.10,iron)

stonewall('center foundation',-3.1,2.4,3.9,0,.65)
for i in range(34):
 x=-3.1+i*.162
 if -.55<x<.5:
  box('net shed siding below window',(x,3.86,.65),(x+.153,4.04,1.55),red,.004)
  box('net shed siding above window',(x,3.86,2.65),(x+.153,4.04,3.30),red,.004)
 else:box('net shed siding',(x,3.86,.65),(x+.153,4.04,3.30),red,.004)
box('net shed back',(-3.1,5.95,0),(2.4,6.1,3.6),timber)
# A textured door built from individual world-coordinate boards.
for i in range(10):
 x=-2.75+i*.16;box('net_shed_door',(x,3.70,.05),(x+.153,3.82,2.50),blue,.007)
for z in (.4,1.97):box('net_shed_door brace',(-2.77,3.65,z),(-1.13,3.70,z+.12),timber)
beam('net_shed_door diagonal',(-2.72,3.64,.6),(-1.18,3.64,1.96),.095,timber)
box('door iron latch',(-1.4,3.58,1.12),(-1.13,3.65,1.2),iron)
# The right store steps forward, blocking sight lines around its corner.
stonewall('east_store_front',2.4,8.18,2.9,0,4.15)
stonewall('east_store_front end',9.26,10.5,2.9,0,4.15)
stonewall('east_store_front under window',8.18,9.26,2.9,0,2.15)
stonewall('east_store_front over window',8.18,9.26,2.9,3.25,.9)
box('east store side closure',(10.38,2.9,0),(10.62,6.25,4.75),stone)
box('east rear wall',(2.4,6,0),(10.5,6.25,4.15),mortar)
wall('east return',(2.4,2.9),(2.4,6),4.15,.3,stone)
for i in range(18):
 x=4.65+i*.145;box('east_cargo_doors',(x,2.77,.05),(x+.138,2.87,2.72),blue,.005)
for z in (.42,2.2):
 box('east_cargo_doors strap',(4.64,2.71,z),(7.25,2.77,z+.09),iron)
for x in (4.6,7.29):box('east door stone frame',(x-.12,2.66,0),(x+.12,3.03,2.9),mortar,.025)
box('east door lintel',(4.49,2.64,2.75),(7.42,3.1,2.98),mortar,.02)
for x in (5.89,6.1):tube('cargo handles',[(x,2.7,1.1),(x,2.6,1.12),(x,2.6,1.35),(x,2.7,1.37)],.017,iron)
# Real open windows with deep reveals and bars, no glazing.
for x,y,h in ((-.05,3.77,2.1),(8.7,2.70,2.7)):
 light('AREA',(x,y+.12,h),1,size=(.95,.95),rot=(90,0,0),portal=True,name='open window portal')
 for xx in (x-.52,x+.49):box('window jamb',(xx,y-.08,h-.55),(xx+.07,y+.06,h+.55),timber)
 for zz in (h-.55,h+.48):box('window lintel',(x-.52,y-.08,zz),(x+.56,y+.08,zz+.07),timber)
 mullions('window bars',(x-.45,y-.06),(x+.45,y-.06),h-.45,h+.45,iron,4,2,w=.018)
 box('window sill',(x-.6,y-.2,h-.59),(x+.61,y+.08,h-.51),stone,.015)

for x0,x1,y,h in ((-10.7,-2.95,3.05,3.7),(-3.25,2.5,3.2,3.35),(2.2,10.7,2.35,4.25)):
 mesh('sloped corrugated store roof',[(x0,y,h),(x1,y,h),(x1,6.45,h+.8),(x0,6.45,h+.8)],[(0,1,2,3)],roof)
 for rib in range(int((x1-x0)/.09)):
  xx=x0+rib*.09
  tube('roof corrugation',[(xx,y,h+.005),(xx,6.45,h+.805)],.018,roof)
 box('heavy eaves beam',(x0,y-.03,h-.15),(x1,y+.15,h),timber)
 for xx in range(math.ceil(x0),math.floor(x1)+1):beam('eave rafter',(xx,y-.1,h-.1),(xx,6.3,h+.65),.11,timber)
 tube('rain gutter',[(x0,y-.08,h),(x1,y-.08,h)],.055,iron)
for x,y,h in ((-3.25,3.25,3.38),(10.25,2.43,4.25)):
 tube('downpipe',[(x,y,h),(x,y-.15,h-.25),(x,y-.15,.15),(x+.18,y-.32,.1)],.055,iron)

# Barrier and mooring hardware at the edge. A clear longitudinal route stays inside it.
for x in [-10.3,-8.2,-6.1,-4.0,-1.9,.2,2.3,4.4,6.5,8.6,10.3]:
 box('quay railing post',(x-.085,-5.84,-.25),(x+.085,-5.66,1.13),timber,.02)
 box('post cap',(x-.11,-5.86,1.13),(x+.11,-5.64,1.18),iron,.015)
for z in (.38,.97):box('continuous barrier rail',(-10.4,-5.81,z),(10.4,-5.70,z+.10),timber,.018)
for x in (-10.3,10.3):
 for z in (.4,1.0):box('end barrier',(x-.07,-5.7,z),(x+.07,3.3,z+.09),timber)
for x in (-8.1,-2.0,4.4,8.6):
 cyl('mooring bollard',x,-5.21,0,.12,.42,iron)
 beam('bollard crossbar',(x-.24,-5.21,.33),(x+.24,-5.21,.33),.10,iron)
 coil(x+.4,-5.12,.005,.27)
for x in (-6.1,2.3):
 place('lifebuoy',x,-5.59,z=.25,yaw=180,name='railing lifebuoy')
 tube('lifebuoy hanger',[(x,-5.76,1.15),(x,-5.52,.99)],.012,rope)

# End rails are supported at normal two-metre spans.
for x in (-10.3,10.3):
 for y in (-3.6,-1.5,.6,2.7):
  box('end rail post',(x-.085,y-.085,-.10),(x+.085,y+.085,1.14),timber,.012)
# Retaining banks and the side ranges enclose a working dry tidal dock.
for side in (-1,1):
 xa,xb=sorted((side*10.7,side*25))
 box('harbour side bank',(xa,-24,-2.03),(xb,9,-.10),mortar)
 for ya,yb,hh in ((-21,-9,3.65),(-6,7,4.2)):
  x0,x1=sorted((side*13,side*20))
  box('side range masonry',(x0,ya,-.1),(x1,yb,hh),mortar)
  mesh('side range pitched roof',[(x0-.2,ya-.15,hh),(x1+.2,ya-.15,hh),((x0+x1)/2,ya-.15,hh+1.1),(x0-.2,yb+.15,hh),(x1+.2,yb+.15,hh),((x0+x1)/2,yb+.15,hh+1.1)],[(0,2,5,3),(2,1,4,5)],roof)
  mesh('side range gables',[(x0,ya,hh),(x1,ya,hh),((x0+x1)/2,ya,hh+1.1),(x0,yb,hh),(x1,yb,hh),((x0+x1)/2,yb,hh+1.1)],[(0,1,2),(3,5,4)],timber)
  xx=side*12.97
  for i in range(int((yb-ya)/.18)):
   yy=ya+i*.18
   box('side range timber siding',(xx-.035,yy,.3),(xx+.035,yy+.173,hh),red if side<0 else blue)
  for yy in (ya+2,ya+6,ya+9):
   for i in range(10):
    yv=yy+i*.15
    box('side range cargo shutter',(xx-.08,yv,.02),(xx+.08,yv+.143,2.65),timber)
   for zz in (.5,2.1):
    box('side range shutter strap',(xx-.10,yy,zz),(xx+.10,yy+1.5,zz+.07),iron)
  for zz in (.27,hh-.15):
   box('side range sill and eaves',(xx-.11,ya,zz),(xx+.11,yb,zz+.13),timber)

# Cargo grouped around walls, with quiet differences in height and orientation.
for name,x,y,layers in [('west_crates',-4.45,2.97,4),('bay_crates',-9.45,5.45,4),('east_crates',8.85,2.08,4),('corner_crates',3.25,2.11,4)]:
 for level in range(layers):
  place('wooden_crate_02',x+rng.uniform(-.035,.035),y+rng.uniform(-.03,.03),z=level*top('wooden_crate_02'),yaw=rng.uniform(-2,2),name=name if level else name+'_foot')
for x,y in ((-5.4,2.6),(-8.8,4.8),(9.55,1.22),(3.9,2.0),(-4.6,1.75)):
 place('wooden_crate_01',x,y,yaw=rng.uniform(-16,16),name='loose cargo')
for name,x,y,sc in [('west_barrels',-9.35,2.4,1.),('west_barrels',-8.55,2.6,1.05),('east_barrels',7.8,2.15,1.),('east_barrels',8.25,1.35,.95),('bay_barrels',-6.3,5.3,1.)]:
 place('wine_barrel_01',x,y,scale=sc,yaw=rng.uniform(-40,40),name=name)
 if x<-8:coil(x,y,top('wine_barrel_01',sc),.25,4)
place('hand_truck',-5.65,3.09,yaw=17,name='cargo trolley')
place('wooden_broom',10.08,2.6,yaw=-10,name='broom')
place('wooden_bucket_02',9.8,.55,name='tar bucket')
place('barrel_03',-9.65,1.2,name='blue drum')

# Rope-mending bench and tackle; no wall net or drying frame.
place('WoodenTable_03',.9,3.28,name='mending_bench')
bt=top('WoodenTable_03')
place('metal_toolbox',1.23,3.22,z=bt,yaw=-7,name='bench tackle')
coil(.45,3.18,bt,.23,6)
place('wooden_bucket_01',1.7,2.85,name='small bucket')
place('plastic_crate_03',-.05,3.22,z=0,name='bench side box')
place('plastic_crate_03',-.05,3.22,z=top('plastic_crate_03'),name='bench side box')
for x,y in ((-3.65,3.2),(7.45,1.23)):
 place('ocean_buoy',x,y,scale=.61,yaw=rng.uniform(-20,20),name='west_stored_buoy' if x<0 else 'east_stored_buoy')
for x,y in ((-9.65,3.16),(1.9,3.68),(9.8,2.70)):
 place('life_jacket',x,y,z=1.35,name='hanging lifejacket')
 tube('jacket peg',[(x,y+.27,2.32),(x,y,2.32)],.025,iron)

# Shelves in loading recess, dressed individually rather than identical stacks.
for z in (.55,1.2,1.85):
 box('bay_shelf',(-8.35,5.55,z),(-6.85,5.95,z+.065),timber)
 for i in range(3):
  place('plastic_crate_01' if i%2 else 'plastic_crate_03',-8.08+i*.47,5.72,z=z+.065,yaw=rng.uniform(-5,5),scale=.8,name='bay supplies')
for x in (-8.35,-6.85):box('bay_shelf upright',(x-.04,5.52,0),(x+.04,5.99,2.2),timber)
# Lobster pots stay at the quay edge, clear of the open promenade.
def lobsterpot(x,y,z):
 for zz in (z+.05,z+.55):
  for yy in (y-.34,y+.34):beam('pot rim',(x-.5,yy,zz),(x+.5,yy,zz),.035,timber)
  for xx in (x-.5,x+.5):beam('pot rim',(xx,y-.34,zz),(xx,y+.34,zz),.035,timber)
 for i in range(11):
  xx=x-.5+i*.1
  for yy in (y-.34,y+.34):beam('pot lath',(xx,yy,z+.05),(xx,yy,z+.55),.025,timber)
  beam('pot top lath',(xx,y-.34,z+.55),(xx,y+.34,z+.55),.025,timber)
 for j in range(8):
  yy=y-.34+j*.097
  for xx in (x-.5,x+.5):beam('pot end lath',(xx,yy,z+.05),(xx,yy,z+.55),.025,timber)
 for zz in (z+.15,z+.3,z+.44):tube('pot lashing',[(x-.51,y-.35,zz),(x+.51,y-.35,zz),(x+.51,y+.35,zz),(x-.51,y+.35,zz),(x-.51,y-.35,zz)],.008,rope)
lobsterpot(5.5,-4.85,0);lobsterpot(5.49,-4.85,.56)
lobsterpot(6.8,-4.83,0)
for x,y,z in ((-9.3,2.4,top('wine_barrel_01')),(-4.42,2.97,4*top('wooden_crate_02')),(8.85,2.08,4*top('wooden_crate_02'))):
 place('wooden_lantern_01',x,y,z=z,name='cargo lantern')
# Small wall lanterns: opaque metal cages and warm luminous cores.
for x,y,z in ((-8.42,3.25,2.5),(-3.35,3.30,2.65),(3.1,2.58,2.9),(7.7,2.56,3.0)):
 box('lantern bracket',(x-.045,y,z+.15),(x+.045,y+.4,z+.21),iron)
 tube('lantern hanger',[(x,y,z+.18),(x,y,z+.04)],.018,iron)
 cyl('lantern bottom',x,y,z-.45,.15,.055,iron)
 cyl('lantern cap',x,y,z-.06,.17,.07,iron)
 cyl('lantern opaque glow',x,y,z-.38,.065,.24,glow)
 for a in range(4):
  xx=x+.12*math.cos(a*math.pi/2);yy=y+.12*math.sin(a*math.pi/2)
  beam('lantern cage',(xx,yy,z-.41),(xx,yy,z-.05),.022,iron)
 light('POINT',(x,y-.13,z-.25),22,col=(1,.53,.23),size=.13,name='warm quay lantern')

# Wooden fishing boats rest on timber bilge supports in the inaccessible dry basin.
def boat(name,x,y,L,W,mat,angle):
 a=math.radians(angle)
 def P(u,v,z):return (x+u*math.cos(a)-v*math.sin(a),y+u*math.sin(a)+v*math.cos(a),z)
 # Cross-sections taper to bow and transom; real open hull, opaque planked sides.
 sections=[(-L*.5,.10),(-L*.36,.74),(-L*.15,1.),(L*.16,.98),(L*.38,.69),(L*.5,.08)]
 for side in (-1,1):
  for band in range(6):
   verts=[]
   for u,w in sections:
    for k in (band,band+1):
     t=k/6;verts.append(P(u,side*W/2*w*(.42+.58*t),-1.92+.98*t+.14*(abs(u)/(L/2))**3))
   ob=mesh(name+' hull strake',verts,[(i*2,i*2+1,i*2+3,i*2+2) for i in range(5)],mat)
   sol=ob.modifiers.new('plank thickness','SOLIDIFY');sol.thickness=.035
  tube(name+' gunwale',[P(u,side*W/2*w,-.94+.14*(abs(u)/(L/2))**3) for u,w in sections],.055,timber)
 for u,w in sections[1:-1]:
  tube(name+' inner rib',[P(u,-W*.45*w,-.98),P(u,-W*.2*w,-1.85),P(u,W*.2*w,-1.85),P(u,W*.45*w,-.98)],.045,timber)
 for u in (-L*.27,0,L*.24):
  pp=[P(u-.13,-W*.37,-1.15),P(u+.13,-W*.37,-1.15),P(u+.13,W*.37,-1.15),P(u-.13,W*.37,-1.15)]
  mesh(name+' seat',pp,[(0,1,2,3)],timber)
 for i in range(5):
  v=(i-2)*W*.085;beam(name+' bottom board',P(-L*.36,v,-1.82),P(L*.35,v,-1.82),.15,timber)
 for u in (-L*.26,L*.25):
  beam(name+' grounding crib',P(u,-W*.65,-1.99),P(u,W*.65,-1.99),.12,timber)
  for side in (-1,1):beam(name+' bilge prop',P(u,side*W*.52,-2.03),P(u,side*W*.36,-1.32),.09,timber)
 beam(name+' oar',P(-L*.37,-W*.15,-1.1275),P(L*.32,W*.32,-1.1275),.045,timber)
 for u in (-L*.27,L*.27):
  px,py,pz=P(u,W*.49,-1.0);place('old_tyre',px,py,z=-1.6,scale=.65,yaw=angle,name=name+' fender')
  tube(name+' fender lanyard',[P(u,W*.40,-1.15),P(u,W*.49,-.94),(px,py,-1.35)],.012,rope)
 tube(name+' mooring line',[P(-L*.45,0,-.85),(x-2,-6.35,-.45),(x-2,-5.78,1.08),(x-2,-5.69,1.05),(x-2,-5.74,.96)],.022,rope)
boat('ochre dinghy',-5.3,-8.0,5.2,1.85,blue,12)
boat('red fishing boat',4.4,-10.0,6.1,2.1,red,-20)
# Weathered sleepers and small debris stay at wall/edge, outside the useful route.
for i in range(11):
 x=rng.uniform(-9.5,9.5); y=rng.choice([rng.uniform(-5.55,-5.35),rng.uniform(2.65,2.8)])
 if 2.5<x<7.4 and y>2:continue
 beam('discarded short batten',(x,y,.03),(x+rng.uniform(.25,.65),y+rng.uniform(-.1,.1),.03),.045,timber)
world_hdri('overcast_soil_puresky',.8,110)
light('AREA',(-3,0,6),160,col=(.68,.78,1),size=(7,4),name='soft sky fill')
light('AREA',(-7.2,3.62,1.7),1,size=(2.6,2.5),rot=(90,0,0),portal=True,name='open cargo bay portal')
# Consolidate masonry and fasteners so the planner can ray-cast efficiently.
# All source vertices are in world space; shared edge bevels do not change texture coordinates.
def consolidate(prefix):
 obs=[o for o in s.objects if o.type=='MESH' and o.name.startswith(prefix)]
 if len(obs)<2:return
 verts=[];faces=[];slots=[];face_slots=[]
 for ob in obs:
  me=ob.data;offset=len(verts)
  verts.extend(tuple(ob.matrix_world@v.co) for v in me.vertices)
  mapping=[]
  for mat in me.materials:
   if mat not in slots:slots.append(mat)
   mapping.append(slots.index(mat))
  for poly in me.polygons:
   faces.append(tuple(offset+i for i in poly.vertices));face_slots.append(mapping[poly.material_index])
 me=bpy.data.meshes.new(prefix+' combined');me.from_pydata(verts,[],faces)
 for mat in slots:me.materials.append(mat)
 for poly,idx in zip(me.polygons,face_slots):poly.material_index=idx
 ob=bpy.data.objects.new(prefix+' combined',me);s.collection.objects.link(ob)
 bpy.data.batch_remove(ids=obs)
 if prefix not in ('recessed iron nail','distant timber cladding','side range timber siding','side range cargo shutter'):
  bevel=ob.modifiers.new('small worn stone edges','BEVEL');bevel.width=.008;bevel.segments=2
for prefix in ('quay sea face','opposite seawall','west store lower','west store right','west store lintel','center foundation','east_store_front','recessed iron nail','distant timber cladding','side range timber siding','side range cargo shutter'):
 consolidate(prefix)
anchors=['sliding_door_west','net_shed_door','east_cargo_doors','west_crates','bay_crates','east_crates','corner_crates','west_stored_buoy','east_stored_buoy','mending_bench']
finish(ROOT/'out'/'harbor_pier.blend',anchors,[-9.7,-4.6,9.7,2.15],dict(kind='outdoor',floor_max=.12))
preview(ROOT/'previews'/'harbor_pier',[
 ((-8.7,-3.6,1.5),(0.0,3.2,1.55)),
 ((8.8,-3.6,1.5),(-3.7,3.1,1.55)),
 ((-1.0,1.2,1.5),(-4.2,-8.0,-.25)),
 ((4.3,-1.3,1.5),(7.4,2.4,1.5)),
 ((-.15,1.65,1.5),(.8,3.4,1.5)),
 ((-6.4,1.35,1.5),(-7.9,4.3,1.4)),
 ((-4.5,-4.8,1.5),(-5.2,-8.1,-1.15)),
 ((6.0,1.10,1.5),(6.0,2.77,1.5)),
 ((-4.45,1.32,1.5),(-4.45,2.97,1.30)),
],samples=48,threads=16)
print('HARBOR_STATS',json.dumps({'meshes':sum(o.type=='MESH' for o in s.objects),'objects':len(s.objects),'anchors':anchors}),flush=True)
