"""A timber and plaster tea house, with a hall and a quiet preparation room."""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *

s=reset(); rng=random.Random(128); H_=3.25
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
s.view_settings.exposure=.60
# Do not leave backup blends outside the scene's delivery path on rebuild.
bpy.context.preferences.filepaths.save_version=0
floor=pbr('WoodFloor070',2.1,tint=(.68,.52,.36),rough=.63,bump=.25)
plaster=pbr('Plaster003',2.8,tint=(.76,.68,.52),rough=.83,bump=.13)
sideplaster=pbr('Plaster003',2.8,tint=(.51,.58,.44),rough=.85,bump=.12)
wood=pbr('Wood051',2.,tint=(.24,.12,.063),rough=.53,bump=.20)
boards=pbr('Planks037A',2.2,tint=(.34,.22,.13),rough=.63,bump=.25)
# Limewash covers the coarse colour variation of the underlying plaster texture.
# Retain fine irregularity while removing the rejected raised stucco appearance.
for material,paint in [(plaster,(.56,.49,.37)),(sideplaster,(.34,.40,.29))]:
 nt=material.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 src=bs.inputs['Base Color'].links[0].from_socket
 mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MIX';mix.inputs[0].default_value=.88
 mix.inputs[2].default_value=(*paint,1);nt.links.new(src,mix.inputs[1]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
 for node in nt.nodes:
  if node.type=='BUMP':node.inputs['Strength'].default_value=.10;node.inputs['Distance'].default_value=.0015
stone=pbr('Tiles107',1.7,tint=(.47,.46,.40),rough=.72)
clay=flat('unglazed red clay',(.23,.069,.028),.72)
celadon=flat('soft celadon glaze',(.28,.43,.34),.29)
tinmats=[flat('tin aged green',(.12,.19,.15),.55,.55),flat('tin umber',(.24,.14,.065),.5,.5),flat('tin charcoal',(.09,.10,.095),.51,.65)]
paper=flat('warm opaque lamp paper',(.72,.48,.23),.8,emit=(1,.53,.19),strength=.65)
box('hall_floor',(-5.5,0,-.12),(2.5,8,0),floor)
box('side_floor',(2.5,0,-.12),(6,8,0),stone)
box('ceiling',(-5.65,-.15,H_),(6.15,8.15,H_+.18),plaster)
wall('south',(-5.5,0),(6,0),H_,.22,plaster,[(.8,2.75,.83,2.65),(2.95,4.2,0,2.5),(4.4,6.4,.83,2.65),(8.3,10.5,.9,2.65)],base=wood,frame=wood)
for k in range(6):
 x=-2.55+k*1.25/6
 box('entrance_door_plank',(x+.003,-.045,.015),(x+1.25/6-.003,.055,2.49),boards,.008)
for z in [.16,.95,2.32]:box('entrance_door_crosspiece',(-2.54,.055,z),(-1.31,.09,z+.095),wood,.008)
box('entrance_door_latch',(-1.50,.09,1.05),(-1.42,.13,1.22),tinmats[2],.015)
wall('north',(-5.5,8),(6,8),H_,.22,plaster,base=wood)
wall('west',(-5.5,0),(-5.5,8),H_,.22,plaster,base=wood)
wall('east',(6,0),(6,8),H_,.22,sideplaster,[(2.0,4.25,.9,2.65)],base=wood,frame=wood)
wall('room_partition',(2.5,0),(2.5,8),H_,.18,sideplaster,[(2.8,4.6,0,2.65)],base=wood,frame=wood)
box('side_lower_ceiling',(2.61,.12,3.02),(5.88,7.88,3.25),sideplaster)
# Timber dado, framing and exposed beams give the rooms a legible construction.
box('west_dado',(-5.38,.13,.14),(-5.34,7.88,.83),boards)
box('west_rail',(-5.36,.13,.83),(-5.30,7.88,.90),wood,.015)
box('north_dado',(-5.37,7.84,.14),(5.88,7.88,.88),boards)
box('north_rail',(-5.37,7.78,.88),(5.88,7.87,.94),wood,.015)
for x in [-5.27,-1.45,2.5,5.78]:
 box('ceiling_beam',(x-.10,.12,2.99),(x+.10,7.88,3.25),wood,.015)
for y in [.20,3.5,7.78]:
 box('cross_beam',(-5.38,y-.09,3.08),(5.88,y+.09,3.25),wood,.015)
for x,y in [(-5.27,.22),(-5.27,3.5),(-5.27,7.78),(2.5,2.7),(2.5,4.7),(5.78,7.78)]:
 box('timber_post',(x-.09,y-.09,0),(x+.09,y+.09,3.12),wood,.012)
for a,b in [(-4.7,-2.75),(-1.1,.9),(2.8,5.0)]:
 mullions('south_lattice',(a,0),(b,0),.83 if a<2 else .9,2.65,wood,6,4,.028,.035)
 light('AREA',((a+b)/2,.02,1.74),1,size=(b-a,1.78),rot=(90,0,0),portal=True,name='window_portal')
mullions('east_lattice',(6,2),(6,4.25),.9,2.65,wood,7,4,.028,.035)
light('AREA',(5.98,3.125,1.77),1,size=(2.25,1.75),rot=(90,0,-90),portal=True,name='east_portal')
world_hdri('abandoned_pathway',1.2,110)

def lathe(name,x,y,z,profile,mat,n=48):
 # World-space rings, including inner walls on the tea cups.
 verts=[(x+r*math.cos(2*math.pi*i/n),y+r*math.sin(2*math.pi*i/n),z+h) for r,h in profile for i in range(n)]
 faces=[]
 for k in range(len(profile)-1):
  for i in range(n):
   j=(i+1)%n; faces.append((k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i))
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(mat);me.update()
 ob=bpy.data.objects.new(name,me);s.collection.objects.link(ob)
 for p in me.polygons:p.use_smooth=True
 return ob

def tin(x,y,z,r=.085,h=.19,mat=None):
 mat=mat or rng.choice(tinmats)
 lathe('tea_tin',x,y,z,[(0,0),(r,0),(r,.012),(r,h-.025),(r*1.04,h-.025),(r*1.04,h),(0,h)],mat)
 lathe('tin_lid_rim',x,y,z,[(r*1.046,h-.026),(r*1.046,h-.018)],tinmats[2])

def cup(x,y,z):
 lathe('small_tea_cup',x,y,z,[(0,0),(.023,0),(.026,.01),(.039,.047),(.038,.052),(.033,.052),(.022,.014),(0,.014)],celadon)

def tea_service(x,y,z,angle=0):
 box('tea_tray',(x-.26,y-.18,z),(x+.26,y+.18,z+.023),wood,.01)
 for yy in [-.175,.175]:box('tray_rim',(x-.26,y+yy-.006,z+.023),(x+.26,y+yy+.006,z+.04),wood,.005)
 pot=place('tea_set_01',x-.09,y+.018,z=z+.023,scale=.8,yaw=angle,only=['teapot'],name='clay_teapot')
 for ob in pot:
  ob.data=ob.data.copy();ob.data.materials.clear();ob.data.materials.append(clay)
 for dx,dy in [(.115,-.09),(.16,.065),(-.08,-.105)]:cup(x+dx,y+dy,z+.023)

# Three groups of low tea tables, with slightly irregular seats and serving trays.
for i,(x,y) in enumerate([(-3.65,2.0),(-3.55,5.35),(.35,1.45)]):
 yaw=[2,-3,5][i]
 place('chinese_tea_table',x,y,yaw=yaw,scale=1.15,name=f'low_table_{i}')
 tea_service(x,y,top('chinese_tea_table',1.15),yaw)
 if i<2:
  place('chinese_sofa',-4.76,y,yaw=90,scale=.85,name=f'carved_settee_{i}')
  place('chinese_stool',x+.12,y+.96,yaw=rng.uniform(-8,8),scale=.74,name='guest_stool')
  place('chinese_stool',x+.18,y-.90,yaw=rng.uniform(-10,10),scale=.74,name='guest_stool')
 else:
  place('chinese_armchair',1.48,1.5,yaw=-86,scale=.70,name='east_armchair')
  place('chinese_stool',-.60,1.38,yaw=-8,scale=.74,name='guest_stool')

# North wall service furniture and two eye-height carved cabinets.
place('chinese_cabinet',-4.40,7.48,scale=.76,name='north_cabinet')
place('chinese_commode',-.75,7.42,scale=.55,name='service_commode')
countertop=top('chinese_commode',.55)
tea_service(-1.3,7.37,countertop)
place('wicker_basket_01',.0,7.4,z=countertop,scale=.8,yaw=-7,name='counter_basket')
place('antique_ceramic_vase_01',-3.31,7.35,scale=.85,name='floor_vase')
place('chinese_cabinet',1.65,7.46,scale=.76,name='herb_cabinet')
place('chinese_console_table',-5.02,3.65,yaw=90,scale=.70,name='wall_console')
place('antique_ceramic_vase_01',-5.02,3.65,z=top('chinese_console_table',.70),scale=.72,name='console_vase')
for cx in [-4.40,1.65]:
 levels=shelf_levels(cx,7.43,2.13,minz=1.05,gap=.20)
 print('CABINET_SHELVES',cx,levels,flush=True)
 for j,zz in enumerate(levels):
  if zz>2.0:continue
  tin(cx-.23,7.42,zz,r=.075,h=.18)
  place('ceramic_pot',cx+.17,7.42,z=zz,scale=.37,yaw=rng.uniform(-15,15),name='cabinet_tea_pot')
place('potted_plant_01',-5.0,.64,scale=.8,name='window_plant')
place('wicker_basket_02',1.82,6.37,yaw=-9,name='floor_basket')

# Freestanding carved screens nest against the partition; the central door stays clear.
place('chinese_screen_panels',2.18,1.42,yaw=90,scale=1.17,name='entry_screen')
place('chinese_screen_panels',2.18,6.10,yaw=90,scale=1.17,name='inner_screen')

def shelf(name,x,y,w=1.25):
 # Purpose-built open shelving for pots and unlabelled tea tins.
 box(name+'_back',(x-w/2,y+.17,.13),(x+w/2,y+.21,2.18),boards)
 for dx in [-w/2,w/2]:box(name+'_upright',(x+dx-.035,y-.20,0),(x+dx+.035,y+.22,2.23),wood,.012)
 for j,z in enumerate([.16,.62,1.08,1.54,2.0]):
  box(name+'_board',(x-w/2,y-.22,z-.04),(x+w/2,y+.22,z),wood,.01)
  if j==4:continue
  for k in range(5):
   xx=x-w*.38+k*w*.19+rng.uniform(-.022,.022)
   yy=y+rng.uniform(-.045,.045)
   pick=rng.random()
   if pick<.34:
    aid='ceramic_pot' if j%2==0 else 'antique_ceramic_vase_01'
    sc=.32 if aid=='ceramic_pot' else .55
    place(aid,xx,yy,z=z,yaw=rng.uniform(-25,25),scale=sc,name='shelf_pottery')
   elif pick<.49:
    place('tea_set_01',xx,yy,z=z,scale=.64,only=['teapot'],yaw=-12,name='shelf_teapot')
   else:tin(xx,yy,z,r=rng.uniform(.065,.083),h=rng.uniform(.16,.25))

shelf('hall_tea_shelf',.92,5.28,1.45)
shelf('side_pot_shelf',3.47,7.55,1.38)
shelf('side_tin_shelf',5.02,7.55,1.35)
place('chinese_commode',5.52,5.82,yaw=-90,scale=.46,name='side_preparation_cabinet')
ztop=top('chinese_commode',.46)
tea_service(5.49,5.56,ztop,85)
place('ceramic_pot',5.50,6.29,z=ztop,scale=.52,name='prep_pot')
place('wicker_basket_02',4.82,6.85,scale=.9,yaw=-8,name='supply_basket')
place('chinese_tea_table',4.35,1.52,scale=1.2,yaw=-3,name='private_tea_table')
tea_service(4.35,1.52,top('chinese_tea_table',1.2),4)
place('chinese_stool',3.43,1.62,scale=.74,yaw=5,name='private_stool')
place('chinese_armchair',5.30,1.55,scale=.7,yaw=-90,name='private_armchair')
place('potted_plant_02',5.48,.58,scale=.65,name='side_plant')

for i,(x,y,p) in enumerate([(-3.6,2.1,85),(-3.6,5.4,90),(.15,4.25,110),(4.35,2.0,70),(4.3,6.0,80)]):
 sc=.72
 place('chinese_chandelier',x,y,z=(3.02 if x>2.5 else H_)-top('chinese_chandelier',sc),scale=sc,name='carved_hanging_lamp')
 # An opaque lit paper core and a soft warm bulb beneath the visible fixture.
 lathe('lamp_paper_core',x,y,(3.02 if x>2.5 else H_)-.39,[(0,0),(.13,0),(.13,.22),(0,.22)],paper)
 light('POINT',(x,y,(3.02 if x>2.5 else H_)-.57),p,col=(1,.65,.32),size=.20,name='warm_lamp')


# Full tea-house stock: ceramic services, cups, seasonal tins and wrapped tea.
linen=pbr('Fabric081C',.45,tint=(.38,.30,.18),bump=.16,rough=.92)
porcelain=flat('warm ivory porcelain',(.70,.69,.57),.30)
blue=flat('cobalt ceramic decoration',(.025,.064,.12),.38)
wrap=flat('unprinted tea cake paper',(.43,.32,.17),.88)
cord=flat('natural tying cord',(.25,.17,.09),.9)

def bowl(x,y,z,r=.09,mat=celadon):
 return lathe('serving_bowl',x,y,z,[(0,0),(r*.45,0),(r*.48,.012),(r,.065),(r,.072),(r*.91,.072),(r*.41,.021),(0,.021)],mat)

def gaiwan(x,y,z):
 lathe('gaiwan_saucer',x,y,z,[(0,0),(.045,0),(.070,.012),(.070,.018),(.04,.011),(0,.011)],porcelain)
 lathe('gaiwan_bowl',x,y,z+.011,[(0,0),(.027,0),(.052,.063),(.048,.067),(.023,.014),(0,.014)],porcelain)
 lathe('gaiwan_lid',x,y,z+.067,[(0,.025),(.014,.025),(.015,.017),(.047,.002),(.047,0),(0,0)],porcelain)
 lathe('gaiwan_blue_rim',x,y,z+.011,[(.050,.060),(.051,.063)],blue)

def cake(x,y,z,r=.105):
 lathe('wrapped_tea_cake',x,y,z,[(0,0),(r*.94,0),(r,.008),(r,.032),(r*.91,.038),(0,.038)],wrap)
 for off in [-.024,.024]:box('tea_cake_string',(x-r*.85,y+off-.001,z+.038),(x+r*.85,y+off+.001,z+.040),cord)

def brushpot(x,y,z):
 lathe('bamboo_utensil_holder',x,y,z,[(0,0),(.034,0),(.034,.112),(.030,.112),(.030,.013),(0,.013)],wood)
 for k in range(5):
  dx,dy=rng.uniform(-.019,.019),rng.uniform(-.019,.019)
  box('bamboo_tea_scoop',(x+dx-.003,y+dy-.003,z+.013),(x+dx+.003,y+dy+.003,z+rng.uniform(.16,.21)),boards,.002)

def stack_cups(x,y,z,count=3):
 for k in range(count):cup(x+rng.uniform(-.002,.002),y,z+k*.033)

def localbox(name,x,y,lo,hi,mat,yaw=0,bevel=.005):
 ob=box(name,lo,hi,mat,bevel)
 R=Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(yaw),4,'Z')
 ob.data.transform(R)
 return ob

