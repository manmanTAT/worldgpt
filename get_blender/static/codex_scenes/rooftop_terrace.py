"""A well-used residents' roof garden and its screened service court."""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
from pilot_lib import _load, _bbox

NAME='rooftop_terrace'
s=reset(); rng=random.Random(214)
s.cycles.device='CPU'; s.render.threads_mode='FIXED'; s.render.threads=16
s.render.image_settings.file_format='PNG'; s.view_settings.exposure=.55
s.render.resolution_x=864; s.render.resolution_y=480
s.render.use_persistent_data=True
s.render.image_settings.color_mode='RGB'
s.render.film_transparent=False
if hasattr(bpy.context.preferences.filepaths,'file_preview_type'): bpy.context.preferences.filepaths.file_preview_type='NONE'
bpy.context.preferences.filepaths.save_version=0
pave=pbr('Concrete032',1.8,tint=(.72,.70,.65),bump=.22)
curb=pbr('Concrete036',1.7,tint=(.71,.72,.69),bump=.22)
plaster=pbr('PaintedPlaster006',2.1,tint=(.65,.40,.23),bump=.18)
timber=pbr('Planks021',1.8,tint=(.31,.29,.23),bump=.28)
metal=pbr('Metal041A',1.4,tint=(.30,.36,.36),rough=.67,bump=.18)
soil=pbr('Ground108',.85,tint=(.34,.29,.20),bump=.35)
brick=pbr('Bricks108B',1.8,tint=(.5,.42,.37),bump=.25)
black=flat('rubber and dark steel',(.027,.032,.030),.8)
zinc=flat('aged zinc',(.32,.36,.36),.65,.65)
terracotta=flat('unglazed clay',(.35,.14,.07),.9)
ivory=flat('enamel cup',(.76,.74,.65),.35)
warm=flat('opaque warm lamp',(.95,.63,.25),.6,emit=(1,.47,.15),strength=3)
leafm=[flat('fallen leaf '+str(i),c,.95) for i,c in enumerate(((.23,.13,.04),(.31,.21,.07),(.16,.21,.065)))]

def tube(name,a,b,r,mat,n=12):
 a=Vector(a); b=Vector(b); d=(b-a).normalized(); u=d.cross(Vector((0,0,1)))
 if u.length<.01:u=d.cross(Vector((0,1,0)))
 u.normalize(); v=d.cross(u)
 verts=[tuple(p+r*(u*math.cos(2*math.pi*j/n)+v*math.sin(2*math.pi*j/n))) for p in (a,b) for j in range(n)]
 faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(mat)
 ob=bpy.data.objects.new(name,me);s.collection.objects.link(ob);return ob

def cable(name,pts,r,mat):
 for j in range(len(pts)-1):tube(name+str(j),pts[j],pts[j+1],r,mat,8)

def plant(a,x,y,z,width,h,part,name):
 objs=_load(a)['objs'];objs=[o for o in objs if part in o.name]
 lo,hi=_bbox(objs);sc=min(width/max(hi.x-lo.x,hi.y-lo.y),h/(hi.z-lo.z))
 return place(a,x,y,z=z,scale=sc,yaw=rng.uniform(0,360),only=[part],name=name)

# The camera's walking datum is the top of an actual elevated roof slab.
box('roof slab',(-7,-5.5,-.35),(7,5.5,-.075),curb)
box('mortar bed',(-6.85,-5.35,-.075),(6.85,5.35,-.025),black)
for i in range(23):
 for j in range(18):
  x=-6.83+i*.594; y=-5.33+j*.592
  box('weathered paving', (x+.009,y+.009,-.025),(x+.584,y+.582,0),pave,.006)
for nm,a,b in [('north',(-7,5.5),(7,5.5)),('south',(-7,-5.5),(7,-5.5)),('west',(-7,-5.5),(-7,5.5)),('east',(7,-5.5),(7,5.5))]:
 wall('parapet '+nm,a,b,1.02,.24,curb)
 if a[0]==b[0]:
  x=a[0]
  for j in range(11):box('coping '+nm,(x-.17,-5.5+j,1.02),(x+.17,-4.512+j,1.09),curb,.015)
 else:
  y=a[1]
  for j in range(14):box('coping '+nm,(-7+j,y-.17,1.02),(-6.012+j,y+.17,1.09),curb,.015)
 # waterproofing upstand at the inside foot
 wall('flashing '+nm,a,b,.13,.27,zinc)

