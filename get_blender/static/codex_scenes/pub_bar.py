"""An old local pub, worn oak bar, booth snug and rear barrel store. Seed 481."""
import sys, math, random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(481); s.view_settings.exposure=.3
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
s.render.image_settings.file_format='PNG'; s.render.film_transparent=False
s.render.use_file_extension=True
# Distinct aged palette, metre-based textures.
oak=pbr('Wood095',1.8,tint=(.34,.22,.13),bump=.22)
trim=pbr('Wood092',1.8,tint=(.22,.13,.075),bump=.2)
floor=pbr('WoodFloor051',2.0,tint=(.56,.43,.29),bump=.28)
plaster=pbr('Plaster003',2.2,tint=(.38,.40,.23),bump=.15)
ceiling=pbr('Plaster003',2.5,tint=(.53,.48,.35),bump=.13)
brick=pbr('Bricks106A',1.5,tint=(.58,.45,.32),bump=.3)
stone=pbr('Concrete031',2.,tint=(.44,.41,.34),bump=.3)
leather=pbr('Leather030',.65,tint=(.52,.065,.045),bump=.18)
brass=pbr('Metal048A',.7,tint=(.52,.33,.12),rough=.39,bump=.15)
metal=flat('blackened_iron',(.035,.029,.022),.65,.7)
pewter=flat('aged_pewter',(.32,.34,.32),.32,.8)
cream=flat('cream_ceramic',(.64,.57,.39),.38)
beer=flat('dark_empty_mug_interior',(.028,.019,.01),.7)
cloth=pbr('Fabric061',.45,tint=(.6,.50,.32),bump=.15)
# All generated meshes bake transforms to preserve world texture coordinates.
def bake(o):
 o.data.transform(o.matrix_world);o.matrix_world=Matrix.Identity(4);return o
def cylinder(name,loc,r,depth,mat,rot=None,vertices=32):
 bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=depth,location=loc)
 o=bpy.context.object;o.name=name
 if rot:o.rotation_euler=rot
 o.data.materials.append(mat)
 for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
 return bake(o)
def rod(name,a,b,r,mat):
 a,b=Vector(a),Vector(b);o=cylinder(name,(a+b)/2,r,(b-a).length,mat)
 # cylinder was baked; rebuild oriented local geometry about midpoint
 mid=(a+b)/2;M=Matrix.Translation(mid)@(b-a).to_track_quat('Z','Y').to_matrix().to_4x4()@Matrix.Translation(-mid)
 o.data.transform(M);return o
def torus(name,loc,major,minor,mat,rot=(0,0,0)):
 bpy.ops.mesh.primitive_torus_add(major_radius=major,minor_radius=minor,major_segments=32,minor_segments=8,location=loc,rotation=rot)
 o=bpy.context.object;o.name=name;o.data.materials.append(mat)
 for p in o.data.polygons:p.use_smooth=True
 return bake(o)
def mug(x,y,z,angle=0):
 cylinder('tankard_body',(x,y,z+.075),.047,.15,pewter)
 cylinder('tankard_dark_inset',(x,y,z+.151),.041,.002,beer)
 torus('tankard_lip',(x,y,z+.153),.044,.004,pewter)
 torus('tankard_handle',(x+.062*math.cos(angle),y+.062*math.sin(angle),z+.08),.039,.007,pewter,(math.pi/2,0,angle))
def coaster(x,y,z):cylinder('worn_cork_coaster',(x,y,z+.002),.065,.004,cloth)
def bottle(x,y,z,scale=1):
 v=rng.choice(['champagne','burgundy','bordeaux','alsace'])
 place('wine_bottles_01',x,y,z=z,exact=['wine_bottles_01_'+v],scale=scale,yaw=rng.uniform(-180,180),name='bottles')
def dressed(x,y,z):
 for j in range(rng.randint(2,3)):
  xx=x+rng.uniform(-.36,.36); yy=y+rng.uniform(-.18,.18)
  coaster(xx,yy,z);mug(xx,yy,z+.004,rng.uniform(0,6.28))
 place('wooden_bowl_02',x+.3,y+.08,z=z,name='snack_bowl')
 box('folded_linen',(x-.36,y+.14,z),(x-.19,y+.26,z+.015),cloth,.005)
