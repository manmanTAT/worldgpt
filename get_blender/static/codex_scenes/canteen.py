"""Factory canteen, deterministic CC0 assets and world-coordinate construction."""
import sys, math, random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(713); s.view_settings.exposure=.55
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
bpy.context.preferences.filepaths.save_version=0
floor=pbr('Terrazzo018',.42,tint=(.62,.60,.53),rough=.76,bump=.13)
kfloor=pbr('Tiles043',1.4,tint=(.57,.60,.56),bump=.15)
plaster=pbr('Plaster003',2.5,tint=(.80,.79,.68),bump=.18)
teal=pbr('Plaster002',2.2,tint=(.24,.43,.39),bump=.19)
wood=pbr('Wood051',1.8,tint=(.63,.47,.29),bump=.16)
steel=flat('brushed stainless steel',(.39,.43,.43),.48,.78)
nt=steel.node_tree; bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
noise=nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=185.;noise.inputs['Roughness'].default_value=.75
bumpnode=nt.nodes.new('ShaderNodeBump');bumpnode.inputs['Strength'].default_value=.09;bumpnode.inputs['Distance'].default_value=.0007
nt.links.new(noise.outputs['Fac'],bumpnode.inputs['Height']);nt.links.new(bumpnode.outputs['Normal'],bs.inputs['Normal'])
dark=flat('painted iron',(.065,.085,.078),.57,.35)
edge=flat('brown phenolic edge',(.12,.075,.035),.6)
cream=flat('warm enamel',(.70,.72,.63),.35)
ceramic=flat('ivory crockery',(.77,.78,.69),.29)
blue=flat('blue enamel rim',(.025,.09,.135),.38)
traymat=flat('ochre moulded trays',(.28,.22,.10),.63)
grout=flat('kitchen grout',(.36,.39,.34),.85)
tiles=[flat('tile '+str(i),(.58+i*.012,.65+i*.01,.59+i*.009),.4) for i in range(5)]
red=flat('oxblood locker paint',(.24,.065,.04),.62,.12)
rubber=flat('rubber feet',(.022,.026,.023),.85)
lightmat=flat('fluorescent diffuser',(.77,.80,.73),.3,emit=(.8,.88,1),strength=2.4)

def bake(o):
 m=o.matrix_world.copy();o.data.transform(m);o.matrix_world=Matrix.Identity(4);return o

def cyl(name,loc,r,depth,mat,rot=(0,0,0),verts=24):
 bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=depth,location=loc,rotation=rot)
 o=bpy.context.object;o.name=name;o.data.materials.append(mat);bake(o)
 b=o.modifiers.new('soft edges','BEVEL');b.width=.006;b.segments=2
 for p in o.data.polygons:p.use_smooth=True
 return o

def pipe(name,a,b,r,mat):
 v=Vector(b)-Vector(a); o=cyl(name,(Vector(a)+Vector(b))/2,r,v.length,mat,tuple(v.to_track_quat('Z','Y').to_euler()),16);return o

def lathe(name,x,y,z,profile,mat,N=48):
 vs=[(x+r*math.cos(i*2*math.pi/N),y+r*math.sin(i*2*math.pi/N),z+h) for r,h in profile for i in range(N)]
 fs=[]
 for j in range(len(profile)-1):
  for i in range(N):fs.append((j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i))
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(mat);o=bpy.data.objects.new(name,me);s.collection.objects.link(o)
 for p in me.polygons:p.use_smooth=True
 return o

def plate(x,y,z,name='plate'):
 lathe(name,x,y,z,[(0,0),(.075,0),(.085,.006),(.118,.016),(.129,.025),(.128,.03),(.117,.025),(.087,.014),(0,.014)],ceramic)
 lathe(name+' blue rim',x,y,z,[(.122,.028),(.128,.03),(.129,.027)],blue)