# Stair bulkhead: recessed opaque fire door, vent, cap, conduits and fixtures.
box('stair housing',(2.0,2.05,0),(6.25,5.36,2.94),plaster,.035)
box('stair roof drip',(1.85,1.90,2.94),(6.40,5.5,3.09),curb,.02)
box('roof dark waterproof top',(1.91,1.96,3.09),(6.34,5.44,3.13),black)
box('door recess',(2.54,2.014,.025),(3.79,2.05,2.38),black)
box('stairdoor panel',(2.62,1.96,.035),(3.71,2.02,2.30),metal,.014)
for x in (2.54,3.71):box('stairdoor jamb',(x,1.91,.025),(x+.08,2.08,2.38),zinc,.009)
box('stairdoor header',(2.54,1.91,2.30),(3.79,2.08,2.38),zinc,.009)
box('stairdoor kick',(2.68,1.944,.10),(3.65,1.958,.43),zinc)
for z in (.36,1.13,2.08):tube('stairdoor hinge',(2.64,1.91,z),(2.64,1.91,z+.10),.024,zinc)
tube('stairdoor handle',(3.48,1.87,1.03),(3.48,1.87,1.20),.018,zinc)
tube('stairdoor handle mount',(3.48,1.87,1.05),(3.48,1.96,1.05),.018,zinc)
box('stairdoor closer',(3.25,1.88,2.15),(3.57,1.96,2.23),zinc,.01)
box('vent dark backing',(4.55,2.005,1.33),(5.65,2.05,2.08),black)
for j in range(12):box('wallvent slat',(4.55,1.96,1.33+j*.062),(5.65,2.04,1.36+j*.062),zinc,.008)
for x in (4.53,5.65):box('wallvent frame',(x,1.94,1.29),(x+.025,2.05,2.10),zinc)
place('industrial_wall_lamp',4.13,1.95,z=2.34,name='entry fixture')
light('POINT',(4.13,1.70,2.51),32,(1,.60,.30),.12,name='entry warm light')
place('garden_hose_wall_mounted_01',2.0,3.05,z=.32,yaw=-90,name='hose')
place('plastic_broom',1.81,4.64,yaw=-85,name='broom')
for x in (5.92,6.06):
 tube('bulkhead riser',(x,1.94,.14),(x,1.94,2.83),.022,zinc)
 for z in (.3,1.3,2.3):box('pipe clamp',(x-.045,1.91,z),(x+.045,2.055,z+.035),zinc)

# The service court has a head-height timber screen, open at the south end.
for y in (-2.2,-.65,.9):box('screen post',(2.43,y-.055,0),(2.55,y+.055,1.94),timber,.013)
for j in range(16):box('service_screen slat',(2.42,-2.2,.18+j*.106),(2.56,.94,.25+j*.106),timber,.008)
for y in (-3.25,-.75):
 for dy in (-.35,.34):
  box('AC support pier',(5.63,y+dy-.08,0),(5.97,y+dy+.08,.96),curb,.012)
  box('AC support rail',(5.53,y+dy-.065,.96),(6.06,y+dy+.065,1.05),zinc,.005)
 cable('condensate drain',[(5.772,y+.076,.65),(5.772,y+.076,.12),(6.72,y+.076,.12)],.012,zinc)
 place('exterior_aircon_unit',5.80,y,z=.65,yaw=90,exact=['exterior_aircon_unit_rusted' if y< -2 else 'exterior_aircon_unit'],scale=1.25,name='ac_south' if y<-2 else 'ac_north')
 # insulated lines connected back to the parapet and service wall
 for dz in (0,.12):
  cable('insulated refrigerant',[(6.02,y,.87+dz),(6.65,y,.87+dz),(6.65,1.6,.87+dz),(6.22,1.6,.87+dz)],.035,black)
for x in (4.05,4.60):
 tube('vent stack',(x,4.5,3.13),(x,4.5,3.78),.10,zinc,20)
 tube('vent cowl',(x,4.5,3.75),(x,4.5,3.83),.17,zinc,20)
place('utility_box_02',5.08,1.73,z=.16,name='electrical_cabinet')
place('metal_toolbox',6.07,.85,z=0,yaw=-12,name='service tools')
place('plastic_crate_03',4.1,1.62,z=0,yaw=7,name='service crate')
place('pipe_wrench',4.1,1.62,z=.27,yaw=65,scale=.8,name='wrench')

