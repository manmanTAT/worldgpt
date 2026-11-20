"""A working neighbourhood laundromat, with an offset stock room. All units metres."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *

s=reset(); rng=random.Random(2718)
s.view_settings.exposure=.25
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
bpy.context.preferences.filepaths.save_version=0
floor=pbr('Terrazzo013',.55,rough=.72,bump=.18)
plaster=pbr('Plaster007',2.3,tint=(.72,.77,.69),bump=.15)
rearpaint=pbr('PaintedPlaster017',2.,tint=(.50,.62,.58),bump=.16)
ceiling=pbr('Plaster002',2.8,tint=(.78,.79,.73),bump=.12)
tile=pbr('Tiles074',1.2,tint=(.45,.64,.60),bump=.18)
steel=pbr('Metal048A',1.3,rough=.43,bump=.12)
wood=pbr('Wood092',1.8,tint=(.65,.51,.32),bump=.15)
stockfloor=pbr('Concrete030',2.,tint=(.55,.57,.52),bump=.2)
cream=flat('aged appliance enamel',(.69,.72,.65),.38,.16)
blue=flat('faded petrol enamel',(.085,.24,.26),.43,.25)
black=flat('charcoal rubber',(.022,.029,.028),.8)
portmat=flat('opaque recessed drum cover',(.036,.052,.055),.38,.25)
trim=flat('anodised aluminium',(.32,.36,.35),.39,.7)
white=flat('warm white plastic',(.75,.74,.65),.58)
yellow=flat('muted mustard plastic',(.65,.38,.075),.5)
navy=flat('blue basket plastic',(.05,.16,.24),.58)
green=flat('green detergent',(.11,.34,.19),.48)
orange=flat('orange detergent',(.72,.23,.06),.48)
red=flat('indicator red',(.35,.018,.008),.4,emit=(.5,.025,.005),strength=.5)
led=flat('indicator mint',(.12,.43,.27),.4,emit=(.18,.65,.33),strength=.5)
diffuser=flat('fluorescent diffuser',(.8,.85,.79),.6,emit=(.78,.88,1),strength=2)

# Geometric helpers bake all coordinates into the mesh for consistent PBR mapping.
def bake(o,mat):
 o.data.materials.append(mat)
 T=Matrix.Translation(o.location) @ o.rotation_euler.to_matrix().to_4x4() @ Matrix.Diagonal((*o.scale,1))
 o.data.transform(T); o.matrix_world=Matrix.Identity(4)
 for f in o.data.polygons:f.use_smooth=True
 return o
def cylinder(name,p,r,depth,mat,axis=(0,0,1),verts=48):
 bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=depth,location=p)
 o=bpy.context.object;o.name=name
 o.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler()
 return bake(o,mat)
def ring(name,p,major,minor,mat,axis=(0,1,0)):
 bpy.ops.mesh.primitive_torus_add(major_segments=64,minor_segments=12,location=p,major_radius=major,minor_radius=minor)
 o=bpy.context.object;o.name=name;o.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler()
 return bake(o,mat)
def rod(name,a,b,r,mat):
 a,b=Vector(a),Vector(b);return cylinder(name,(a+b)/2,r,(b-a).length,mat,b-a,24)
def turn_objects(objs,origin,yaw):
 T=Matrix.Translation(origin)@Matrix.Rotation(math.radians(yaw),4,'Z')
 for o in objs:o.data.transform(T)

# L-shaped shell: 63 m2 public room plus a 13 m2 stock room with a lower roof.
box('public terrazzo',(0,0,-.14),(10,6.3,0),floor)
box('stock room concrete',(6,6.3,-.14),(10,9.5,0),stockfloor)
box('public ceiling',(-.1,-.1,3.2),(10.1,6.4,3.34),ceiling)
box('stock ceiling',(5.9,6.3,2.78),(10.1,9.6,2.92),ceiling)
wall('front',(0,0),(10,0),3.2,.2,plaster,[(.65,3.65,.72,2.85),(4.05,5.45,0,2.55),(5.85,9.35,.72,2.85)],base=blue,frame=trim)
wall('west',(0,0),(0,6.3),3.2,.2,plaster,base=blue)
wall('east',(10,0),(10,6.3),3.2,.2,plaster,[(4.6,5.85,1.75,2.8)],base=blue,frame=trim)
wall('dryer wall',(0,6.3),(6,6.3),3.2,.2,plaster,base=blue)
wall('partition',(6,6.3),(10,6.3),3.2,.2,rearpaint,[(.85,2.55,0,2.38)],base=blue,frame=white)
wall('stock west',(6,6.3),(6,9.5),2.78,.2,rearpaint,base=blue)
wall('stock north',(6,9.5),(10,9.5),2.78,.2,rearpaint,[(.45,2.25,1.9,2.55)],base=blue,frame=trim)
wall('stock east',(10,6.3),(10,9.5),2.78,.2,rearpaint,base=blue)
box('washer splashback',(.101,.15,.14),(.13,6.18,1.78),tile)
box('folding splashback',(9.87,.18,.14),(9.899,4.5,1.48),tile)
box('west dado cap',(.12,.14,1.78),(.16,6.18,1.82),blue)
box('east dado cap',(9.84,.14,1.48),(9.9,4.5,1.52),blue)
for a,b in ((.65,3.65),(5.85,9.35)):
 mullions('shopfront',(a,0),(b,0),.72,2.85,trim,3,1)
 light('AREA',((a+b)/2,.04,1.78),1,size=(b-a,2.1),rot=(90,0,0),portal=True,name='front portal')
mullions('side window',(10,4.6),(10,5.85),1.75,2.8,trim,2,1)
light('AREA',(9.97,5.22,2.26),1,size=(1.25,1.05),rot=(0,90,0),portal=True,name='side portal')
mullions('stock window',(6.45,9.5),(8.25,9.5),1.9,2.55,trim,3,1)
light('AREA',(7.35,9.46,2.22),1,size=(1.8,.65),rot=(-90,0,0),portal=True,name='stock portal')
# Entrance is an open, framed doorway. No glass anywhere.
box('entrance threshold',(4.05,-.12,0),(5.45,.2,.018),trim)
box('entrance mat',(4.0,.24,.002),(5.55,1.05,.018),black,.018)
for y in (1.15,3.8,6.1):
 box('cross beam',(.1,y-.085,2.99),(9.9,y+.085,3.21),cream)
for x in (2.3,7.1):
 rod('overhead service conduit',(x,.12,3.03),(x,6.18,3.03),.021,trim)
for x,y,power in ((2.6,2.35,140),(3.0,4.8,160),(7.5,3.65,140),(8.1,7.85,100)):
 h=2.78 if y>6.3 else 3.2
 box('light fixing',(x-.52,y-.09,h-.13),(x+.52,y+.09,h),cream,.018)
 box('visible fluorescent fixture',(x-.48,y-.065,h-.15),(x+.48,y+.065,h-.125),diffuser,.012)
 light('AREA',(x,y,h-.17),power,col=(.84,.92,1) if y<6.3 else (1,.82,.6),size=(1.,.18),name='fluorescent')
world_hdri('bethnal_green_entrance',1.1,115)

# Commercial appliances, built as distinct solid cabinets with opaque door centres.
anchors=[]
def machine(name,x,y,yaw,tall=False,colour=cream):
 before=set(s.objects)
 w=.88; d=.85; height=2.15 if tall else 1.24
 box(name+'_body',(-w/2,-d/2,.10),(w/2,d/2,height),colour,.032)
 box(name+'_toe',(-.39,-.39,.035),(.39,.39,.13),black,.012)
 for xx in (-.33,.33):
  for yy in (-.3,.3):cylinder(name+'_foot',(xx,yy,.04),.043,.08,black)
 box(name+'_top',(-.455,-.44,height-.035),(.455,.44,height+.015),steel,.012)
 levels=(.60,1.55) if tall else (.58,)
 for k,z in enumerate(levels):
  paneltop=z+.42
  box(name+'_front'+str(k),(-.414,-.447,z-.44),(.414,-.428,paneltop),colour,.012)
  cylinder(name+'_port',(0,-.465,z),.294,.025,black,(0,1,0))
  ring(name+'_door rim',(0,-.492,z),.264,.034,steel)
  ring(name+'_seal',(0,-.511,z),.224,.016,black)
  cylinder(name+'_opaque door',(0,-.504,z),.218,.012,portmat,(0,1,0))
  # Visible solid drum pattern, subtle rather than a mirror or glass surface.
  for ang in range(0,360,30):
   a=math.radians(ang);cylinder(name+'_drum perforation',(.165*math.sin(a),-.513,z+.165*math.cos(a)),.009,.003,black,(0,1,0),12)
  box(name+'_latch',(.255,-.553,z-.07),(.32,-.496,z+.08),black,.022)
  for xx in (-.36,.36):
   for zz in (z-.37,z+.36):cylinder(name+'_screw',(xx,-.46,zz),.007,.009,trim,(0,1,0),12)
 control=height-.13 if not tall else 1.065
 box(name+'_controls',(-.39,-.473,control-.095),(.39,-.449,control+.095),blue,.007)
 cylinder(name+'_dial',(-.23,-.496,control),.047,.035,white,(0,1,0),32)
 box(name+'_dial marker',(-.234,-.518,control+.012),(-.228,-.516,control+.037),black)
 box(name+'_display',(-.1,-.487,control-.035),(.075,-.475,control+.035),black,.006)
 for j in range(3):box(name+'_status',(-.075+j*.042,-.489,control-.005),(-.061+j*.042,-.487,control+.007),led)
 box(name+'_coinplate',(.15,-.486,control-.065),(.30,-.473,control+.065),steel,.004)
 box(name+'_coin slot',(.213,-.49,control-.035),(.223,-.487,control+.035),black)
 if not tall:
  box(name+'_drawer',(-.355,-.459,.96),(-.09,-.443,1.045),cream,.006)
  box(name+'_drawer grip',(-.30,-.469,.988),(-.145,-.457,1.005),trim,.004)
 for j in range(7):box(name+'_base vent',(-.25+j*.077,-.457,.17),(-.20+j*.077,-.447,.181),black)
 turn_objects(set(s.objects)-before,(x,y,0),yaw)
 anchors.append(name)
for i,y in enumerate((1.05,2.10,3.15,4.20,5.25)):
 machine('washer_%02d'%i,.67,y,90,colour=cream if i!=3 else white)
 rod('washer feed riser',(.23,y,1.24),(.23,y,2.32),.022,trim)
 cylinder('isolation valve',(.27,y,1.85),.06,.025,red,(1,0,0),24)
 rod('valve connection',(.22,y,1.85),(.31,y,1.85),.022,trim)
rod('water supply rail',(.23,.65,2.32),(.23,5.8,2.32),.028,trim)
for i,x in enumerate((1.82,2.89,3.96,5.03)):
 machine('dryer_%02d'%i,x,5.73,0,True,blue if i in (0,4) else cream)
 rod('dryer exhaust',(x,5.9,2.16),(x,5.9,2.81),.10,trim)
 ring('duct joint',(x,5.9,2.53),.102,.009,trim,axis=(0,0,1))

# Two folding tables: one island, one along the east wall. Substantial open aisles.
def table(name,x,y,w,d):
 box(name+'_top',(x-w/2,y-d/2,.9),(x+w/2,y+d/2,.96),wood,.025)
 box(name+'_edge',(x-w/2-.008,y-d/2-.008,.88),(x+w/2+.008,y+d/2+.008,.91),blue,.012)
 for dx in (-w/2+.12,w/2-.12):
  for dy in (-d/2+.1,d/2-.1):
   box(name+'_leg',(x+dx-.025,y+dy-.025,.015),(x+dx+.025,y+dy+.025,.89),trim,.008)
   box(name+'_foot',(x+dx-.038,y+dy-.038,0),(x+dx+.038,y+dy+.038,.035),black,.008)
 box(name+'_lower shelf',(x-w/2+.09,y-d/2+.07,.23),(x+w/2-.09,y+d/2-.07,.265),wood,.009)
 anchors.append(name)
table('island folding table',4.55,2.1,2.55,.95)
table('east folding counter',9.35,3.05,.92,2.7)

def basket(name,x,y,z,col,yaw=0):
 before=set(s.objects)
 box(name+'_base',(-.30,-.21,0),(.30,.21,.034),col,.027)
 for h in (.055,.12,.185,.25,.31):
  for yy in (-.211,.211):box(name+'_long rib',(-.315,yy-.012,h),(.315,yy+.012,h+.027),col,.009)
  for xx in (-.307,.307):box(name+'_end rib',(xx-.012,-.21,h),(xx+.012,.21,h+.027),col,.009)
 for xx in (-.285,-.19,-.095,0,.095,.19,.285):
  for yy in (-.211,.211):box(name+'_upright',(xx-.012,yy-.012,.025),(xx+.012,yy+.012,.34),col,.008)
 for xx in (-.307,.307):
  for yy in (-.175,-.085,.085,.175):box(name+'_end upright',(xx-.012,yy-.012,.025),(xx+.012,yy+.012,.34),col,.008)
  box(name+'_handle',(xx-.025,-.095,.355),(xx+.025,.095,.385),col,.018)
 turn_objects(set(s.objects)-before,(x,y,z),yaw)
 return .385

# Real scanned cleaning bottles plus solid, handled detergent jugs without text labels.
def jug(name,x,y,z,col,yaw=0):
 before=set(s.objects)
 box(name+'_bottle',(-.084,-.057,0),(.084,.057,.235),col,.036)
 box(name+'_shoulder',(-.06,-.05,.19),(.052,.05,.278),col,.031)
 cylinder(name+'_cap',(-.023,0,.29),.034,.043,white)
 # Side handle is rigid moulded plastic, not a transparent material.
 ring(name+'_handle',(.081,0,.205),.048,.012,col,axis=(0,1,0))
 box(name+'_label',(-.061,-.058,.058),(.061,-.056,.157),white,.012)
 box(name+'_label band',(-.061,-.060,.11),(.061,-.058,.132),col,.004)
 turn_objects(set(s.objects)-before,(x,y,z),yaw)
basket('island basket',3.78,2.10,.96,yellow,-9)
basket('blue waiting basket',5.25,2.12,.96,navy,5)
jug('left detergent',4.42,2.30,.96,green,12)
jug('orange softener',4.66,2.28,.96,orange,-8)
place('bleach_bottle',4.87,2.29,z=.96,yaw=13,name='table bleach')
place('plastic_crate_02',4.15,2.1,z=.265,yaw=-3,scale=1.12,name='under table crate')
place('wicker_basket_01',5.18,2.08,z=.265,scale=1.35,yaw=5,name='under table wicker')
basket('east basket',9.35,2.14,.96,white,3)
place('plastic_crate_02',9.35,3.8,z=.96,yaw=88,scale=1.08,name='east crate')
for i in range(5):jug('east detergent',9.49+rng.uniform(-.035,.035),2.7+i*.19,.96,[green,blue,orange][i%3],rng.uniform(-14,14))
place('multi_cleaner_bottle',9.17,3.35,z=.96,yaw=-9,name='counter cleaner')
place('plastic_bottle_gallon',9.35,3.25,z=.265,yaw=20,scale=1.2,name='spare gallon')
for x,y,sc,yaw in ((2.0,.45,1.25,180),(7.6,.45,1.3,180)):
 place('painted_wooden_bench',x,y,scale=sc,yaw=yaw,name='waiting bench')
basket('floor basket',8.75,.72,0,navy,13)
place('plastic_bottle_gallon',.69,1.05,z=1.255,scale=1.1,yaw=12,name='washer gallon')
place('multi_cleaner_bottle',.68,3.16,z=1.255,yaw=88,name='washer cleaner')
jug('washer detergent',.68,4.20,1.255,orange,90)

# Customer supply cabinet sits on the partition; its panels supply a large textured anchor.
box('supply cabinet_body',(8.79,5.83,.12),(9.82,6.15,2.20),blue,.022)
for z in (.3,.85,1.4,1.95):
 box('supply cabinet_shelf',(8.82,5.65,z),(9.79,6.13,z+.035),wood,.008)
 for i in range(5):jug('retail jug',8.94+i*.17,5.86+rng.uniform(-.025,.025),z+.035,[green,orange,blue][(i+int(z*10))%3],rng.uniform(-12,12))
anchors.append('supply cabinet')
place('wall_clock',6.1,6.175,z=2.47,scale=1.2,name='clock')
# Power panel on the east wall with visible conduit connections.
place('power_box_01',9.82,5.66,z=1.06,yaw=-90,name='power panel')
rod('power conduit',(9.82,5.66,1.56),(9.82,5.66,3.06),.018,trim)

# Stock room: shelves, real scanned bags and uneven supply groups.
racks=[(6.78,9.08,0,'stock rack west'),(8.02,9.08,0,'stock rack north'),(9.49,8.36,-90,'stock rack east')]
for x,y,yaw,name in racks:
 place('steel_frame_shelves_01',x,y,yaw=yaw,name=name);anchors.append(name)
 levels=sorted(shelf_levels(x,y,2.23))
 for n,lv in enumerate(levels):
  for j,u in enumerate((-.34,0,.34)):
   a=math.radians(yaw);u+=rng.uniform(-.025,.025);v=rng.uniform(-.035,.035)
   px=x+u*math.cos(a)-v*math.sin(a);py=y+u*math.sin(a)+v*math.cos(a)
   if (n+j)%3==0:
    place('cardboard_box_01',px,py,z=lv+.002,yaw=yaw+rng.uniform(-5,5),scale=.58,name='stock carton')
   elif (n+j)%3==1:
    place('plastic_bottle_gallon',px,py,z=lv+.002,yaw=yaw+rng.uniform(-16,16),scale=.94,name='stock gallon')
   else:
    jug('stock detergent',px,py,lv+.002,[orange,green,blue][n%3],yaw+rng.uniform(-15,15))
for x,y,sc,yaw in ((6.48,7.03,.95,15),(6.53,7.64,1.05,-18),(7.03,8.14,.84,32)):
 place('trashbag',x,y,scale=sc,yaw=yaw,name='sealed laundry sack')
place('hand_truck',9.43,6.94,yaw=-75,scale=.85,name='stock trolley')
place('plastic_broom',6.45,8.55,yaw=90,name='stock broom')
for i,(x,y) in enumerate(((8.9,8.95),(8.94,8.55))):
 place('cardboard_box_01',x,y,yaw=12-i*20,scale=.72,name='floor carton')
place('cardboard_box_01',8.9,8.95,z=top('cardboard_box_01',.72),yaw=4,scale=.6,name='stacked carton')
box('stock work shelf',(6.12,6.59,.95),(6.67,7.8,1.0),wood,.015)
for y in (6.7,7.65):box('stock work bracket',(6.12,y,.68),(6.49,y+.035,.95),trim,.008)
place('boombox',6.4,7.15,z=1.0,yaw=90,scale=.55,name='staff radio')
place('bleach_bottle',6.36,7.58,z=1.0,yaw=80,name='stock bleach')

# Small fixed wear marks and chips near heavily used edges; no loose clutter in aisles.
wear=flat('dark floor scuffs',(.20,.22,.19),.9)
for i in range(32):
 x=rng.choice((rng.uniform(1.2,1.65),rng.uniform(8.45,8.75)))
 y=rng.uniform(1.1,5.3)
 box('floor scuff',(x,y,.001),(x+rng.uniform(.025,.095),y+rng.uniform(.003,.008),.0015),wear)
for y in (1.0,2.1,3.2,4.3,5.4):
 box('wall socket',(.135,y,2.05),(.17,y+.075,2.16),white,.008)
 for z in (2.083,2.12):cylinder('socket pin hole',(.172,y+.037,z),.006,.003,black,(1,0,0),12)

meta=dict(kind='interior',floor_max=.12)
s['laundromat_mesh_count']=sum(o.type=='MESH' for o in s.objects)
s['laundromat_materials']=['Terrazzo013','Plaster007','PaintedPlaster017','Plaster002','Tiles074','Metal048A','Wood092','Concrete030']
finish(ROOT/'out'/'laundromat.blend',anchors,[.35,.3,9.65,9.15],meta)
preview(ROOT/'previews'/'laundromat',[
 ((5.1,1.15,1.5),(2.6,4.45,1.25)),
 ((2.0,4.45,1.5),(7.7,2.3,1.2)),
 ((6.55,3.85,1.5),(8.05,6.95,1.35)),
 ((7.7,6.95,1.5),(8.1,9.15,1.25)),
 ((2.6,2.7,1.5),(.75,3.15,1.05)),
 ((5.05,3.65,1.5),(4.45,2.1,1.03)),
 ((8.65,8.0,1.5),(6.5,7.5,1.0)),
],samples=48,threads=16)
