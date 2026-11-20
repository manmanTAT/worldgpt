"""A family breakfast kitchen and dining room, CC0 assets, deterministic CPU build."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
NAME='home_kitchen_dining'
s=reset(); rng=random.Random(239); s.view_settings.exposure=.65
bpy.context.preferences.filepaths.save_version=0
s.render.threads_mode='FIXED';s.render.threads=16;s.cycles.device='CPU';s.render.image_settings.file_format='PNG'
s.render.resolution_x=864;s.render.resolution_y=480
s.render.use_file_extension=True
# Differing materials and real-scale surfaces.
plaster=pbr('Plaster004',2.4,tint=(.77,.77,.65),bump=.16)
diningwall=pbr('Plaster007',2.6,tint=(.66,.38,.23),bump=.13)
ceiling=pbr('Plaster004',3,tint=(.87,.84,.72),bump=.1)
wood=pbr('Wood058',1.8,tint=(.56,.39,.23),bump=.18)
floor=pbr('WoodFloor040',2.2,bump=.22)
kfloor=pbr('Tiles074',1.5,tint=(.72,.69,.60),bump=.18)
paint=pbr('Wood094',2.,tint=(.16,.31,.30),bump=.12)
trim=flat('old ivory painted trim',(.65,.62,.51),.64)
stone=pbr('Marble014',1.7,tint=(.45,.46,.42),rough=.57,bump=.12)
metal=flat('aged brass hardware',(.27,.20,.10),.38,.75)
steel=flat('brushed steel',(.3,.32,.31),.35,.75)
black=flat('charcoal enamel',(.035,.043,.041),.34)
cream=flat('warm ceramic glaze',(.72,.69,.57),.28)
blue=flat('blue ceramic glaze',(.12,.25,.29),.31)
rust=flat('ochre ceramic glaze',(.43,.22,.09),.4)
cloth=pbr('Fabric028',.7,tint=(.65,.42,.23),bump=.25)
# Retain subtle wear while avoiding the appearance of crumbling plaster.
for mat,col,factor in ((plaster,(.58,.58,.48),.48),(diningwall,(.53,.29,.17),.58),(ceiling,(.67,.64,.55),.72)):
 nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');src=bs.inputs['Base Color'].links[0].from_socket
 mix=nt.nodes.new('ShaderNodeMixRGB');mix.inputs[0].default_value=factor;mix.inputs[2].default_value=(*col,1)
 nt.links.new(src,mix.inputs[1]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
# Helpers with all mesh vertices kept in world coordinates.
def cyl(name,x,y,z,r,h,mat,vertices=32):
 bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=h,location=(x,y,z+h/2));o=bpy.context.object;o.name=name;o.data.materials.append(mat)
 bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 for p in o.data.polygons:p.use_smooth=True
 bevel=o.modifiers.new('soft edges','BEVEL');bevel.width=.002;bevel.segments=2
 return o

def lathe(name,x,y,z,profile,mat,n=48):
 vs=[];fs=[]
 for r,h in profile:
  for i in range(n):
   a=i*2*math.pi/n;vs.append((x+r*math.cos(a),y+r*math.sin(a),z+h))
 for j in range(len(profile)-1):
  for i in range(n):a=j*n+i;b=j*n+(i+1)%n;fs.append((a,b,b+n,a+n))
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(mat);o=bpy.data.objects.new(name,me);s.collection.objects.link(o)
 for p in me.polygons:p.use_smooth=True
 return o

def dish(x,y,z,r=.13,mat=cream,name='crockery'):
 return lathe(name,x,y,z,[(.001,0),(r*.6,0),(r*.88,.012),(r,.025),(r,.033),(r*.87,.028),(r*.62,.012),(.001,.012)],mat)
def cup(x,y,z,mat=cream,name='cup'):
 lathe(name,x,y,z,[(.001,0),(.035,0),(.044,.085),(.041,.091),(.036,.085),(.029,.012),(.001,.012)],mat)
 # curved handle in a vertical plane
 vs=[(x+.044+.025*math.sin(i*math.pi/16),y,z+.045+.031*math.cos(i*math.pi/16)) for i in range(17)]
 tube(name+'_handle',vs,.008,mat)
def tube(name,pts,r,mat):
 cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=3;sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
 for q,p in zip(sp.points,pts):q.co=(*p,1)
 o=bpy.data.objects.new(name,cu);s.collection.objects.link(o);o.data.materials.append(mat)
 bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.convert(target='MESH');o.select_set(False);return o

def front(name,x,y,z,w,h,mat=paint):
 box(name+'_panel',(x-w/2,y,z),(x+w/2,y+.025,z+h),mat,.006)
 for xx in (x-w/2,x+w/2-.05):box(name+'_stile',(xx,y-.018,z),(xx+.05,y+.012,z+h),mat,.005)
 for zz in (z,z+h-.05):box(name+'_rail',(x-w/2+.05,y-.018,zz),(x+w/2-.05,y+.012,zz+.05),mat,.005)
 box(name+'_pull',(x-.075,y-.055,z+h-.12),(x+.075,y-.04,z+h-.10),metal,.006)

def cabinet(name,x,y,w=.8,z=0,h=.9,upper=False):
 d=.34 if upper else .62
 box(name+'_case',(x-w/2,y-d/2,z+.08),(x+w/2,y+d/2,z+h-.035),paint,.009)
 if not upper:box(name+'_toe',(x-w/2+.04,y-d/2+.055,z),(x+w/2-.04,y+d/2,z+.1),black)
 if upper:front(name,x,y-d/2-.025,z+.085,w-.035,h-.135)
 else:
  front(name,x,y-d/2-.025,z+.13,w-.035,h-.37)
  front(name+'_drawer',x,y-d/2-.025,z+h-.22,w-.035,.17)
 box(name+'_top',(x-w/2-.01,y-d/2-.04,z+h-.035),(x+w/2+.01,y+d/2+.015,z+h),wood if upper else stone,.008)

# 61 square metres; a lower kitchen ceiling and a wide cased opening.
box('kitchen_floor',(-4.8,0,-.12),(0,6.4,0),kfloor)
box('dining_floor',(0,0,-.12),(4.8,6.4,0),floor)
box('kitchen_ceiling',(-4.9,-.1,2.9),(0,6.5,3.08),ceiling)
box('dining_ceiling',(0,-.1,3.15),(4.9,6.5,3.3),ceiling)
wall('north',(-4.8,6.4),(4.8,6.4),3.15,.2,plaster,base=trim)
wall('south',(-4.8,0),(4.8,0),3.15,.2,diningwall,base=trim)
wall('west',(-4.8,0),(-4.8,6.4),2.9,.2,plaster,[(2.05,4.6,1.18,2.52)],frame=trim,base=trim)
wall('east',(4.8,0),(4.8,6.4),3.15,.2,diningwall,[(1.5,4.6,1.02,2.65)],frame=trim,base=trim)
wall('room_return',(0,0),(0,6.4),3.15,.22,plaster,[(1.45,4.7,0,2.55)],frame=wood,base=trim)
box('dining_north_paint',(.12,6.285,.15),(4.7,6.30,3.15),diningwall)
box('opening_beam',(-.18,1.38,2.55),(.18,4.77,2.81),wood,.015)
for x in (1.5,3.8):box('dining_ceiling_joist',(x-.07,.1,3.01),(x+.07,6.3,3.15),wood,.012)
for x0,x1 in ((-4.7,-.13),(.14,4.7)):
 for y in (.12,6.23):box('cornice',(x0,y,2.79 if x0<0 else 3.04),(x1,y+.06,2.89 if x0<0 else 3.14),trim,.01)
mullions('kitchen_window',(-4.8,2.05),(-4.8,4.6),1.18,2.52,trim,3,2)
mullions('dining_window',(4.8,1.5),(4.8,4.6),1.02,2.65,trim,3,2)
box('wide_kitchen_sill',(-4.86,1.98,1.12),(-4.44,4.67,1.18),wood,.012)
box('wide_dining_sill',(4.43,1.43,.96),(4.87,4.67,1.02),wood,.012)
# Dining beadboard adds human scale, with rails and imperfect worn grain.
for i in range(46):
 x=.14+i*.099
 box('dining_north_wainscot',(x,6.255,.14),(x+.094,6.284,1.02),trim,.002)
 box('dining_south_wainscot',(x,.112,.14),(x+.094,.142,1.02),trim,.002)
for y in (.14,6.23):box('dado_cap',(.13,y,1.02),(4.7,y+.055,1.07),wood,.006)
# North kitchen run: oven in a properly sized gap.
for i,(x,w) in enumerate(((-4.05,.72),(-3.27,.8),(-1.82,.8),(-.87,.96))):cabinet('base_cabinet_'+str(i),x,5.96,w)
# Continuous worktop lengths around the freestanding cooker.
for ob in list(s.objects):
 if ob.name.startswith('base_cabinet_') and '_top' in ob.name:bpy.data.objects.remove(ob,do_unlink=True)
for a,b in ((-4.69,-2.83),(-2.27,-.38)):
 box('continuous_counter',(a,5.61,.865),(b,6.29,.9),stone,.008)
box('corner_counter',(-4.69,5.54,.865),(-3.94,5.61,.9),stone,.006)
place('electric_stove',-2.55,5.93,scale=1.035,name='cooker')
# Backsplash, separate glazed handmade tiles with restrained uneven tones.
grout=flat('warm backsplash grout',(.38,.38,.31),.8)
box('backsplash_ground',(-4.65,6.275,.91),(-.25,6.29,1.62),grout)
tiles=[flat('glazed tile '+str(i),(.48+i*.015,.54+i*.012,.48+i*.011),.37) for i in range(5)]
for j in range(5):
 for i in range(28):
  x=-4.65+i*.1572
  box('backsplash_tile',(x+.003,6.256,.92+j*.136),(x+.153,6.275,1.05+j*.136),rng.choice(tiles),.003)
for i,x in enumerate((-4.05,-3.22,-1.72,-.86)):cabinet('upper_cabinet_'+str(i),x,6.05,.76,z=1.65,h=.87,upper=True)
box('cooker_hood',(-2.88,5.78,1.85),(-2.22,6.29,1.98),trim,.018)
box('hood_chimney',(-2.73,6.01,1.98),(-2.37,6.27,2.9),trim,.012)
# West sink run constructed with a true recess in its worktop.
box('sink_base',(-4.68,2.05,.1),(-4.02,5.5,.86),paint,.012)
for i in range(6):
 y=2.07+i*.565
 box('sink_front_panel',(-4.015,y,.15),(-3.985,y+.54,.81),paint,.007)
 for yy in (y+.02,y+.49):box('sink_stile',(-3.98,yy,.16),(-3.955,yy+.035,.8),paint,.003)
 for z in (.17,.75):box('sink_rail',(-3.98,y+.03,z),(-3.955,y+.51,z+.035),paint,.003)
 box('sink_pull',(-3.94,y+.22,.73),(-3.92,y+.37,.748),metal,.004)
for y0,y1 in ((2.02,2.95),(3.72,5.54)):box('sink_counter',(-4.69,y0,.86),(-3.94,y1,.9),stone,.008)
for x0,x1 in ((-4.69,-4.59),(-4.10,-3.94)):box('sink_edge',(x0,2.95,.86),(x1,3.72,.9),stone,.008)
box('sink_bottom',(-4.58,2.97,.66),(-4.11,3.70,.69),cream,.015)
for x in (-4.60,-4.12):box('sink_side',(x,2.95,.67),(x+.025,3.72,.89),cream,.012)
for y in (2.95,3.70):box('sink_end',(-4.58,y,.67),(-4.1,y+.025,.89),cream,.012)
cyl('drain',-4.34,3.33,.69,.035,.004,steel)
tube('tap',[(-4.62,3.35,.9),(-4.62,3.35,1.19),(-4.59,3.35,1.25),(-4.45,3.35,1.25),(-4.39,3.35,1.18)],.018,steel)
# South wall: tall cupboard, fridge and a narrow cookbook niche.
cabinet('pantry',-3.85,.56,1.22,z=0,h=2.33,upper=True)
# pantry faces into the room, rotate its world geometry by 180 about its center
for o in list(s.objects):
 if o.type=='MESH' and o.name.startswith('pantry'):
  for v in o.data.vertices:v.co.x=-7.7-v.co.x;v.co.y=1.12-v.co.y
# refrigerator is opaque enamel, including its textured door seals
box('fridge_body',(-2.75,.15,.04),(-1.96,.91,1.94),cream,.05)
for z0,z1 in ((.13,1.30),(1.34,1.88)):
 box('fridge_seal',(-2.72,.91,z0),(-1.99,.935,z1),black,.014)
 box('fridge_door',(-2.70,.935,z0+.015),(-2.01,.98,z1-.015),cream,.035)
 box('fridge_handle',(-2.64,.99,z0+.13),(-2.615,1.035,min(z1-.08,z0+.5)),metal,.008)
box('pantry_plinth',(-4.44,.4,0),(-3.26,.72,.09),paint,.006)
box('cookbook_plinth',(-1.61,.14,0),(-.39,.45,.17),wood,.006)
# Small coloured magnets, no textual notes.
for i in range(7):
 x=-2.53+rng.random()*.38;z=1.45+rng.random()*.3
 box('fridge_magnet',(x,.981,z),(x+.035,.99,z+.03),rng.choice((blue,rust,wood)),.005)
box('cookbook_back',(-1.61,.12,.15),(-.39,.18,2.3),wood)
for x in (-1.61,-.43):box('cookbook_side',(x,.12,.15),(x+.04,.48,2.3),wood)
for z in (.2,.6,1.03,1.47,1.91,2.30):
 box('cookbook_shelf',(-1.61,.12,z-.035),(-.39,.49,z),wood,.006)
 if z<2.:book_row(-1.01,.31,z,180,.75,rng,name='cookbooks')
# Kitchen worktop dressing.
place('vintage_electric_kettle',-1.28,5.95,z=.9,yaw=-20,name='kettle')
place('pot_enamel_01',-2.56,6.01,z=top('electric_stove',1.035),yaw=15,name='supper_pot')
place('wooden_cutting_board',-3.34,5.93,z=.9,yaw=-8,name='cutting_board')
for a,x,y in (('yellow_onion',-3.42,5.94),('lemon',-3.26,5.92)):place(a,x,y,z=.944,yaw=rng.uniform(-70,70),name='counter_food')
place('wooden_spoon',-3.65,5.87,z=.9,yaw=22,name='spoon')
place('brass_pan_01',-4.30,4.75,z=.9,yaw=42,name='pan')
place('wooden_bowl_01',-4.28,2.43,z=.9,name='fruit_bowl')
for i,(dx,dy) in enumerate(((-.06,-.04),(.05,-.04),(0,.06))):place('food_apple_01',-4.28+dx,2.43+dy,z=.925,yaw=i*73,name='fruit')
place('long_life_food',-.79,6.05,z=.9,only=['milk'],name='milk')
cup(-.62,5.83,.9,blue);cup(-.85,5.79,.9,cream)
# Soap bottle and sponge at sink.
cyl('soap',-4.42,3.92,.9,.037,.12,blue);box('soap_pump',(-4.44,3.90,1.02),(-4.37,3.93,1.05),black,.008)
box('sponge',(-4.25,3.90,.9),(-4.15,3.97,.935),rust,.012)
# Draining rack and plates resting directly on the worktop to the north of sink.
for i in range(9):tube('drainer_wire',[(-4.53,4.17+i*.035,.91),(-4.53,4.17+i*.035,.96),(-4.04,4.17+i*.035,.96),(-4.04,4.17+i*.035,.91)],.004,steel)
for i in range(5):dish(-4.3,4.33,.966+i*.019,r=.11)
# A few household canisters on top of the cabinets.
for x in (-4.2,-3.94,-1.9,-1.65):
 cyl('storage_crock',x,6.05,2.52,.085,rng.uniform(.14,.22),rng.choice((cream,blue,rust)))
# Dining room furniture and breakfast left in progress.
place('dining_table',2.55,3.22,scale=.91,yaw=90,name='family_table');bpy.context.view_layer.update()
# The draped cloth extends above the usable tabletop in the library bounds.
hit,loc,*_=s.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((2.55,3.22,1.4)),Vector((0,0,-1)))
assert hit
tabletop=loc.z
print('TABLE_SURFACE',tabletop,flush=True)
for x,y,yaw in ((1.58,2.66,-87),(1.54,3.77,-95),(3.54,2.64,88),(3.56,3.78,94),(2.52,4.55,4),(2.60,1.84,177)):
 place('painted_wooden_chair_01',x,y,yaw=yaw,name='dining_chair')
for x,y in ((2.14,2.7),(2.97,2.71),(2.15,3.77),(2.96,3.75)):
 dish(x,y,tabletop+.006,r=.125)
 cup(x+.08,y+.21,tabletop+.006,rng.choice((cream,blue)))
 # a folded linen napkin and small dull cutlery
 box('linen_napkin',(x-.17,y-.11,tabletop+.003),(x-.12,y+.08,tabletop+.012),cloth,.003)
 box('table_knife',(x+.15,y-.1,tabletop+.004),(x+.165,y+.09,tabletop+.009),steel,.003)
place('croissant',2.13,2.7,z=tabletop+.023,yaw=15,scale=.8,name='breakfast')
place('croissant',2.97,3.75,z=tabletop+.023,yaw=-12,scale=.85,name='breakfast')
place('jug_01',2.49,3.12,z=tabletop+.005,yaw=24,name='milk_jug')
place('wicker_basket_01',2.59,3.64,z=tabletop+.005,scale=.9,yaw=-12,name='breadbasket')
place('hamburger_buns',2.58,3.64,z=tabletop+.04,only=['_02'],name='bread')
place('wooden_bowl_02',2.57,2.88,z=tabletop+.005,name='preserve_bowl')
# A family sideboard with crockery and photographs, anchored against north wall.
place('painted_wooden_cabinet',2.05,5.95,yaw=0,name='sideboard');sb=top('painted_wooden_cabinet')
place('tea_set_01',2.0,5.95,z=sb,name='tea_service')
place('standing_picture_frame_02',2.49,6.06,z=sb,yaw=-12,name='family_photo')
place('vintage_cabinet_01',3.94,5.96,scale=.82,name='dresser')
# Open crockery shelves on north dining wall; backs and brackets attach them to wall.
for z in (1.78,2.22):
 box('plate_shelf',(1.25,5.97,z-.035),(2.87,6.28,z),wood,.009)
 for x in (1.35,2.74):box('shelf_bracket',(x,6.13,z-.18),(x+.04,6.27,z-.035),metal,.005)
 for x in (1.46,1.79,2.17):
  for j in range(rng.randint(3,6)):dish(x,6.12,z+j*.017,r=.11,mat=cream,name='shelf_crockery')
 cup(2.55,6.12,z,blue)
place('ceramic_vase_04',3.94,5.95,z=top('vintage_cabinet_01',.82),name='dresser_jug')
# South dining wall: entrance door, bench and pictures.
box('entry_door',(3.25,.105,.02),(4.24,.155,2.22),wood,.008)
for x in (3.2,4.24):box('entry_architrave',(x,.10,0),(x+.06,.19,2.3),trim,.006)
box('entry_header',(3.2,.10,2.23),(4.3,.19,2.3),trim,.006)
for x in (3.38,3.81):
 for z,h in ((.19,.65),(.98,1.05)):box('entry_recess',(x,.157,z),(x+.3,.174,z+h),wood,.008)
box('entry_handle',(3.34,.18,1.01),(3.48,.23,1.04),metal,.008)
box('bench_seat',(.55,.22,.42),(2.65,.7,.48),wood,.018)
for x in (.65,2.5):
 for y in (.3,.6):box('bench_leg',(x,y,0),(x+.075,y+.075,.42),wood,.008)
place('wicker_basket_02',.93,.45,z=.48,yaw=8,name='sewing_basket')
place('binder_notebook',1.8,.45,z=.48,only=['closed'],yaw=9,name='home_notebook')
place('hanging_picture_frame_02',1.35,.17,z=1.45,yaw=180,name='dining_art')
place('fancy_picture_frame_01',2.41,.17,z=1.55,yaw=180,scale=.8,name='small_art')
# Sill plants, varied in height and species.
for aid,x,y,z,sc in (('potted_plant_04',-4.62,2.25,1.18,1.1),('potted_plant_02',-4.64,4.27,1.18,.47),('potted_plant_04',4.61,1.78,1.02,1.25),('potted_plant_01',4.63,4.23,1.02,.43),('potted_plant_04',4.61,3.64,1.02,.9)):
 place(aid,x,y,z=z,scale=sc,yaw=rng.uniform(-35,35),name='sill_plant')
# Radiator beneath dining window: connected pipes, brackets and shallow ribs.
for i in range(23):
 y=1.75+i*.107
 box('radiator_fin',(4.48,y,.21),(4.66,y+.075,.81),trim,.022)
for z in (.28,.73):tube('radiator_pipe',[(4.60,1.70,z),(4.60,4.22,z)],.024,trim)
tube('radiator_supply',[(4.59,1.7,.28),(4.59,1.6,.28),(4.59,1.6,.02)],.018,trim)
# Minor floor disorder, all outside the principal aisles.
place('wicker_basket_02',-3.93,1.22,yaw=-16,name='shopping_basket')
place('wooden_broom',-4.56,1.2,yaw=90,name='broom')
box('kitchen_mat',(-3.85,2.7,.002),(-3.25,3.95,.014),cloth,.01)
box('entry_mat',(3.2,.31,.002),(4.26,.92,.014),cloth,.012)
place('rubber_boots',4.45,.48,only=['boots_r_LOD0'],yaw=15,name='boot')
place('rubber_boots',4.41,.84,only=['boots_l_LOD0'],yaw=-9,name='boot')
# Broaden the dining room eastward; preserve the fitted window/radiator grouping.
for ob in list(s.objects):
 if ob.type!='MESH':continue
 east_group=ob.name.startswith(('east_','dining_window','wide_dining_sill','radiator'))
 east_plant=ob.name.startswith('sill_plant') and ob.matrix_world.translation.x>0
 if east_group:
  for v in ob.data.vertices:v.co.x+=.9
 elif east_plant or ob.name.startswith('boot'):ob.location.x+=.9
 # Extend the room's boundary meshes at their eastern ends.
 elif ob.name in ('dining_floor','dining_ceiling','dining_north_paint') or ob.name.startswith(('north_','south_','cornice','dado_cap')):
  for v in ob.data.vertices:
   if v.co.x>4.6:v.co.x+=.9
# Stop the dado rail at the entrance architraves.
for ob in list(s.objects):
 if ob.type=='MESH' and ob.name.startswith('dado_cap') and max(v.co.y for v in ob.data.vertices)<1:
  bpy.data.objects.remove(ob,do_unlink=True)
for a,b in ((.13,3.2),(4.3,5.6)):
 box('south_dado_rail',(a,.14,1.02),(b,.195,1.07),wood,.006)
# Extend the narrow beadboards with the added wall length.
for i in range(9):
 x=4.694+i*.1
 for y in (.112,6.255):box('extended_wainscot',(x,y,.14),(x+.095,y+.03,1.02),trim,.002)
# Pull the western dining chairs in slightly to keep a 1.3 m access aisle.
for ob in s.objects:
 if ob.name.startswith('dining_chair') and ob.location.x<2:ob.location.x+=.18
# Art on the partition returns connects the two spaces without any text.
place('hanging_picture_frame_02',-.14,.72,z=1.39,yaw=-90,scale=.85,name='kitchen_return_art')
place('fancy_picture_frame_02',.14,5.5,z=1.45,yaw=90,scale=.72,name='dining_return_art')
# A towel lies partly on the sink edge and hangs down its front.
box('folded_dishcloth',(-4.12,3.78,.901),(-3.95,4.0,.911),cloth,.003)
box('hanging_dishcloth',(-3.947,3.78,.64),(-3.939,4.0,.906),cloth,.003)
# Visible practical fixtures and daylight through unglazed openings.
world_hdri('bloem_hill_02',1.5,75)
light('AREA',(-4.77,3.33,1.86),1,size=(2.5,1.34),rot=(90,0,-90),portal=True,name='west_window_portal')
light('AREA',(5.67,3.05,1.83),1,size=(3.1,1.63),rot=(90,0,90),portal=True,name='east_window_portal')
for x,y,zh,power in ((-2.5,3.3,2.9,135),(2.55,3.2,3.15,105)):
 cyl('ceiling_rose',x,y,zh-.025,.09,.025,trim)
 tube('pendant_cord',[(x,y,zh-.025),(x,y,zh-.52)],.009,black)
 lathe('enamel_pendant',x,y,zh-.77,[(.28,0),(.28,.015),(.1,.25),(.06,.26)],blue)
 cyl('pendant_diffuser',x,y,zh-.755,.18,.01,cream)
 light('POINT',(x,y,zh-.79),power,col=(1,.78,.52),size=.16,name='warm_pendant')
for x in (-3.6,-1.3):
 box('under_cabinet_fixture',(x-.33,5.92,1.62),(x+.33,6.03,1.65),cream,.005)
 light('AREA',(x,5.96,1.61),18,col=(1,.83,.61),size=(.6,.09),name='worktop_task_light')
anchors=['upper_cabinet_0','upper_cabinet_2','pantry','cookbooks','fridge','sideboard','dresser','entry_door','dining_art','sink_front']
# Opaque correspondence geometry: remove transmission from loaded materials.
for m in bpy.data.materials:
 if m.use_nodes:
  for node in m.node_tree.nodes:
   if node.type=='BSDF_PRINCIPLED' and 'Transmission Weight' in node.inputs:node.inputs['Transmission Weight'].default_value=0
s['mesh_count']=sum(o.type=='MESH' for o in s.objects)
s['scene_round']=3
finish(ROOT/'out'/f'{NAME}.blend',anchors,[-4.48,.25,5.35,6.12],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/NAME,[
 ((-.55,2.15,1.5),(-3.2,5.55,1.25)),
 ((-2.65,4.5,1.5),(-2.6,.35,1.25)),
 ((.65,4.7,1.5),(3.15,2.6,1.12)),
 ((3.85,1.23,1.5),(1.9,5.85,1.35)),
 ((-2.60,4.54,1.5),(-3.16,5.99,1.12)),
 ((1.0,3.2,1.5),(2.55,3.3,.88)),
 ((-2.78,3.35,1.5),(-4.4,3.4,1.04)),
 ],samples=48,threads=16)
