"""Small-town post office: public hall, open service hatches, working sorting room."""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(4217)
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
s.view_settings.exposure=.35
bpy.context.preferences.filepaths.file_preview_type='NONE'
s.render.image_settings.file_format='PNG'
s.render.film_transparent=False
s.render.use_file_extension=True
s.render.use_overwrite=True
s.render.resolution_x=768; s.render.resolution_y=432
s.render.image_settings.color_mode='RGB'
s.render.image_settings.color_depth='8'
s.render.use_persistent_data=True
s.render.fps=16
s.render.engine='CYCLES'
s.cycles.use_denoising=True
s.render.threads=16
bpy.context.preferences.filepaths.save_version=0
# All measured catalogue models use their native dimensions unless a scale is stated.
plaster=pbr('Plaster007',2.3,tint=(.78,.65,.43),bump=.16)
# A thin ochre paint wash softens the scanned plaster staining.
nt=plaster.node_tree; bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
source=bs.inputs['Base Color'].links[0].from_socket
wash=nt.nodes.new('ShaderNodeMixRGB');wash.blend_type='MIX';wash.inputs[0].default_value=.58
wash.inputs[2].default_value=(.52,.43,.29,1)
nt.links.new(source,wash.inputs[1]);nt.links.new(wash.outputs[0],bs.inputs['Base Color'])
backpaint=pbr('PaintedPlaster017',2.1,tint=(.70,.76,.68),bump=.18)
ceiling=pbr('Plaster002',2.7,tint=(.79,.77,.68),bump=.12)
terrazzo=pbr('Terrazzo013',.65,tint=(.69,.66,.56),bump=.2)
floorwood=pbr('WoodFloor051',2.0,tint=(.68,.61,.48),bump=.22)
wood=pbr('Wood095',1.8,tint=(.48,.32,.17),bump=.22)
green=pbr('Wood094',1.9,tint=(.20,.32,.26),bump=.18)
lightwood=pbr('Wood066',1.7,tint=(.68,.53,.33),bump=.18)
metal=pbr('Metal046B',.8,tint=(.45,.46,.42),bump=.14)
krafts=[pbr('Paper005',.65,tint=c,bump=.2) for c in ((.70,.48,.27),(.49,.32,.16),(.78,.60,.38),(.58,.43,.29))]
white=flat('aged cream paper',(.69,.66,.55),.84)
papers=[white,flat('buff envelopes',(.58,.46,.29),.9),flat('pale blue envelopes',(.43,.52,.55),.9)]
black=flat('rubber and dark recess',(.018,.024,.021),.72)
brass=flat('tarnished brass',(.30,.23,.11),.42,.72)
steel=flat('painted steel frames',(.105,.135,.12),.48,.5)
tape=flat('brown packing tape',(.34,.21,.095),.44)
ink=flat('faded ink',(.16,.20,.22),.85)
red=flat('muted postal red',(.31,.055,.027),.65)
lightmat=flat('fluorescent diffuser',(.83,.85,.80),.5,emit=(.78,.89,1),strength=3.5)
# A box may rotate, but bake its vertices so all PBR projection stays in world metres.
def rb(name,x,y,z,w,d,h,mat,yaw=0,bev=.003):
 o=box(name,(x-w/2,y-d/2,z),(x+w/2,y+d/2,z+h),mat,bev)
 if yaw:
  M=Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation((-x,-y,0))
  o.data.transform(M)
 return o

def cyl(name,loc,r,depth,mat,rot=(0,0,0),vertices=24):
 bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=depth,location=loc,rotation=tuple(math.radians(v) for v in rot))
 o=bpy.context.object;o.name=name;o.data.materials.append(mat)
 o.data.transform(o.matrix_world);o.matrix_world=Matrix.Identity(4)
 be=o.modifiers.new('rounded metal edge','BEVEL');be.width=.002;be.segments=2
 return o

