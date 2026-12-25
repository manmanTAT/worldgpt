"""Open summer nursery: two ventilated greenhouse bays and a potting lean-to.
All vegetation and equipment is static; open frame bays have no glazing.
"""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
from pilot_lib import _load, _bbox

NAME='greenhouse_nursery'
rng=random.Random(821)
s=reset()
s.render.resolution_x=768
s.render.resolution_y=480
s.render.threads_mode='FIXED'; s.render.threads=16
s.cycles.device='CPU'
s.view_settings.exposure=-.15
bpy.context.preferences.filepaths.save_version=0

gravel=pbr('Ground108',1.3,tint=(.75,.73,.66),rough=.94,bump=.38)
soil=pbr('Ground110',.55,tint=(.26,.19,.12),bump=.24)
wood=pbr('WoodFloor064',1.85,tint=(.55,.52,.40),rough=.86,bump=.18)
brick=pbr('Bricks109A',1.65,tint=(.55,.58,.49),bump=.24)
metal=pbr('Metal046B',1.3,tint=(.43,.5,.45),rough=.7,bump=.15)
cloth=pbr('Fabric023',.7,tint=(.35,.39,.23),bump=.12)
steel=flat('faded sage structural enamel',(.22,.31,.25),.68,.35)
edge=flat('galvanized edge',(.29,.33,.31),.48,.68)
black=flat('nursery recycled plastic',(.022,.028,.019),.84)
clay=flat('unglazed terracotta rim',(.36,.135,.062),.95)
leafmat=flat('dried leaf ochre',(.23,.13,.037),.98)
lampmat=flat('warm opal small diffuser',(.8,.72,.51),.5,emit=(1,.74,.35),strength=2)

def round_mesh(name,loc,radius,depth,mat,verts=24,axis=(0,0,1)):
 axis=Vector(axis).normalized();u=axis.cross(Vector((0,1,0))).normalized();v=axis.cross(u)
 center=Vector(loc);points=[]
 for dz in (-depth/2,depth/2):
  for i in range(verts):
   a=math.tau*i/verts
   points.append(center+axis*dz+radius*(u*math.cos(a)+v*math.sin(a)))
 faces=[tuple(reversed(range(verts))),tuple(range(verts,2*verts))]
 for i in range(verts):
  j=(i+1)%verts;faces.append((i,j,verts+j,verts+i))
 me=bpy.data.meshes.new(name);me.from_pydata(points,[],faces);me.materials.append(mat)
 o=bpy.data.objects.new(name,me);s.collection.objects.link(o)
 return o

def cylinder(name,loc,radius,depth,mat,verts=24):
 o=round_mesh(name,loc,radius,depth,mat,verts)
 be=o.modifiers.new('soft edge','BEVEL');be.width=.003;be.segments=2
 return o

def rod(name,a,b,r,mat):
 d=Vector(b)-Vector(a)
 # Choose a stable cross product even for long rails running along Y.
 axis=d.normalized();u=axis.cross(Vector((1,0,0)) if abs(axis.y)>.98 else Vector((0,1,0))).normalized();v=axis.cross(u)
 pts=[]
 for p in (Vector(a),Vector(b)):
  for i in range(10):pts.append(p+r*(u*math.cos(math.tau*i/10)+v*math.sin(math.tau*i/10)))
 fs=[tuple(reversed(range(10))),tuple(range(10,20))]+[(i,(i+1)%10,(i+1)%10+10,i+10) for i in range(10)]
 me=bpy.data.meshes.new(name);me.from_pydata(pts,[],fs);me.materials.append(mat)
 o=bpy.data.objects.new(name,me);s.collection.objects.link(o);return o

def panel(name,corners,mat):
 me=bpy.data.meshes.new(name);me.from_pydata(corners,[],[(0,1,2,3)]);me.materials.append(mat)
 ob=bpy.data.objects.new(name,me);s.collection.objects.link(ob)
 return ob