def mug(x,y,z):
 lathe('enamel mug',x,y,z,[(0,0),(.038,0),(.043,.012),(.045,.096),(.043,.103),(.038,.102),(.037,.018),(0,.018)],ceramic,32)
 lathe('mug rim',x,y,z,[(.038,.101),(.042,.105),(.045,.101)],blue,32)
 # C shaped handle, bonded to cup at each end.
 pts=[(x+.041+.031*math.sin(i*math.pi/12),y,z+.052+.034*math.cos(i*math.pi/12)) for i in range(13)]
 for a,b in zip(pts,pts[1:]):pipe('mug handle',a,b,.006,ceramic)

def tray(x,y,z,name='tray',w=.48,d=.33):
 box(name,(x-w/2,y-d/2,z),(x+w/2,y+d/2,z+.012),traymat,.025)
 for sg in (-1,1):
  box(name+' rim',(x-w/2,y+sg*d/2-.009,z+.007),(x+w/2,y+sg*d/2+.009,z+.031),traymat,.012)
  box(name+' rim',(x+sg*w/2-.009,y-d/2,z+.007),(x+sg*w/2+.009,y+d/2,z+.031),traymat,.012)

def worktop(name,x0,x1,y0,y1,z=.91):
 box(name+' surface',(x0,y0,z-.05),(x1,y1,z),steel,.015)
 for x in (x0+.08,x1-.08):
  for y in (y0+.08,y1-.08):
   box(name+' leg',(x-.025,y-.025,.04),(x+.025,y+.025,z-.05),steel,.008)
   cyl(name+' foot',(x,y,.035),.035,.07,rubber)
 box(name+' lower shelf',(x0+.05,y0+.05,.24),(x1-.05,y1-.05,.27),steel,.01)

# High dining ceiling, lower kitchen, stout cross-beams and iron support posts.
box('dining floor',(0,0,-.12),(12,8.0,0),floor)
box('kitchen floor',(0,8,-.12),(12,11.5,0),kfloor)
box('high ceiling',(-.15,-.15,3.85),(12.15,8.1,4.03),plaster)
box('kitchen ceiling',(-.15,8,3.15),(12.15,11.65,3.32),plaster)
wall('west',(0,0),(0,11.5),3.85,.23,plaster,[(.8,3.,1.3,3.1),(4.1,6.4,1.3,3.1),(8.7,10.7,1.45,2.65)],frame=dark,base=dark)
wall('east',(12,0),(12,11.5),3.85,.23,plaster,base=dark)
wall('south',(0,0),(12,0),3.85,.23,plaster,[(4.7,7.1,1.45,3.15)],frame=dark,base=dark)
wall('north',(0,11.5),(12,11.5),3.15,.23,plaster,base=dark)
wall('hatchwall',(0,8),(12,8),3.85,.18,plaster,[(.8,7.7,1.06,2.44),(9.25,10.95,0,2.5)],frame=dark,base=dark)
# Washable lower walls and rails.
box('west dado',(.116,.15,.14),(.14,7.86,1.22),teal)
box('east dado',(11.86,.15,.14),(11.884,7.86,1.38),teal)
box('south dado',(.15,.116,.14),(11.85,.14,1.36),teal)
for a,b in ((.15,9.18),(11.02,11.85)):
 box('hatch teal',(a,7.88,.14),(b,7.90,1.01),teal)
for y in (3.55,7.1):
 box('ceiling girder',(0,y-.10,3.48),(12,y+.1,3.85),dark)
 for x in (.20,11.8):
  box('wall pilaster',(x-.09,y-.14,0),(x+.09,y+.14,3.5),teal,.015)
  box('column base',(x-.14,y-.18,0),(x+.14,y+.18,.16),dark,.01)
for a,b in ((.8,3.),(4.1,6.4),(8.7,10.7)):
 zl,zh=(1.3,3.1) if a<8 else (1.45,2.65)
 mullions('factory window',(0,a),(0,b),zl,zh,dark,3,2,.045)
 light('AREA',(.02,(a+b)/2,(zl+zh)/2),1,size=(b-a,zh-zl),rot=(90,0,90),portal=True,name='window portal')