# Open pergola creates a shaded, asymmetrical dining corner.
for x in (-6.05,-1.30):
 for y in (1.0,4.78):
  box('post shoe',(x-.11,y-.11,0),(x+.11,y+.11,.20),zinc,.01)
  box('pergola post',(x-.065,y-.065,.06),(x+.065,y+.065,2.64),timber,.014)
for y in (.97,4.81):box('pergola beam',(-6.25,y-.075,2.55),(-1.1,y+.075,2.77),timber,.012)
for i in range(10):
 x=-6.16+i*.55
 box('pergola rafter',(x-.042,.78,2.74),(x+.042,5.,2.87),timber,.01)
pts=[]
for j in range(41):
 t=j/40;pts.append((-6.06+4.76*t,.96,2.53-.35*math.sin(math.pi*t)))
cable('festoon wire',pts,.009,black)
for j in range(1,10):
 t=j/10;x=-6.06+4.76*t;z=2.53-.35*math.sin(math.pi*t)
 tube('festoon drop',(x,.96,z),(x,.96,z-.10),.011,black)
 tube('festoon bulb',(x,.96,z-.16),(x,.96,z-.10),.031,warm,12)
 if j in (2,5,8):light('POINT',(x,.96,z-.20),4,(1,.62,.32),.08,name='festoon practical')

# Planters with full soil beds; shrubs are individual catalogue variants.
def bed(name,x,y,w,d,h):
 box(name+' liner',(x-w/2+.055,y-d/2+.055,.04),(x+w/2-.055,y+d/2-.055,h-.05),black)
 for j in range(int(h/.13)):
  z=.06+j*.13
  for sy in (-1,1):box(name+' front',(x-w/2,y+sy*d/2-.035,z),(x+w/2,y+sy*d/2+.035,z+.12),timber,.008)
  for sx in (-1,1):box(name+' end',(x+sx*w/2-.035,y-d/2,z),(x+sx*w/2+.035,y+d/2,z+.12),timber,.008)
 box(name+' soil',(x-w/2+.055,y-d/2+.055,h-.06),(x+w/2-.055,y+d/2-.055,h-.045),soil)
 for dx in (-w/2+.09,w/2-.09):
  for dy in (-d/2,d/2):
   box(name+' corner',(x+dx-.035,y+dy-.042,.02),(x+dx+.035,y+dy+.042,h+.015),zinc,.004)
 for i in range(max(1,int(w/.62))):
  px=x-w/2+.35+i*.60
  plant('didelta_spinosa',px,y,h-.045,.93,rng.uniform(.75,1.15),'_small_',name+' shrub')

bed('west_planter',-6.32,-2.65,.69,3.65,.80)
bed('north_planter',-3.80,5.00,3.7,.62,.78)
bed('south_planter',-2.9,-4.87,2.65,.65,.67)
bed('divider_planter',.90,-1.4,.75,2.20,.78)
bed('corner_planter',6.36,-4.70,.65,.68,.72)
# Supplement the lengthwise troughs, keeping stems on the soil.
for x,y,z in [(-6.32,-3.65,.755),(-6.32,-2.75,.755),(-6.32,-1.78,.755),(.9,-1.95,.735),(.9,-.95,.735)]:
 plant('didelta_spinosa',x,y,z,1.0,1.1,'_medium_','perennial')

place('outdoor_table_chair_set_01',-3.90,2.77,yaw=9,name='cafe table and chairs')
place('outdoor_table_chair_set_01',-3.55,-1.73,yaw=-17,name='south cafe set')
# A larger shared table, plain tabletop without the indoor cloth.
place('plastic_monobloc_chair_01',-1.98,3.03,yaw=78,name='spare chair')
place('painted_wooden_bench',-5.25,.17,yaw=90,name='garden_bench')
place('potted_plant_01',-1.75,4.56,name='tall pot')
place('potted_plant_02',-.96,4.66,yaw=30,scale=.85,name='low pot')

# A potting station on the exposed west side of the stair enclosure.
box('potting_hutch back',(.38,4.86,.13),(1.65,4.97,1.88),timber,.012)
for x in (.40,1.56):box('potting_hutch leg',(x,4.30,0),(x+.08,4.95,1.88),timber,.008)
for z in (.20,.83,1.38,1.84):box('potting_hutch shelf',(.38,4.31,z),(1.65,4.99,z+.055),timber,.01)
for i,(x,z) in enumerate(((.58,.885),(.93,.885),(1.35,.885),(.62,1.435),(1.12,1.435),(.67,1.895))):
 place('planter_pot_clay',x,4.61,z=z,scale=rng.uniform(.72,1.05),yaw=rng.uniform(0,360),name='potting pots')