# L-shaped footprint: public room 10 x 8 m, store 5 x 4 m behind its east half.
box('pub_floor',(-.15,-.15,-.13),(10.15,8.15,0),floor)
box('store_floor',(5,8,-.13),(10.15,12.15,0),stone)
box('pub_ceiling',(-.15,-.15,3.08),(10.15,8.15,3.25),ceiling)
box('store_ceiling',(5,8,2.76),(10.15,12.15,2.95),ceiling)
wall('front',(0,0),(10,0),3.08,.24,plaster,[(.8,2.5,.85,2.5),(4.3,6.4,.85,2.5)],base=trim,frame=trim)
wall('west',(0,0),(0,8),3.08,.24,plaster,base=trim)
wall('east',(10,0),(10,12),3.08,.24,plaster,base=trim)
wall('back',(0,8),(10,8),3.08,.24,plaster,[(7.65,9.25,0,2.36)],base=trim,frame=trim)
wall('store_west',(5,8),(5,12),2.76,.24,brick,base=trim)
wall('store_back',(5,12),(10,12),2.76,.24,brick,[(2.25,3.6,1.75,2.48)],frame=trim)
for a,b in ((.8,2.5),(4.3,6.4)):
 mullions('front_window',(a,0),(b,0),.85,2.5,trim,3,3)
 light('AREA',((a+b)/2,.02,1.67),1,size=(b-a,1.65),rot=(90,0,0),portal=True)
mullions('store_window',(7.25,12),(8.6,12),1.75,2.48,metal,3,1)
light('AREA',(7.9,11.98,2.1),1,size=(1.35,.73),rot=(-90,0,0),portal=True)
world_hdri('beach_parking',.32,135)
# Panelled walls with recessed infills and rails.
for side in ['west','east']:
 x=.14 if side=='west' else 9.80
 for j in range(13):
  y=.18+j*.59
  box('wall_panel_'+side,(x,y,.17),(x+.06,y+.54,1.14),oak,.008)
  box('panel_stile_'+side,(x-.012,y,.14),(x+.085,y+.035,1.19),trim,.004)
 for z in (.13,1.14):box('dado_rail_'+side,(x-.025,.13,z),(x+.10,7.87,z+.065),trim,.008)
for x0,x1 in ((.15,.72),(2.58,4.22),(6.48,9.87)):
 for z in (.14,1.13):box('front_rail',(x0,.13,z),(x1,.22,z+.07),trim,.006)
 box('front_panelling',(x0,.14,.2),(x1,.19,1.13),oak)
for y in (1.0,3.45,5.95,7.85):
 box('heavy_crossbeam',(.12,y-.12,2.83),(9.88,y+.12,3.08),trim,.025)
 for x in (.15,9.65):box('beam_corbel',(x,y-.17,2.55),(x+.2,y+.17,2.88),oak,.035)
for x in (2.7,5.4,8.1):box('ceiling_joist',(x-.045,.1,3.00),(x+.045,7.9,3.08),oak,.008)
def shift_new(before,delta):
 for o in set(bpy.context.scene.objects)-before:
  if o.type=='MESH':
   o.data=o.data.copy();o.data.transform(Matrix.Translation(delta)@o.matrix_world);o.matrix_world=Matrix.Identity(4)
# Long bar, with 1.46 m service aisle and a 1.4 m east access.
bar_before=set(bpy.context.scene.objects)
box('bar_carcass',(.8,6.05,0),(6.45,6.85,1.04),trim,.02)
box('bar_counter',(.68,5.92,1.04),(6.58,6.98,1.13),oak,.045)
for j in range(8):
 x=.86+j*.70
 box('bar_panels',(x,6.015,.17),(x+.62,6.045,.94),oak,.012)
 for z in (.16,.92):box('bar_moulding',(x,5.99,z),(x+.62,6.035,z+.035),brass,.006)
 for xx in (x,x+.59):box('bar_moulding',(xx,5.99,.19),(xx+.03,6.035,.92),trim,.005)
rod('brass_footrail',(.85,5.7,.21),(6.35,5.7,.21),.027,brass)
for x in (1.05,2.6,4.2,5.8,6.25):rod('footrail_support',(x,6.04,.24),(x,5.7,.21),.021,brass)
for i,x in enumerate((1.05,2.1,3.2,4.28,5.3,6.2)):
 place('bar_chair_round_01',x,5.27+rng.uniform(-.13,.12),yaw=rng.uniform(-17,17),name='bar_stools')