def parcel(x,y,z,w=.38,d=.30,h=.23,yaw=0,name='wrapped_parcel'):
 mat=rng.choice(krafts)
 obs=[rb(name,x,y,z,w,d,h,mat,0,.009)]
 obs.append(rb(name+'_top_seam',x,y,z+h,.043,d,.0013,tape,0,.0003))
 obs.append(rb(name+'_front_tape',x,y-d/2-.0008,z,.043,.0015,h,tape,0,.0003))
 obs.append(rb(name+'_back_tape',x,y+d/2+.0008,z,.043,.0015,h,tape,0,.0003))
 obs.append(rb(name+'_label',x+w*.23,y-d*.12,z+h+.0015,w*.26,d*.34,.001,white,0,.0001))
 # Tiny nonverbal marks suggest sorting ink without a textual sign.
 if rng.random()<.42:
  obs.append(rb(name+'_front_label',x-w*.22,y-d/2-.0019,z+h*.43,w*.29,.0015,h*.35,white,0,.0002))
 obs.append(rb(name+'_stamp',x+w*.26,y+d*.005,z+h+.0026,w*.07,d*.055,.0005,ink,0,0))
 if yaw:
  M=Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation((-x,-y,0))
  for ob in obs:ob.data.transform(M)
 return z+h+.003

def letters(x,y,z,n=7,w=.24,d=.13,yaw=0,name='letter_bundle'):
 for j in range(n):
  a=yaw+rng.uniform(-3,3); xx=x+rng.uniform(-.008,.008);yy=y+rng.uniform(-.008,.008)
  rb(name,xx,yy,z+j*.0024,w*rng.uniform(.93,1),d,.0023,rng.choice(papers),a,.0003)
 return z+n*.0024

def tray(x,y,z,name='sorting_tray'):
 rb(name,x,y,z,.37,.28,.018,steel)
 rb(name,x-.18,y,z,.012,.28,.055,steel)
 rb(name,x+.18,y,z,.012,.28,.055,steel)
 rb(name,x,y+.134,z,.36,.012,.055,steel)
 letters(x,y,z+.018,rng.randint(7,14),.27,.17,yaw=rng.uniform(-4,4))

# The 10 by 10.4 m footprint has a taller public hall and a lower rear annex.
box('public terrazzo',(-5,0,-.14),(5,4.8,0),terrazzo)
box('sorting floor',(-5,4.8,-.14),(5,10.4,0),floorwood)
box('public ceiling',(-5.15,-.15,3.65),(5.15,4.9,3.82),ceiling)
box('sorting ceiling',(-5.15,4.8,3.10),(5.15,10.55,3.28),ceiling)
wall('front',(-5,0),(5,0),3.65,.24,plaster,[(.7,3.0,.95,2.95),(4.1,5.5,0,2.65),(6.5,9.4,.95,2.95)],base=green,frame=green)
wall('west',(-5,0),(-5,10.4),3.65,.24,plaster,base=green)
wall('east',(5,0),(5,10.4),3.65,.24,plaster,[(5.7,8.1,1.35,2.75)],base=green,frame=green)
wall('rear',(-5,10.4),(5,10.4),3.1,.24,backpaint,[(.7,3.4,2.35,2.90),(7.6,9.1,0,2.45)],base=green,frame=green)
# Woodwork on all four sides, with uninterrupted wall runs avoiding the openings.
for nm,x in (('west dado',-4.865),('east dado',4.865)):
 box(nm,(x-.018,.14,.14),(x+.018,4.70,1.05),green)
 box(nm+' rail',(x-.035,.14,1.05),(x+.035,4.70,1.10),wood)
for x0,x1 in ((-4.87,-.97),(.57,4.87)):
 box('front dado',(x0,.125,.14),(x1,.15,.90),green)
 box('front dado cap',(x0,.12,.9),(x1,.18,.95),wood)
for y in (.55,1.3,2.10,2.90,3.7,4.5):
 for x in (-4.83,4.83):rb('dado stile',x,y,.14,.04,.045,.89,wood)
# Opaque paneled entrance and rear dispatch door.
def door(name,x,y,w,h,mat):
 rb(name,x,y,0,w,.075,h,mat,bev=.006)
 for z,hh in ((.2,.72),(1.05,1.22)):
  for xx in (x-w*.245,x+w*.245):rb(name+'_panel',xx,y+.045,z,w*.40,.026,hh,wood,bev=.009)
 rb(name+'_kickplate',x,y+.057,.05,w-.16,.018,.18,metal)
 rb(name+'_handle',x+w*.35,y+.10,.98,.035,.045,.18,brass)
