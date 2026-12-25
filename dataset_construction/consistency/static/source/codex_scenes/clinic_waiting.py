"""A small neighbourhood clinic, with waiting, reception and consulting spaces."""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(2814)
s.render.threads_mode='FIXED';s.render.threads=16;s.cycles.device='CPU'
s.view_settings.exposure=.35
bpy.context.preferences.filepaths.save_version=0
# Muted blue-green painted joinery, cream walls and worn small-chip terrazzo.
floor=pbr('Terrazzo018',1.8,rough=.66,bump=.18)
paint=pbr('Plaster004',2.1,tint=(.78,.81,.74),bump=.16)
cream=pbr('Plaster003',2.4,tint=(.86,.84,.73),bump=.12)
joinery=pbr('PaintedPlaster006',1.8,tint=(.31,.49,.45),bump=.12)
wood=pbr('Wood051',1.8,tint=(.66,.57,.42),bump=.15)
vinyl=pbr('Leather030',.7,tint=(.15,.34,.33),rough=.63,bump=.18)
paper=pbr('Paper006',.4,bump=.12)
white=flat('warm enamel',(.72,.75,.70),.48)
edge=flat('dark teal edging',(.12,.22,.21),.6)
metal=flat('brushed steel',(.3,.34,.33),.38,.72)
black=flat('rubber and dark plastic',(.022,.029,.028),.75)
cap=flat('bottle cap ivory',(.78,.79,.71),.56)
amber=flat('opaque brown medicine bottles',(.16,.065,.023),.37)
blue=flat('blue medical packaging',(.17,.36,.52),.66)
coral=flat('muted red packaging',(.55,.22,.16),.65)
lightmat=flat('fluorescent diffuser',(.8,.84,.78),.45,emit=(.85,.94,1),strength=2)
# Primitive helper applies all coordinates to mesh, retaining metre-scale textures.
def cyl(name,x,y,z,r,h,mat,verts=32):
 bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=h,location=(x,y,z+h/2))
 o=bpy.context.object;o.name=name;o.data.materials.append(mat)
 bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 b=o.modifiers.new('rounded edges','BEVEL');b.width=.004;b.segments=2
 for f in o.data.polygons:f.use_smooth=True
 return o

def rbox(name,x,y,z,w,d,h,mat,yaw=0,bevel=.006):
 o=box(name,(x-w/2,y-d/2,z),(x+w/2,y+d/2,z+h),mat,bevel)
 if yaw:
  M=Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation((-x,-y,0))
  o.data.transform(M)
 return o

def bottle(name,x,y,z,h=.19,r=.035,col=amber):
 cyl(name+'_body',x,y,z,r,h*.76,col)
 cyl(name+'_shoulder',x,y,z+h*.76,r*.82,h*.09,col)
 cyl(name+'_cap',x,y,z+h*.85,r*.63,h*.15,cap)
 # Opaque paper wrapper, with a small colour code and no readable text.
 cyl(name+'_label',x,y,z+h*.26,r+.0008,h*.34,paper)
 rbox(name+'_code',x,y-r-.001,z+h*.35,r*.85,.002,.014,blue,bevel=0)

def carton(name,x,y,z,w=.16,d=.11,h=.16):
 a=rng.uniform(-5,5);rbox(name,x,y,z,w,d,h,paper,a,.003)
 rbox(name+'_band',x,y-d/2-.001,z+h*.68,w*.94,.003,h*.14,rng.choice([blue,joinery,coral]),a,.001)
 rbox(name+'_flap',x,y,z+h,w*.98,d*.98,.002,cap,a,.001)

