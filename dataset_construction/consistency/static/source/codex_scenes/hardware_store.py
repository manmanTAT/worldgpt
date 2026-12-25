"""A long-established neighbourhood hardware shop, with paint aisles and a working stockroom."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(731); s.view_settings.exposure=.25
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'; s.render.image_settings.file_format='PNG'
s.render.resolution_x=768; s.render.resolution_y=480
s.render.use_file_extension=True
# All dimensions are metres. Model footprints were checked in catalog/models.json.
floor=pbr('Concrete030',2.1,tint=(.66,.62,.54),bump=.22)
plaster=pbr('Concrete030',2.1,tint=(.64,.67,.57),bump=.17)
stockwall=pbr('Bricks109B',.85,tint=(.62,.53,.42),bump=.26)
ceiling=pbr('Concrete042A',2.5,tint=(.57,.57,.49),bump=.13)
wood=pbr('Wood094',1.8,tint=(.52,.35,.20),bump=.22)
metal=pbr('Metal048A',1.4,tint=(.34,.39,.35),rough=.64,bump=.18)
paper=flat('unprinted kraft board',(.31,.20,.105),.88)
nt=paper.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
tc=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=180
nt.links.new(tc.outputs['Object'],noise.inputs['Vector'])
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.13;bp.inputs['Distance'].default_value=.001
nt.links.new(noise.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs['Normal'],bs.inputs['Normal'])
trim=flat('oxblood shelf enamel',(.19,.055,.028),.51,.25)
iron=flat('darkened zinc',(.15,.17,.16),.48,.7)
rubber=flat('black rubber',(.035,.038,.03),.87)
cream=flat('aged cream enamel',(.62,.61,.47),.55,.15)
white=flat('warm tube',(.82,.86,.76),.4,emit=(.9,1,.85),strength=3)
labelcols=[(.55,.38,.14),(.17,.28,.27),(.44,.18,.105),(.42,.43,.33)]
canmats=[pbr('Metal048A',.48,tint=c,rough=.54,bump=.14) for c in labelcols]
# Baked primitive geometry preserves world-metre material coordinates.
def tube_mesh(name,a,b,r1,r2,mat,n=24,bevel=0):
 a=Vector(a);b=Vector(b);axis=(b-a).normalized()
 seed=Vector((1,0,0)) if abs(axis.x)<.8 else Vector((0,1,0))
 u=axis.cross(seed).normalized();v=axis.cross(u).normalized()
 verts=[tuple(p+rad*(math.cos(i*math.tau/n)*u+math.sin(i*math.tau/n)*v)) for p,rad in ((a,r1),(b,r2)) for i in range(n)]
 faces=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]+[tuple(reversed(range(n))),tuple(range(n,2*n))]
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(mat)
 for poly in me.polygons[:n]:poly.use_smooth=True
 o=bpy.data.objects.new(name,me);s.collection.objects.link(o)
 if bevel:
  mod=o.modifiers.new('soft rolled edge','BEVEL');mod.width=bevel;mod.segments=2
 return o
def cyl(name,x,y,z,r,h,mat,n=24,r2=None):
 return tube_mesh(name,(x,y,z),(x,y,z+h),r,r if r2 is None else r2,mat,n,.002)
def bar(name,a,b,r,mat):return tube_mesh(name,a,b,r,r,mat,10)
def can(name,x,y,z,r=.105,h=.25,c=0):
 cyl(name+'_tin',x,y,z,r,h,canmats[c%4]);cyl(name+'_bottom',x,y,z+.004,r+.003,.009,iron)
 cyl(name+'_lid',x,y,z+h-.008,r+.004,.012,metal)
 cyl(name+'_lid_inset',x,y,z+h+.004,r*.79,.002,canmats[c%4])
 # Narrow unprinted cream band, deliberately no signage.
 cyl(name+'_band',x,y,z+h*.20,r+.0008,h*.18,cream)
 if h>.28:
  for dx in (-r,r):bar(name+'_bail', (x+dx,y,z+h*.72),(x+dx,y,z+h+.06),.006,iron)
  bar(name+'_handle',(x-r,y,z+h+.06),(x+r,y,z+h+.06),.007,iron)
def bucket(name,x,y,z,c=0):
 # Hollow tapered opaque pail with a real bottom and rolled rim.
 r=.135;rt=.165;h=.29;verts=[]
 for rad,zz in ((r,z),(rt,z+h),(rt-.009,z+h),(r-.009,z+.014)):
  verts.extend([(x+rad*math.cos(i*math.tau/32),y+rad*math.sin(i*math.tau/32),zz) for i in range(32)])
 faces=[]
 for j in range(3):
  for i in range(32):faces.append((j*32+i,j*32+(i+1)%32,(j+1)*32+(i+1)%32,(j+1)*32+i))
 faces.append(tuple(range(96,128)));me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(canmats[c%4]);o=bpy.data.objects.new(name,me);s.collection.objects.link(o)
 # Handle folded forward, pivoting from both rim sides.
 pts=[(x+rt*math.cos(i*math.pi/16),y-.065*math.sin(i*math.pi/16),z+h-.15*math.sin(i*math.pi/16)) for i in range(17)]
 for a,b in zip(pts,pts[1:]):bar(name+'_bail',a,b,.004,iron)
def carton(name,x,y,z,w=.36,d=.30,h=.27):
 box(name,(x-w/2,y-d/2,z),(x+w/2,y+d/2,z+h),paper,.007)
 box(name+'_tape',(x-.022,y-d/2-.001,z+h*.75),(x+.022,y+d/2+.001,z+h+.001),cream)
def stock(a,x,y,z,yaw=0,name='merchandise',scale=1):return place(a,x,y,z=z,yaw=yaw,scale=scale,name=name)
# 8.6 x 11.8 m shop with a lower back addition and an offset stockroom doorway.
box('worn shop floor',(-4.45,-.12,-.16),(4.45,11.95,0),floor)
box('shop ceiling',(-4.45,-.15,3.65),(4.45,8.4,3.8),ceiling)
box('stockroom ceiling',(-4.45,8.3,3.08),(4.45,11.95,3.23),ceiling)
wall('west',(-4.3,0),(-4.3,11.8),3.65,.22,plaster,base=trim)
wall('east',(4.3,0),(4.3,11.8),3.65,.22,plaster,[(3.4,5.1,2.48,3.32),(6.1,7.6,2.48,3.32),(9.1,10.7,1.8,2.75)],base=trim,frame=cream)
wall('front',(-4.3,0),(4.3,0),3.65,.22,plaster,[(.6,3.5,.7,3.05),(3.9,5.1,0,2.65),(5.5,8.0,.7,3.05)],base=trim,frame=trim)
wall('back',(-4.3,11.8),(4.3,11.8),3.08,.22,stockwall,base=iron)
wall('stockroom partition',(-4.3,8.3),(4.3,8.3),3.65,.16,plaster,[(3.8,5.8,0,2.55)],frame=trim,base=trim)
for a,b in ((-3.7,-.8),(1.2,3.7)):
 mullions('shopfront bars',(a,0),(b,0),.7,3.05,iron,4,2,.025)
 light('AREA',((a+b)/2,.02,1.9),1,size=(b-a,2.35),rot=(90,0,0),portal=True,name='front daylight portal')
for a,b,z0,z1 in ((3.4,5.1,2.48,3.32),(6.1,7.6,2.48,3.32),(9.1,10.7,1.8,2.75)):
 mullions('clerestory',(4.3,a),(4.3,b),z0,z1,iron,3,1)
 light('AREA',(4.18,(a+b)/2,(z0+z1)/2),1,size=(b-a,z1-z0),rot=(90,0,-90),portal=True,name='side daylight portal')
world_hdri('potsdamer_platz',.65,115)
# Purlins, concrete nibs, wiring and visible fluorescent fittings.
for y in (2.8,5.55,8.15):
 box('deep cross beam',(-4.18,y-.105,3.37),(4.18,y+.105,3.65),wood,.012)
 for x in (-4.12,4.12):box('pilaster',(x-.07,y-.14,0),(x+.07,y+.14,3.42),plaster,.006)
bar('surface conduit',(-4.12,.3,3.12),(-4.12,11.6,3.12),.017,iron)
for x,y,z,power in ((-2.65,4.5,3.17,140),(0,4.8,3.17,170),(2.65,4.7,3.17,140),(0,1.5,3.25,120),(-1.9,9.9,2.84,105),(2.3,10.2,2.84,95)):
 roof=3.65 if y<8.3 else 3.08
 for dy in (-.50,.50):bar('lamp suspension',(x,y+dy,z+.08),(x,y+dy,roof),.009,iron)
 box('fluorescent housing',(x-.16,y-.72,z),(x+.16,y+.72,z+.08),cream,.014)
 for dx in (-.085,.085):bar('fluorescent tube',(x+dx,y-.65,z-.015),(x+dx,y+.65,z-.015),.022,white)
 light('AREA',(x,y,z-.055),power,col=(.84,.94,1) if y<8.3 else (1,.79,.55),size=(.3,1.4),name='fluorescent illumination')
# Counter is hand-built in a tired dark stain, with panelled front and a thick worktop.
box('sales_counter carcass',(-3.83,1.48,0),(-1.18,2.25,.94),wood,.018)
box('sales_counter top',(-3.91,1.40,.94),(-1.10,2.33,1.015),wood,.025)
for x in (-3.7,-2.83,-1.96):
 box('sales_counter recessed panel',(x,2.253,.15),(x+.7,2.265,.79),trim,.015)
 for xx in (x,x+.68):box('sales_counter stile',(xx,2.27,.12),(xx+.025,2.29,.84),wood,.003)
bar('counter foot rail',(-3.76,2.42,.17),(-1.26,2.42,.17),.026,iron)
stock('CashRegister_01',-2.95,1.85,1.015,180,name='register',scale=.78)
stock('metal_stool_01',-2.75,.62,0,name='staff stool')
stock('Drill_01',-1.55,1.88,1.015,20,name='counter drill')
stock('measuring_tape_01',-1.36,2.15,1.015,-22,name='counter measure')
stock('vintage_stapler',-2.32,1.72,1.015,80,name='stapler')
for i in range(5):box('invoice slips',(-2.32+i*.006,2.03,1.016+i*.002),(-1.99+i*.006,2.23,1.018+i*.002),cream)
for i in range(7):stock('cleaner_tin_01',-3.68+i*.105,2.10,1.015,rng.uniform(-15,15),name='counter tins')
box('entry mat',(-.45,.25,.001),(.75,1.03,.018),rubber,.01)
# Rack coordinates use local u along the bay and v across its depth.
def xy(x,y,u,v,yaw):
 a=math.radians(yaw);return (x+u*math.cos(a)-v*math.sin(a),y+u*math.sin(a)+v*math.cos(a))
def rack(name,x,y,yaw=0,width=1.14,depth=.52,height=2.16):
 def rb(tag,u0,v0,z0,u1,v1,z1,mat):
  ps=[xy(x,y,u,v,yaw) for u in (u0,u1) for v in (v0,v1)]
  return box(name+'_'+tag,(min(p[0] for p in ps),min(p[1] for p in ps),z0),(max(p[0] for p in ps),max(p[1] for p in ps),z1),mat,.004)
 for u in (-width/2,width/2):
  for v in (-depth/2,depth/2):rb('upright',u-.018,v-.018,0,u+.018,v+.018,height,trim)
 levels=(.13,.57,1.01,1.45,1.89)
 for z in levels:
  rb('shelf',-width/2,-depth/2,z-.032,width/2,depth/2,z,metal)
  for v in (-depth/2,depth/2):rb('lip',-width/2,v-.012,z-.025,width/2,v+.012,z+.025,trim)
 return levels
cleaners=['all_purpose_cleaner','multi_cleaner_5_litre','bleach_bottle','multi_cleaner_bottle','plastic_bottle_gallon']
# Wall bays: shop-facing products in staggered front and back rows.
for side in (-1,1):
 for j,y in enumerate((3.55,4.77,5.99,7.21)):
  name=('west' if side<0 else 'east')+'_bay_'+str(j);x=side*3.86;yaw=90 if side<0 else -90
  levels=rack(name,x,y,yaw,width=1.14,depth=.48)
  for k,z in enumerate(levels):
   for i in range(4 if side>0 else 5):
    if rng.random()<.12:continue
    u=-.40+i*(.25 if side>0 else .20)+rng.uniform(-.014,.014)
    for v in (-.12,.10):
     px,py=xy(x,y,u,v,yaw)
     if side>0:
      a=cleaners[(j+k+i//2)%len(cleaners)];stock(a,px,py,z,yaw+rng.uniform(-6,6),name=name+'_goods',scale=.88)
     elif k<3:can(name+'_paint',px,py,z,.082,.22+(j%2)*.025,(j+k)%4)
     else:stock('cleaner_tin_01' if j%2 else 'leather_cleaner_can',px,py,z,yaw+rng.uniform(-9,9),name=name+'_smallcan')
# Low double-sided gondolas leave 1.65 m side aisles and a 2.0 m centre aisle.
for side in (-1,1):
 for j,y in enumerate((3.65,4.87,6.09)):
  x=side*1.43;name=('paint_island' if side<0 else 'sundries_island')+str(j)
  levels=rack(name,x,y,90,width=1.14,depth=.82,height=1.98)
  # A narrow spine separates two sets of stock.
  box(name+'_spine',(x-.025,y-.56,.13),(x+.025,y+.56,1.88),wood,.006)
  for k,z in enumerate(levels[:4]):
   for face in (-1,1):
    for i in range(3):
     if rng.random()<.10:continue
     px=x+face*.235+rng.uniform(-.013,.013);py=y-.37+i*.37+rng.uniform(-.01,.01)
     if side<0:can(name+'_paint',px,py,z,.122 if k<2 else .108,.31 if k<2 else .265,(j+k)%4)
     elif k==0:bucket(name+'_pail',px,py,z,(j+i)%4)
     else:
      a=cleaners[(j+k)%len(cleaners)]
      stock(a,px+face*.075,py,z,90*face+rng.uniform(-10,10),name=name+'_cleaner')
      if rng.random()<.82:stock(a,px-face*.095,py+rng.uniform(-.015,.015),z,90*face+rng.uniform(-10,10),name=name+'_reserve')
  # A few irregular cartons above the merchandise, not a uniform skyline.
  if j!=1:
   for i in range(2):carton(name+'_overstock',x,y-.28+i*.52,1.89,w=.60,d=.39,h=.22+.06*i)
# Tool display on the shop side of the partition. Upright tools attach to visible peg hooks.
box('tool_wall backing',(-4.02,8.135,.64),(-.77,8.19,2.55),wood,.012)
for x in (-4.02,-2.94,-1.86,-.78):box('tool_wall rail',(x,8.08,.62),(x+.035,8.135,2.57),trim,.005)
# Real small dark drilled perforations, visual detail without boolean costs.
for ix in range(35):
 for iz in range(19):
  x=-3.94+ix*.09;z=.72+iz*.095
  bar('pegboard recess',(x,8.129,z),(x,8.132,z),.006,rubber)
for row,z in enumerate((.84,1.43,2.04)):
 for i in range(10):
  x=-3.85+i*.305+rng.uniform(-.015,.015)
  a=('adjustable_wrench','cross_pein_hammer','flathead_screwdriver','wooden_hammer_01','vintage_hand_drill')[((i//2)+row)%5]
  if a=='vintage_hand_drill' and row==2:a='adjustable_wrench'
  stock(a,x,8.055,z,rng.uniform(-5,5),name='tool_wall tools',scale=.92)
  # Bracket reaches the tool at its upper handle/head, visibly supported.
  zz=z+top(a,.92)*.78
  bar('tool_wall hook',(x,8.13,zz),(x,8.005,zz),.006,iron)
  bar('tool_wall hooktip',(x,8.005,zz),(x,8.005,zz+.035),.006,iron)
# Tool bins and real tabletop tools near the shop entrance, right wall.
levels=rack('front_tool_rack',3.83,1.86,-90,width=1.6,depth=.55,height=2.12)
for k,z in enumerate(levels):
 for i in range(3):
  a=('Drill_01','hand_plane_no4','metal_toolbox','plastic_crate_03','garden_sprinkler_01')[k]
  stock(a,3.83,1.31+i*.51,z,-90+rng.uniform(-7,7),name='front_tool_rack goods',scale=.88)
# Ladder nook and garden fittings beside the stockroom opening.
for x in (2.08,2.85):stock('ladder_sectioned_01',x,8.02,0,rng.uniform(-4,4),name='ladder_display')
stock('garden_hose_wall_mounted_01',3.71,8.06,1.00,0,name='hose display',scale=.85)
stock('wooden_broom',3.80,7.88,0,8,name='shop broom')
# Below front windows: bucket piles and boxed overflow, set out of the entrance route.
for x,y,c in ((1.53,.44,0),(1.94,.52,1),(2.41,.39,3),(2.83,.48,0)):
 bucket('front bucket',x,y,0,c)
 bucket('nested front bucket',x,y,.09,c)
# Stockroom racks and parcels. Shelves are real weathered asset geometry.
for j,x in enumerate((-3.25,-2.22,-1.19,.02)):
 name='stock_rack_'+str(j);stock('worn_metal_rack',x,11.32,0,0,name=name)
 levels=shelf_levels(x,11.32,2.0)
 print('STOCK_LEVELS',name,levels,flush=True)
 for k,z in enumerate(levels):
  if k%2:
   for dx in (-.22,.22):carton(name+'_carton',x+dx,11.32,z,w=.37,d=.40,h=.25)
  else:
   stock('plastic_crate_02',x,11.32,z,0,name=name+'_crate',scale=.92)
# Storage crates supported by wood slats on floor, leaving the centre stockroom free.
for x,y in ((-3.53,9.24),(-3.46,9.92)):
 for dx in (-.3,0,.3):box('pallet slat',(x+dx-.06,y-.30,0),(x+dx+.06,y+.30,.065),wood,.006)
 for k in range(3):stock('plastic_crate_02',x,y,.065+k*top('plastic_crate_02'),0,name='back stacked crates')
stock('hand_truck',-2.66,9.14,0,130,name='stock dolly')
# Repair / goods-in bench with an authentic vice and small open toolbox.
box('stock_bench top',(2.20,9.31,.92),(4.06,10.13,.985),wood,.015)
for x in (2.27,3.96):
 for y in (9.39,10.05):box('stock_bench leg',(x-.045,y-.045,0),(x+.045,y+.045,.92),trim,.005)
box('stock_bench shelf',(2.23,9.35,.16),(4.02,10.08,.20),wood,.008)
stock('metal_toolbox',3.36,9.70,.985,0,name='bench toolbox')
stock('bench_vice_01',2.53,9.55,.985,0,name='bench vice')
stock('combination_wrench',3.73,9.54,.985,20,name='loose wrench')
stock('tongue_groove_pliers',3.92,9.74,.985,-15,name='loose pliers')
for x in (2.6,3.3,3.82):carton('bench parcels',x,9.73,.20,w=.46,d=.43,h=.40)
stock('power_box_01',4.07,10.76,1.2,-90,name='fuse cabinet')
bar('fuse conduit',(4.07,10.76,1.65),(4.07,10.76,3.08),.016,iron)
stock('wooden_ladder_02',2.76,11.24,0,5,name='back stepladder',scale=.95)
for i in range(3):carton('back delivery',1.03,11.34,i*.32,w=.58,d=.51,h=.32)
# More lived-in stockroom storage: short lumber on brackets and a bench parts shelf.
for y in (8.85,10.35):
 bar('lumber rack upright',(-4.04,y,.65),(-4.04,y,2.68),.024,iron)
 for z in (1.3,1.9,2.5):bar('lumber rack arm',(-4.04,y,z),(-3.66,y,z),.02,iron)
for level,z in enumerate((1.325,1.925,2.525)):
 for i in range(4):
  xx=-4.02+i*.085
  box('trim lumber',(xx,8.67+rng.uniform(-.08,.06),z),(xx+.065,10.59+rng.uniform(-.06,.06),z+.045),wood,.003)
box('bench tool backing',(4.105,9.28,1.15),(4.16,10.16,1.72),wood,.006)
for i,a in enumerate(('adjustable_wrench','cross_pein_hammer','flathead_screwdriver','wooden_hammer_01')):
 y=9.40+i*.21
 stock(a,4.05,y,1.28,-90,name='bench hanging tool')
 bar('bench tool hook',(4.11,y,1.48),(4.005,y,1.48),.006,iron)
box('bench parts shelf',(3.82,9.20,1.75),(4.16,10.22,1.785),metal,.005)
for y in (9.32,9.62,10.07):
 bar('shelf diagonal bracket',(4.14,y,1.58),(3.84,y,1.75),.012,iron)
for i in range(7):stock('cleaner_tin_01',3.97,9.31+i*.13,1.785,-90+rng.uniform(-7,7),name='bench shelf tins')
for i in range(5):stock('lubricant_spray',2.92+i*.11,9.99,.985,rng.uniform(-15,15),name='bench sprays')
# Small-part timber cubbies on the wall behind the counter.
box('counter cubbies back',(-4.17,1.15,1.45),(-4.10,2.45,2.57),wood,.006)
for z in (1.45,1.79,2.13,2.47):
 box('counter cubbies shelf',(-4.10,1.15,z),(-3.79,2.45,z+.025),wood,.003)
 for i in range(4):
  y=1.31+i*.30
  box('counter hardware box',(-4.06,y-.12,z+.025),(-3.82,y+.12,z+.19),canmats[i%4],.004)
for y in (1.15,1.47,1.79,2.12,2.45):box('counter cubby divider',(-4.10,y,1.45),(-3.79,y+.025,2.50),wood,.003)
# Small realistic folded packing offcuts on the goods-in bench and its lower shelf.
for i in range(4):box('packing offcut',(2.86+i*.012,9.41,.986+i*.003),(3.12+i*.012,9.61,.989+i*.003),paper)
# Used packaging, a paint spill and scuffs remain close to edges, clear of walking lanes.
for i in range(18):
 x=rng.choice([-1,1])*rng.uniform(3.57,4.0);y=rng.uniform(2.7,7.7)
 box('floor wear',(x-.055,y-.02,.0004),(x+.055,y+.02,.001),rubber)
carton('open delivery box',-3.60,2.90,0,.46,.38,.26)
stock('dustpan',3.94,10.35,0,-90,name='stock dustpan')
# No animation, glass, people, or large reflective surfaces.
anchors=['tool_wall','sales_counter','west_bay_0','west_bay_2','east_bay_1','east_bay_3','paint_island0','paint_island2','sundries_island1','front_tool_rack','ladder_display','stock_rack_0','stock_rack_2','stock_bench','back stepladder']
s.render.image_settings.file_format='PNG';s.render.threads=16
s.render.film_transparent=False;s.render.use_file_extension=True
s.render.image_settings.color_mode='RGB';s.render.fps=16
s.render.filepath=''
s.render.engine='CYCLES';s.cycles.device='CPU'
s.render.use_persistent_data=True
# Disable Blender backup sidecars; the only output blend is this scene.
bpy.context.preferences.filepaths.save_version=0
print('SCENE_MESHES',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'hardware_store.blend',anchors,[-4.02,.25,4.02,11.55],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'hardware_store',[
 ((.20,1.18,1.5),(-.15,6.4,1.35)),
 ((2.70,7.39,1.5),(2.86,2.5,1.35)),
 ((-.15,7.25,1.5),(-2.05,4.0,1.30)),
 ((.55,8.98,1.5),(-1.1,11.15,1.25)),
 ((-.65,10.72,1.5),(3.12,9.55,1.15)),
 ((-2.40,6.60,1.5),(-2.4,8.13,1.53)),
 ((2.29,4.82,1.5),(3.86,4.85,1.34)),
 ((-.42,3.03,1.5),(-2.5,1.9,1.1))
],samples=48,threads=16)
# Additional inspection views expose the ladder nook and entrance tool shelves.
preview(ROOT/'previews'/'hardware_store_details',[
 ((.30,7.15,1.5),(3.05,8.10,1.35)),
 ((2.30,2.00,1.5),(3.83,1.85,1.30))
],samples=48,threads=16)