def plant(a,x,y,z,scale=1,yaw=None,name='nursery_plant'):
 out=place(a,x,y,z=z,scale=scale,yaw=rng.uniform(0,360) if yaw is None else yaw,name=name)
 for source,o in zip(_load(a)['objs'],out):
  if source.name.lower().endswith('_pot') and rng.random()<.65:
   for slot in o.material_slots:slot.link='OBJECT';slot.material=black
 return out

def clayplant(x,y,z,sc=1,kind='fern_02',part='fern_02_a',width=.36,name='herb_pot'):
 place('planter_pot_clay',x,y,z=z,scale=sc,yaw=rng.uniform(-180,180),name=name)
 h=top('planter_pot_clay',sc)
 cylinder('potting_soil',(x,y,z+h*.85),.105*sc,.016,soil)
 objs=[o for o in _load(kind)['objs'] if o.name==part]
 lo,hi=_bbox(objs);ps=width/max(hi.x-lo.x,hi.y-lo.y)
 place(kind,x,y,z=z+h*.88,exact=[part],scale=ps,yaw=rng.uniform(0,360),name=name+'_foliage')

box('nursery_ground',(-19,-15,-.2),(19,24,-.025),gravel)
box('working_gravel',(-6.4,-.7,-.1),(6.4,12.5,0),gravel)
# Low masonry plinths and opaque metal frames, open from knee to eaves.
for x in (-6,6):
 wall('mossy_greenhouse_plinth',(x,0),(x,12),.43,.18,brick)
 box('plinth_cap',(x-.13,0,.43),(x+.13,12,.47),edge)
 for y in (0,2.4,4.8,7.2,9.6,12):
  box('portal_upright',(x-.055,y-.055,.44),(x+.055,y+.055,2.95),steel,.012)
  for zz in (.55,2.7):
   cylinder('post_bolt',(x,y,zz),.017,.025,edge,12)
 box('side_eave',(x-.065,-.08,2.88),(x+.065,12.1,3.01),steel,.012)
 box('open_bay_rail',(x-.026,0,1.68),(x+.026,12,1.73),steel)
 for y in (1.2,3.6,6,8.4):
  box('window_mullion',(x-.024,y-.025,.47),(x+.024,y+.025,2.91),steel)
for y in (0,2.4,4.8,7.2,9.6,12):
 box('central_gutter_column',(-.055,y-.055,0),(.055,y+.055,2.95),steel,.01)
 for cx in (-3,3):
  rod('pitched_greenhouse_rafter',(cx-3,y,2.96),(cx,y,4.05),.043,steel)
  rod('pitched_greenhouse_rafter',(cx,y,4.05),(cx+3,y,2.96),.043,steel)
  rod('truss_tie',(cx-3,y,2.92),(cx+3,y,2.92),.022,edge)
  rod('truss_kingpost',(cx,y,2.92),(cx,y,4.05),.018,edge)
for cx in (-3,3):
 for xx in (-2.97,-1.5,0,1.5,2.97):
  zz=4.05-abs(xx)*1.09/3
  rod('roof_purlin',(cx+xx,-.12,zz),(cx+xx,12.12,zz),.027,steel)
 # Shade strips are opaque woven material; the other roof bays are open.
 for ya,yb in ((2.4,4.05),(6,7.2)):
  for side in (-1,1):
   panel('summer_shade_cloth',[(cx,ya,4.04),(cx+side*2.95,ya,2.965),(cx+side*2.95,yb,2.965),(cx,yb,4.04)],cloth)
 rod('ridge_cap',(cx,-.18,4.07),(cx,12.12,4.07),.045,edge)
box('central_rain_gutter',(-.14,-.15,2.97),(.14,12.2,3.08),metal,.015)
for x in (-6.11,6.11):
 rod('downpipe',(x,9.6,2.98),(x,9.6,.1),.043,edge)