def wallrack(name,x,y,width,yaw=0,levels=(1.48,1.99)):
 # A shallow display rack with bracket-supported shelves; coordinates stay world-space.
 def pt(u,v):
  a=math.radians(yaw);return x+u*math.cos(a)-v*math.sin(a),y+u*math.sin(a)+v*math.cos(a)
 for u in [-width/2+.055,width/2-.055]:
  localbox(name+'_stile',x,y,(u-.028,.08,levels[0]-.24),(u+.028,.13,levels[-1]+.32),wood,yaw)
 for j,z in enumerate(levels):
  localbox(name+'_shelf',x,y,(-width/2,-.17,z-.035),(width/2,.14,z),boards,yaw)
  for u in [-width/2+.08,width/2-.08]:
   localbox(name+'_bracket',x,y,(u-.025,-.14,z-.13),(u+.025,.1,z-.036),wood,yaw)
  n=int(width/.23)
  for k in range(n):
   u=-width/2+.14+k*(width-.28)/max(1,n-1)
   px,py=pt(u,-.015+rng.uniform(-.02,.02))
   typ=(k+2*j)%7
   if typ==0:place('antique_ceramic_vase_01',px,py,z=z,scale=.61,yaw=rng.uniform(0,360),name=name+'_blue_vase')
   elif typ==1:place('tea_set_01',px,py,z=z,scale=.60,only=['teapot'],yaw=yaw+rng.uniform(-15,15),name=name+'_pot')
   elif typ==2:gaiwan(px,py,z)
   elif typ==3:
    for q in range(3):cake(px,py,z+.04*q,r=.092)
   elif typ==4:
    for q in range(3):bowl(px,py,z+q*.045,r=.077,mat=porcelain)
   else:tin(px,py,z,r=rng.uniform(.060,.078),h=rng.uniform(.18,.27))