door('entrance_door',-.2,.035,1.36,2.62,green)
door('dispatch_door',3.35,10.25,1.46,2.42,green)
# rear door front detailing faces the interior
for ob in list(s.objects):
 if ob.name.startswith('dispatch_door_'):
  for v in ob.data.vertices:v.co.y=20.5-v.co.y
for a,b in ((-4.3,-2.),(1.5,4.4)):
 mullions('front window',(a,0),(b,0),.95,2.95,green,3,2,w=.047,d=.07)
 light('AREA',((a+b)/2,.01,1.95),1,size=(b-a,2.),rot=(90,0,0),portal=True,name='daylight portal')
mullions('sorting side window',(5,5.7),(5,8.1),1.35,2.75,green,3,2,w=.045,d=.07)
light('AREA',(4.98,6.9,2.05),1,size=(2.4,1.4),rot=(90,0,-90),portal=True,name='side daylight portal')
mullions('clerestory',(-4.3,10.4),(-1.6,10.4),2.35,2.9,green,3,1)
light('AREA',(-2.95,10.38,2.62),1,size=(2.7,.55),rot=(-90,0,0),portal=True,name='rear daylight portal')
world_hdri('autumn_hilly_field',1.05,115)
# Framed service partition. The public passages stop at a 2.2 m side opening.
wall('service partition',(-5,4.8),(5,4.8),3.65,.15,green,[(.55,2.85,1.09,2.35),(3.35,5.65,1.09,2.35),(7.25,9.45,0,2.55)],base=wood,frame=wood)
# Counter front is individually framed, worn timber, with two working positions.
box('counter_body',(-4.7,4.14,0),(1.85,4.78,1.015),green,.012)
box('counter_top',(-4.8,3.99,1.015),(1.94,5.02,1.09),wood,.022)
for i in range(8):
 x=-4.63+i*.80
 rb('counter_panel',x+.34,4.117,.18,.66,.025,.68,green,bev=.008)
 rb('counter_stile',x,4.09,.10,.044,.05,.87,wood)
box('counter_bottom_rail',(-4.70,4.075,.12),(1.85,4.115,.19),wood,.005)
box('counter_top_rail',(-4.70,4.075,.88),(1.85,4.115,.95),wood,.005)
# Header rails, cornice and substantial exposed roof structure.
for y in (.24,4.62):
 box('public cornice',(-4.87,y-.04,3.40),(4.87,y+.04,3.49),wood,.008)
for x in (-4.85,4.85):box('side cornice',(x-.04,.14,3.4),(x+.04,4.69,3.49),wood,.008)
for y in (5.12,7.65,10.15):
 box('sorting ceiling beam',(-4.88,y-.09,2.88),(4.88,y+.09,3.1),wood,.012)
for x in (-3.9,-1.4,1.2,3.75):box('ceiling joist',(x-.045,4.95,3.015),(x+.045,10.25,3.10),wood,.004)
# Public private-mail boxes on the west wall: varied dark brass doors, no numbers.
box('mailbox_bank_back',(-4.88,.55,.56),(-4.56,2.8,2.15),wood,.012)
mailcols=[flat('old brass box '+str(i),(.20+i*.016,.16+i*.013,.085+i*.007),.54,.62) for i in range(5)]
for row in range(5):
 for col in range(7):
  y=.59+col*.312;z=.60+row*.30
  box('mailbox_door',(-4.55,y,z),(-4.515,y+.282,z+.268),rng.choice(mailcols),.006)
  box('mailbox_slot',(-4.509,y+.045,z+.19),(-4.504,y+.232,z+.207),black,.002)
  cyl('mailbox_keyhole',(-4.501,y+.224,z+.07),.015,.008,brass,rot=(0,90,0),vertices=12)
  box('mailbox_key_slit',(-4.495,y+.222,z+.064),(-4.491,y+.226,z+.076),black)
# Waiting benches and writing ledge face the free public floor.
place('painted_wooden_bench',-4.49,3.55,yaw=90,scale=1.1,name='waiting_bench_west')
place('painted_wooden_bench',3.02,.53,yaw=180,scale=1.3,name='waiting_bench_front')
# An unattended small parcel is on the bench seat; native seat height checked on build.
# public wrapping / form-writing ledge, wall mounted at east
box('writing_ledge',(4.25,1.65,.97),(4.86,3.66,1.025),wood,.012)
for y in (1.86,3.39):
 rb('writing_ledge_leg',4.6,y,0,.065,.065,.97,green)
 box('ledge_bracket',(4.32,y-.025,.83),(4.85,y+.025,.88),steel)