# Rear potting lean-to. A short partition makes a separate supply alcove.
wall('rear_wall',(-6,12),(6,12),2.65,.2,wood)
wall('service_partition',(0,9.45),(0,12),2.45,.14,wood)
box('potting_roof',(-6.18,9.55,2.72),(6.18,12.22,2.8),metal)
for x in (-5.8,-3,0,3,5.8):box('lean_to_joist',(x-.045,9.5,2.57),(x+.045,12,2.72),wood)
# Distinct, weathered rear door with raised battens and latch.
for i in range(8):
 box('rear_service_door_plank',(-1.95+i*.117,11.86,.05),(-1.837+i*.117,11.94,2.2),wood,.006)
for z in (.3,1.85):box('rear_service_door_batten',(-1.94,11.81,z),(-1.02,11.87,z+.12),steel,.005)
box('rear_service_door_latch',(-1.15,11.76,1.02),(-1.06,11.82,1.08),edge,.008)
for x in (-2.02,-.97):box('rear_door_frame',(x,11.77,0),(x+.06,11.95,2.26),steel)
box('rear_door_frame',(-2.02,11.77,2.2),(-.91,11.95,2.27),steel)

def bench(name,x,ya,yb,width=1.24,z=.83):
 for y in (ya+.16,(ya+yb)/2,yb-.16):
  for xx in (x-width/2+.08,x+width/2-.08):
   box(name+'_legs',(xx-.035,y-.035,.015),(xx+.035,y+.035,z-.06),edge,.005)
  if name!='potting_bench' or abs(y-(ya+yb)/2)>.01:
   box(name+'_crossbrace',(x-width/2,y-.026,.21),(x+width/2,y+.026,.26),edge)
 for xx in (x-width/2+.03,x+width/2-.03):box(name+'_apron',(xx-.035,ya,z-.15),(xx+.035,yb,z-.03),wood)
 # Lengthwise slats make drains, with worn end grain and narrow gaps.
 for j in range(9):
  a=x-width/2+j*width/9
  box(name+'_slat',(a,ya,z-.055),(a+width/9-.012,yb,z),wood,.007)
 return z

# Four long bench runs; 1.6 m central and 2.1 m side aisles.
for row,x in enumerate((-4.92,-1.49,1.49,4.92)):
 for segment,(ya,yb) in enumerate(((1.4,4.15),(4.4,7.5))):
  z=bench('growing_bench_%d_%d'%(row,segment),x,ya,yb)
  for iy in range(6):
   for ix in range(2):
    if (row==2 and segment==0) or rng.random()<.13:continue
    px=x+(ix-.5)*.53+rng.uniform(-.045,.045)
    py=ya+.25+iy*(yb-ya-.5)/5+rng.uniform(-.055,.055)
    n='bench_plants_%d_%d'%(row,segment)
    if row==0:
     clayplant(px,py,z,sc=rng.uniform(.85,1.15),kind='fern_02',part='fern_02_'+rng.choice('abcd'),width=rng.uniform(.3,.47),name=n)
    elif row==1:
     plant('potted_plant_02',px,py,z,scale=rng.uniform(.52,.64),name=n)
    elif row==2:
     plant('potted_plant_04',px,py,z,scale=rng.uniform(1.05,1.6),name=n)
    else:
     if iy%2:plant('potted_plant_01',px,py,z,scale=rng.uniform(.33,.43),name=n)
     else:clayplant(px,py,z,sc=.95,kind='shrub_03',part='shrub_03_'+rng.choice('abcd')+'_LOD0',width=.27,name=n)
 # Underbench flats and haphazard spare pot stacks, safely outside the aisles.
 for k in range(4):
  py=(2.0,3.45,5.1,6.65)[k]+rng.uniform(-.06,.06)
  place('plastic_crate_01',x+.15,py,z=0,yaw=rng.uniform(-12,12),name='empty_transport_flat')
  for j in range(rng.randint(2,4)):
   place('planter_pot_clay',x-.35,py+.1,z=j*.075,scale=.83,yaw=rng.uniform(-180,180),name='nested_spare_pots')