wallrack('west_display_south',-5.26,1.95,2.05,90)
wallrack('west_display_north',-5.26,5.35,2.10,90)
wallrack('service_wall_display',-.70,7.76,2.75,0,(1.64,2.15))
# Back of the side room and its partition become a working tea preparation area.
wallrack('side_partition_display',2.72,5.95,1.90,90,(1.38,1.93))
wallrack('side_east_display',5.76,5.82,2.10,-90,(1.58,2.12))

# Low, slim window cupboards add occupied surfaces without blocking the glazing.
def window_console(name,x,y,width,yaw=0):
 localbox(name+'_body',x,y,(-width/2,-.18,.13),(width/2,.18,.65),boards,yaw)
 localbox(name+'_top',x,y,(-width/2-.04,-.20,.65),(width/2+.04,.20,.70),wood,yaw)
 for u in [-width/2+.06,width/2-.06]:
  for v in [-.12,.12]:localbox(name+'_feet',x,y,(u-.033,v-.033,0),(u+.033,v+.033,.14),wood,yaw)
 for k in range(5):
  u=-width*.40+k*width*.20
  localbox(name+'_panel',x,y,(u-width*.09,-.194,.20),(u+width*.09,-.181,.58),wood,yaw)
 for k in range(int(width/.24)):
  u=-width*.40+k*.24;a=math.radians(yaw);px=x+u*math.cos(a);py=y+u*math.sin(a)
  if k%3==0:gaiwan(px,py,.70)
  elif k%3==1:stack_cups(px,py,.70,4)
  else:tin(px,py,.70,r=.072,h=.20)