place('office_notepads',4.52,2.13,z=1.025,exact=['office_notepads_a4_stack'],yaw=90,name='public_forms')
place('stationery_supplies',4.53,2.72,z=1.025,yaw=90,name='public_pencils')
tray(4.52,3.35,1.025,'public_form_tray')
place('potted_plant_02',1.15,.55,scale=.85,name='window_plant')
# A small incoming parcel left beside the bench, and extra envelope bundles.
parcel(3.98,.48,0,.43,.38,.31,-8,'waiting_parcel')
letters(4.54,1.80,1.025,8,.28,.19,3,'spare_forms')
# Hand-in post cabinet beside the side passage, deliberately opaque slot.
rb('posting_cabinet',1.48,4.48,0,.70,.59,1.82,green,bev=.016)
rb('posting_cabinet_door',1.48,4.175,.18,.55,.025,1.04,wood,bev=.006)
rb('posting_cabinet_slot',1.48,4.174,1.48,.49,.020,.07,black,bev=.006)
rb('posting_cabinet_lip',1.48,4.13,1.47,.53,.09,.026,brass)
cyl('posting_cabinet_lock',(1.69,4.149,.92),.023,.012,brass,rot=(90,0,0))
place('wall_clock',-1.83,4.69,z=2.60,scale=1.5,name='public_clock')
# Desktop details. A real cash register faces the clerk behind the hatch.
place('CashRegister_01',-3.75,4.60,z=1.09,scale=.70,yaw=180,name='cash_register')
place('binder_notebook',-2.70,4.34,z=1.09,exact=['binder_notebook_closed'],yaw=-7,name='counter_ledger')
place('stationery_supplies',-2.20,4.63,z=1.09,yaw=17,name='clerk_pens')
tray(-3.0,4.73,1.09,'counter_letter_tray')
parcel(-.72,4.42,1.09,.43,.34,.25,6,'counter_parcel')
letters(.09,4.31,1.09,9,yaw=-9)
# Mechanical parcel scale: opaque enamel base, metal platform, small dial.
rb('weighing_scale',.22,4.72,1.09,.45,.34,.16,green,bev=.025)
rb('weighing_scale_platform',.22,4.72,1.255,.51,.39,.028,metal,bev=.012)
cyl('scale_dial',(.22,4.541,1.18),.065,.012,white,rot=(90,0,0),vertices=32)
rb('scale_needle',.22,4.530,1.18,.004,.003,.048,black,yaw=0,bev=0)
# A stamp with grip and an ink pad on the first position.
rb('ink_pad',-3.42,4.20,1.09,.13,.09,.025,black)
rb('rubber_stamp_base',-3.20,4.25,1.09,.07,.045,.022,wood)
cyl('rubber_stamp_handle',(-3.20,4.25,1.14),.019,.06,black)
# Rear sorting furniture: the main desk leaves a 1.7 m aisle along either side.
place('metal_office_desk',-.75,7.30,scale=1.20,name='sorting_table')
desktop=top('metal_office_desk',1.2)
place('metal_stool_02',-.54,8.30,yaw=12,name='sorter_stool')
place('WoodenTable_03',4.48,8.75,yaw=-90,name='dispatch_table')
dispatchtop=top('WoodenTable_03')
place('office_notepads',4.47,8.90,z=dispatchtop,exact=['office_notepads_a4_stack'],yaw=90,name='dispatch_forms')
parcel(4.46,8.35,dispatchtop,.34,.32,.24,-5,'dispatch_parcel')
place('binder_notebook',4.47,9.18,z=dispatchtop,exact=['binder_notebook_closed'],yaw=90,name='dispatch_ledger')
for x,y,w,d,h in ((-1.5,7.28,.48,.37,.30),(-.89,7.48,.39,.30,.19),(.12,7.40,.40,.40,.34)):
 parcel(x,y,desktop,w,d,h,rng.uniform(-8,8),'sorting_parcel')