box('floor',(-5.2,-.2,-.12),(5.2,7.8,0),floor)
wall('south',(-5,0),(5,0),3.08,.22,cream,[(1.4,3.7,1.12,2.65),(6.25,8.5,1.3,2.55)],base=edge,frame=white)
wall('west',(-5,0),(-5,7.6),3.08,.22,cream,[(1.15,4.05,1.25,2.6)],base=edge,frame=white)
wall('east',(5,0),(5,7.6),2.88,.22,paint,[(3.8,5.8,1.45,2.55)],base=edge,frame=white)
wall('north',(-5,7.6),(5,7.6),3.08,.22,paint,base=edge)
wall('room_divider',(0,0),(0,7.6),3.08,.18,paint,[(2.15,3.85,0,2.35),(5.8,7.15,0,2.3)],base=edge,frame=wood)
wall('reception_hatch',(-5,5.5),(0,5.5),3.08,.18,joinery,[(.62,3.92,1.02,2.24)],base=edge,frame=wood)
box('hatch_counter',(-4.45,5.17,1.0),(-1.01,5.94,1.065),wood,.025)
# Wall protection rails and shallow pilasters in the converted shopfront.
for y0,y1 in ((.12,2.08),(3.92,5.38)):
 box('waiting_chair_rail',(-.135,y0,.84),(-.105,y1,.94),edge,.008)
box('west_chair_rail',(-4.89,.15,.85),(-4.85,5.37,.95),edge,.008)
box('consulting_wall_rail',(4.85,.15,.86),(4.89,7.45,.96),edge,.008)
for x in (-4.78,-.23):
 box('reception_pilaster',(x-.07,5.34,0),(x+.07,5.42,3.06),cream,.009)
# Opaque entrance door (no glass) and brushed kickplate.
rbox('entrance_door',-4.3,.125,.025,1.05,.06,2.29,wood,bevel=.009)
for x in (-4.86,-3.74):box('entry_frame',(x-.035,.11,0),(x+.035,.22,2.4),edge,.006)
box('entry_lintel',(-4.9,.11,2.32),(-3.7,.22,2.4),edge)
box('entrance_kickplate',(-4.78,.162,.12),(-3.82,.178,.36),metal,.004)
box('entry_latch',(-3.94,.17,1.0),(-3.87,.205,1.15),metal,.004)
box('entry_handle',(-4.02,.205,1.06),(-3.85,.245,1.085),metal,.01)
# Door parked flat against the consulting wall, out of the 1.7 m opening.
box('consult_door',(.105,3.94,.03),(.165,4.99,2.3),wood,.012)
box('consult_door_kickplate',(.168,4.05,.13),(.18,4.9,.4),metal,.002)
box('consult_door_handle',(.18,4.78,1.03),(.25,4.96,1.065),metal,.01)
for nm,p0,p1,zl,zh,nx in [('south_wait',(-3.6,0),(-1.3,0),1.12,2.65,3),('south_consult',(1.25,0),(3.5,0),1.3,2.55,3),('west',(-5,1.15),(-5,4.05),1.25,2.6,3),('east',(5,3.8),(5,5.8),1.45,2.55,2)]:
 mullions(nm,p0,p1,zl,zh,white,nx,2,w=.045)
# Ceilings: lowered acoustic ceiling in consulting room, shallow transverse beams in waiting.
box('waiting_ceiling',(-5.1,-.1,3.08),(.05,7.7,3.22),cream)
box('consulting_ceiling',(.05,-.1,2.88),(5.1,7.7,3.08),cream)
for y in (1.0,4.95):box('waiting_crossbeam',(-4.9,y,2.88),(-.1,y+.14,3.08),white,.012)
for x in (.15,1.35,2.55,3.75,4.85):box('ceiling_Trail',(x,-.02,2.858),(x+.018,7.6,2.88),white)
for j in range(13):
 y=j*.6;box('ceiling_Trail',(.1,y,2.858),(4.9,y+.018,2.88),white)
# A few ventilation grilles mounted to the ceiling.
for x,y,z in [(-.7,4.8,3.065),(4.3,6.65,2.85)]:
 rbox('vent_frame',x,y,z-.03,.52,.38,.03,white)
 for k in range(12):rbox('vent_slot',x-.23+k*.041,y,z-.032,.013,.29,.003,black,bevel=0)