mullions('south window',(4.7,0),(7.1,0),1.45,3.15,dark,3,2)
light('AREA',(5.9,.02,2.3),1,size=(2.4,1.7),rot=(90,0,0),portal=True,name='window portal')
world_hdri('abandoned_pathway',.85,135)
# Heating fins, pipes and window ledges visually ground the factory shell.
for yc in (1.9,5.25):
 for i in range(18):
  y=yc-.77+i*.09
  box('radiator fin',(.19,y,.24),(.39,y+.055,.97),cream,.025)
 for z in (.33,.86):pipe('heating manifold',(.29,yc-.84,z),(.29,yc+.86,z),.035,cream)
 pipe('heating pipe',(.22,yc-.82,.12),(.22,yc+.82,.12),.025,cream)
 box('deep window ledge',(.11,yc-1.05,1.23),(.43,yc+1.05,1.3),steel,.01)
for x in (2.5,6.,9.5):
 pipe('ceiling conduit',(x,.2,3.76),(x,7.8,3.76),.018,dark)
 for y in (1.8,5.15):
  for dx in (-.48,.48):pipe('fixture suspension',(x+dx,y,3.85),(x+dx,y,3.28),.009,dark)
  box('strip light housing',(x-.72,y-.14,3.20),(x+.72,y+.14,3.29),steel,.025)
  box('strip light diffuser',(x-.65,y-.10,3.18),(x+.65,y+.10,3.205),lightmat,.02)
  light('AREA',(x,y,3.16),95,col=(.84,.91,1),size=(1.3,.23),name='fluorescent')
# Rows of long laminate tables, varying stool offsets and used place settings.
for ti,(x,y) in enumerate(((3.3,1.7),(8.0,1.7),(3.3,5.1),(8.0,5.1))):
 box('longtable edge',(x-1.60,y-.43,.722),(x+1.60,y+.43,.765),edge,.025)
 box('longtable laminate',(x-1.585,y-.415,.762),(x+1.585,y+.415,.785),wood,.014)
 for xx in (x-1.35,x+1.35):
  for yy in (y-.30,y+.30):
   pipe('table steel leg',(xx,yy,.035),(xx,yy,.725),.033,dark)
   cyl('table rubber foot',(xx,yy,.025),.039,.05,rubber)
  pipe('table end brace',(xx,y-.31,.29),(xx,y+.31,.29),.025,dark)
 pipe('table cross brace',(x-1.35,y,.31),(x+1.35,y,.31),.026,dark)
 for side in (-1,1):
  for j,dx in enumerate((-1.28,-.43,.43,1.28)):
   sx=x+dx+rng.uniform(-.07,.07);sy=y+side*(.73+rng.uniform(-.04,.05))
   place('metal_stool_02',sx,sy,yaw=rng.uniform(-23,23),name='dining stool')
   if rng.random()<.63:
    tx=x+dx;ty=y+side*.20
    before=set(s.objects)
    tray(tx,ty,.785)
    plate(tx-.05,ty,.797)
    if rng.random()<.5:place('croissant',tx-.05,ty,z=.811,yaw=rng.uniform(0,360),scale=.75,name='breakfast pastry')
    mug(tx+.16,ty-.04,.797)
    R=Matrix.Translation((tx,ty,0))@Matrix.Rotation(math.radians(rng.uniform(-7,7)),4,'Z')@Matrix.Translation((-tx,-ty,0))
    for obj in set(s.objects)-before:
     if obj.type=='MESH':
      obj.data=obj.data.copy();obj.data.transform(R@obj.matrix_world);obj.matrix_world=Matrix.Identity(4)
   elif rng.random()<.8:mug(x+dx,y+side*.23,.785)
 # grouped condiments down the middle, without labels.
 for dx in (-.7,.75):
  box('napkin holder',(x+dx-.065,y-.055,.785),(x+dx+.065,y+.055,.88),steel,.008)
  for k in range(5):box('paper napkin edge',(x+dx-.053+k*.018,y-.048,.86),(x+dx-.049+k*.018,y+.048,.92),cream)
  for off in (-.13,.13):
   cyl('salt shaker',(x+dx+off,y,.832),.026,.094,ceramic)
   cyl('perforated cap',(x+dx+off,y,.882),.028,.01,steel)
