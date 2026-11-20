"""An occupied joiner's workshop, with a separate timber and finishing store."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(8219)
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
s.view_settings.exposure=.95
bpy.context.preferences.filepaths.save_version=0
if hasattr(bpy.context.preferences.filepaths,'use_save_preview'):bpy.context.preferences.filepaths.use_save_preview=False
s.render.image_settings.file_format='PNG'
# All sizes of imported models checked against catalog/models.json.
fl=pbr('Concrete044D',2.3,tint=(.58,.46,.31),bump=.22)
br=pbr('Bricks110A',1.35,tint=(.72,.65,.52),bump=.25)
# The masonry atlas has tall cells; compress its vertical repeat to real brick courses.
next(n for n in br.node_tree.nodes if n.type=='MAPPING').inputs['Scale'].default_value=(1/1.1,1/1.1,1/.50)
pl=pbr('Plaster002',2.1,tint=(.52,.56,.45),bump=.17)
wood=pbr('Wood066',1.8,tint=(.87,.74,.54),rough=.68,bump=.22)
raw=pbr('Wood096',1.7,tint=(.78,.65,.44),bump=.25)
darkwood=pbr('Planks023A',1.9,tint=(.70,.58,.40),bump=.23)
roof=pbr('Concrete031',2.4,tint=(.55,.54,.47),bump=.12)
steel=pbr('Metal049A',.8,tint=(.30,.33,.30),bump=.18)
iron=flat('blackened iron',(.055,.066,.062),.65,.65)
cream=flat('aged enamel',(.44,.46,.37),.67,.25)
dust=flat('pale sawdust',(.52,.34,.16),.98)
endgrain=pbr('Wood096',.65,tint=(.6,.46,.28),bump=.17)
# Mesh rotations are baked into vertices, retaining world-space material mapping.
def rb(name,center,dim,mat,yaw=0,bevel=.003):
 x,y,z=center;dx,dy,dz=dim
 o=box(name,(x-dx/2,y-dy/2,z-dz/2),(x+dx/2,y+dy/2,z+dz/2),mat,bevel)
 if yaw:
  M=Matrix.Translation(center)@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation((-x,-y,-z))
  o.data.transform(M)
 return o

def rod(name,a,b,r,mat,verts=12):
 a,b=Vector(a),Vector(b);d=b-a
 bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=d.length,location=(a+b)/2)
 o=bpy.context.object;o.name=name;o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
 o.data.materials.append(mat);bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 return o

def bolt(x,y,z):
 rod('forged fixing',(x,y,z),(x,y-.012,z),.012,iron,6)

# Main room 7.1 x 8 m; side store 3.9 x 8 m, with a 2.2 m clear connection.
box('continuous dusty floor',(-5.65,-.15,-.14),(5.65,8.15,0),fl)
wall('south',(-5.5,0),(5.5,0),4.15,.24,br,[(.65,2.15,1.25,3.65),(3.05,4.65,1.25,3.65),(7.65,9.85,1.3,3.0)],frame=darkwood,base=darkwood)
wall('north',(-5.5,8),(5.5,8),4.15,.24,br,base=darkwood)
wall('west',(-5.5,0),(-5.5,8),4.15,.24,br,[(1.5,3.2,1.3,3.7),(4.35,6.05,1.3,3.7)],frame=darkwood,base=darkwood)
wall('east',(5.5,0),(5.5,8),3.45,.24,pl,base=darkwood)
wall('partition',(1.6,0),(1.6,8),3.45,.18,pl,[(2.8,5.0,0,2.85)],frame=darkwood,base=darkwood)
box('main ceiling',(-5.65,-.15,4.15),(1.7,8.15,4.3),roof)
box('lower store ceiling',(1.6,-.15,3.45),(5.65,8.15,3.61),darkwood)
box('clerestory closure',(1.58,0,3.45),(1.73,8,4.18),br)
# Low painted band, shaped around the windows.
box('north painted dado',(-5.37,7.865,.16),(5.37,7.88,1.1),pl)
box('west painted dado',(-5.38,.13,.16),(-5.36,7.87,1.1),pl)
for y in (.6,3.85,7.45):
 box('oak cross beam',(-5.4,y-.1,3.87),(1.58,y+.1,4.15),darkwood,.015)
 for x in (-5.30,1.37):
  box('beam bearing',(x-.12,y-.14,3.52),(x+.12,y+.14,3.88),darkwood,.012)
for x in (-4,-2.2,-.4):box('ceiling joist',(x-.055,.12,4.02),(x+.055,7.88,4.15),wood)
for y in (.9,3.9,7.1):box('store joist',(1.7,y-.065,3.27),(5.38,y+.065,3.45),wood)
for a,b in ((-4.85,-3.35),(-2.45,-.85),(2.15,4.35)):
 zh=3.65 if a<0 else 3.0;zl=1.25 if a<0 else 1.3
 mullions('tall south window',(a,0),(b,0),zl,zh,cream,3,4,.035,.055)
 light('AREA',((a+b)/2,.03,(zl+zh)/2),1,size=(b-a,zh-zl),rot=(90,0,0),portal=True)
for a,b in ((1.5,3.2),(4.35,6.05)):
 mullions('tall west window',(-5.5,a),(-5.5,b),1.3,3.7,cream,3,4,.035,.055)
 light('AREA',(-5.47,(a+b)/2,2.5),1,size=(b-a,2.4),rot=(90,0,90),portal=True)
world_hdri('abandoned_slipway',2.0,155)
# Visible conduits and pendant fixtures.
for x,y,z in ((-3.1,2.0,4.15),(-1.5,5.9,4.15),(3.55,2.0,3.45),(3.55,6.4,3.45)):
 place('hanging_industrial_lamp',x,y,z=z-top('hanging_industrial_lamp'),name='pendant')
 light('POINT',(x,y,z-1.27),170 if x<0 else 120,col=(1.,.78,.52),size=.16,name='warm pendant bulb')
rod('north supply conduit',(-5.3,7.82,2.8),(5.25,7.82,2.8),.017,iron)
rod('conduit drop',(-.15,7.82,.2),(-.15,7.82,2.8),.017,iron)
box('switch enclosure',(-.26,7.72,1.28),(-.04,7.82,1.52),cream,.018)
for z in (1.35,1.44):box('switch',(-.19,7.69,z),(-.12,7.72,z+.025),iron,.004)
# Joinery benches, built as massive glued plank tops, aprons and mortised frames.
def bench(name,x,y,L=2.5,D=.87):
 for yy in (-D/2+.11,D/2-.11):
  for xx in (-L/2+.19,L/2-.19):
   rb(name+' leg',(x+xx,y+yy,.43),(.12,.12,.86),darkwood)
   bolt(x+xx,y+yy-.065,.64)
 for yy in (-D/2+.075,D/2-.075):
  rb(name+' apron',(x,y+yy,.76),(L-.12,.09,.21),wood)
  rb(name+' stretcher',(x,y+yy,.23),(L-.15,.075,.12),darkwood)
 for i in range(7):
  rb(name+' top',(x,y-D/2+(i+.5)*D/7,.90),(L,D/7-.003,.10),wood,bevel=.007)
 for i in range(5):rb(name+' lower shelf',(x,y-.30+i*.15,.31),(L-.3,.146,.045),raw)
 # dark bench dog sockets placed flush into the top
 for i in range(9):
  rod(name+' dog hole',(x-L/2+.2+i*(L-.4)/8,y-D/2+.14,.948),(x-L/2+.2+i*(L-.4)/8,y-D/2+.14,.951),.010,iron)
 return .95
bench('assembly_bench',-2.0,4.1,2.7,.96)
bench('window_bench',-3.1,.70,3.2,.85)
bench('tool_bench',-3.2,7.32,3.65,.9)
bench('finishing_bench',3.5,.73,2.65,.82)
# Primary bench equipment rests at actual top height.
for x,y,yaw in ((-3.0,3.80,0),(-4.26,.54,0),(-1.80,7.08,0)):
 place('bench_vice_01',x,y,z=.95,yaw=yaw,name='bench_vice')
for x,y,yaw in ((-1.55,4.14,14),(-3.5,.61,-8),(-3.0,7.18,6)):
 place('hand_plane_no4',x,y,z=.95,yaw=yaw,name='hand_plane')
place('metal_toolbox',-4.45,7.35,z=.95,yaw=-5,name='toolbox')
place('old_drill_press',-.55,7.36,z=.95,name='drill_press')
bench('drill_stand',-.55,7.38,1.05,.83)
place('Drill_01',4.47,.56,z=.95,yaw=45,name='hand_drill')
place('wooden_bowl_01',2.64,.66,z=.95,name='turned_bowl')
place('carved_wooden_plate',4.25,.75,z=.95,yaw=20,name='sample_plate')
# Mallet is laid flat by the transformed-asset helper below.
# Timber on the working surfaces and lower shelves.
for x,y,z,L,w,angle in ((-2.0,4.33,.98,1.35,.19,3),(-2.0,4.33,1.04,1.27,.16,3),(-2.8,.86,.98,.74,.16,-5),(-3.4,7.56,.98,1.1,.18,0)):
 rb('unfinished stock',(x,y,z),(L,w,.06),raw,angle)
for bx,by,L in ((-2,4.1,2.7),(-3.1,.7,3.2),(-3.2,7.32,3.65),(3.5,.73,2.65)):
 for i in range(9):
  x=bx+rng.uniform(-L/2+.3,L/2-.3); y=by+rng.uniform(-.23,.23)
  rb('underbench offcut',(x,y,.35+i//3*.045),(rng.uniform(.28,.57),.09,.04),raw,rng.uniform(-4,4))
# North wall tool boards: individual boards, shelf lips, rails and hardware.
def toolboard(name,x,y,w=1.45):
 for i in range(9):
  rb(name,(x-w/2+(i+.5)*w/9,y,1.87),(w/9-.005,.055,1.28),darkwood)
 for z in (1.30,2.43):rb(name+' rail',(x,y-.055,z),(w+.08,.08,.08),wood)
 for xx in (x-w/2+.08,x+w/2-.08):
  for z in (1.38,2.35):bolt(xx,y-.04,z)
 rb(name+' shelf',(x,y-.15,1.29),(w+.07,.3,.055),wood)
 return y-.09
for name,x,w in (('saw_board',-4.43,1.5),('hammer_board',-2.65,1.65)):
 yy=toolboard(name,x,7.80,w)
 if name=='saw_board':
  for z,dx in ((1.58,-.22),(2.02,.18)):
   place('handsaw_wood',x+dx,yy-.015,z=z,yaw=90,name=name+'_saw')
   rod('saw hanging peg',(x+dx-.24,7.75,z+.1),(x+dx-.24,7.64,z+.1),.018,iron)
 else:
  for i,aid in enumerate(('cross_pein_hammer','wooden_hammer_01','cross_pein_hammer','vintage_hand_drill')):
   px=x-.61+i*.39
   place(aid,px,yy-.035,z=1.71 if i<3 else 1.52,name=name+'_tool')
   rod('tool peg',(px,7.75,1.97),(px,7.62,1.97),.014,iron)
  place('rusted_hacksaw',x,yy-.03,z=2.17,name='hanging hacksaw')
# Additional chisels and measuring squares, handmade rack along partition front.
# Partition's main-room face, tool backing oriented along Y.
for j in range(10):rb('chisel_board',(1.46,1.45,.99+j*.11),(.06,1.6,.105),wood)
for y in (.75,.95,1.17,1.41,1.66,1.91,2.10):
 rod('chisel handle',(1.35,y,1.63),(1.35,y,1.82),.021,darkwood)
 rb('chisel blade',(1.35,y,1.48),(.014,.026,.30),steel)
 rod('chisel peg',(1.44,y,1.66),(1.30,y,1.66),.012,iron)
rb('chisel retaining rail',(1.30,1.43,1.59),(.045,1.7,.045),raw)
# Chest of many drawers on main-room east wall; opaque, textured front is an anchor.
box('drawer_cabinet body',(.79,5.44,0),(1.48,7.42,1.64),darkwood,.015)
for iz in range(5):
 for iy in range(4):
  y=5.70+iy*.48;z=.20+iz*.305
  rb('drawer_cabinet front',(.765,y,z),(.055,.452,.278),wood)
  rod('drawer pull',(.717,y-.06,z),(.717,y+.06,z),.012,iron)
  for dy in (-.06,.06):rod('drawer mounting',(.737,y+dy,z),(.712,y+dy,z),.010,iron)
box('drawer_cabinet top',(.68,5.36,1.64),(1.54,7.49,1.72),wood,.012)
for y in (5.65,6.1,6.55,7.0):
 place('spray_paint_bottles',1.1,y,z=1.72,yaw=rng.uniform(-15,15),name='finishes')
# End wall: shallow storage with open bins, no blank walls.
def openrack(name,x,y,w=1.5,depth=.44,h=2.25):
 for xx in (x-w/2,x+w/2):rb(name+' upright',(xx,y,h/2),(.075,depth,h),darkwood)
 rb(name+' back',(x,y+depth/2-.025,h/2),(w,.045,h),wood)
 for z in (.12,.62,1.12,1.62,2.17):
  rb(name+' shelf',(x,y,z),(w+.07,depth,.055),raw)
  if z<2:
   for i in range(3):
    xx=x-w/2+.25+i*(w-.5)/2
    rb(name+' bin bottom',(xx,y,z+.045),(.36,.35,.035),wood)
    for side in (-1,1):rb(name+' bin side',(xx+side*.18,y,z+.14),(.026,.35,.19),raw)
    rb(name+' bin front',(xx,y-.175,z+.115),(.36,.025,.15),raw)
    for k in range(4):
     rb('short wood blanks',(xx+rng.uniform(-.1,.1),y+rng.uniform(-.1,.1),z+.09+k*.025),(.16,.065,.023),wood,rng.uniform(-12,12))
openrack('hardware_bins',3.7,7.57,2.5,.46,2.3)
# Timber racks against the east wall; the aisle remains over 2 m wide.
for y in (2.7,4.65,6.65):
 rb('timber_rack post',(5.15,y,1.35),(.095,.10,2.7),iron)
 for z in (.27,.82,1.4,1.99):
  rb('timber_rack arm',(4.89,y,z),(.62,.07,.07),iron)
  bolt(5.15,y-.057,z)
for row,z in enumerate((.315,.865,1.445,2.035)):
 for j in range(5):
  x=4.65+j*.105
  for k in range((4 if j%2 else 3) if row<3 else (2 if j%2 else 1)):
   length=rng.uniform(2.9,4.25)
   rb('timber_stock',(x,4.62+rng.uniform(-.08,.08),z+k*.047),(.087,length,.044),raw if (j+k)%3 else wood,rng.uniform(-.3,.3))
# Vertical boards in a restrained floor rack in south-east corner.
for j in range(8):
 x=4.61+(j%4)*.17;y=.45+(j//4)*.19;h=rng.uniform(1.7,2.55)
 rb('upright_planks',(x,y,h/2),(.15,.075,h),raw,rng.uniform(-4,4))
for z in (.15,1.24):rb('plank retaining bar',(4.90,.23,z),(.85,.065,.07),iron)
# Partition rear, timber samples and a clamp rail, facing into the store.
for y in (5.35,5.65,5.97,6.35,6.68,7.05,7.38):
 rb('clamp_rack strip',(1.77,y,1.54),(.055,.05,1.18),steel)
 for z in (1.03,1.97):
  rb('clamp_rack jaw',(1.86,y,z),(.24,.09,.07),iron)
 rod('clamp screw',(1.97,y,1.82),(1.97,y,2.03),.012,steel)
 rod('clamp handle',(1.97,y-.07,1.81),(1.97,y+.07,1.81),.013,darkwood)
rb('clamp support rail',(1.76,6.4,2.09),(.13,2.5,.10),wood)
# Small floor furniture and work in progress, kept out of the connection.
place('wooden_stool_01',-3.8,5.09,yaw=-18,name='bench_stool')
place('folding_wooden_stool',-2.08,1.40,yaw=12,name='window_stool')
place('wooden_bucket_01',-4.82,7.02,name='offcut_bucket')
place('wooden_broom',-5.12,6.86,yaw=15,name='broom')
place('wooden_ladder_02',2.23,6.98,yaw=-15,name='step_ladder')
place('wooden_crate_02',3.65,6.83,yaw=-3,name='crate')
place('metal_stool_02',4.13,1.44,name='finishing_stool')
# Closed boarded door on rear wall: a clear, textured eye-level anchor.
for i in range(7):rb('rear_door',(.25+(i-3)*.14,7.83,1.15),(.137,.075,2.30),darkwood)
for z in (.24,1.93):rb('rear_door brace',(.25,7.76,z),(1.03,.06,.12),wood)
for x in (-.31,.81):rb('rear_door frame',(x,7.81,1.2),(.09,.16,2.4),wood)
rb('rear_door lintel',(.25,7.80,2.4),(1.2,.16,.10),wood)
rod('door handle',(.58,7.69,1.12),(.58,7.69,1.30),.018,iron)
# Work remnants: clustered, irregular shavings, not evenly spread decoration.
for cx,cy,count in ((-2.2,3.43,115),(-3.5,1.1,65),(-3.5,6.78,65),(4.4,4.7,50)):
 for i in range(count):
  x=rng.gauss(cx,.32);y=rng.gauss(cy,.18)
  rb('floor wood shaving',(x,y,.003),(rng.uniform(.009,.055),rng.uniform(.003,.011),.004),dust,rng.uniform(0,180),0)
# Fine curled shavings on bench, and scattered chips right beside the workpiece.
for i in range(45):
 x=rng.uniform(-2.45,-1.65);y=rng.uniform(3.84,4.00)
 rb('bench shaving',(x,y,.953),(rng.uniform(.015,.04),.006,.004),raw,rng.uniform(0,180),0)
for i in range(14):
 x=rng.uniform(4.4,4.9);y=rng.uniform(6.85,7.05)
 rb('floor offcut',(x,y,.022),(rng.uniform(.12,.29),.055,.043),raw,rng.uniform(-30,30))
# Finishing bench trays, tiny opaque tins and square stock on the window sill.
for x,y,z in ((-2.22,.59,.95),(-3.95,.87,.95),(-3.75,7.58,.95)):
 rb('tray bottom',(x,y,z+.015),(.27,.20,.03),darkwood)
 for dx in (-.14,.14):rb('tray side',(x+dx,y,z+.05),(.02,.22,.10),wood)
 for dy in (-.105,.105):rb('tray end',(x,y+dy,z+.05),(.30,.02,.10),wood)
 for k in range(8):
  rod('loose dowel',(x-.09+k*.025,y-.065,z+.048),(x-.09+k*.025,y+.065,z+.048),.009,raw)
for x in (-4.58,-4.36,-1.92,-1.71,2.41,2.64):
 z=1.25 if x<0 else 1.3
 rod('opaque finish tin',(x,0,z),(x,0,z+.13),.065,cream,24)
 rod('tin lid',(x,0,z+.13),(x,0,z+.14),.067,iron,24)
# Surface dressing: tools in use, a glued frame, finish tins and an uneven rag.
def laid(aid,x,y,z,yaw=0,name='laid tool'):
 obs=place(aid,0,0,name=name)
 M=Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Rotation(math.radians(90),4,'X')
 for o in obs:o.matrix_world=M@o.matrix_world
 pts=[o.matrix_world@Vector(v) for o in obs for v in o.bound_box]
 lo=Vector(tuple(min(p[k] for p in pts) for k in range(3)));hi=Vector(tuple(max(p[k] for p in pts) for k in range(3)))
 shift=Matrix.Translation((x-(lo.x+hi.x)/2,y-(lo.y+hi.y)/2,z-lo.z))
 for o in obs:o.matrix_world=shift@o.matrix_world
laid('wooden_hammer_01',-2.61,7.34,.95,22,'laid mallet')
place('measuring_tape_01',-1.12,3.86,z=.95,yaw=65,name='tape measure')
place('screwdrivers_02',-2.91,.55,z=.95,yaw=14,name='screwdrivers')
place('small_oil_can_01',-4.86,7.43,z=.95,yaw=-10,name='oil can')
place('can_rusted',-4.04,7.55,z=.95,name='brush tin')
place('tongue_groove_pliers',-1.28,7.17,z=.95,yaw=68,name='adjusting pliers')
for x,y in ((2.44,.93),(2.72,.97),(4.48,.87)):
 place('can_rusted',x,y,z=.95,yaw=rng.uniform(-180,180),name='varnish tin')
place('lubricant_spray',-.33,7.60,z=.95,name='machine oil')
# Brushes rest in the open tin: ferrules and bristle tips emerge above its rim.
for i in range(4):
 x=-4.075+i*.022
 rod('brush wooden handle',(x,7.55,.97),(x,7.55,1.20+i*.015),.007,wood)
 rb('brush ferrule',(x,7.55,1.22+i*.015),(.014,.008,.035),steel)
 rb('brush bristles',(x,7.55,1.25+i*.015),(.016,.008,.034),dust)
# A small rectangular cabinet-door frame on the finishing bench, held by bar clamps.
for y in (.53,.91):rb('frame glue up',(3.48,y,.982),(.70,.055,.064),raw)
for x in (3.10,3.86):rb('frame glue up',(x,.72,.982),(.064,.435,.064),raw)
for x in (3.27,3.68):
 rb('glue clamp bar',(x,.72,1.03),(.025,.65,.035),iron)
 for y in (.43,1.01):rb('glue clamp jaw',(x,y,1.00),(.07,.055,.12),steel)
 rod('glue clamp screw',(x,1.03,1.0),(x,1.16,1.0),.009,steel)
 rod('glue clamp handle',(x-.05,1.16,1.0),(x+.05,1.16,1.0),.012,darkwood)
# Carpenter's square on the island, pencils, sanding block, and scraps.
rb('square stock',(-.98,4.24,.965),(.07,.30,.03),darkwood,7)
rb('square blade',(-1.18,4.37,.953),(.42,.045,.006),steel,7)
for i in range(3):
 rod('pencil',(-2.55+i*.025,3.84,.956),(-2.48+i*.025,4.02,.956),.004,dust,6)
rb('sanding block',(-.95,4.0,.98),(.16,.075,.06),endgrain,8)
# A cloth left beside the plane; analytic folds all stay above the bench surface.
cloth=flat('faded blue work rag',(.15,.21,.23),.98)
verts=[];faces=[];nn=15
for j in range(nn):
 for i in range(nn):
  u=i/(nn-1);v=j/(nn-1)
  verts.append((-3.75+u*.32,.48+v*.24,.953+.022*(math.sin(u*12+v*4)**2)*math.sin(math.pi*v)))
for j in range(nn-1):
 for i in range(nn-1):
  a=j*nn+i;faces.append((a,a+1,a+nn+1,a+nn))
me=bpy.data.meshes.new('rag folds');me.from_pydata(verts,[],faces);me.materials.append(cloth)
o=bpy.data.objects.new('rag on window bench',me);s.collection.objects.link(o)
for p in me.polygons:p.use_smooth=True
# Drying joinery components on an additional west wall batten, beneath the sill.
for y in (4.62,4.99,5.42,5.81):
 rb('west sample bracket',(-5.21,y,.78),(.27,.05,.07),iron)
 for i in range(3):rb('west sample stock',(-5.20,y,.83+i*.055),(.18,.28,.052),raw)
# Extra small partition shelves, with thin moulding samples and opaque finish cans.
for z in (.72,1.20,1.70,2.17):
 rb('sample_shelf',(1.86,1.53,z),(.37,1.45,.045),darkwood)
 for y in (.96,2.08):rb('sample_shelf bracket',(1.79,y,z-.10),(.20,.04,.16),iron)
 for i in range(6):
  rb('moulding_samples',(1.89,1.06+i*.17,z+.043),(.23,.105,.04),raw if i%2 else wood,rng.uniform(-8,8))
# Local edge scuffs on the top apron and uneven cutting remnants, at contact height.
for i in range(28):
 x=rng.uniform(-3.2,-.8)
 rb('bench edge wear',(x,3.627,.876),(rng.uniform(.012,.05),.002,rng.uniform(.002,.008)),raw,0,0)
anchors=['saw_board','hammer_board','chisel_board','drawer_cabinet','hardware_bins','timber_stock','clamp_rack','rear_door','drill_press']
print('SCENE_AUDIT',json.dumps(dict(mesh_objects=sum(o.type=='MESH' for o in s.objects),objects=len(s.objects),anchors=anchors)),flush=True)
finish(ROOT/'out'/'carpentry_workshop.blend',anchors,[-5.15,.30,5.13,7.68],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'carpentry_workshop',[
 ((-4.7,2.3,1.5),(-1.6,6.3,1.4)),
 ((.65,5.1,1.5),(-3.1,1.7,1.4)),
 ((3.0,2.5,1.5),(4.3,6.2,1.5)),
 ((3.7,5.8,1.5),(.1,3.2,1.5)),
 ((-3.7,5.95,1.5),(-3.5,7.6,1.53)),
 ((-.8,2.72,1.5),(-2.1,4.14,1.0)),
 ((3.40,2.30,1.5),(3.5,.72,1.02)),
 ((-.85,6.22,1.5),(1.10,6.40,1.45)),
],samples=48,threads=16)