window_console('south_window_cupboard',-.10,.34,1.85,180)
window_console('side_window_cupboard',4.06,.36,1.95,180)
window_console('east_window_cupboard',5.66,3.16,1.85,-90)

# Tea tables are in use: bowls, covered gaiwans, cups and a folded cloth around each tray.
for x,y,sc in [(-3.65,2.,1.15),(-3.55,5.35,1.15),(.35,1.45,1.15),(4.35,1.52,1.2)]:
 z=top('chinese_tea_table',sc)
 bowl(x-.29,y+.29,z,r=.105,mat=porcelain)
 gaiwan(x+.28,y+.28,z)
 box('folded_table_cloth',(x-.33,y-.35,z),(x-.07,y-.24,z+.016),linen,.006)
 cup(x+.31,y-.26,z+.004)
 brushpot(x-.32,y+.03,z)
 # A bamboo coaster under the spare cup.
 lathe('small_bamboo_coaster',x+.31,y-.26,z,[(0,0),(.055,0),(.055,.004),(0,.004)],boards)

# Additional preparation wares on the long north sideboard.
for x in [-.86,-.63,-.39]:
 gaiwan(x,7.54,countertop)
for x in [-1.73,-1.52,-1.29,-1.06]:
 stack_cups(x,7.18,countertop,3)