shift_new(bar_before,(0,-1.1,0))
# Cabinet shelving: individual named bays are compact revisit anchors.
for k,(a,b) in enumerate(((.65,2.65),(2.73,4.73),(4.81,7.15))):
 pre='backbar_'+str(k)
 box(pre+'_back',(a,7.78,.78),(b,7.87,2.65),oak,.008)
 for x in (a,b-.075):box(pre+'_stile',(x,7.38,0),(x+.075,7.81,2.72),trim,.01)
 box(pre+'_cabinet',(a,7.34,0),(b,7.79,.85),oak,.012)
 for x in (a+.08,(a+b)/2+.03):
  box(pre+'_door',(x,7.31,.11),(x+(b-a)/2-.14,7.35,.77),trim,.01)
  cylinder('cabinet_knob',(x+.13,7.285,.56),.018,.025,brass,(math.pi/2,0,0))
 for lv in (.86,1.39,1.93,2.49):
  box(pre+'_shelf',(a-.025,7.34,lv-.045),(b+.025,7.83,lv),oak,.008)
  if lv<2.4:
   for row in range(2):
    for j in range(int((b-a-.22)/.16)):
     if rng.random()<.13:continue
     bottle(a+.14+j*.16+rng.uniform(-.015,.015),7.47+row*.18,lv,rng.uniform(.88,1.08))
  else:
   for j in range(3):place('carved_wooden_plate',a+.3+j*.55,7.56,z=lv,name='stored_platters')
# Taps, drip tray and everyday bar clutter.
bar_before=set(bpy.context.scene.objects)
box('drip_tray',(2.72,6.27,1.13),(4.20,6.62,1.16),metal,.012)
for x in (2.92,3.37,3.85):
 rod('beer_tap_column',(x,6.48,1.16),(x,6.48,1.62),.035,brass)
 rod('beer_tap_spout',(x,6.48,1.48),(x,6.25,1.48),.023,brass)
 rod('beer_tap_nozzle',(x,6.25,1.48),(x,6.25,1.41),.02,brass)
 rod('tap_handle',(x,6.48,1.58),(x,6.43,1.79),.025,trim)
for j in range(17):box('tray_slats',(2.75+j*.083,6.29,1.16),(2.77+j*.083,6.59,1.17),pewter,.002)
place('CashRegister_01',6.15,6.55,z=1.13,scale=.73,yaw=5,name='register')
for x,y in ((1.1,6.22),(1.6,6.48),(4.6,6.24),(5.05,6.56),(5.65,6.17)):
 coaster(x,y,1.13);mug(x,y,1.134,rng.random()*6.28)
for x in (1.9,2.12,4.8,5.1):bottle(x,6.75,1.13,rng.uniform(.86,1.0))
place('metal_jug',4.42,6.66,z=1.13,name='bar_jug')
box('bar_towel',(5.55,6.52,1.13),(5.95,6.85,1.145),cloth,.008)
shift_new(bar_before,(0,-1.1,0))
# Burgundy upholstered booth alcoves along the east wall.
for i,y in enumerate((1.50,3.50,5.50)):
 pre='booth_'+str(i)
 for by in (y-.75,y+.75):
  box(pre+'_base',(8.02,by-.26,.04),(9.78,by+.26,.38),trim,.025)
  box(pre+'_cushion',(8.04,by-.27,.38),(9.76,by+.27,.49),leather,.065)
  backy=by-.25 if by<y else by+.16
  box(pre+'_back',(7.98,backy,.43),(9.8,backy+.10,1.31),trim,.025)
  for q in range(5):
   x=8.04+q*.34
   box(pre+'_upholstery',(x,backy-.025,.54),(x+.325,backy+.125,1.25),leather,.04)
  box(pre+'_cap',(7.96,backy-.035,1.30),(9.82,backy+.135,1.35),oak,.022)
 box(pre+'_table',(8.20,y-.39,.74),(9.59,y+.39,.81),oak,.03)
 for x in (8.47,9.35):
  cylinder('booth_table_leg',(x,y,.37),.055,.74,metal)
  box('booth_table_foot',(x-.15,y-.24,.015),(x+.15,y+.24,.055),metal,.02)
 dressed(8.87,y,.81)
 place(('hanging_picture_frame_02','fancy_picture_frame_01','fancy_picture_frame_02')[i],9.84,y,z=(1.50,1.50,1.40)[i],yaw=-90,scale=(.95,1.15,.92)[i],name='booth_art')
# Dart corner and irregular cluster of paintings, no text signs.
box('dart_surround',(.13,2.73,1.19),(.23,3.75,2.27),trim,.02)
place('dartboard',.263,3.24,z=1.505,yaw=90,name='dartboard')
# Three static darts embedded at the target face.
for y,z in ((3.19,1.77),(3.28,1.81),(3.31,1.66)):
 rod('dart_shaft',(.29,y,z),(.43,y+.015,z+.02),.003,pewter)
 box('dart_flight',(.415,y-.008,z+.005),(.45,y+.033,z+.047),leather,.002)
