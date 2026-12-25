"""A small established corner grocery; deterministic CC0 assets, CPU only."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'scripts'))
from pilot_lib import *
from pilot_lib import _load, _bbox
s=reset(); s.render.image_settings.file_format='PNG'; rng=random.Random(271); s.view_settings.exposure=.35
s.render.threads_mode='FIXED';s.render.threads=16;s.cycles.device='CPU'
bpy.context.preferences.filepaths.save_version=0
if hasattr(bpy.context.preferences.filepaths,'use_save_preview'): bpy.context.preferences.filepaths.use_save_preview=False
floor=pbr('Terrazzo013',1.2,rough=.74,bump=.22)
paint=pbr('Concrete030',2.4,tint=(.78,.69,.46),bump=.16)
stockpaint=pbr('Concrete046',2.2,tint=(.61,.65,.59),bump=.18)
ceiling=pbr('Concrete031',2.8,tint=(.72,.72,.65),bump=.12)
wood=pbr('Wood066',1.8,tint=(.55,.39,.24),rough=.73,bump=.22)
concrete=pbr('Concrete032',2.0,rough=.85,bump=.25)
red=flat('aged_oxblood_paint',(.19,.045,.026),.6)
cream=flat('cream_enamel',(.55,.51,.36),.55)
steel=flat('dark_forged_metal',(.072,.077,.067),.55,.65)
def paper_surface(name,col):
 m=flat(name,col,.83);nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=145
 bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.12;bump.inputs['Distance'].default_value=.0004
 nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],b.inputs['Normal'])
 return m
paper=paper_surface('kraft_paper',(.44,.29,.13))
packmats=[paper_surface('packet_'+str(i),c) for i,c in enumerate(((.52,.23,.07),(.12,.30,.23),(.68,.52,.14))) ]
lightmat=flat('fluorescent_diffuser',(.8,.87,.77),.45,emit=(.85,1,.89),strength=2)
box('shop_floor',(0,0,-.13),(8,6.8,0),floor)
box('stock_floor',(0,6.8,-.13),(8,10,0),concrete)
box('shop_ceiling',(-.1,-.1,3.65),(8.1,6.85,3.8),ceiling)
box('stock_ceiling',(-.1,6.8,2.85),(8.1,10.1,3.0),ceiling)
wall('front',(0,0),(8,0),3.65,.22,paint,[(.45,3.45,.62,2.95),(4.0,5.5,0,2.95),(6.0,7.65,.75,2.95)],base=red,frame=red)
wall('west',(0,0),(0,10),3.65,.22,paint,[(.5,1.95,.75,2.95),(7.3,8.8,1.75,2.6)],base=red,frame=red)
wall('east',(8,0),(8,10),3.65,.22,paint,base=red)
wall('back',(0,10),(8,10),2.85,.22,stockpaint,base=red)
wall('partition',(0,6.8),(8,6.8),3.65,.16,stockpaint,[(5.0,6.7,0,2.5)],base=red,frame=red)
for a,b,z in ((.45,3.45,.62),(6.,7.65,.75)):
 mullions('front_bars',(a,0),(b,0),z,2.95,red,nx=3,nz=2,w=.035)
 light('AREA',((a+b)/2,.02,(z+2.95)/2),1,size=(b-a,2.95-z),rot=(90,0,0),portal=True)
for a,b,z,h in ((.5,1.95,.75,2.95),(7.3,8.8,1.75,2.6)):
 mullions('west_bars',(0,a),(0,b),z,h,red,3,1)
 light('AREA',(.02,(a+b)/2,(z+h)/2),1,size=(b-a,h-z),rot=(90,0,90),portal=True)
light('AREA',(4.75,.02,1.48),1,size=(1.5,2.9),rot=(90,0,0),portal=True)
world_hdri('potsdamer_platz',1.8,150)
# Framing, uneven old ceiling beams, surface conduit and practical fixtures.
for y in (1.9,4.6,6.65):
 box('ceiling_beam',(.1,y-.09,3.36),(7.9,y+.09,3.65),wood,.015)
box('partition_pilaster',(4.75,6.61,0),(4.96,6.9,3.65),red,.012)
for x,y,z,p in ((1.6,3.2,3.38,160),(5.7,4.9,3.38,180),(6.2,1.5,3.38,110),(2.3,8.35,2.8,125),(6.2,8.6,2.8,110)):
 box('lamp_back',(x-.64,y-.11,z),(x+.64,y+.11,z+.05),steel,.01)
 box('lamp_diffuser',(x-.59,y-.075,z-.035),(x+.59,y+.075,z),lightmat,.012)
 if z>3:box('lamp_hanger',(x-.025,y-.025,z+.05),(x+.025,y+.025,3.65),steel)
 light('AREA',(x,y,z-.045),p,col=(.84,.93,1) if y>6.8 else (1,.91,.73),size=(1.15,.16),name='practical')
box('electrical_conduit',(7.84,.15,2.7),(7.88,9.86,2.74),cream,.015)
place('power_box_01',7.81,7.4,z=1.4,yaw=-90,name='fusebox')
# Each shelf is an individually named revisit anchor. Dimensions are from catalog.
anchors=[]
foodparts=['long_life_food_tomatoes','long_life_food_beans','long_life_food_milk','long_life_food_sardines']
def uv(x,y,u,v,yaw):
 a=math.radians(yaw);return x+u*math.cos(a)-v*math.sin(a),y+u*math.sin(a)+v*math.cos(a)
def goods(aid,part,x,y,z,yaw,scale=1,name='groceries'):
 return place(aid,x,y,z=z,yaw=yaw,scale=scale,exact=[part] if part else None,name=name)
def merch_shelf(aid,x,y,yaw,name,width,depth,height):
 place(aid,x,y,yaw=yaw,name=name);anchors.append(name)
 levels=sorted(shelf_levels(x,y,height+.06,minz=.15,gap=.16))
 for li,z in enumerate(levels):
  if z>height-.16: continue
  part=foodparts[(len(anchors)+li)%4]
  # The selected model's actual bounding box defines spacing, never catalogue-set width.
  obj=[o for o in _load('long_life_food')['objs'] if o.name==part]
  lo,hi=_bbox(obj);w,d,h=hi-lo
  # Keep each row within its board and below the next shelf.
  nextz=next((q for q in levels if q>z+.08),height)
  sc=min(1.,(nextz-z-.065)/h)
  step=w*sc+.018
  count=int((width-.1)/step)
  for row in range(2 if depth>.4 else 1):
   for j in range(count):
    if rng.random()<.12:continue
    u=(j-(count-1)/2)*step+rng.uniform(-.006,.006)
    v=-depth/2+.08+d*sc/2+row*(d*sc+.025)
    px,py=uv(x,y,u,v,yaw)
    if part.endswith('milk') and j%4==0:
     pm=packmats[(li+j)%3];ww=w*sc*.85;dd=d*sc*.9;hh=h*sc*.92
     # Small paper dry-goods cartons with an unlettered cream band.
     if yaw in (90,-90):ww,dd=dd,ww
     box('dry_food_box',(px-ww/2,py-dd/2,z+.002),(px+ww/2,py+dd/2,z+.002+hh),pm,.003)
     box('dry_food_band',(px-ww/2-.001,py-dd/2-.001,z+hh*.57),(px+ww/2+.001,py+dd/2+.001,z+hh*.71),cream,.001)
    else:
     goods('long_life_food',part,px,py,z+.002,yaw+rng.uniform(-7,7),sc,name+'_stock')
     if part.endswith(('beans','tomatoes')) and rng.random()<.17 and 2*h*sc<nextz-z-.05:
      goods('long_life_food',part,px,py,z+.002+h*sc,yaw+rng.uniform(-8,8),sc,name+'_stock')
 # A few bulk cartons on the top, always wholly supported.
 return levels
for j,y in enumerate((2.85,4.3,5.75)):
 merch_shelf('wooden_bookshelf_worn',.43,y,90,'west_pantry_'+str(j),1.25,.51,2.06)
for j,x in enumerate((.94,2.4,3.88)):
 merch_shelf('wooden_bookshelf_worn',x,6.39,0,'back_pantry_'+str(j),1.25,.51,2.06)
for j,y in enumerate((4.3,5.75)):
 merch_shelf('wooden_bookshelf_worn',7.56,y,-90,'east_pantry_'+str(j),1.25,.51,2.06)
for j,(x,y,yaw) in enumerate(((3.05,3.05,90),(3.05,4.05,90),(3.67,3.05,-90),(3.67,4.05,-90))):
 merch_shelf('worn_metal_rack',x,y,yaw,'island_'+str(j),.81,.51,1.9)
# Uneven reserve cartons occupy only selected shelf tops.
for j,(x,y,yaw) in enumerate(((.43,3.0,90),(.43,5.5,90),(1.0,6.39,0),(4.0,6.39,0),(7.56,5.7,-90))):
 place('cardboard_box_01',x,y,z=top('wooden_bookshelf_worn'),scale=.65,yaw=yaw+rng.uniform(-6,6),name='reserve_carton')
place('plastic_crate_02',4.32,4.08,yaw=5,name='restocking_crate')
place('cardboard_box_01',4.28,3.45,yaw=-8,scale=.78,name='restocking_carton')
# Checkout, worn paneling and drawer faces. Counter extends to a proper staff aisle.
box('checkout_body',(5.1,.95,.1),(6.2,2.85,1.0),wood,.025)
box('checkout_plinth',(5.15,1.,0),(6.15,2.8,.13),red,.012)
box('checkout_top',(5.03,.88,1.0),(6.27,2.92,1.065),wood,.025)
for y in (1.25,1.85,2.45):
 box('checkout_panel',(5.075,y-.24,.25),(5.1,y+.24,.84),red,.009)
box('checkout_trim',(5.06,.98,.89),(5.09,2.83,.94),cream,.006)
anchors.append('checkout')
place('CashRegister_01',5.7,1.6,z=1.065,yaw=90,scale=.88,name='register');anchors.append('register')
place('painted_wooden_stool',7.1,1.68,yaw=14,name='cashier_stool')
place('wicker_basket_01',5.91,2.53,z=1.065,name='checkout_basket')
for i in range(6):goods('long_life_food',foodparts[i%2],5.27+.16*(i%2),2.3+.16*(i//2),1.065,12+i*3,.7,'basket_goods')
for i in range(5):
 box('folded_bag',(5.35,.99,1.065+i*.008),(5.65,1.22,1.073+i*.008),paper,.003)
# Shallow customer-side shelves below the front window, with baskets of loose produce.
box('produce_bench',(.32,.22,.06),(3.5,.83,.49),wood,.012)
for x in (.52,1.7,2.88):
 box('produce_feet',(x,.29,0),(x+.12,.73,.08),red)
# Open slatted fruit crates built at real produce-box scale; bottoms at z.
def fruitcrate(x,y,z,fruit,index,yaw=0):
 # Build all timbers in world coordinates so wood texture keeps metre scale.
 width=.68;depth=.46
 box('produce_crate_bottom',(x-width/2,y-depth/2,z),(x+width/2,y+depth/2,z+.032),wood,.005)
 for xx in (-width/2,width/2-.035):
  box('crate_corner',(x+xx,y-depth/2,z),(x+xx+.035,y-depth/2+.035,z+.23),wood,.004)
  box('crate_corner',(x+xx,y+depth/2-.035,z),(x+xx+.035,y+depth/2,z+.23),wood,.004)
 for zz in (.045,.145):
  for sy in (-1,1):box('crate_slats',(x-width/2,y+sy*depth/2-.012,z+zz),(x+width/2,y+sy*depth/2+.012,z+zz+.065),wood,.004)
  for sx in (-1,1):box('crate_slats',(x+sx*width/2-.012,y-depth/2,z+zz),(x+sx*width/2+.012,y+depth/2,z+zz+.065),wood,.004)
 # Real photogrammetric fruit rests on crate bottom; second layer nests on first.
 fw={'food_apple_01':.1,'food_lime_01':.06,'food_pomegranate_01':.12,'food_kiwi_01':.07}[fruit]
 nx=int(.59/(fw+.008));ny=int(.37/(fw+.008))
 for row in range(ny):
  for col in range(nx):
   px=x+(col-(nx-1)/2)*(fw+.008)+rng.uniform(-.005,.005);py=y+(row-(ny-1)/2)*(fw+.008)+rng.uniform(-.005,.005)
   place(fruit,px,py,z=z+.032,yaw=rng.uniform(-180,180),name='produce_'+str(index))
for j,(x,fr) in enumerate(((.8,'food_apple_01'),(1.66,'food_pomegranate_01'),(2.52,'food_lime_01'))):fruitcrate(x,.53,.49,fr,j)
# Crates on floor at the display end, outside the main entrance and aisle.
fruitcrate(.62,1.32,0,'food_kiwi_01',3)
fruitcrate(1.42,1.31,0,'food_apple_01',4)
place('plastic_crate_02',2.45,1.2,yaw=6,name='empty_return_crate')
# Stockroom: broad doorway connects to a packing aisle between racking.
for j,x in enumerate((1.5,4.02)):
 name='stock_rack_'+str(j);place('steel_frame_shelves_03',x,9.48,name=name);anchors.append(name)
 for zi,z in enumerate(sorted(shelf_levels(x,9.45,2.4,minz=.12))):
  if z>2.1:continue
  for k in range(4):
   xx=x-.85+k*.56
   a='cardboard_box_01' if (k+zi)%3 else 'plastic_crate_03'
   scale=.77 if a=='cardboard_box_01' else .85
   place(a,xx,9.48+rng.uniform(-.025,.025),z=z+.002,yaw=rng.uniform(-5,5),scale=scale,name=name+'_cartons')
merch_shelf('worn_metal_rack',7.55,9.17,-90,'stock_tins',.81,.51,1.9)
place('WoodenTable_03',.48,8.14,yaw=90,name='packing_bench')
benchz=top('WoodenTable_03')
place('cardboard_box_01',.49,8.37,z=benchz,yaw=-3,scale=.78,name='packing_box')
for j in range(4):goods('long_life_food',foodparts[j%2],.48,7.72+j*.13,benchz,90+rng.uniform(-12,12),name='packing_tins')
place('hand_truck',7.43,7.65,yaw=-80,name='handtruck')
for j,(x,y,n) in enumerate(((1.65,7.25,3),(2.15,7.28,2),(3.04,7.23,3),(7.38,8.4,2))):
 z=0
 for k in range(n):
  place('cardboard_box_01',x,y,z=z,yaw=rng.uniform(-5,5),scale=.85,name='delivery_cartons');z+=top('cardboard_box_01',.85)
# Opaque wood service door at the back, metal kick plate and pull handle.
box('service_door',(5.75,9.84,.02),(6.9,9.9,2.38),wood,.009)
for x in (5.69,6.9):box('service_frame',(x,9.79,0),(x+.065,9.91,2.45),red,.006)
box('service_header',(5.69,9.79,2.38),(6.965,9.91,2.45),red)
box('door_kick',(5.83,9.817,.08),(6.83,9.84,.36),steel,.004)
box('door_handle',(6.69,9.75,.98),(6.72,9.82,1.2),steel,.009)
anchors.append('service_')
# Store-room wall ledge with surplus cans; utility details occupy the remaining walls.
box('stock_wall_ledge',(1.0,6.91,1.45),(4.25,7.18,1.49),wood,.008)
for x in (1.16,2.5,4.1):box('ledge_bracket',(x,6.9,1.24),(x+.035,7.18,1.45),steel,.005)
for j in range(20):
 if rng.random()<.15:continue
 goods('long_life_food',foodparts[j%4],1.15+j*.153,7.035,1.49,rng.uniform(-10,10),.8,'stock_ledge_goods')
# Narrow shelf behind the cashier: household basics segregated from food.
for z in (.55,1.03,1.51,2.0):
 box('household_shelf',(7.57,.48,z-.035),(7.88,2.93,z),wood,.006)
 for j in range(12):
  a='bleach_bottle' if j%3 else 'all_purpose_cleaner'
  place(a,7.71,.64+j*.19,z=z,yaw=-90+rng.uniform(-5,5),scale=.85,name='household_goods')
for y in (.55,2.85):box('household_upright',(7.8,y,0),(7.88,y+.05,2.06),red,.005)
anchors.append('household_')
# Small scuffed threshold and mat, no glass or transparent surfaces anywhere.
mat=pbr('Fabric028',1.1,tint=(.2,.18,.12),bump=.2)
box('entry_mat',(4.05,.12,.002),(4.97,1.27,.013),mat,.012)
# Imported scans may contain small glossy pieces; all surfaces remain opaque.
for m in bpy.data.materials:
 if m.use_nodes:
  for n in m.node_tree.nodes:
   if n.type=='BSDF_PRINCIPLED':
    n.inputs['Transmission Weight'].default_value=0
    n.inputs['Roughness'].default_value=max(.27,n.inputs['Roughness'].default_value)
print('SCENE_MESHES',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'grocery_shop.blend',anchors,[.2,.2,7.8,9.8],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'grocery_shop',[
 ((4.65,1.35,1.5),(2.8,5.8,1.3)),
 ((5.3,5.8,1.5),(2.9,1.1,1.2)),
 ((2.5,5.15,1.5),(6.7,2.0,1.25)),
 ((5.8,7.65,1.5),(2.5,9.35,1.25)),
 ((1.95,3.9,1.5),(.45,4.3,1.22)),
 ((4.05,2.05,1.5),(5.65,1.7,1.25)),
 ((4.25,8.6,1.5),(6.3,6.15,1.4)),
 ((1.9,2.25,1.5),(1.5,.65,.47)),
 ((7.1,2.65,1.5),(5.65,1.6,1.22)),
],samples=48,threads=16)