# Tiled serving front with an opaque hot-food counter, open hatch to the kitchen.
box('serving plinth',(.65,7.46,0),(7.85,8.35,.15),dark,.01)
box('serving body',(.65,7.48,.15),(7.85,8.34,.98),teal,.015)
for ix in range(28):
 for iz in range(3):
  x=.68+ix*.254;z=.19+iz*.252
  box('serving tiles',(x,7.458,z),(x+.245,7.482,z+.243),tiles[rng.randrange(5)],.004)
box('serving stainless top',(.60,7.38,.99),(7.91,8.40,1.06),steel,.025)
for y in (7.21,7.33):pipe('tray slide',(.74,y,.95),(7.77,y,.95),.021,steel)
for x in (1.,3.2,5.4,7.5):pipe('tray rail bracket',(x,7.47,.87),(x,7.21,.95),.018,steel)
for x in (1.1,1.65):
 for i in range(8):tray(x,7.82,1.06+i*.023,name='stacked service trays')
for x in (2.45,2.86,3.28):
 for i in range(rng.randint(8,13)):plate(x,7.70,1.06+i*.019,'service crockery')
for x in (4.1,4.85,5.6):
 # Lidded gastronorm warming pans with black bridge handles.
 box('food pan',(x-.29,7.65,1.06),(x+.29,8.12,1.16),steel,.035)
 box('food pan lid',(x-.30,7.64,1.16),(x+.30,8.13,1.18),steel,.026)
 for xx in (x-.075,x+.075):box('pan handle foot',(xx-.012,7.865,1.18),(xx+.012,7.905,1.22),dark,.006)
 box('pan lid handle',(x-.09,7.86,1.215),(x+.09,7.91,1.24),dark,.012)
place('wooden_spoon',5.95,7.85,z=1.06,yaw=20,name='serving spoon')
place('pot_enamel_01',6.35,7.93,z=1.06,scale=1.6,name='soup pot')
place('metal_jug',7.1,7.84,z=1.06,name='water jug')
# Hatch head, clock and a compact bank of staff lockers on the right wall.
place('wall_clock',8.5,7.85,z=2.45,scale=1.45,name='wall clock')
for i in range(3):
 y=1.05+i*.59
 box('lockerbank plinth',(11.40,y-.24,0),(11.83,y+.24,.11),dark,.008)
 box('lockerbank cabinet',(11.38,y-.27,.10),(11.85,y+.27,1.99),red,.02)
 box('lockerbank door',(11.345,y-.245,.18),(11.38,y+.245,1.93),red,.012)
 for z in (1.65,1.72,1.79):box('lockerbank vent',(11.332,y-.15,z),(11.344,y+.15,z+.018),dark,.003)
 pipe('lockerbank handle',(11.30,y-.17,1.04),(11.30,y-.17,1.20),.012,steel)
 for z in (1.04,1.20):pipe('lockerbank handle mounting',(11.30,y-.17,z),(11.35,y-.17,z),.012,steel)
 for z in (.36,1.7):box('lockerbank hinge',(11.325,y+.22,z),(11.375,y+.25,z+.08),steel,.005)
# Opaque entrance door with kick plate, jambs and push handle.
box('entrance door',(8.2,.13,.02),(9.55,.20,2.5),teal,.015)
for x in (8.13,9.55):box('entrance frame',(x,.12,0),(x+.07,.25,2.58),dark)
box('entrance lintel',(8.13,.12,2.5),(9.62,.25,2.58),dark)
box('entrance kickplate',(8.25,.205,.08),(9.5,.215,.42),steel)
pipe('entrance pull',(9.27,.28,1.0),(9.27,.28,1.35),.018,steel)
for z in (1.,1.35):pipe('entrance mount',(9.27,.21,z),(9.27,.28,z),.015,steel)
# Tray return shelf against east wall; plates left in small uneven piles.
worktop('returnstation',11.1,11.82,4.15,6.65)
for z in (1.32,1.77):
 box('returnstation shelf',(11.12,4.15,z),(11.81,6.65,z+.045),steel,.01)