tray(-.78,7.02,desktop,'active_letter_tray')
place('stationery_supplies',-.25,7.13,z=desktop,yaw=-10,name='sorting_pencils')
place('office_notepads',.15,7.02,z=desktop,exact=['office_notepads_note_stack'],yaw=13,name='sorting_notes')
place('cardboard_box_01',-1.30,7.24,z=0,scale=.9,yaw=-6,name='underdesk_box')
# Three measured real shelving units against north wall, filled at raycast board heights.
for i,x in enumerate((-3.9,-2.58,-1.23)):
 name='parcel_rack_'+str(i)
 place('steel_frame_shelves_01',x,9.97,name=name)
 levels=sorted(shelf_levels(x,9.97,2.23,minz=.06))
 print('RACK_LEVELS',i,levels,flush=True)
 for lev in levels:
  for j in range(2):
   xx=x+(j-.5)*.45; yy=9.97+rng.uniform(-.025,.025)
   w=rng.uniform(.29,.39);d=rng.uniform(.28,.38);h=rng.uniform(.16,.27)
   if rng.random()<.34:
    sc=min(.73,d/.52,h/.34)
    place('cardboard_box_01',xx,yy,z=lev,scale=sc,yaw=rng.uniform(-5,5),name=name+'_stock')
   else:parcel(xx,yy,lev,w,d,h,rng.uniform(-5,5),name+'_stock')
place('drawer_cabinet',.23,10.0,name='archive_cabinet')
place('painted_wooden_cabinet_02',1.63,9.91,scale=.85,name='supply_cupboard')
# Dress the actual internal shelves, rather than placing things on the top rail.
for xx,yy,ww,zz,prefix in ((.23,10.,.82,1.95,'archive_cabinet'),(1.63,9.91,.56,2.25,'supply_cupboard')):
 levels=sorted(shelf_levels(xx,yy,zz,minz=.70,gap=.20))
 print('CABINET_LEVELS',prefix,levels,flush=True)
 for li,lev in enumerate(levels):
  if lev>zz-.09 or (prefix=='supply_cupboard' and lev<.9):continue
  parcel(xx-ww*.20,yy,lev,ww*.43,.28,.16+rng.random()*.04,rng.uniform(-5,5),prefix+'_packet')
  letters(xx+ww*.26,yy,lev,rng.randint(12,28),ww*.34,.22,rng.uniform(-5,5),prefix+'_letters')

# The upper part of the blue cupboard is recessed, so probe its shallower shelves.
upper_levels=sorted(shelf_levels(1.63,10.13,2.12,minz=1.15,gap=.16))
print('UPPER_CUPBOARD_LEVELS',upper_levels,flush=True)
for lev in upper_levels:
 if lev<1.95:parcel(1.48,10.13,lev,.25,.16,.13,-2,'supply_cupboard_upper_packet')
 letters(1.80,10.13,lev,14,.21,.16,3,'supply_cupboard_upper_mail')
# Pigeonholes face the central room on the west wall, with low cupboards beneath.
box('sorting_cubbies_back',(-4.87,5.6,.15),(-4.79,9.39,2.25),wood,.005)
box('sorting_cubbies_lower',(-4.79,5.6,.15),(-4.26,9.39,.81),green,.008)
for j in range(6):
 y=5.65+j*.62
 box('sorting_cubbies_door',(-4.245,y,.22),(-4.22,y+.55,.72),green,.008)
 rb('sorting_cubbies_pull',-4.20,y+.39,.57,.045,.12,.025,brass)
for z in (.81,1.16,1.51,1.86,2.21):
 box('sorting_cubbies_board',(-4.79,5.6,z),(-4.23,9.39,z+.035),wood,.004)
for j in range(10):
 y=5.6+j*.42
 box('sorting_cubbies_divider',(-4.79,y,.845),(-4.24,y+.025,2.21),lightwood,.003)
# Mail sits on the actual shelf boards, each compartment has its own uneven bundle.
for row,z in enumerate((.845,1.195,1.545,1.895)):
 for col in range(9):
  if rng.random()<.13:continue
  yy=5.81+col*.42
  bundle_top=letters(-4.50,yy,z,rng.randint(12,34),.30,.22,rng.uniform(-4,4),'sorting_cubbies_mail')
  if rng.random()<.32:parcel(-4.49,yy,bundle_top,.30,.23,.14,rng.uniform(-4,4),'sorting_cubbies_packet')