world_hdri('abandoned_pathway',.8,115)
light('AREA',(-2.45,.02,1.9),1,size=(2.3,1.53),rot=(90,0,0),portal=True,name='south_wait_portal')
light('AREA',(2.375,.02,1.925),1,size=(2.25,1.25),rot=(90,0,0),portal=True,name='south_consult_portal')
light('AREA',(-4.98,2.6,1.925),1,size=(2.9,1.35),rot=(90,0,90),portal=True,name='west_portal')
light('AREA',(4.98,4.8,2.0),1,size=(2,1.1),rot=(90,0,-90),portal=True,name='east_portal')
for x,y,z,power,col in [(-2.6,2.7,3.08,150,(1,.89,.73)),(-2.5,6.55,3.08,95,(1,.94,.83)),(2.45,2.25,2.88,115,(.83,.92,1)),(2.45,5.7,2.88,115,(.83,.92,1))]:
 rbox('ceiling_light_housing',x,y,z-.09,1.22,.24,.09,white)
 for xx in (x-.47,x+.47):rbox('fixture_end',xx,y,z-.11,.08,.24,.025,metal)
 rbox('ceiling_light_diffuser',x,y,z-.105,1.03,.17,.02,lightmat)
 light('AREA',(x,y,z-.13),power,col=col,size=(1.05,.18),name='fluorescent practical')
# Waiting chairs in two short offset rows, leaving a central crossing and clear hatch approach.
for row,x,ys in [(0,-4.32,[1.3,2.12,2.95,3.77]),(1,-2.4,[1.35,2.19,3.08])]:
 for j,y in enumerate(ys):place('dining_chair_02',x+rng.uniform(-.025,.025),y,yaw=90+rng.uniform(-2.5,2.5),name=f'waiting_seat_{row}_{j}')
place('wheelchair_01',-.7,.82,yaw=176,name='wheelchair')
place('modern_coffee_table_01',-3.1,4.55,name='magazine_table')
# Catalog magazines laid down with exact mesh bounding-box re-grounding.
def magazine(part,x,y,z,yaw=0):
 obs=place('decorative_book_set_01',0,0,exact=[part],name='magazine')
 R=Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Rotation(math.pi/2,4,'Y')
 for o in obs:o.matrix_world=R@o.matrix_world
 pts=[o.matrix_world@Vector(c) for o in obs for c in o.bound_box]
 lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)));hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
 T=Matrix.Translation((x-(lo.x+hi.x)/2,y-(lo.y+hi.y)/2,z-lo.z))
 for o in obs:o.matrix_world=T@o.matrix_world
 return hi.z-lo.z
magparts=['magazine_01_cover89','magazine_01_cover74','magazine_01_cover73','magazine_01_cover72','magazine_01_cover71','magazine_01_cover53']
mt=top('modern_coffee_table_01')
for x,y,n in [(-3.43,4.48,4),(-2.94,4.56,3),(-2.68,4.4,1)]:
 z=mt+.002
 for j in range(n):z+=magazine(rng.choice(magparts),x+rng.uniform(-.012,.012),y+rng.uniform(-.012,.012),z,rng.uniform(-20,20))+.001
# Narrow wall magazine shelving below the hatch-side corner.
box('leaflet_rack_back',(-.145,4.35,.7),(-.105,5.25,1.9),wood,.01)
for z in (.73,1.08,1.43):
 box('leaflet_rack_shelf',(-.36,4.35,z),(-.12,5.25,z+.035),wood,.008)
 book_row(-.245,4.8,z+.036,90,.66,rng,name='leaflet_rack_books')
 box('leaflet_rack_lip',(-.37,4.35,z+.035),(-.345,5.25,z+.115),edge,.008)
# Window radiators with valves and brackets.
def radiator(x,y,w):
 box('radiator_back',(x-w/2,y,.22),(x+w/2,y+.08,.74),white,.012)
 for i in range(int(w/.065)):
  xx=x-w/2+.03+i*.065;rbox('radiator_fin',xx,y-.025,.23,.045,.13,.49,white,bevel=.012)
 for xx in (x-w/2+.04,x+w/2-.04):cyl('radiator_pipe',xx,y,.02,.016,.23,white)
 rbox('radiator_valve',x+w/2+.05,y,.66,.08,.08,.07,cap)