# Tall potted stock at outer bay corners, leaving the cross aisle open.
for x,y,sc in ((-5.35,.6,.95),(5.36,.6,.95),(-5.35,8.25,1.15),(5.3,8.25,1.05)):
 plant('potted_plant_01',x,y,0,sc,name='floor_stock')

# Work benches and raised propagation trays in the potting shelter.
bench('potting_bench',-3.95,10.45,11.58,width=2.75,z=.89)
place('drawer_cabinet',1.02,11.57,name='seed_drawer_cabinet')
place('painted_wooden_cabinet_02',5.33,11.48,scale=.83,name='supply_cabinet')
place('steel_frame_shelves_01',3.22,11.55,name='propagation_rack')
place('wooden_display_shelves_01',-5.69,9.35,yaw=90,name='terracotta_rack')

# Soil tray: shallow opaque steel edges and damp compost.
box('potting_tray',(-4.8,10.5,.89),(-3.64,11.24,.93),edge,.012)
box('loose_compost',(-4.76,10.54,.93),(-3.68,11.2,.956),soil,.015)
for x in (-4.81,-3.67):box('potting_tray_lip',(x,10.5,.91),(x+.035,11.25,1.025),edge)
box('potting_tray_back',(-4.81,11.22,.91),(-3.635,11.25,1.08),edge)
place('trowel_01',-4.23,10.78,z=.956,yaw=-28,name='used_trowel')
place('garden_gloves_01',-3.32,10.72,z=.89,yaw=18,name='left_out_gloves')
place('watering_can_metal_01',-2.85,11.1,z=.89,scale=1.45,yaw=-24,name='watering_can_bench')
place('compost_bag_02',-4.66,11.02,z=0,scale=.85,yaw=16,name='opened_compost')
place('compost_bag_02',-3.97,11.02,z=0,scale=.85,yaw=-7,name='stored_compost')
place('compost_bag_02',-3.98,11.03,z=top('compost_bag_02',.85),scale=.85,yaw=4,name='stored_compost')
place('rusted_spade_01',-5.67,11.8,yaw=8,name='spade_against_wall')
place('wooden_broom',-2.37,11.79,yaw=-7,name='potting_broom')
place('wooden_bucket_02',-5.45,10.17,z=0,scale=.8,name='soil_bucket')
place('watering_can_metal_01',4.72,9.92,z=0,scale=1.6,yaw=36,name='watering_can_floor')
place('garden_hose_wall_mounted_01',.15,10.7,z=.5,yaw=90,name='hose_reel')

# A tool board is an eye-level opaque anchor with visible joints and hooks.
for j in range(11):
 x=-5.1+j*.205
 box('tool_board_plank',(x,11.73,1.22),(x+.199,11.8,2.25),wood,.004)
for z in (1.3,2.1):box('toolboard_mounting_batten',(-5.1,11.8,z),(-2.85,11.91,z+.09),wood)
for x in (-4.95,-4.53,-4.08,-3.61,-3.13):
 rod('board_hook',(x,11.72,1.92),(x,11.65,1.92),.012,edge)
 rod('board_hook_tip',(x,11.65,1.92),(x,11.65,1.96),.012,edge)
# Small tools lie on their work surface; hooks hold coils of twine.
for x in (-4.95,-4.08):
 for j in range(4):
  pts=[]
  for i in range(49):
   a=i*math.tau/48;pts.append((x+.09*math.sin(a),11.675-j*.012,1.8+.135*math.cos(a)))
  for a,b in zip(pts,pts[1:]):rod('twine_coil',a,b,.004,clay)

