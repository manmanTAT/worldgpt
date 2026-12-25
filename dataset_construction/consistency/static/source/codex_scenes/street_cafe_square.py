"""A worn neighborhood cafe square at blue hour. All geometry is static; CC0 assets."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
import pilot_lib as lib
s=reset(); rng=random.Random(418)
s.render.threads_mode='FIXED';s.render.threads=16;s.cycles.device='CPU'
bpy.context.preferences.filepaths.save_version=0
s.view_settings.exposure=.55
stone=pbr('Tiles040',3.6,tint=(.36,.36,.33),rough=.88,bump=.15)
asphalt=pbr('Asphalt031',3.2,bump=.28)
trim=pbr('Travertine009',1.6,tint=(.68,.64,.53),bump=.18)
brick=pbr('Bricks108A',1.8,tint=(.62,.46,.34),bump=.25)
green=pbr('WoodFloor070',1.8,tint=(.16,.29,.23),rough=.73,bump=.2)
wood=pbr('WoodFloor070',1.8,tint=(.44,.32,.19),bump=.25)
canvas=pbr('Fabric086',1.6,tint=(.17,.27,.23),bump=.13)
soil=pbr('Ground106',1.7,tint=(.23,.18,.12),rough=.95,bump=.32)
metal=flat('iron charcoal',(.055,.068,.064),.72,.65)
cream=flat('aged cream trim',(.53,.49,.37),.82)
ceramic=flat('warm porcelain',(.72,.67,.52),.3)
bulb=flat('opaque warm lamp diffuser',(.85,.53,.2),.45,emit=(1,.53,.16),strength=3)
leafmats=[flat('fallen leaf '+str(i),c,.95) for i,c in enumerate([(.20,.12,.035),(.29,.18,.055),(.10,.12,.034)])]
# The main square has a low kerb and one continuous level pedestrian surface.
box('ground',(-8,-28,-.25),(27,7,0),asphalt)
box('square paving',(0,-10,0),(18,0,.12),stone)
box('south footway',(0,-17,0),(18,-14.4,.12),stone)
box('west passage',(0,-14.4,0),(1.7,-10,.12),stone)
box('east passage',(16.4,-14.4,0),(18,-10,.12),stone)
for x in range(36):
 box('individual worn kerbstone',(x*.5,-10.16,0),(x*.5+.492,-10,.16),trim,.015)
 box('south kerbstone',(x*.5,-14.4,0),(x*.5+.492,-14.24,.16),trim,.015)
# Narrow channel grates and slab bands articulate the plaza without a decorative grid.
for y in [-8.8,-5.5,-.65]:
 box('stone drainage band',(.15,y,.12),(17.8,y+.17,.126),trim)
for x in [1.4,8.8,16.9]:
 box('drain recess',(x,-9.7,.121),(x+.32,-9.1,.125),metal)
 for i in range(9):box('drain slots',(x+.025,-9.67+i*.06,.126),(x+.29,-9.65+i*.06,.134),cream)
# Three modular fronts form a believable small urban enclosure, with an offset fourth frontage.
APT='modular_urban_apartments_facade'; FAC='modular_factory_facade'
a=[('door_centered_small_01','window_centered_small'),('door_centered_large_01','window_centered_large'),('door_centered_small_02','window_centered_double')]
facade(APT,9,0,0,a,'north apartments',back=brick,rows=('01','02'),z0=.12)
facade(APT,0,-15,90,a+a[:2],'west apartments',back=brick,rows=('01','02','03'),z0=.12)
facade(FAC,18,0,-90,[('door_centered_small_01','window_centered_medium'),('door_recessed_large_01','window_centered_large'),('door_centered_large_01','window_centered_double'),('door_centered_small_01','window_tall_small'),('door_centered_small_01','window_centered_medium')],'east workshops',back=brick,rows=('01','02'),z0=.12)
facade(APT,18,-17,180,a+a[:1],'south residences',back=brick,rows=('01','02'),z0=.12)
# Return fronts terminate views down the two short side streets.
facade(APT,18,-23,180,a+a+a[:1],'distant cross street',back=brick,rows=('01','02'),z0=.12)
facade(FAC,-4,-24,90,[('door_centered_small_01','window_centered_medium')]*4,'west return',back=brick,rows=('01','02'),z0=.12)
facade(APT,22,0,-90,a+a+a[:2],'east return',back=brick,rows=('01','02','03'),z0=.12)
# Cafe: recessed open servery and an opaque paneled entry, an upper loggia and fabric awnings.
wall('cafe brick front',(0,0),(9,0),3.0,.35,brick,[(.7,2.4,.12,2.75),(3.0,5.7,.92,2.7),(6.3,8.5,.92,2.7)],z0=.12,frame=cream)
wall('cafe upper floor',(0,0),(9,0),4.3,.35,brick,[(.88,2.12,4.1,6.25),(3.88,5.12,4.1,6.25),(6.88,8.12,4.1,6.25)],z0=3.12,frame=cream)
box('upper floor deck',(0,0,3.12),(9,2.9,3.25),wood)
box('cafe rear',(0,2.7,.12),(9,3,7.42),brick)
box('cafe floor',(0,0,0),(9,2.9,.12),stone)
box('cafe ceiling',(0,0,2.9),(9,3,3.06),wood)
box('entry oak slab',(.77,.04,.14),(2.33,.12,2.7),green)
for x in [1.13,1.96]:
 for z in [.56,1.36,2.15]:
  box('cafe_entry panel',(x-.29,-.015,z-.29),(x+.29,.035,z+.29),wood,.018)
box('entry handle',(2.15,-.08,1.16),(2.19,-.01,1.42),metal,.012)
# Shop servery is physically open, with shelving and practical light behind the counter.
for x0,x1 in [(2.94,5.76),(6.24,8.56)]:
 box('cafe counter',(x0,-.13,.89),(x1,.78,.96),wood,.025)
 box('cafe_counter panels',(x0,-.16,.13),(x1,-.08,.86),green,.015)
 for x in [x0+.15+i*.18 for i in range(int((x1-x0-.25)/.18))]:
  box('counter beading',(x,-.18,.2),(x+.022,-.15,.8),wood,.003)
 for z in [.55,1.4,2.04]:box('service shelves',(x0,2.22,z),(x1,2.63,z+.045),wood)
 for z in [1.445,2.085]:
  for i in range(9):
   x=x0+.17+i*(x1-x0-.34)/9
   place('tea_set_01',x,2.4,z=z,exact=['tea_set_01_cup_small_01'],yaw=rng.uniform(-30,30),name='stored porcelain')
 for x in [x0+.36,x1-.4]:place('jug_01',x,.38,z=.96,scale=.8,name='service jug')
 light('AREA',((x0+x1)/2,.1,1.9),1,size=(x1-x0,1.7),rot=(90,0,0),portal=True,name='servery daylight portal')
 light('AREA',((x0+x1)/2,1.25,2.8),100,col=(1,.67,.38),size=1.6,name='servery practical')
 box('servery visible fixture',(x0+.2,1.15,2.82),(x1-.2,1.35,2.87),bulb)
# Above the cafe, deep open shuttered windows instead of glass.
for x in [1.5,4.5,7.5]:
 for side in [-1,1]:
  x0=x+side*.77
  box('window shutter',(x0-.17,-.25,4.08),(x0+.17,-.19,6.27),green)
  for j in range(18):box('shutter louver',(x0-.155,-.28,4.13+j*.115),(x0+.155,-.235,4.17+j*.115),wood,.005)
 box('window sill',(x-.73,-.38,4.02),(x+.73,.02,4.1),trim,.01)
 for z in [4.1,6.2]:box('upper frame',(x-.64,-.24,z),(x+.64,-.19,z+.055),cream)
 for xx in [x-.62,x,x+.62]:box('upper frame',(xx-.023,-.24,4.1),(xx+.023,-.19,6.25),cream)
box('cafe cornice',(-.05,-.28,7.22),(9.05,.1,7.4),trim,.025)
box('cafe belt course',(-.05,-.25,3.12),(9.05,.1,3.28),trim,.01)
# Sloped green canvas awnings and their brackets, all in world coordinates.
def beam(name,a,b,r,mat):
 d=Vector(b)-Vector(a);bpy.ops.mesh.primitive_cylinder_add(vertices=10,radius=r,depth=d.length,location=(Vector(a)+Vector(b))/2)
 o=bpy.context.object;o.name=name;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat)
 bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);return o
for x0,x1 in [(.45,2.62),(2.85,5.86),(6.05,8.72)]:
 me=bpy.data.meshes.new('canvas');me.from_pydata([(x0,-.21,3.0),(x1,-.21,3.0),(x1,-2.28,2.55),(x0,-2.28,2.55)],[],[(0,1,2,3)]);me.materials.append(canvas)
 o=bpy.data.objects.new('cafe canvas awning',me);s.collection.objects.link(o)
 box('canvas valance',(x0,-2.29,2.38),(x1,-2.27,2.56),canvas)
 for x in [x0+.08,x1-.08]:beam('awning bracket',(x,-.25,2.08),(x,-2.26,2.54),.022,metal)
 beam('awning front rail',(x0,-2.25,2.55),(x1,-2.25,2.55),.025,metal)
# Opaque utility / shop surfaces offer distinct eye-height revisits.
place('rollershutter_door',13.5,-.24,z=.12,exact=['rollershutter_door'],scale=.97,name='closed_shop')
place('utility_box_02',17.54,-7.25,z=.12,yaw=-90,scale=1.2,name='east_utility')
place('utility_box_01',.43,-8.25,z=.12,yaw=90,scale=1.18,name='west_utility')
# Dining furniture: each real part is placed independently so chairs do not march in a grid.
def subset_height(a,exact):
 obs=[o for o in lib._load(a)['objs'] if o.name in exact];lo,hi=lib._bbox(obs);return hi.z-lo.z
setid='outdoor_table_chair_set_01';tab='outdoor_table_chair_set_01_table';chair='outdoor_table_chair_set_01_chair_01'
tabh=subset_height(setid,[tab]);print('TABLE HEIGHT',tabh,flush=True)
def table(x,y,angle,index):
 place(setid,x,y,z=.12,yaw=angle,exact=[tab],name='cafe_table_'+str(index))
 for side in [-1,1]:
  a=math.radians(angle);d=.7+rng.uniform(-.06,.07)
  cx=x-side*d*math.sin(a);cy=y+side*d*math.cos(a)
  place(setid,cx,cy,z=.12,yaw=angle+(0 if side>0 else 180)+rng.uniform(-11,11),exact=[chair],name='cafe chair')
 z=.12+tabh
 place('potted_plant_04',x+.18,y+.06,z=z,scale=.58,name='table succulent')
 for dx,dy in [(-.17,-.17),(.1,.23)]:
  place('tea_set_01',x+dx,y+dy,z=z,exact=['tea_set_01_saucer_circular_03'],name='saucer')
  sh=subset_height('tea_set_01',['tea_set_01_saucer_circular_03'])
  place('tea_set_01',x+dx,y+dy,z=z+sh*.55,exact=['tea_set_01_cup_small_01'],yaw=rng.uniform(0,360),name='coffee cup')
 if index%2==0:
  place('tea_set_01',x-.14,y+.13,z=z,exact=['tea_set_01_plate_large_circular_03'],scale=.65,name='pastry plate')
  ph=subset_height('tea_set_01',['tea_set_01_plate_large_circular_03'])*.65
  place('croissant',x-.14,y+.13,z=z+ph*.75,yaw=rng.uniform(-50,50),scale=.8,name='pastry')
for i,(x,y,a_) in enumerate([(1.7,-2.8,8),(4.2,-2.8,-5),(6.8,-2.75,12),(2.15,-5.45,-15),(4.9,-5.65,7),(7.45,-5.35,-9)]):table(x,y,a_,i)
# Timber planter screens separate cafe seating from the public route.
for i,(x,y,yaw) in enumerate([(9.3,-1.9,90),(9.3,-4.35,90),(9.3,-7.05,90),(.63,-5.65,90)]):
 name='terrace_planter_'+str(i)
 place('planter_box_03',x,y,z=.12,yaw=yaw,name=name)
 # Soil is enclosed by the planter, stems meet the visible soil surface.
 box('planter soil',(x-.28,y-.38,.91),(x+.28,y+.38,.94),soil)
 obs=[o for o in lib._load('didelta_spinosa')['objs'] if 'small' in o.name];lo,hi=lib._bbox(obs);sc=.75/(hi.z-lo.z)
 place('didelta_spinosa',x,y,z=.94,yaw=rng.uniform(0,360),only=['small'],scale=sc,name=name+'_foliage')
# An offset masonry tree bed creates real occlusion, with benches facing the open square.
box('tree bed',(11.05,-6.85,.12),(13.15,-4.4,.72),brick,.035)
box('tree soil',(11.17,-6.73,.71),(13.03,-4.52,.735),soil)
for a_,b_ in [((11,-6.9,.72),(13.2,-6.7,.81)),((11,-4.55,.72),(13.2,-4.35,.81)),((11,-6.7,.72),(11.2,-4.55,.81)),((13,-6.7,.72),(13.2,-4.55,.81))]:box('tree coping',a_,b_,trim,.015)
place('tree_small_02',12.08,-5.6,z=.735,scale=.85,name='square tree')
for x,y in [(11.48,-6.2),(12.7,-6.25),(11.5,-4.9),(12.7,-4.9)]:
 place('fern_02',x,y,z=.735,exact=['fern_02_a'],scale=.75,yaw=rng.uniform(0,360),name='tree bed fern')
for i,(x,y,yaw) in enumerate([(12.1,-7.45,180),(14.05,-5.6,90),(11.9,-3.65,0),(.65,-11.8,90)]):
 place('painted_wooden_bench',x,y,z=.12,yaw=yaw,scale=1.10,name='public_bench_'+str(i))
# Two parked fabric-covered cars on the service lane, clear of both kerbs.
place('covered_car',5.0,-12.15,z=0,yaw=88,name='covered_car_west')
place('covered_car',12.65,-12.2,z=0,yaw=92,name='covered_car_east')
for i,(x,y) in enumerate([(3.05,-8.9),(15.5,-9.0),(10.3,-13.4)]):
 # A recessed frame top sits flush with the paving; no visible raised manhole box.
 place('water_manhole_cover',x,y,z=(.12 if y>-10 else 0)-top('water_manhole_cover')+.006,yaw=rng.uniform(0,180),name='manhole_'+str(i))
for x,y,yaw in [(1.35,-9.35,65),(16.8,-2.0,-30)]:
 place('fire_hydrant',x,y,z=.12,yaw=yaw,skip=['aged'],name='hydrant')
# Street lamps with opaque luminous heads, and warm practical fixtures on the cafe.
for i,(x,y,yaw) in enumerate([(10.2,-8.9,0),(15.65,-2.8,110),(2.0,-14.9,180),(16,-15,180)]):
 place('street_lamp_01',x,y,z=.12,yaw=yaw,name='street light')
 light('POINT',(x,y,3.68),155,col=(1,.65,.34),size=.23,name='street lamp practical')
for x in [.38,2.68,5.98,8.78]:
 place('industrial_wall_sconce',x,-.33,z=2.0,yaw=180,name='cafe wall light')
 light('POINT',(x,-.55,2.18),34,col=(1,.56,.25),size=.13,name='cafe wall practical')
# Wall services, shop deliveries and small disorder occupy edges, leaving central walking routes clear.
for x in [10.0,16.5]:
 place('exterior_aircon_unit',x,-.3,z=3.6,exact=['exterior_aircon_unit'],name='air conditioner')
 for dx in [-.27,.27]:box('aircon bracket',(x+dx-.025,-.48,3.56),(x+dx+.025,.03,3.61),metal)
for x,y,yaw in [(17.45,-10.7,-90),(.5,-7.15,90)]:
 place('metal_trash_can',x,y,z=.12,only=['rust'],yaw=yaw,name='public bin')
place('trashbag',17.45,-11.4,z=.12,scale=.72,yaw=26,name='tied refuse')
for i in range(3):place('plastic_crate_02',8.45,.85,z=.12+i*.25,yaw=4,name='cafe delivery crate')
place('wooden_broom',8.8,.35,z=.12,yaw=-20,name='cafe broom')
place('watering_can_metal_01',10.95,-4.0,z=.12,yaw=-45,scale=1.3,name='watering can')
for x,y in [(10.15,-.65),(16.8,-.65),(6.5,-16.35),(14.2,-16.3)]:
 place('planter_box_02',x,y,z=.12,name='frontage planter')
 for dx in [-.4,-.12,.2,.42]:place('shrub_03',x+dx,y,z=.52,only=['_b_'],yaw=rng.uniform(0,360),scale=1.25,name='planter flowers')
# Discrete pipes and mortar repair edges add scale to otherwise broad walls.
for x in [.2,8.88]:
 beam('cafe rainwater pipe',(x,-.27,.2),(x,-.27,7.3),.045,metal)
 for z in [.5,1.8,3.3,5.,6.6]:box('pipe bracket',(x-.08,-.22,z),(x+.08,.01,z+.045),metal)
# Leaves collect near planters, bench feet and kerbs rather than blanketing the floor.
for i in range(115):
 cx,cy=rng.choice([(11,-7),(13.8,-5.7),(9.4,-7.5),(1.0,-6),(4,-9.7),(15,-9.7)])
 x=cx+rng.uniform(-1.0,1.0);y=cy+rng.uniform(-.35,.35);z=.124
 if not (0<x<18 and -10<y<0):continue
 a_=rng.uniform(0,math.tau);l=rng.uniform(.035,.075);w=l*.4
 verts=[(x+math.cos(a_)*l,y+math.sin(a_)*l,z),(x-math.sin(a_)*w,y+math.cos(a_)*w,z+.005),(x-math.cos(a_)*l,y-math.sin(a_)*l,z),(x+math.sin(a_)*w,y-math.cos(a_)*w,z+.002)]
 me=bpy.data.meshes.new('leaf');me.from_pydata(verts,[],[(0,1,2,3)]);me.materials.append(rng.choice(leafmats));o=bpy.data.objects.new('fallen leaf',me);s.collection.objects.link(o)
# Remove actual glazing from building kits; replace lamp glass with opaque diffusers.
# Vegetation alpha cutouts are retained so individual leaves have their correct silhouette.
cleaned={}
for o in list(s.objects):
 if o.type!='MESH':continue
 glassidx=[]
 for idx,m in enumerate(o.data.materials):
  if not m:continue
  glass='glass' in m.name.lower() or 'glazing' in m.name.lower()
  if m.use_nodes:
   for n in m.node_tree.nodes:
    if n.type=='BSDF_GLASS':glass=True
    if n.type=='BSDF_PRINCIPLED' and n.inputs['Transmission Weight'].default_value>.1:glass=True
  if glass:glassidx.append(idx)
 if not glassidx:continue
 if o.name.startswith(('window','door')):
  key=o.data.name
  if key not in cleaned:
   me=o.data.copy();bm=bmesh.new();bm.from_mesh(me);bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index in glassidx],context='FACES');bm.to_mesh(me);bm.free();cleaned[key]=me
  o.data=cleaned[key]
 else:
  o.data=o.data.copy()
  for idx in glassidx:o.data.materials[idx]=bulb if 'light' in o.name else cream
world_hdri('aarfontein_dusk',1.15,105)
anchors=['cafe_entry','cafe_counter','closed_shop','east_utility','west_utility','covered_car_west','covered_car_east','terrace_planter_0','terrace_planter_1','terrace_planter_2','public_bench_0','public_bench_1']
print('SCENE_MESHES',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'street_cafe_square.blend',anchors,[.7,-15.9,17.3,-.7],dict(kind='street',floor_max=.2))
preview(ROOT/'previews'/'street_cafe_square',[
 ((8.3,-8.7,1.5),(4.5,-2.6,1.8)),
 ((2.8,-8,1.5),(13.0,-4.4,1.8)),
 ((15.8,-13.8,1.5),(6.8,-9,1.6)),
 ((7.2,-8.4,1.5),(10.6,-15.5,2.2)),
 ((4.4,-4.1,1.5),(4.2,-2.6,.95)),
 ((14.8,-7.9,1.5),(12.4,-6.6,1.0)),
 ((10.9,-2.5,1.5),(13.7,-.2,1.5)),
],samples=48,threads=16)