radiator(-2.55,.17,1.6);radiator(2.35,.17,1.5)
place('potted_plant_01',-4.48,4.75,scale=.8,name='waiting_plant')
place('wall_clock',-2.65,5.375,z=2.42,name='hatch_clock')
# A notice-free framed abstract leaf relief on the solid partition.
box('botanical_frame',(-.175,.43,1.36),(-.115,1.68,2.14),wood,.008)
box('botanical_back',(-.18,.48,1.41),(-.176,1.63,2.09),paper)
for i in range(9):
 y=.58+i*.113;z=1.55+.22*math.sin(i*.58)
 box('botanical_stem',(-.185,y-.004,1.48),(-.181,y+.004,z+.23),edge)
 rbox('botanical_leaf',-.19,y,z,.009,.065,.11,joinery,bevel=.024)
# Reception worktop and under-counter cupboards behind the hatch.
box('reception_worktop',(-4.6,5.7,.76),(-1.0,6.32,.805),white,.018)
for x in (-4.17,-1.45):
 rbox('reception_pedestal',x,6.01,.08,.7,.52,.68,joinery)
 for z in (.14,.35,.56):
  rbox('reception_drawer',x,6.29,z,.65,.035,.185,wood)
  rbox('reception_pull',x,6.325,z+.11,.18,.035,.02,metal)
place('dining_chair_02',-2.8,6.8,yaw=1,name='reception_chair')
# Paperwork and compact monitor; screen is matte and blank.
def monitor(x,y,z,yaw=0):
 rbox('monitor_base',x,y,z,.3,.22,.025,black,yaw)
 rbox('monitor_stand',x,y,z+.025,.06,.055,.16,black,yaw)
 rbox('monitor_body',x,y,z+.18,.48,.045,.32,black,yaw,.015)
 rbox('monitor_screen',x,y-.025,z+.2,.43,.003,.275,flat('unlit screen',(.045,.07,.07),.85),yaw,.003)
monitor(-2.0,6.03,.805,180)
place('office_notepads',-3.55,6.01,z=.805,exact=['office_notepads_a4_stack'],yaw=7,name='reception_forms')
place('stationery_supplies',-3.0,6.0,z=.805,name='reception_stationery')
place('binder_notebook',-2.95,5.5,z=1.065,exact=['binder_notebook_closed'],yaw=7,name='hatch_ledger')
bottle('hatch_sanitiser',-1.35,5.5,1.065,h=.22,col=white)
rbox('sanitiser_pump',-1.33,5.5,1.285,.09,.025,.025,white)
# Tall fitted reception file cabinet with open pigeonholes, uneven files and cartons.
def cupboard(name,x,y,w=1.25):
 rbox(name+'_back',x,y+.23,.12,w,.04,2.05,joinery)
 for xx in (x-w/2+.025,x+w/2-.025):rbox(name+'_side',xx,y,.12,.05,.5,2.05,white)
 for z in (.12,.8,1.15,1.5,1.85,2.17):rbox(name+'_board',x,y,z,w,.5,.035,white)
 for xx in (x-w/4,x+w/4):
  rbox(name+'_lowerdoor',xx,y-.267,.17,w/2-.025,.035,.6,joinery)
  rbox(name+'_pull',xx+(w/4-.09)*(1 if xx<x else -1),y-.295,.6,.025,.04,.13,metal)
 return [.835,1.185,1.535,1.885]
filelev=cupboard('reception_files',-3.75,7.22,1.65)
for z in filelev:
 book_row(-3.92,7.2,z,0,.95,rng,name='reception_files_binders')
 carton('reception_files_archive',-3.13,7.18,z,w=.26,d=.3,h=.22)