def tray(name,x,y,z,nx=5,ny=3):
 box(name+'_base',(x-.3,y-.21,z),(x+.3,y+.21,z+.025),black,.008)
 for xx in (x-.3,x+.28):box(name+'_rim',(xx,y-.21,z+.02),(xx+.02,y+.21,z+.07),black)
 for yy in (y-.21,y+.19):box(name+'_rim',(x-.3,yy,z+.02),(x+.3,yy+.02,z+.07),black)
 for i in range(nx):
  for j in range(ny):
   px=x+(i-(nx-1)/2)*.116;py=y+(j-(ny-1)/2)*.12
   cylinder('seedling_cell',(px,py,z+.05),.05,.06,black,12)
   cylinder('seedling_compost',(px,py,z+.082),.044,.007,soil,12)
   if rng.random()>.12:
    part='shrub_sorrel_01_'+rng.choice('abcdefghijk')
    lo,hi=_bbox([o for o in _load('shrub_sorrel_01')['objs'] if o.name==part])
    sc=min(rng.uniform(.075,.11)/max(hi.x-lo.x,hi.y-lo.y),.15/max(.001,hi.z-lo.z))
    place('shrub_sorrel_01',px,py,z=z+.086,exact=[part],scale=sc,yaw=rng.uniform(0,360),name=name+'_seedling')

# Raycast exact shelf tops so stock sits on the boards.
for level in shelf_levels(3.22,11.55,2.3):
 if level>.45:
  tray('propagation_flat',3.22,11.55,level)
 else:
  place('plastic_crate_03',3.22,11.55,z=level,name='propagation_crate')
for level in shelf_levels(1.02,11.57,2.05):
 if level>.8:
  for x in (.72,1.19):
   for j in range(3):place('planter_pot_clay',x,11.57,z=level+j*.055,scale=.68,name='seed_cabinet_spares')
for level in shelf_levels(5.33,11.48,2.3):
 if level>.4:
  place('plastic_crate_03',5.33,11.48,z=level,scale=.8,name='supply_flats')
for level in shelf_levels(-5.69,9.35,1.7):
 for py in (9.06,9.37,9.64):
  for j in range(rng.randint(2,4)):
   place('planter_pot_clay',-5.69,py,z=level+j*.065,scale=.7,name='terracotta_stock')
tray('active_seedling_flat',-3.1,11.53,.89)
for y in (1.75,2.4,3.08,3.75):
 for x in (1.18,1.8):tray('young_seedlings',x,y,.83,nx=5,ny=3)
for x,y in ((-2.97,10.48),(-3.38,11.2),(-5.07,11.4)):
 place('planter_pot_clay',x,y,z=.89,scale=.8,yaw=rng.uniform(0,360),name='worktop_spares')

# A transverse raised display ends the right row and partially hides the alcove.
bench('cross_bench',2.4,8.95,9.82,width=2.5,z=.82)
for i,x in enumerate((1.5,2.4,3.3)):
 tray('hardening_seedlings',x,9.3,.82)
for x in (1.3,3.55):plant('potted_plant_02',x,9.67,.82,.52,name='cross_bench_herbs')

# Visible practical fixtures under the rear shelter.
for x in (-3.4,2.8):
 box('bulkhead_lamp_mount',(x-.32,10.7,2.51),(x+.32,10.85,2.58),steel,.025)
 box('bulkhead_lamp_diffuser',(x-.28,10.72,2.48),(x+.28,10.83,2.51),lampmat,.018)
 light('AREA',(x,10.77,2.45),36,col=(1,.78,.49),size=(.55,.15),name='potting_practical')

# Daylight portals occupy open wall bays, no panes are added.
world_hdri('autumn_field_puresky',.8,55)
for x in (-6,6):
 for y in (1.2,3.6,6,8.4):
  light('AREA',(x,y,1.68),1,size=(2.25,2.3),rot=(90,0,90 if x<0 else -90),portal=True,name='open_bay_portal')

# Surrounding nursery yard screens the horizon with planted stock and a fence.
for y in (1,4.4,8,12.5,16):
 for x in (-9,9):
  place('tree_small_02',x+rng.uniform(-.5,.5),y,z=-.025,scale=rng.uniform(.9,1.25),yaw=rng.uniform(0,360),name='yard_trees')
for y in (-2,2,6,10,14,18):
 for x in (-10.8,10.8):box('yard_fence_post',(x-.045,y-.045,-.025),(x+.045,y+.045,1.6),wood)