brushpot(.20,7.22,countertop)
for k in range(3):cake(-.35,7.22,countertop+k*.04)
box('counter_linen',(-.75,7.22,countertop),(-.48,7.38,countertop+.014),linen,.006)
for y in [5.12,5.31,6.51]:
 tin(5.52,y,ztop,r=.072,h=.22)
brushpot(5.42,6.10,ztop)
for y in [5.94,6.14]:stack_cups(5.68,y,ztop,4)

# Uneven low stacks and reserves are kept at room edges, clear of the connecting aisle.
for x,y,sc in [(-2.8,7.38,1.5),(3.14,6.95,1.4),(4.60,7.01,1.3)]:
 basket=place('wicker_basket_02',x,y,scale=sc,yaw=rng.uniform(-15,15),only=['base'],name='reserve_tea_hamper')
 bz=max((ob.matrix_world@Vector(v)).z for ob in basket for v in ob.bound_box)
 place('wicker_basket_01',x+.025,y,z=bz,scale=sc*.82,yaw=8,name='stacked_basket')
for x,y in [(-4.91,6.75),(2.98,4.94)]:
 place('ceramic_pot',x,y,scale=.74,yaw=rng.uniform(-30,30),name='floor_storage_crock')
place('wooden_bucket_01',5.49,4.60,scale=.8,name='cleaning_bucket')
place('wooden_broom',5.76,4.67,yaw=-90,scale=.90,name='broom_against_wall')
place('chinese_stool',-.02,6.90,scale=.74,yaw=12,name='server_stool')
place('chinese_stool',3.12,.87,scale=.70,yaw=8,name='spare_private_stool')