box('oche_line',(2.62,2.65,.001),(2.65,3.85,.008),trim)
for aid,y,z,sc in [('fancy_picture_frame_02',1.03,1.40,.9),('hanging_picture_frame_03',2.06,1.65,1),('fancy_picture_frame_01',4.45,1.45,1.2),('hanging_picture_frame_02',5.55,1.85,.9),('fancy_picture_frame_02',6.85,1.43,1)]:
 place(aid,.22,y,z=z,yaw=90,scale=sc,skip=['glass'],name='west_gallery')
# Front corner table and bench provide a snug, leave main aisle clear.
place('round_wooden_table_02',2.0,1.35,name='snug_table');dressed(2.,1.35,.75)
place('dining_chair_02',1.17,1.32,yaw=90,name='snug_chair')
place('dining_chair_02',2.58,.64,yaw=-40,name='snug_chair')
place('painted_wooden_bench',3.35,.43,yaw=180,name='front_bench')
# A second well-used table breaks up the open front bay, with uneven chairs.
place('round_wooden_table_02',4.7,1.85,name='front_table');dressed(4.7,1.85,.75)
place('dining_chair_02',4.0,1.48,yaw=118,name='front_chair')
place('dining_chair_02',5.38,2.34,yaw=-61,name='front_chair')
place('wine_bottles_01',4.65,1.85,z=.75,exact=['wine_bottles_01_bordeaux'],name='table_bottle')
place('wooden_crate_01',3.4,.36,scale=.65,name='under_bench_crate')
# Closed entrance at front, with panels, hardware and worn threshold.
box('entry_door',(7.04,.125,.025),(8.22,.20,2.45),trim,.012)
for x in (7.12,7.66):
 for z in (.19,1.15):box('entry_door_panel',(x,.20,z),(x+.47,.24,z+.84),oak,.014)
for x in (6.96,8.22):box('entry_frame',(x,.1,0),(x+.08,.28,2.55),oak,.008)
box('entry_header',(6.96,.1,2.47),(8.30,.28,2.55),oak,.008)
rod('entry_handle',(8.05,.29,.96),(8.05,.29,1.14),.018,brass)
box('entry_mat',(6.82,.32,.001),(8.38,1.15,.015),pbr('Carpet012',1.6,tint=(.3,.22,.12),bump=.15))
# Store: barrel bank to west, slatted stock shelving east and uneven crates at rear.
for i,(x,y) in enumerate(((5.65,8.77),(5.67,9.67),(5.63,10.58),(5.64,11.48),(6.53,11.49))):
 place('wine_barrel_01',x,y,yaw=rng.uniform(-25,25),name='barrel_'+str(i))
 if i in (1,3):place('wine_barrel_01',x,y,z=top('wine_barrel_01'),scale=.82,yaw=20,name='stacked_barrel_'+str(i))
