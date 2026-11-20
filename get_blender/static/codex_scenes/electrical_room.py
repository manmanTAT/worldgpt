"""A working telephone exchange: relay aisle and adjoining calibration bay. CC0 assets."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *

s=reset(); rng=random.Random(8301)
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
s.view_settings.exposure=.15
s.render.image_settings.file_format='PNG'
s.render.film_transparent=False
s.render.use_file_extension=True
# Do not leave a backup outside the scene's delivery paths on rebuild.
bpy.context.preferences.filepaths.save_version=0
floor=pbr('Concrete048',2.1,tint=(.48,.52,.49),bump=.22)
def aged_paint(name,col):
 m=flat(name,col,.84);nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 tc=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=3.3;noise.inputs['Detail'].default_value=4
 nt.links.new(tc.outputs['Object'],noise.inputs['Vector'])
 ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.15;ramp.color_ramp.elements[0].color=(*[c*.65 for c in col],1)
 ramp.color_ramp.elements[1].position=.85;ramp.color_ramp.elements[1].color=(*col,1)
 nt.links.new(noise.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],b.inputs['Base Color'])
 fine=nt.nodes.new('ShaderNodeTexNoise');fine.inputs['Scale'].default_value=95;nt.links.new(tc.outputs['Object'],fine.inputs['Vector'])
 bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.17;bp.inputs['Distance'].default_value=.004
 nt.links.new(fine.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs[0],b.inputs['Normal']);return m
plaster=aged_paint('aged_putty_paint',(.39,.41,.37))
paint=aged_paint('bluegreen_dado',(.12,.21,.21))
steel=pbr('Metal061B',1.4,tint=(.37,.4,.39),rough=.65,bump=.18)
panel=pbr('Metal053C',1.1,tint=(.48,.53,.48),rough=.58,bump=.15)
# Most of the old sheet metal remains painted; retain only subtle oxidation marks.
nt=panel.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
old=bs.inputs['Base Color'].links[0].from_socket
coat=nt.nodes.new('ShaderNodeMixRGB');coat.blend_type='MIX';coat.inputs[0].default_value=.83;coat.inputs[2].default_value=(.27,.31,.29,1)
nt.links.new(old,coat.inputs[1]);nt.links.new(coat.outputs[0],bs.inputs['Base Color'])
alloy=pbr('Metal048A',1.3,tint=(.66,.67,.62),rough=.5,bump=.12)
dark=flat('charcoal_powdercoat',(.028,.038,.039),.6,.5)
rubber=flat('cable_rubber',(.014,.018,.018),.75)
cream=flat('warm_enamel',(.49,.47,.36),.55,.35)
paper=flat('aged_paper',(.62,.57,.4),.95)
red=flat('red_bakelite',(.23,.035,.02),.47)
blue=flat('blue_patch_cable',(.025,.12,.19),.66)
ochre=flat('yellow_patch_cable',(.37,.23,.035),.66)
green=flat('green_pilot',(.025,.16,.045),.38,emit=(.1,.65,.18),strength=.8)
amber=flat('amber_pilot',(.38,.12,.013),.4,emit=(1,.22,.02),strength=.6)
glow=flat('opal_light_diffuser',(.7,.76,.73),.45,emit=(.76,.88,1),strength=2)

def cable(name,points,r=.012,mat=rubber):
 cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=12;cu.bevel_depth=r;cu.bevel_resolution=2
 sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(points)-1)
 for p,co in zip(sp.bezier_points,points):p.co=co;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
 ob=bpy.data.objects.new(name,cu);s.collection.objects.link(ob);cu.materials.append(mat)
 return ob

def cyl(name,a,b,r,mat,n=12):
 a,b=Vector(a),Vector(b);d=(b-a).normalized();u=d.cross(Vector((0,0,1)))
 if u.length<.01:u=d.cross(Vector((0,1,0)))
 u.normalize();v=d.cross(u)
 verts=[tuple(p+r*(math.cos(i*2*math.pi/n)*u+math.sin(i*2*math.pi/n)*v)) for p in (a,b) for i in range(n)]
 faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(mat);o=bpy.data.objects.new(name,me);s.collection.objects.link(o);return o

box('continuous_slab',(-5.15,-.15,-.15),(5.15,8.15,0),floor)
wall('west',(-5,0),(-5,8),3.7,.24,plaster,base=dark)
wall('east',(5,0),(5,8),3.15,.24,plaster,[(1.1,2.7,1.65,2.65),(4.4,6.4,1.65,2.65)],base=dark,frame=steel)
wall('north',(-5,8),(5,8),3.7,.24,plaster,base=dark)
wall('south',(-5,0),(5,0),3.7,.24,plaster,[(1,3.4,2.35,3.25),(7,9.25,1.55,2.65)],base=dark,frame=steel)
wall('bay_partition',(1,0),(1,8),3.15,.2,paint,[(2.4,4.5,0,2.65)],frame=steel,base=dark)
box('main_ceiling',(-5.12,-.12,3.7),(1.12,8.12,3.86),plaster)
box('bay_ceiling',(1.1,-.12,3.15),(5.12,8.12,3.3),plaster)
box('west_dado',(-4.878,.13,.14),(-4.85,7.87,1.32),paint)
box('north_dado',(-4.87,7.85,.14),(4.87,7.88,1.32),paint)
box('south_dado',(-4.87,.12,.14),(4.87,.15,1.3),paint)
box('east_dado',(4.85,.13,.14),(4.88,7.87,1.3),paint)
for y in (1.05,4.05,7.25):
 box('concrete_rib',(-4.88,y-.12,3.39),(.9,y+.12,3.7),plaster)
 for x in (-4.78,.78):box('structural_pilaster',(x-.09,y-.14,0),(x+.09,y+.14,3.39),paint)
for y0,y1 in ((1.1,2.7),(4.4,6.4)):
 mullions('east_window',(5,y0),(5,y1),1.65,2.65,steel,3,1)
 light('AREA',(4.96,(y0+y1)/2,2.15),1,size=(y1-y0,1),rot=(90,0,-90),portal=True,name='east_daylight_portal')
for a,b,z0,z1 in ((-4,-1.6,2.35,3.25),(2,4.25,1.55,2.65)):
 mullions('south_window',(a,0),(b,0),z0,z1,steel,3,1)
 light('AREA',((a+b)/2,.02,(z0+z1)/2),1,size=(b-a,z1-z0),rot=(90,0,0),portal=True,name='south_daylight_portal')
world_hdri('approaching_storm',.7,145)

# Cable ladders have supported rungs, hangers and several imperfect bundled runs.
for x in (-4.15,-.2):
 for xx in (x-.24,x+.24):box('tray_side',(xx-.025,.7,2.96),(xx+.025,7.45,3.08),steel)
 for i in range(34):
  y=.72+i*.2;box('tray_rung',(x-.25,y-.018,2.96),(x+.25,y+.018,2.99),steel)
 for y in (1.35,3.6,6.8):
  for xx in (x-.22,x+.22):cyl('tray_suspension',(xx,y,3.05),(xx,y,3.7),.009,steel)
 for j in range(8):
  xx=x-.17+j*.047;cable('overhead_bundle',[(xx,.72,3.015),(xx+.02,2.8,3.02),(xx-.015,5.1,3.02),(xx,7.4,3.02)],.017,rubber if j%3 else blue)

anchors=[]
def rack(name,x,y,yaw,variant):
 anchors.append(name)
 ang=math.radians(yaw)
 def P(a,b,z):return (x+a*math.cos(ang)-b*math.sin(ang),y+a*math.sin(ang)+b*math.cos(ang),z)
 def B(n,lo,hi,ma,bev=.006):
  pts=[P(a,b,z) for a in (lo[0],hi[0]) for b in (lo[1],hi[1]) for z in (lo[2],hi[2])]
  return box(name+'_'+n,tuple(min(p[i] for p in pts) for i in range(3)),tuple(max(p[i] for p in pts) for i in range(3)),ma,bev)
 B('plinth',(-.39,-.39,0),(.39,.39,.12),dark)
 B('case',(-.38,-.36,.12),(.38,.37,2.25),panel if variant%2 else steel)
 B('front_recess',(-.34,-.377,.2),(.34,-.36,2.16),dark)
 for a in (-.335,.335):B('rack_rail',(a-.018,-.407,.17),(a+.018,-.374,2.19),alloy)
 for k in range(7):
  z=.25+k*.263
  B('instrument',(-.306,-.414,z),(.306,-.379,z+.235),cream if (k+variant)%3 else panel)
  for a in (-.283,.283):
   for zz in (z+.025,z+.21):cyl(name+'_screw',P(a,-.415,zz),P(a,-.423,zz),.012,steel,8)
  if (k+variant)%3==0:
   for q in range(12):B('vent',(-.247+q*.042,-.422,z+.07),(-.229+q*.042,-.415,z+.19),dark,.001)
  elif (k+variant)%3==1:
   for a in (-.16,.075):
    B('meter_bezel',(a-.095,-.434,z+.075),(a+.08,-.415,z+.202),dark)
    B('opaque_meter_face',(a-.078,-.438,z+.088),(a+.063,-.434,z+.188),paper,.002)
    cable(name+'_needle',[P(a-.035,-.443,z+.1),P(a+rng.uniform(-.04,.035),-.443,z+.166)],.002,dark)
    for t in range(5):
     B('dial_tick',(a-.062+t*.026,-.442,z+.17),(a-.059+t*.026,-.438,z+.182),dark,.0005)
   for a in (-.18,0,.18):cyl(name+'_knob',P(a,-.418,z+.038),P(a,-.455,z+.038),.025,dark)
  else:
   for q in range(8):
    a=-.24+q*.068
    cyl(name+'_socket',P(a,-.417,z+.16),P(a,-.436,z+.16),.018,dark)
    B('switch',(a-.014,-.447,z+.045),(a+.014,-.42,z+.095),red if q==6 else dark,.003)
   for a in (-.23,.23):cyl(name+'_pilot',P(a,-.425,z+.212),P(a,-.436,z+.212),.012,green if variant%2 else amber)
  if k in (1,4):
   for a in (-.21,.21):
    cable(name+'_handle',[P(a,-.424,z+.065),P(a,-.475,z+.075),P(a,-.475,z+.165),P(a,-.424,z+.175)],.009,steel)
 socket_rows=[k for k in range(7) if (k+variant)%3==2]
 for j in range(2+variant%3):
  a=-.24+j*.068;end=-.24+(7-j)*.068
  z1=.41+socket_rows[0]*.263;z2=.41+socket_rows[-1]*.263
  cable(name+'_patch',[P(a,-.448,z1),P(a+.02,-.54,z1-.15),P(end-.04,-.54,max(.18,z1-.35-rng.random()*.14)),P(end,-.448,z2)],.008,[rubber,blue,ochre][j%3])
  for aa,zz in ((a,z1),(end,z2)):cyl(name+'_patch_plug',P(aa,-.431,zz),P(aa,-.465,zz),.014,dark)
 cable(name+'_riser',[P(.29,.12,2.24),P(.29,.12,2.72),P(.15,.06,3.015)],.032,rubber)

for i,y in enumerate((1.55,2.42,3.29,4.16,5.03,5.9)):
 rack('west_rack_'+str(i),-4.13,y,90,i)
for i,y in enumerate((2.72,3.59,4.46,5.33)):
 rack('island_rack_'+str(i),-.2,y,-90,i+3)

# Main switchboard occupies the end of the corridor, with conduits fed from above.
for i,x in enumerate((-3.55,-2.35,-1.15)):
 name='switchboard_'+str(i);anchors.append(name)
 box(name+'_mount',(x-.51,7.53,.55),(x+.51,7.84,2.32),steel,.025)
 place('utility_box_02',x,7.55,z=.6,scale=1.05,name=name,yaw=0)
 for q in range(3):cable('switchboard_feed',[(x-.25+q*.25,7.63,1.78),(x-.25+q*.25,7.63,2.65),(x-.25+q*.25,7.78,3.4)],.025,steel)
 place('power_box_01',x,7.38,z=1.82,name=name+'_isolator')

# West wall services, low skirting trunk and a closed service door at the entrance.
for z in (.32,.42):cable('west_conduit',[(-4.81,.35,z),(-4.81,7.6,z)],.02,steel)
box('service_door',(-.75,.16,0),(.65,.23,2.4),panel,.015)
for x in (-.79,.69):box('door_frame',(x-.035,.14,0),(x+.035,.27,2.47),steel)
box('door_lintel',(-.825,.14,2.4),(.725,.27,2.47),steel)
box('door_pushplate',(.4,.235,.95),(.53,.25,1.25),alloy)
cyl('door_handle',(.43,.25,1.05),(.43,.32,1.05),.026,dark)
anchors.append('service_door')

# Calibration bench at the back of the lower maintenance bay.
box('testbench_top',(1.35,6.88,.86),(4.72,7.78,.93),alloy,.018)
for x in (1.43,4.58):
 for y in (6.98,7.65):box('bench_leg',(x-.045,y-.045,0),(x+.045,y+.045,.86),steel,.005)
box('bench_lower',(1.4,7.02,.19),(4.66,7.7,.24),steel)
for x in (1.85,2.65,3.6,4.25):
 place('cardboard_box_01',x,7.36,z=.24,scale=rng.uniform(.65,.9),yaw=rng.uniform(-7,7),name='bench_spares')
place('vintage_radio_transceiver',1.95,7.35,z=.93,yaw=0,name='radio_bench')
place('vintage_spacecraft_instrument',2.85,7.48,z=.93,yaw=-4,name='calibration_instrument')
place('retro_multimeter',3.5,7.18,z=.93,yaw=10,name='bench_multimeter')
place('metal_toolbox',4.35,7.44,z=.93,yaw=-5,name='bench_tools')
place('metal_stool_02',2.45,6.34,yaw=17,name='work_stool')
box('bench_repair_mat',(2.33,6.95,.931),(3.19,7.29,.937),rubber,.005)
place('screwdrivers_02',2.48,7.08,z=.937,yaw=-14,name='bench_screwdrivers')
place('tongue_groove_pliers',3.02,7.09,z=.937,yaw=48,name='bench_pliers')
place('combination_wrench',3.88,7.11,z=.93,yaw=-55,name='bench_wrench')
place('lubricant_spray',4.04,7.57,z=.93,yaw=-8,name='contact_cleaner')
place('can_rusted',1.49,7.52,z=.93,name='small_parts_tin')
for j in range(7):
 cyl('loose_terminal', (3.64+j*.026,6.99,.935),(3.64+j*.026,6.99,.956),.009,alloy)
anchors.extend(['radio_bench','calibration_instrument','bench_tools'])
# A vertical patchboard and worn component drawers make a large textured anchor.
box('patchboard_back',(1.55,7.7,1.48),(3.6,7.82,2.54),panel,.015)
for row in range(6):
 for col in range(15):
  x=1.65+col*.129;z=1.59+row*.15
  cyl('patchboard_socket',(x,7.68,z),(x,7.705,z),.023,dark)
for j in range(9):
 x=1.65+j*.129;z=1.59+(4+j%2)*.15;ex=1.65+(j+4)*.129;ez=1.59+(2+j%2)*.15
 cable('patchboard_lead',[(x,7.67,z),(x+.03,7.56,z-.25),(ex-.05,7.5,ez-.13-rng.random()*.13),(ex,7.67,ez)],.008,blue if j%2 else ochre)
 for xx,zz in ((x,z),(ex,ez)):cyl('patchboard_plug',(xx,7.645,zz),(xx,7.69,zz),.016,dark)
anchors.append('patchboard')
for x in (3.8,4.23,4.66):
 for i in range(5):
  z=1.5+i*.16;box('parts_drawer',(x-.18,7.58,z),(x+.18,7.82,z+.145),cream,.008)
  box('drawer_pull',(x-.055,7.55,z+.055),(x+.055,7.59,z+.075),dark,.004)

# A side desk faces into the bay, with test leads and a task lamp on the steel top.
place('metal_office_desk',4.25,3.55,yaw=-90,name='metal_desk')
dt=top('metal_office_desk')
place('vintage_spacecraft_instrument',4.45,3.95,z=dt,yaw=-90,name='desk_instrument')
place('retro_multimeter',4.13,3.05,z=dt,yaw=-95,name='desk_meter')
place('binder_notebook',4.02,3.65,z=dt,yaw=74,only=['closed'],name='manual')
place('industrial_pipe_lamp',4.52,2.91,z=dt,yaw=-90,name='tasklamp')
light('POINT',(4.39,2.96,dt+.28),16,(1,.63,.32),size=.09,name='warm_tasklight')
place('metal_stool_02',3.15,3.7,yaw=-12,name='desk_stool')
anchors.extend(['metal_desk','desk_instrument'])
for j in range(4):
 cable('loose_test_leads',[(3.94,3.08+j*.035,dt+.012),(4.03,3.34+j*.025,dt+.014),(4.31,3.41+j*.025,dt+.015),(4.42,3.3+j*.035,dt+.012)],.006,red if j%2 else rubber)

# Spare equipment shelves in the entrance alcove.
for i,x in enumerate((1.7,2.82,3.94)):
 name='spares_rack_'+str(i);place('worn_metal_rack',x,.55,yaw=180,name=name);anchors.append(name)
 levels=shelf_levels(x,.55,2.1)
 print('SHELF',name,levels,flush=True)
 for k,z in enumerate(levels):
  if z>1.92:continue
  aid=['vintage_spacecraft_instrument','plastic_crate_03','retro_multimeter','cardboard_box_01'][(k+i)%4]
  place(aid,x-.18+rng.uniform(-.025,.025),.53,z=z+.002,yaw=180+rng.uniform(-7,7),scale=.8,name='shelf_spares')
  place('cardboard_box_01',x+.23,.55,z=z+.002,yaw=180+rng.uniform(-12,12),scale=rng.uniform(.44,.6),name='shelf_carton')
for x,y,sc,yaw in ((1.55,5.3,.9,9),(1.6,5.8,.72,-8),(4.42,6.29,.85,4)):
 place('plastic_crate_02',x,y,scale=sc,yaw=yaw,name='floor_spares')
# A coil is low on the floor, against the partition, outside the circulation path.
for j in range(5):
 pts=[(1.45+.23*math.cos(t*2*math.pi/24),1.9+.25*math.sin(t*2*math.pi/24),.019+j*.023) for t in range(25)]
 cable('floor_cable_coil',pts,.012,rubber)

# Surface-mounted electrical fittings and clipped conduits on the bay partition.
for y in (1.12,5.25,6.2):
 place('power_box_01',1.18,y,z=1.27,yaw=90,name='bay_breaker')
 cable('bay_conduit',[(1.16,y,1.77),(1.16,y,2.82),(1.16,7.72,2.82)],.015,steel)
 for z in (1.95,2.3,2.65):box('conduit_clip',(1.11,y-.033,z-.012),(1.185,y+.033,z+.012),alloy)
anchors.append('bay_breaker')

# Visible fluorescent battens, uneven lighting and a warmer wall bulkhead.
for x,y,z,power in ((-2.25,1.6,3.4,180),(-2.25,4.3,3.4,220),(-2.25,6.7,3.4,170),(3.05,2.2,3.13,125),(3.05,5.65,3.13,155)):
 for xx in (x-.45,x+.45):cyl('batten_support',(xx,y,z),(xx,y,3.7 if x<1 else 3.15),.013,steel)
 box('fluorescent_housing',(x-.68,y-.14,z-.075),(x+.68,y+.14,z),steel,.014)
 for yy in (y-.07,y+.07):cyl('fluorescent_tube',(x-.59,yy,z-.1),(x+.59,yy,z-.1),.025,glow,16)
 light('AREA',(x,y,z-.13),power,(.76,.86,1),size=(1.2,.22),name='fluorescent_light')
place('industrial_wall_lamp',-4.75,7.02,z=2.25,yaw=90,name='wall_bulkhead')
light('POINT',(-4.52,7.02,2.45),28,(1,.65,.32),size=.13,name='bulkhead_light')

# Entrance wall terminal panels, fed by surface conduits below the high window.
for i,x in enumerate((-3.9,-3.18,-2.46)):
 box('entry_terminal_mount',(x-.26,.16,.73),(x+.26,.28,1.85),panel,.015)
 place('power_box_01',x,.34,z=1.14,yaw=180,scale=1.16,name='entry_terminal')
 cable('entry_conduit',[(x,.22,1.85),(x,.22,2.16),(-4.8,.22,2.16)],.016,steel)
anchors.append('entry_terminal')

# Small scratches, joints and worn remnants of aisle boundary paint.
for y in (2,4,6):box('floor_joint',(-4.83,y,0),(4.83,y+.009,.001),dark)
for x in (-2.95,-1.18):
 for j in range(15):
  y=.7+j*.43
  box('worn_aisle_edge',(x,y,.001),(x+.035,y+rng.uniform(.25,.39),.002),ochre)
for i in range(35):
 x=rng.uniform(-4.7,4.65);y=rng.uniform(.3,7.7)
 box('slab_scuff',(x,y,.001),(x+rng.uniform(.02,.12),y+.004,.0018),dark)

print('MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'electrical_room.blend',anchors,[-4.7,.35,4.65,7.65],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'electrical_room',[
 ((-2.55,.9,1.5),(-2.1,6.8,1.65)),
 ((-2.05,6.65,1.5),(-3.1,1.8,1.55)),
 ((2.25,2.65,1.5),(3.25,7.35,1.42)),
 ((3.1,6.05,1.5),(2.7,.6,1.35)),
 ((-2.38,3.25,1.5),(-3.8,3.3,1.36)),
 ((2.95,5.8,1.5),(2.8,7.35,1.22)),
 ((2.55,3.35,1.5),(4.25,3.6,1.05)),
 ],samples=48,threads=16)