for x in (-10.8,10.8):
 for z in (.55,1.25):box('yard_fence_rail',(x-.04,-2,z),(x+.04,18,z+.09),wood)
 for i in range(130):
  y=-5+i*.177
  box('side_yard_fence_board',(x-.035,y,-.025),(x+.035,y+.165,1.45+rng.uniform(-.03,.03)),wood,.003)
for i in range(122):
 x=-10.8+i*.177
 box('rear_yard_fence_board',(x,18,-.025),(x+.165,18.07,1.5),wood,.003)
# A closed front boundary and stock yard are visible when turning back.
for i in range(136):
 x=-12+i*.177
 box('front_yard_fence_board',(x,-5.03,-.025),(x+.166,-4.97,1.48+rng.uniform(-.035,.035)),wood,.004)
for z in (.35,1.14):box('front_fence_rail',(-12,-4.97,z),(12,-4.9,z+.085),steel)
for x in (-11,-8,-5,-2,1,4,7,10):
 box('front_fence_post',(x-.055,-4.96,-.025),(x+.055,-4.84,1.65),steel,.008)
for x in (-8,-4,0,4,8):
 place('tree_small_02',x,-6.8,z=-.025,scale=rng.uniform(1.0,1.4),yaw=rng.uniform(0,360),name='entrance_yard_tree')
for x in (-4.3,3.5):
 bench('outdoor_stock_bench',x,-2.9,-1.75,width=2.2,z=.65)
 for xx in (-.65,0,.65):
  for yy in (-2.65,-2.02):plant('potted_plant_01',x+xx,yy,.65,rng.uniform(.45,.6),name='outdoor_plant_stock')
for i in range(30):
 x=rng.choice((-1,1))*rng.uniform(6.8,8.0);y=rng.uniform(-.7,13)
 kind='shrub_02';part='shrub_02_'+rng.choice('abcd')+'_LOD0'
 lo,hi=_bbox([o for o in _load(kind)['objs'] if o.name==part]);sc=rng.uniform(.65,1.05)/max(hi.x-lo.x,hi.y-lo.y)
 place(kind,x,y,z=-.025,scale=sc,exact=[part],yaw=rng.uniform(0,360),name='yard_shrubs')

# Sparse fragments, spilled compost, and weeds concentrate at bench feet.
for i in range(100):
 x=rng.choice((-5.58,-4.28,-2.15,-.84,.84,2.15,4.28,5.58))+rng.uniform(-.09,.09)
 y=rng.uniform(1.3,7.6);a=rng.uniform(0,math.tau);r=rng.uniform(.015,.047)
 panel('fallen_dry_leaf',[(x-r,y,.008),(x,y+r*.5,.012),(x+r,y,.008),(x,y-r*.5,.004)],leafmat)
for i in range(35):
 x=rng.uniform(-4.9,-3.7);y=rng.uniform(10.54,11.18)
 cylinder('compost_crumb',(x,y,.96),rng.uniform(.006,.018),.007,soil,8)

anchors=['seed_drawer_cabinet','supply_cabinet','propagation_rack','terracotta_rack','tool_board_plank','rear_service_door','bench_plants_1_1','cross_bench_herbs']
meta=dict(kind='outdoor',floor_max=.12)
print('SCENE_MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/f'{NAME}.blend',anchors,[-5.78,.25,5.78,11.4],meta)
preview(ROOT/'previews'/NAME,[
 ((-3.35,.15,1.5),(-2.6,7.6,1.5)),
 ((3.2,1.1,1.5),(3.2,8.2,1.35)),
 ((-3.2,8.6,1.5),(-3,2.9,1.2)),
 ((.7,8,1.5),(-3.35,11.25,1.25)),
 ((-3.9,9.1,1.5),(-4.1,10.95,1.02)),
 ((3.95,10.05,1.5),(3.22,11.55,1.25)),
],samples=48,threads=16)