for i,y in enumerate((8.96,10.43)):
 pre='stock_shelf_'+str(i)
 for xx in (9.23,9.77):
  for yy in (y-.60,y+.60):box(pre+'_post',(xx-.035,yy-.035,0),(xx+.035,yy+.035,2.35),oak,.006)
 for z in (.15,.68,1.21,1.74,2.27):
  box(pre+'_board',(9.19,y-.64,z-.055),(9.82,y+.64,z),oak,.006)
  for j in range(2):
   yy=y-.31+j*.6
   if z<1.4:place('plastic_crate_02',9.5,yy,z=z,yaw=90+rng.uniform(-4,4),name='beverage_crate')
   else:
    for k in range(4):bottle(9.32+(k%2)*.24,yy-.16+(k//2)*.25,z,rng.uniform(.88,1.03))
for x,y,n in ((7.05,11.55,3),(8.06,11.53,2),(8.99,11.56,2)):
 z=0
 for j in range(n):
  place('wooden_crate_01',x+rng.uniform(-.035,.035),y,z=z,yaw=rng.uniform(-7,7),name='stacked_crates');z+=top('wooden_crate_01')
place('plastic_crate_01',8.9,8.57,yaw=12,name='returned_crate')
# A fixed maintenance shelf and cleaning supplies on the rear partition.
box('store_utility_shelf',(5.22,8.17,1.32),(7.20,8.5,1.38),oak,.008)
for x in (5.4,6.9):box('utility_bracket',(x,8.17,1.05),(x+.06,8.45,1.32),metal)
for x in (5.45,5.62,5.85):place('multi_cleaner_bottle',x,8.34,z=1.38,yaw=rng.uniform(-12,12),name='cleaning_stock')
place('metal_jug',6.65,8.34,z=1.38,name='store_jug')
# Visible warm pendants, with practical sources under opaque shades.
glow=flat('warm_bulb',(.85,.53,.20),emit=(1,.57,.22),strength=3)
def pendant(x,y,ceiling_z,power,scale=.65):
 h=top('hanging_industrial_lamp',scale)
 place('hanging_industrial_lamp',x,y,z=ceiling_z-h,scale=scale,name='pendant')
 cylinder('bulb_diffuser',(x,y,ceiling_z-h+.025),.10,.035,glow)
 light('POINT',(x,y,ceiling_z-h-.035),power,col=(1,.64,.33),size=.16,name='warm_pendant')
for x in (1.65,3.8,6.0):pendant(x,5.35,3.08,105,.57)
for x,y in ((2.5,2.0),(5.8,3.4)):pendant(x,y,3.08,85,.53)
pendant(7.65,9.95,2.76,95,.47)
for y in (1.5,3.5,5.5):
 place('industrial_wall_lamp',9.76,y,z=2.18,yaw=-90,name='booth_sconce')
 light('POINT',(9.54,y,2.39),34,col=(1,.62,.32),size=.15,name='booth_light')
for y in (3.24,6.2):
 place('industrial_wall_lamp',.23,y,z=2.32,yaw=90,name='west_sconce')
 light('POINT',(.43,y,2.52),40,col=(1,.68,.39),size=.15,name='gallery_light')
# Small non-obstructing disorder around the furniture.
place('plastic_crate_03',.46,7.31,yaw=-6,name='bar_returns')
for j in range(5):bottle(.38+(j%2)*.13,7.2+(j//2)*.1,.07,.82)
box('linen_on_crate',(8.75,8.48,.26),(8.99,8.66,.275),cloth,.01)
# No transmissive or mirror materials; small bottle geometry stays opaque.
for m in bpy.data.materials:
 if m.use_nodes:
  for n in m.node_tree.nodes:
   if n.type=='BSDF_PRINCIPLED':
    if m.name.startswith('wine_bottles_01_glass'):
     # The source transmission mask separates the bottle from its paper labels.
     color=n.inputs['Base Color'];trans=n.inputs['Transmission Weight']
     tintnode=m.node_tree.nodes.new('ShaderNodeMixRGB');tintnode.blend_type='MIX'
     tintnode.inputs[2].default_value=(*rng.choice([(.035,.065,.014),(.085,.032,.008),(.018,.045,.026)]),1)
     if color.links:m.node_tree.links.new(color.links[0].from_socket,tintnode.inputs[1])
     else:tintnode.inputs[1].default_value=color.default_value
     if trans.links:m.node_tree.links.new(trans.links[0].from_socket,tintnode.inputs[0])
     else:tintnode.inputs[0].default_value=.88
     m.node_tree.links.new(tintnode.outputs[0],color)
    if 'Transmission Weight' in n.inputs:
     for l in list(n.inputs['Transmission Weight'].links):m.node_tree.links.remove(l)
     n.inputs['Transmission Weight'].default_value=0
# Avoid automatic .blend backup outside the requested deliverable set.
s.render.threads=16;bpy.context.preferences.filepaths.save_version=0;bpy.context.preferences.filepaths.file_preview_type='NONE'
anchors=['backbar_0','backbar_1','backbar_2','bar_panels','booth_0','booth_1','booth_2','dartboard','west_gallery','entry_door','barrel_1','stacked_barrel_1','stock_shelf_0','stock_shelf_1','stacked_crates']
finish(ROOT/'out'/'pub_bar.blend',anchors,[.35,.35,9.65,11.65],dict(kind='interior',floor_max=.12))
print('MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
preview(ROOT/'previews'/'pub_bar',[
 ((1.5,2.4,1.5),(5.0,5.6,1.35)),
 ((5.9,4.1,1.5),(9.2,3.55,1.3)),
 ((6.95,4.1,1.5),(2.,1.3,1.35)),
 ((8.35,8.85,1.5),(6.7,11.3,1.25)),
 ((3.65,3.35,1.5),(3.45,5.7,1.4)),
 ((1.75,3.24,1.5),(.12,3.24,1.65)),
 ((7.6,10.1,1.5),(9.6,10.5,1.3)),
 ((6.98,6.15,1.5),(3.5,7.25,1.35)),
],samples=48,threads=16)