place('watering_can_metal_01',1.23,4.60,z=.255,yaw=70,name='watering can')
place('garden_gloves_01',.55,4.42,z=.885,scale=.75,yaw=19,name='gloves')
place('trowel_01',1.12,4.46,z=.885,yaw=80,scale=.7,name='trowel')
place('planter_box_02',.20,3.86,z=0,yaw=90,scale=.75,name='seed tray')
place('planter_pot_clay',.08,4.01,z=.34,scale=.65,name='empty pot')
place('planter_pot_clay',.31,3.72,z=.34,scale=.65,name='empty pot')

for x,y,z,sc in [(.83,4.78,.255,.7),(.63,4.79,.255,.66),(1.43,4.77,1.435,.58),(.97,4.78,1.895,.8),(1.34,4.75,1.895,.65)]:
 place('planter_pot_clay',x,y,z=z,scale=sc,yaw=rng.uniform(0,360),name='reserve terracotta pots')
place('garden_gloves_01',-5.0,.05,z=.45,yaw=40,scale=.8,name='bench gloves')
# Dress each cafe tabletop using the actual selected table's measured height.
lo,hi=_bbox([o for o in _load('outdoor_table_chair_set_01')['objs'] if o.name.endswith('_table')])
tabletop=hi.z-lo.z
for x,y in ((-3.90,2.77),(-3.55,-1.73)):
 place('potted_plant_04',x+.13,y+.07,z=tabletop,scale=.68,name='table succulent')
 place('tea_set_01',x-.16,y-.12,z=tabletop,exact=['tea_set_01_cup_small_01'],name='tea cup')
 place('tea_set_01',x+.05,y-.19,z=tabletop,exact=['tea_set_01_saucer_circular_04'],name='saucer')
place('watering_can_metal_01',-5.45,-4.28,z=0,yaw=-21,scale=1.2,name='garden watering can')
place('planter_pot_clay',-5.31,-3.78,z=0,scale=1.2,name='spare pot')
place('planter_pot_clay',-5.68,-3.88,z=0,scale=.9,name='spare pot')

# Small scale wear: drain gratings, repair patches, windblown leaves and gravel.
for x,y in ((-6.48,-4.98),(6.48,4.98),(6.48,-4.98)):
 box('drain inset',(x-.17,y-.17,.001),(x+.17,y+.17,.008),black)
 for k in range(9):box('drain bars',(x-.16+k*.038,y-.16,.008),(x-.145+k*.038,y+.16,.018),zinc)
for j in range(92):
 x=rng.uniform(-6.5,6.5); y=rng.choice([rng.uniform(-5.2,-4.55),rng.uniform(4.95,5.2)])
 if x>1.8 and y>2:continue
 ang=rng.uniform(0,math.tau); le=rng.uniform(.025,.075);wi=le*.42
 cx=Vector((x,y,.004));u=Vector((math.cos(ang),math.sin(ang),0));v=Vector((-u.y,u.x,0))
 vs=[tuple(cx-u*le),tuple(cx+v*wi),tuple(cx+u*le),tuple(cx-v*wi),tuple(cx+Vector((0,0,.008)))]
 me=bpy.data.meshes.new('dry leaf');me.from_pydata(vs,[],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)]);me.materials.append(rng.choice(leafm))
 ob=bpy.data.objects.new('windblown leaf',me);s.collection.objects.link(ob)