place('drawer_cabinet',-.75,7.18,scale=.86,name='record_cabinet')
place('potted_plant_04',-.75,7.18,z=top('drawer_cabinet',.86),name='reception_plant')
for x,y in [(-4.38,6.76),(-4.35,7.08)]:place('cardboard_box_01',x,y,scale=.65,yaw=rng.uniform(-8,8),name='archive_delivery')
# Consulting desk, guest chair, records and lamp.
place('metal_office_desk',2.55,4.95,yaw=180,scale=.9,name='consult_desk')
dt=top('metal_office_desk',.9)
place('dining_chair_02',2.35,6.02,name='clinician_chair')
place('dining_chair_02',2.08,3.85,yaw=175,name='patient_chair')
place('dining_chair_02',3.08,3.92,yaw=187,name='companion_chair')
monitor(3.05,5.02,dt,180)
place('office_notepads',2.22,4.96,z=dt,exact=['office_notepads_a4_stack'],yaw=-10,name='consult_papers')
place('binder_notebook',1.97,4.73,z=dt,exact=['binder_notebook_closed'],yaw=-8,name='consult_notes')
place('stationery_supplies',2.5,5.19,z=dt,yaw=10,name='desk_stationery')
place('desk_lamp_arm_01',1.88,5.09,z=dt,scale=.6,yaw=-70,name='consult_lamp')
light('POINT',(1.92,4.96,dt+.34),7,col=(1,.77,.48),size=.07,name='desk lamp practical')
# Two open medicine cabinets: no glass. Contents are grouped by type, with gaps.
for k,x in enumerate((2.25,3.85)):
 levels=cupboard(f'medicine_cabinet_{k}',x,7.23,1.45)
 for j,z in enumerate(levels):
  if (j+k)%2==0:
   for n in range(8):
    xx=x-.57+n*.157+rng.uniform(-.012,.012)
    bottle(f'medicine_cabinet_{k}_bottle',xx,7.13+rng.uniform(-.045,.025),z,h=rng.uniform(.16,.235),r=rng.uniform(.027,.036),col=amber if n%3 else white)
   for n in range(4):bottle('reserve_bottles',x-.43+n*.24,7.36,z,h=.21,r=.032)
  else:
   for n in range(5):carton(f'medicine_cabinet_{k}_pack',x-.53+n*.25,7.15,z,w=rng.uniform(.16,.21),d=.19,h=rng.uniform(.14,.23))
   for n in (0,3):carton('medical_stack',x-.53+n*.25,7.15,z+.235,w=.17,d=.18,h=.07) if False else None
# An examination couch with vinyl upholstery and a real paper roll; no fake draped cloth.
for x in (3.99,4.61):
 for y in (.9,2.45):rbox('exam_couch_leg',x,y,.025,.045,.045,.69,metal)
box('exam_couch_rail',(3.93,.8,.59),(4.67,2.55,.66),white,.025)
box('exam_couch_cushion',(3.91,.75,.66),(4.69,2.17,.78),vinyl,.065)
# Raised head section is a rounded padded board rotated about its foot edge.
o=box('exam_couch_headrest',(3.91,2.18,.66),(4.69,2.72,.79),vinyl,.055)
o.data.transform(Matrix.Translation((0,2.18,.66))@Matrix.Rotation(math.radians(18),4,'X')@Matrix.Translation((0,-2.18,-.66)))
for yy in (1.0,2.4):box('couch_crossbar',(3.99,yy,.27),(4.61,yy+.035,.31),metal,.008)
# Rolled paper on a bracket mounted at foot of bed.
roll=cyl('exam_paper_roll',0,0,0,.075,.62,paper)
roll.data.transform(Matrix.Translation((3.99,.83,.53))@Matrix.Rotation(math.pi/2,4,'Y'))
for xx in (3.96,4.64):rbox('roll_support',xx,.83,.49,.03,.12,.11,metal)
place('metal_stool_02',3.5,1.15,scale=.85,name='exam_stool')
# Low procedure trolley by the partition, three trays and dressing supplies.
for x in (.45,1.15):
 for y in (.65,1.2):
  cyl('trolley_leg',x,y,.04,.018,.94,metal)
  cyl('trolley_caster',x,y,.015,.043,.045,black)
for z in (.18,.55,.92):
 rbox('treatment_cart_tray',.8,.925,z,.79,.64,.03,white)
 for yy in (.62,1.23):rbox('treatment_cart_lip',.8,yy,z,.79,.024,.07,metal)