for y in (4.2,6.60):
 for x in (11.15,11.78):box('returnstation upright',(x-.02,y-.02,.05),(x+.02,y+.02,1.84),dark,.006)
for y in (4.5,5.2,6.15):
 for z in (.91,1.365):
  for k in range(rng.randint(3,6)):plate(11.44,y,z+k*.019,'returned plates')
  mug(11.46,y+.22,z)
place('metal_trash_can',11.40,7.06,only=['rust'],scale=.75,name='waste bin')
# Kitchen rear: tile backsplash, preparation tables, stove and hood, tall cold cabinet.
box('kitchen splash backing',(.2,11.34,.9),(8.7,11.38,2.2),grout)
for ix in range(34):
 for iz in range(5):
  x=.21+ix*.249;z=.92+iz*.249
  box('kitchen glazed tile',(x,11.325,z),(x+.241,11.343,z+.241),tiles[rng.randrange(5)],.003)
worktop('prepbench',.5,3.3,10.57,11.32)
worktop('washing bench',5.4,8.5,10.57,11.32)
for x in (3.8,4.55):
 place('electric_stove',x,10.96,scale=1.05,name='cooker')
 place('pot_enamel_01',x,10.98,z=top('electric_stove',1.05),scale=1.2,name='cooking pot')
box('extractor hood',(3.35,10.44,2.08),(5.08,11.35,2.38),steel,.035)
box('extractor duct',(3.95,10.9,2.38),(4.48,11.35,3.15),steel,.015)
for i in range(12):box('hood filter',(3.45+i*.13,10.47,2.065),(3.51+i*.13,11.23,2.08),dark)
for x in (1.15,2.3):
 place('wooden_cutting_board',x,10.93,z=.91,yaw=rng.uniform(-9,9),name='cutting board')
 for k in range(3):place('food_apple_01',x-.1+k*.10,10.92,z=.95,yaw=rng.uniform(0,360),name='prep apples')
place('metal_jug',5.7,10.91,z=.91,name='kitchen jug')
for i in range(5):mug(6.15+i*.20,11.07,.91)
# A shallow opaque utility basin assembled from connected metal surfaces.
box('sink bottom',(7.2,10.68,.91),(8.14,11.17,.93),steel,.035)
for x in (7.16,8.14):box('sink side',(x,10.64,.91),(x+.04,11.21,1.06),steel,.018)
for y in (10.64,11.17):box('sink end',(7.2,y,.91),(8.14,y+.04,1.06),steel,.018)
pipe('tap riser',(7.65,11.26,.91),(7.65,11.26,1.29),.022,steel)
pipe('tap spout',(7.65,11.26,1.29),(7.65,11.00,1.29),.022,steel)
pipe('tap nozzle',(7.65,11.00,1.29),(7.65,11.00,1.23),.022,steel)
for xx in (9.12,10.33):
 for yy in (10.76,11.22):cyl('coldcabinet foot',(xx,yy,.04),.055,.08,dark)
box('coldcabinet body',(9.0,10.65,.08),(10.45,11.34,2.18),cream,.035)
for x in (9.04,9.76):
 box('coldcabinet door',(x,10.60,.20),(x+.65,10.65,2.12),steel,.015)
 pipe('coldcabinet handle',(x+.50,10.54,.99),(x+.50,10.54,1.48),.018,dark)
 for z in (.98,1.48):pipe('coldcabinet fixing',(x+.50,10.54,z),(x+.50,10.63,z),.016,dark)
# Real shelves and stocked crates are visible through the serving hatch.
for ri,(x,y) in enumerate(((1.05,8.88),(11.45,9.35))):
 yaw=90 if ri==1 else 0
 pre='pantryrack' if ri==0 else 'storagerack'
 place('steel_frame_shelves_01',x,y,yaw=yaw,name=pre)
 levels=shelf_levels(x,y,2.3)
 for li,z in enumerate(levels):
  if ri==0:
   for j in range(3):
    xx=x-.36+j*.35
    if li%2==0:
     for k in range(2):place('long_life_food',xx,y,z=z+k*.24,exact=['long_life_food_tomatoes'],name='pantry tins')
    else:place('pot_enamel_01',xx,y,z=z,name='pantry pots')
  else:
   place('plastic_crate_03',x,y,z=z,yaw=90,scale=.9,name='shelf crate')