# Full opaque neighbouring buildings descend below the roof, making the terrace
# unmistakably elevated. Varied setbacks and roof plant break up the skyline.
citym=[pbr('Concrete044D',3,tint=c,bump=.15) for c in ((.44,.43,.40),(.63,.61,.56),(.38,.42,.44))]
windowm=[flat('opaque skyline inset '+str(i),c,.85) for i,c in enumerate(((.025,.035,.044),(.05,.065,.075),(.09,.10,.10),(.15,.13,.105)))]
buildings=[(-17,-9,7,7,5),(-20,3,9,8,9),(-15,16,7,8,3),(-5,22,9,9,12),(7,22,8,8,6),(21,16,9,10,14),(20,1,9,9,7),(22,-13,10,9,12),(8,-23,8,8,7),(-5,-24,9,9,10),(-28,25,9,9,18),(34,28,10,11,21),(-34,-22,10,10,16),(20,36,12,10,23)]
for bi,(x,y,w,d,h) in enumerate(buildings):
 mat=brick if bi%4==0 else citym[bi%3]
 box('city building',(x-w/2,y-d/2,-15),(x+w/2,y+d/2,h),mat,.06)
 box('city roof cornice',(x-w/2-.12,y-d/2-.12,h),(x+w/2+.12,y+d/2+.12,h+.23),curb)
 box('city roof plant',(x-.9,y-.7,h+.23),(x+1.2,y+1.1,h+1.65),citym[0])
 # Opaque inset windows on the two facades facing the terrace.
 for z in range(-12,int(h)-1,3):
  for a in range(max(1,int(w/1.7))):
   xx=x-w/2+.55+a*1.7; yy=y-d/2-.016 if y>0 else y+d/2+.016
   box('city window',(xx,yy-.014,z),(xx+1.03,yy+.014,z+1.6),rng.choice(windowm))
   for dx in (-.055,1.03):box('city jamb',(xx+dx,yy-.055,z-.055),(xx+dx+.055,yy+.055,z+1.65),zinc)
   for zz in (z-.055,z+1.60):box('city lintel',(xx-.055,yy-.06,zz),(xx+1.085,yy+.06,zz+.055),curb)
   box('city window mullion',(xx+.50,yy-.04,z),(xx+.54,yy+.04,z+1.6),zinc)
   box('city window transom',(xx,yy-.04,z+1.10),(xx+1.03,yy+.04,z+1.14),zinc)
  for a in range(max(1,int(d/1.8))):
   yy=y-d/2+.5+a*1.8;xx=x-w/2-.016 if x>0 else x+w/2+.016
   box('city window',(xx-.014,yy,z),(xx+.014,yy+1.05,z+1.6),rng.choice(windowm))
   for dy in (-.055,1.05):box('city jamb',(xx-.055,yy+dy,z-.055),(xx+.055,yy+dy+.055,z+1.65),zinc)
   for zz in (z-.055,z+1.60):box('city lintel',(xx-.06,yy-.055,zz),(xx+.06,yy+1.10,zz+.055),curb)
   box('city window mullion',(xx-.04,yy+.50,z),(xx+.04,yy+.54,z+1.6),zinc)
   box('city window transom',(xx-.04,yy,z+1.10),(xx+.04,yy+1.05,z+1.14),zinc)
 for z in range(-9,int(h),6):
  box('city string course',(x-w/2-.04,y-d/2-.04,z),(x+w/2+.04,y+d/2+.04,z+.09),curb)

# Low buildings close the distant horizon without competing with the near roof.
for i in range(32):
 a=2*math.pi*i/32;x=65*math.cos(a);y=65*math.sin(a);h=rng.uniform(-1,5)
 box('distant city',(x-6,y-6,-20),(x+6,y+6,h),citym[i%3])
 box('distant roof',(x-6.1,y-6.1,h),(x+6.1,y+6.1,h+.16),curb)
world_hdri('aarfontein_dusk',.9,55)
# No glazing anywhere in this scene; small catalogue lamp glass is also opaque.
for ma in bpy.data.materials:
 if ma.use_nodes:
  for nd in ma.node_tree.nodes:
   if nd.type=='BSDF_PRINCIPLED' and 'Transmission Weight' in nd.inputs:nd.inputs['Transmission Weight'].default_value=0
anchors=['stairdoor','wallvent','service_screen','ac_south','ac_north','electrical_cabinet','potting_hutch','north_planter','west_planter','divider_planter']
finish(ROOT/'out'/f'{NAME}.blend',anchors,[-6.65,-5.10,6.65,5.10],dict(kind='outdoor',floor_max=.12))
print('SCENE_MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
preview(ROOT/'previews'/NAME,[
 ((-5.9,-4.15,1.5),(-.5,2.7,1.35)),
 ((.0,1.55,1.5),(-4.5,3.2,1.35)),
 ((4.22,-4.6,1.5),(5.2,.8,1.3)),
 ((-.55,-3.45,1.5),(4.2,2.7,1.45)),
 ((2.95,.25,1.5),(3.35,2.0,1.4)),
 ((.86,2.86,1.5),(.95,4.65,1.1)),
 ((-3.8,.8,1.5),(-3.9,2.75,.75)),
],samples=48,threads=16)