place('medical_box',.8,.925,z=.58,scale=.95,name='medical_kit')
place('medical_box',.81,.93,z=.21,scale=.9,yaw=3,name='reserve_kit')
for x,y in [(.55,.85),(.67,1.03),(.93,.97)]:bottle('treatment_bottle',x,y,.95,h=.15,r=.028)
for x,y in [(.97,.8),(1.04,.89),(.82,.78)]:place('medical_tape',x,y,z=.95,yaw=rng.uniform(-30,30),name='dressing_tape')
# A shallow wall cabinet above the cart gives the south-west corner an eye-level anchor.
rbox('wall_medical_case',.17,1.02,1.35,.17,1.0,.72,white)
for y in (.78,1.27):
 rbox('wall_medical_door',.27,y,1.38,.035,.46,.66,joinery)
 rbox('wall_medical_handle',.303,y,1.58,.035,.025,.13,metal)
# A simple cross symbol is geometry, not a textual sign.
rbox('medical_cross',.293,.78,1.62,.008,.19,.06,cap)
rbox('medical_cross',.293,.78,1.56,.008,.06,.18,cap)
# Wall-mounted equipment behind examination couch; opaque gauge and supply dispensers.
box('exam_equipment_board',(4.79,.95,1.1),(4.87,2.7,1.91),white,.012)
for yy in (1.25,1.75,2.3):
 rbox('exam_dispenser',4.72,yy,1.24,.13,.28,.38,joinery,bevel=.025)
 rbox('exam_dispenser_slot',4.645,yy,1.29,.012,.17,.035,black)
# Pedal bins and lightly disordered stock kept outside the walking routes.
for x,y in ((4.57,6.2),(-4.5,5.95)):
 cyl('pedal_bin',x,y,0,.15,.39,white)
 cyl('pedal_bin_lid',x,y,.39,.16,.035,metal)
 rbox('pedal_bin_pedal',x,y-.16,.03,.1,.1,.025,black)
place('cardboard_box_01',4.5,6.63,scale=.7,yaw=-6,name='consult_delivery')
# Sockets and switch plates, physically mounted.
for x,y,z in ((-.13,1.9,1.2),(-.13,4.1,1.2),(.13,2.0,1.2),(4.87,3.1,.38)):
 rbox('switch_plate',x,y,z,.025,.10,.14,white)
 for zz in (z+.045,z+.09):rbox('switch_button',x+(-.017 if x<0 else .017),y,zz,.01,.046,.022,cap)
# Worn entry mat and shoes' subtle floor scuffs, never raised obstacles.
mat=pbr('Carpet012',1.3,tint=(.3,.33,.31),bump=.15)
box('entry_mat',(-4.84,.28,.001),(-3.75,.84,.012),mat,.006)
# Make image alpha-only plant leaves legal while removing any glass transmission in catalog materials.
for m in bpy.data.materials:
 if m.use_nodes:
  for n in m.node_tree.nodes:
   if n.type=='BSDF_PRINCIPLED' and 'Transmission Weight' in n.inputs:n.inputs['Transmission Weight'].default_value=0
anchors=['reception_hatch','reception_files','record_cabinet','medicine_cabinet_0','medicine_cabinet_1','consult_desk','wall_medical','entrance_door','leaflet_rack','exam_equipment']
print('CLINIC_MESHES',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'clinic_waiting.blend',anchors,[-4.76,.27,4.72,7.32],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'clinic_waiting',[
 ((-.9,3.9,1.5),(-3.6,2.2,1.2)),
 ((-2.75,1.0,1.5),(-2.15,5.7,1.45)),
 ((.75,3.0,1.5),(3.3,6.7,1.25)),
 ((2.1,3.25,1.5),(4.4,1.7,1.1)),
 ((-2.8,4.05,1.5),(-2.7,5.6,1.16)),
 ((3.4,5.65,1.5),(3.55,7.2,1.45)),
 ((-.65,6.15,1.5),(-3.55,7.15,1.3)),
 ((-2.9,3.25,1.5),(-3.1,4.6,.5))
],samples=48,threads=16)