for x,y,n in ((8.65,8.65,4),(8.65,9.12,3),(7.95,8.68,2)):
 for k in range(n):place('plastic_crate_02',x+rng.uniform(-.018,.018),y+rng.uniform(-.015,.015),z=k*.25,yaw=rng.uniform(-3,3),name='stacked crates')
place('wooden_broom',11.64,10.73,yaw=-90,name='cleaning broom')
place('dustpan',11.43,10.85,yaw=-25,name='dustpan')
# Used stock below prep benches, kitchen wall shelf and visible practical lights.
for x in (.9,1.6,2.5,5.9,6.55):place('plastic_crate_03',x,10.95,z=.27,name='underbench crate')
box('kitchen wall shelf',(.55,11.02,1.8),(3.15,11.32,1.84),steel,.01)
for x in (.65,2.95):
 pipe('shelf bracket',(x,11.31,1.5),(x,11.04,1.8),.018,dark)
for x in (.85,1.45,2.05,2.65):
 for i in range(5):plate(x,11.16,1.84+i*.019,'kitchen shelf plates')
for x in (3.0,8.):
 box('kitchen light',(x-.6,9.5,3.02),(x+.6,9.75,3.15),steel,.02)
 box('kitchen diffuser',(x-.55,9.53,3.0),(x+.55,9.72,3.03),lightmat,.01)
 light('AREA',(x,9.63,2.98),130,col=(1,.84,.64),size=(1.1,.2),name='warm kitchen practical')
place('power_box_01',11.79,3.25,z=1.35,yaw=-90,name='electrical box')
pipe('electrical conduit',(11.79,3.25,1.85),(11.79,3.25,3.78),.018,dark)
# A couple of items left against the walls, outside circulation routes.
place('plastic_crate_02',.85,.50,name='empty delivery crate',yaw=-7)
place('metal_jug',2.1,.33,z=0,name='floor milk jug')
# Lunch shelf and a low changing bench on the entrance wall.
box('lunchshelf backboard',(.75,.145,1.36),(3.75,.19,1.88),teal,.01)
box('lunchshelf board',(.75,.18,1.64),(3.75,.48,1.68),wood,.012)
for x in (.88,3.62):pipe('lunchshelf bracket',(x,.2,1.39),(x,.45,1.64),.015,dark)
for i in range(7):
 x=1.+i*.40
 box('lunchbox',(x-.14,.21,1.68),(x+.14,.43,1.82),red if i%3 else cream,.025)
 box('lunchbox lid',(x-.145,.205,1.815),(x+.145,.435,1.835),steel,.012)
 pipe('lunchbox grip',(x-.06,.32,1.845),(x+.06,.32,1.845),.013,dark)
box('entrance bench',(.78,.22,.43),(3.73,.65,.48),wood,.02)
for x in (1.,3.5):
 for y in (.3,.57):box('entrance bench leg',(x-.025,y-.025,0),(x+.025,y+.025,.43),dark,.006)
anchors=['lunchshelf','lockerbank','entrance','returnstation','coldcabinet','pantryrack','storagerack','serving','kitchen shelf','stacked crates']
print('MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'canteen.blend',anchors,[.5,.45,11.5,11.05],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'canteen',[
 ((5.9,.9,1.5),(5.8,7.9,1.25)),
 ((10.8,6.8,1.5),(2.0,2.1,1.25)),
 ((5.9,6.15,1.5),(4.1,8.3,1.3)),
 ((9.95,9.1,1.5),(3.4,10.85,1.45)),
 ((2.7,3.35,1.5),(3.1,1.85,.85)),
 ((9.7,5.75,1.5),(11.45,5.2,1.22)),
 ((6.3,9.5,1.5),(10.5,10.5,1.25)),
 ((10.0,3.1,1.5),(11.5,1.45,1.25)),
 ],samples=48,threads=16)