# Floor staging stays within the edges, clear of the 2.2 m connecting passage.
place('hand_truck',3.91,9.83,yaw=150,name='parcel_dolly')
place('plastic_crate_02',-3.78,5.36,yaw=3,name='mail_crate')
place('plastic_crate_02',-3.76,5.36,z=top('plastic_crate_02'),yaw=-2,name='mail_crate')
for x,y in ((-2.80,9.07),(-3.43,9.13)):
 zz=parcel(x,y,0,.47,.42,.32,rng.uniform(-9,9),'floor_parcel_stack')
 parcel(x+.025,y+.005,zz,.34,.31,.23,rng.uniform(-8,8),'floor_parcel_stack')
place('metal_trash_can',4.52,5.47,scale=.56,exact=['metal_trash_can','metal_trash_can_handle_left','metal_trash_can_handle_right'],name='paper_bin')
place('wooden_broom',-4.61,5.15,yaw=80,name='cleaning_broom')
# Radiator under the side window, wall service hardware and conduit.
for i in range(16):
 y=6.02+i*.115
 rb('radiator_fin',4.71,y,.20,.17,.08,.64,white,bev=.022)
for z in (.29,.73):box('radiator_pipe',(4.73,5.98,z),(4.79,7.80,z+.055),metal,.015)
for y in (6.16,7.60):rb('radiator_foot',4.71,y,0,.21,.08,.24,metal)
place('power_box_01',4.82,9.65,z=1.45,yaw=-90,name='electrical_box')
box('conduit',(4.79,9.64,1.91),(4.82,9.67,3.02),metal,.008)
# Some practical ceiling fixtures are warm metal pendants; rear task lights are cooler.
for x,y in ((-2.70,2.30),(1.20,2.70)):
 place('hanging_industrial_lamp',x,y,z=3.65-top('hanging_industrial_lamp',.70),scale=.70,name='public_pendant')
 light('POINT',(x,y,2.68),135,col=(1,.78,.51),size=.18,name='warm pendant bulb')
for x,y in ((-2.8,6.25),(.65,8.9),(3.15,6.35)):
 rb('fluorescent housing',x,y,2.77,1.28,.22,.09,metal,bev=.015)
 rb('fluorescent diffuser',x,y,2.755,1.17,.16,.018,lightmat,bev=.012)
 for dx in (-.45,.45):rb('fixture suspension',x+dx,y,2.86,.018,.018,.24,steel)
 light('AREA',(x,y,2.73),160,col=(.77,.87,1.0),size=(1.13,.16),name='sorting fluorescent')
# Modest detail over the front windows: curtain-free rails, sockets, worn floor runner.
runner=pbr('Carpet012',1.4,tint=(.25,.27,.21),bump=.18)
box('entrance_mat',(-.95,.19,.001),(.57,1.10,.012),runner,.005)
for x,y in ((4.83,3.8),(-4.83,3.0)):
 rb('wall_socket',x,y,.36,.025,.08,.11,white,bev=.006)
 for z in (.39,.43):rb('socket_hole',x+(.014 if x<0 else -.014),y,z,.006,.018,.012,black,bev=.002)
anchors=['counter','mailbox','posting_cabinet','entrance_door','sorting_cubbies','parcel_rack_0','parcel_rack_1','parcel_rack_2','archive_cabinet','supply_cupboard','sorting_table','dispatch_table','dispatch_door']
print('MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'post_office.blend',anchors,[-4.60,.34,4.60,10.05],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'post_office',[
 ((1.20,1.52,1.5),(-1.85,4.45,1.47)),
 ((.78,3.44,1.5),(-2.5,.55,1.45)),
 ((3.30,5.79,1.5),(-2.75,8.92,1.35)),
 ((-2.77,8.21,1.5),(3.60,5.37,1.48)),
 ((-1.27,2.67,1.5),(-2.00,4.42,1.20)),
 ((-2.68,6.94,1.5),(-4.45,7.1,1.48)),
 ((-.95,8.44,1.5),(-2.60,9.97,1.35)),
 ((-3.30,2.72,1.5),(3.70,1.80,1.35)),
 ((1.35,8.42,1.5),(1.2,10.0,1.48)),
],samples=48,threads=16)