# Timber ceiling slats and lattice friezes break up blank upper walls.
for y in [.62,1.21,1.83,2.46,4.02,4.66,5.30,5.93,6.57,7.20]:
 box('hall_ceiling_rafter',(-5.30,y-.035,3.17),(2.40,y+.035,3.25),wood,.006)
 box('side_ceiling_rafter',(2.61,y-.03,2.96),(5.88,y+.03,3.02),wood,.006)
for x,y,w,yaw in [(-5.36,3.7,7.0,90),(-.1,7.86,9.8,0),(2.615,1.35,2.1,90),(2.615,6.12,3.2,90),(5.86,5.96,3.5,-90)]:
 for z in [2.57,2.82]:localbox('lattice_frieze_rail',x,y,(-w/2,-.025,z),(w/2,.025,z+.035),wood,yaw)
 for i in range(int(w/.16)):
  u=-w/2+.10+i*.16
  localbox('lattice_frieze_bar',x,y,(u-.012,-.022,2.605),(u+.012,.022,2.82),wood,yaw)

# Cup and saucer reserves densely fill the previously empty upper shelf boards.
for x,y,w in [(.92,5.28,1.45),(3.47,7.55,1.38),(5.02,7.55,1.35)]:
 for k in range(6):
  xx=x-w*.40+k*w*.16
  if k%2:stack_cups(xx,y,2.,4)
  else:gaiwan(xx,y,2.)
# Small wall sconces with visible opaque paper shades, each fixed to a timber bracket.
for x,y,yaw in [(-5.25,3.68,90),(-2.61,7.75,0),(2.73,2.08,90)]:
 localbox('sconce_wall_plate',x,y,(-.08,.08,1.75),(.08,.14,2.16),wood,yaw)
 localbox('sconce_bracket',x,y,(-.027,-.10,1.80),(.027,.14,1.84),wood,yaw)
 lathe('sconce_paper',x,y,1.84,[(0,0),(.105,0),(.105,.27),(0,.27)],paper)
 for zz in [1.84,2.10]:lathe('sconce_frame_ring',x,y,zz,[(.107,0),(.107,.015)],wood)
 light('POINT',(x,y,1.98),18,col=(1,.73,.45),size=.09,name='wall_lantern_light')

anchors=['north_cabinet','herb_cabinet','service_commode','entry_screen','inner_screen','hall_tea_shelf','side_pot_shelf','side_tin_shelf','side_preparation_cabinet','private_armchair','east_armchair','entrance_door','west_display_south','west_display_north','service_wall_display','side_partition_display','side_east_display']
print('MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'tea_house.blend',anchors,[-5.12,.38,5.62,7.63],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'tea_house',[
 ((-.75,3.35,1.5),(-3.4,6.0,1.25)),
 ((-2.2,6.3,1.5),(-1.1,1.15,1.25)),
 ((-.65,3.9,1.5),(2.9,5.9,1.35)),
 ((3.40,3.65,1.5),(4.6,7.25,1.3)),
 ((4.5,5.0,1.5),(4.15,1.0,1.15)),
 ((-.70,5.85,1.5),(-.70,7.5,1.50)),
 ((4.25,5.72,1.5),(5.54,5.85,1.35)),
 ((-3.60,3.72,1.5),(-5.15,2.25,1.5)),
 ],samples=48,threads=16)
