"""An inhabited older apartment: sleeping room, short entrance hall and study alcove."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(314); s.view_settings.exposure=.35
s.render.threads_mode='FIXED';s.render.threads=16;s.cycles.device='CPU'
s.render.image_settings.file_format='PNG';s.render.film_transparent=False
s.render.use_file_extension=True;s.render.engine='CYCLES'
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.filepaths.file_preview_type='NONE'
floor=pbr('WoodFloor061',2.0,tint=(.64,.68,.65),rough=.79,bump=.2)
paper=pbr('Wallpaper001B',1.25,tint=(.72,.74,.58),bump=.12)
paint=pbr('Wallpaper001C',1.1,tint=(.61,.68,.64),bump=.12)
ceiling=flat('warm chalk ceiling',(.69,.66,.58),.92)
wood=pbr('Wood096',1.8,tint=(.58,.41,.26),bump=.22)
trim=flat('old ivory enamel',(.58,.54,.43),.65)
dark=flat('dark brown fittings',(.075,.055,.038),.52)
metal=flat('dull brass',(.3,.22,.1),.4,.7)
linen=pbr('Fabric081C',.7,tint=(.66,.62,.49),bump=.22)
duvet=pbr('Fabric083',.95,tint=(.31,.43,.54),bump=.28)
clothm=[pbr('Fabric023',.65,tint=c,bump=.22) for c in ((.18,.24,.31),(.5,.27,.19),(.41,.44,.31),(.58,.52,.41),(.19,.20,.2))]
rug=pbr('Carpet001',1.3,tint=(.4,.25,.15),bump=.25)
sheet=flat('aged loose paper',(.62,.59,.48),.93)
# Faded dyed fabrics preserve texture without multiplying already dark scans.
for m in clothm+[linen,duvet]:
 for node in m.node_tree.nodes:
  if node.type=='MIX_RGB':node.blend_type='MIX';node.inputs[0].default_value=.74
for m in (paint,paper):
 for node in m.node_tree.nodes:
  if node.type=='MIX_RGB':node.blend_type='MIX';node.inputs[0].default_value=.45

def cube(n,x,y,z,w,d,h,m,bev=.01):return box(n,(x-w/2,y-d/2,z),(x+w/2,y+d/2,z+h),m,bev)
def mesh(n,vs,fs,m):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.materials.append(m);me.update();o=bpy.data.objects.new(n,me);s.collection.objects.link(o)
 for p in me.polygons:p.use_smooth=True
 return o
def tube(n,pts,r,m):
 cu=bpy.data.curves.new(n,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=2
 sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
 for p,co in zip(sp.points,pts):p.co=(*co,1)
 ob=bpy.data.objects.new(n,cu);s.collection.objects.link(ob);cu.materials.append(m);return ob
def fabric(n,x,y,z,w,d,m,seed=0,drape=0,amp=.007):
 rr=random.Random(seed);phase=rr.random()*6;vs=[];fs=[];nx=36;ny=42
 for j in range(ny+1):
  v=j/ny
  for i in range(nx+1):
   u=i/nx;xx=x+(u-.5)*w;yy=y+(v-.5)*d
   zz=z+.004+.003*math.sin(u*29+v*9+phase)**2+.004*math.sin(v*23-u*8)**2
   zz+=amp*math.exp(-((v-.75)/.14)**2)*math.sin(u*14+phase)**2
   if drape:zz-=drape*max(0,(abs(u-.5)-.34)/.16)**1.2
   vs.append((xx+.008*math.sin(v*24),yy+.012*math.sin(u*23+phase),zz))
 for j in range(ny):
  for i in range(nx):
   a=j*(nx+1)+i;fs.append((a,a+1,a+nx+2,a+nx+1))
 ob=mesh(n,vs,fs,m);mod=ob.modifiers.new('stitched cloth thickness','SOLIDIFY');mod.thickness=.006;return ob
def turn_group(objects,x,y,angle):
 T=Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(angle),4,'Z')@Matrix.Translation((-x,-y,0))
 for ob in objects:
  # Bake rotation into mesh coordinates to retain metre-scaled textures.
  if ob.type=='MESH':ob.data=ob.data.copy();ob.data.transform(T)
  else:ob.matrix_world=T@ob.matrix_world

def folded(n,x,y,z,w,d,m,seed):
 # Soft folded rectangles, with layered edges instead of corrugated sheets.
 rr=random.Random(seed);before=set(s.objects)
 cube(n+'_lower fold',x,y,z,w,d,.026,m,.012)
 cube(n+'_upper fold',x+rr.uniform(-.009,.009),y+.004,z+.021,w*.98,d*.97,.032,m,.015)
 turn_group(set(s.objects)-before,x,y,rr.uniform(-5,5))

def mug(n,x,y,z):
 mat=flat('used cream stoneware',(.42,.39,.29),.52)
 vs=[];fs=[];rings=((.034,0),(.041,.09),(.035,.09),(.029,.008))
 for r,h in rings:
  for i in range(48):
   a=2*math.pi*i/48;vs.append((x+r*math.cos(a),y+r*math.sin(a),z+h))
 for j in range(3):
  for i in range(48):fs.append((j*48+i,j*48+(i+1)%48,(j+1)*48+(i+1)%48,(j+1)*48+i))
 fs.append(tuple(range(144,192)));mesh(n,vs,fs,mat)
 tube(n+' handle',[(x+.036+.032*math.sin(i*math.pi/20),y,z+.047+.03*math.cos(i*math.pi/20)) for i in range(21)],.007,mat)

# Uneven finish and rubbed areas in the old floor; world-scale procedural wear.
nt=floor.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
src=bs.inputs['Base Color'].links[0].from_socket
coord=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=2.8;noise.inputs['Detail'].default_value=3
nt.links.new(coord.outputs['Object'],noise.inputs['Vector'])
ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.22;ramp.color_ramp.elements[0].color=(.48,.45,.41,1);ramp.color_ramp.elements[1].position=.79;ramp.color_ramp.elements[1].color=(.95,.92,.87,1)
nt.links.new(noise.outputs['Fac'],ramp.inputs[0]);mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.48
nt.links.new(src,mix.inputs[1]);nt.links.new(ramp.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])

# Irregular connected plan: full-height bedroom beside a lower hall and study.
box('subfloor',(-.1,-.1,-.12),(7.9,6.5,-.015),dark)
box('worn floor',(0,0,-.015),(7.8,6.4,0),floor)
wall('west',(0,0),(0,6.4),2.85,.18,paper,[(1.05,3.4,.88,2.45)],base=trim,frame=trim)
wall('north',(0,6.4),(7.8,6.4),2.85,.18,paper,base=trim)
wall('south',(0,0),(7.8,0),2.85,.18,paper,base=trim)
wall('east',(7.8,0),(7.8,6.4),2.6,.18,paint,[(4.05,5.65,1.06,2.3)],base=trim,frame=trim)
wall('bedroom divider',(5.25,0),(5.25,6.4),2.85,.16,paint,[(1.35,3.05,0,2.25)],base=trim,frame=trim)
wall('study return',(6.63,3.55),(7.8,3.55),2.55,.15,paint,base=trim)
box('bedroom ceiling',(-.1,-.1,2.85),(5.35,6.5,3),ceiling)
box('hall lowered ceiling',(5.3,-.1,2.45),(7.9,3.6,2.6),ceiling)
box('study ceiling',(5.3,3.6,2.65),(7.9,6.5,2.8),ceiling)
box('boxed beam',(0,3.55,2.64),(5.25,3.75,2.85),trim)
for y in (.14,6.26):cube('bedroom cornice',2.6,y,2.75,5.0,.09,.1,trim)
for x in (.14,5.12):cube('bedroom cornice',x,3.2,2.75,.09,6.2,.1,trim)
mullions('bedroom open window',(0,1.05),(0,3.4),.88,2.45,trim,3,2)
mullions('study open window',(7.8,4.05),(7.8,5.65),1.06,2.3,trim,2,2)
world_hdri('abandoned_parking',.7,110)
light('AREA',(.02,2.22,1.65),1,size=(2.35,1.57),rot=(90,0,90),portal=True,name='bedroom daylight portal')
light('AREA',(7.77,4.85,1.68),1,size=(1.6,1.24),rot=(90,0,-90),portal=True,name='study daylight portal')
# Opaque gathered curtain panels outside the opening, their hem clears radiator.
for cy in (.84,3.64):
 vs=[];fs=[]
 for j in range(25):
  for i in range(25):
   u=i/24;v=j/24;vs.append((.22+.055*math.cos(u*math.pi*10),cy+(u-.5)*.36,.77+v*1.83))
 for j in range(24):
  for i in range(24):
   a=j*25+i;fs.append((a,a+1,a+26,a+25))
 ob=mesh('curtain',vs,fs,linen);ob.modifiers.new('thickness','SOLIDIFY').thickness=.004
 for i in range(7):cube('curtain tab',.23,cy-.15+i*.05,2.59,.035,.018,.06,linen,.004)
tube('curtain pole',[(.22,.55,2.64),(.22,3.93,2.64)],.017,metal)
# Radiator, pipes and sockets make the walls feel inhabited.
for i in range(24):cube('radiator fin',.22,1.22+i*.085,.13,.18,.06,.56,trim,.023)
for z in (.19,.61):tube('radiator manifold',[(.22,1.18,z),(.22,3.23,z)],.025,trim)
for y in (1.18,3.23):tube('heating pipe',[(.23,y,.19),(.14,y,.1),(.14,6.3,.1)],.013,trim)
for x,y in ((5.145,3.26),(5.145,1.12),(7.69,3.81)):
 cube('switch plate',x,y,1.18,.025,.09,.14,trim,.006);cube('switch toggle',x-.017,y,1.21,.025,.037,.065,trim,.004)

# An old single iron bed; the mattress and loose duvet are fitted to the catalogue dimensions.
place('old_bed_frame',1.23,5.03,yaw=0,scale=1.05,name='iron_bed')
cube('old mattress',1.23,5.03,.43,.86,1.91,.19,linen,.085)
fabric('creased sheet',1.23,5.03,.618,.89,1.94,linen,2)
place('throw_pillows_01',1.23,5.63,z=.632,exact=['throw_pillows_01_pillow01'],scale=.85,yaw=-8,name='bed_pillow')
fabric('unmade blue duvet',1.29,4.76,.64,1.24,1.39,duvet,9,.35,.075)
box('bedside rug',(.57,3.07,.001),(2.85,5.9,.013),rug,.009)
place('side_table_01',2.03,5.78,name='bedside_table')
place('alarm_clock_01',2.01,5.78,z=top('side_table_01'),yaw=-10,skip=['glass'],name='clock')
place('binder_notebook',2.1,5.63,z=top('side_table_01'),only=['closed'],scale=.75,yaw=8,name='bedside_book')
place('standing_picture_frame_02',1.91,5.88,z=top('side_table_01'),scale=.7,name='bedside_photo')
place('portable_cassette_player',2.01,5.76,z=shelf_levels(2.01,5.76,.3,minz=.015,gap=.02)[0],yaw=18,name='walkman')
place('vintage_suitcase',.76,3.62,yaw=8,only=['_01_'],scale=.9,name='suitcase_floor')
place('vintage_suitcase',1.85,6.13,yaw=0,only=['_02_'],scale=.75,name='suitcase_small')
place('hanging_picture_frame_02',1.2,6.285,z=1.55,name='bed_art')

# Full-height walnut wardrobe. Left section is open, right has inset panelled doors.
for x in (2.63,3.55,4.57):cube('wardrobe upright',x,6.0,.08,.06,.58,2.2,wood)
cube('wardrobe back',3.6,6.285,.1,1.98,.035,2.16,wood)
for z in (.08,.2,2.24):cube('wardrobe cornice',3.6,6.0,z,2.07,.64,.07,wood)
for x in (3.82,4.3):
 cube('wardrobe door',x,5.685,.23,.47,.05,1.98,wood)
 for z in (.38,1.32):
  cube('wardrobe inset panel',x,5.648,z,.36,.018,.73,wood,.014)
 for dx in (-.194,.194):cube('wardrobe door stile',x+dx,5.616,.29,.025,.025,1.83,trim,.004)
 cube('wardrobe handle',x+(-.13 if x>4 else .13),5.59,1.03,.025,.04,.15,metal)
for z in (.58,.98,1.43,1.88):cube('wardrobe shelf',3.08,5.98,z,.86,.52,.034,wood)
for j,z in enumerate((.27,.614,1.014,1.464)):
 for i in range((2,4,3,3)[j]):
  folded('wardrobe folded clothes',3.04+rng.uniform(-.02,.02),5.96+rng.uniform(-.014,.014),z+i*.053,.48+rng.uniform(-.025,.025),.36,clothm[(j+i)%5],12+j*7+i)
place('cardboard_box_01',3.02,5.99,z=1.914,scale=.72,yaw=4,name='wardrobe_archive_box')
place('wooden_bowl_02',3.38,5.99,z=1.914,name='wardrobe_small_bowl')
place('wicker_basket_01',3.03,5.96,z=1.623,scale=.78,name='wardrobe_small_basket')
place('wicker_basket_02',3.09,6.0,z=2.31,yaw=5,name='wardrobe_basket')
place('vintage_suitcase',4.0,6.0,z=2.31,only=['_02_'],scale=.7,name='wardrobe_luggage')
# Chest turned into the room, dressing surface with little personal possessions.
place('painted_wooden_cabinet',4.83,4.42,yaw=-90,scale=.8,name='dresser')
dt=top('painted_wooden_cabinet',.8)
place('wicker_basket_01',4.84,4.55,z=dt,scale=.8,yaw=-90,name='dresser_basket')
place('standing_picture_frame_01',4.9,4.16,z=dt,yaw=-90,name='dresser_photo')
place('ceramic_vase_02',4.83,4.81,z=dt,scale=.5,name='dresser_vase')
folded('dresser sweater',4.74,4.39,dt,.28,.32,clothm[3],19)
place('hanging_picture_frame_03',5.145,4.46,z=1.49,yaw=-90,skip=['glass'],name='dresser_portrait')
place('painted_wooden_chair_01',.57,4.01,yaw=82,name='clothes_chair')
folded('sweater on chair',.57,4.0,.46,.32,.32,clothm[1],21)

# A low bookcase and floating shelf occupy the foot-of-bed wall.
for x in (.55,1.55,2.55):cube('bookcase side',x,.32,.06,.04,.4,1.1,wood)
cube('bookcase back',1.55,.13,.08,2.04,.035,1.08,wood)
for z in (.08,.41,.75,1.12):
 cube('bookcase shelf',1.55,.32,z,2.08,.44,.035,wood)
 if z<1.1:
  for x in (1.04,2.05):book_row(x,.32,z+.037,180,.77,rng,name='bookcase_books')
place('potted_plant_04',.77,.32,z=1.155,name='bookcase_plant')
place('standing_picture_frame_02',1.47,.3,z=1.155,yaw=180,name='bookcase_photo')
place('binder_notebook',2.12,.32,z=1.155,only=['closed'],name='bookcase_journal')
for z in (1.48,1.84):
 cube('wall book ledge',1.55,.24,z,1.95,.29,.035,wood)
 book_row(1.18,.26,z+.037,180,.78,rng,name='wall_books')
 place('wicker_basket_02',2.11,.25,z=z+.037,scale=.65,name='wall_basket')
place('hanging_picture_frame_02',3.65,.115,z=1.25,yaw=180,scale=.8,name='south_art')
place('potted_plant_01',4.52,.58,scale=.8,name='corner_plant')

# Entry hall: solid entrance door, shallow shoe bench and coat board.
cube('entrydoor leaf',6.48,.14,.025,1.02,.09,2.16,wood)
for x in (5.92,7.04):cube('entrydoor jamb',x,.18,0,.08,.12,2.25,trim)
cube('entrydoor lintel',6.48,.18,2.18,1.2,.12,.08,trim)
for x in (6.21,6.75):
 for z in (.25,1.08):cube('entrydoor inset panel',x,.195,z,.41,.035,.75,wood)
cube('entrydoor lock',6.88,.22,1.0,.06,.03,.17,metal)
tube('entrydoor lever',[(6.88,.26,1.09),(6.75,.26,1.09)],.013,metal)
cube('hall mat',6.48,.76,.002,1.08,.62,.015,rug)
for x in (7.44,7.66):
 for y in (1.16,2.45):cube('shoe bench leg',x,y,0,.045,.045,.45,wood)
for z in (.1,.44):cube('shoe bench',7.55,1.8,z,.42,1.39,.045,wood)
place('rubber_boots',7.5,1.48,z=.145,yaw=-90,exact=['rubber_boots_r_LOD0','rubber_boots_l_LOD0'],scale=.7,name='boots')
place('wicker_basket_02',7.54,2.18,z=.485,scale=.9,name='hall_basket')
cube('coatpanel board',7.67,1.85,1.6,.06,1.4,.25,wood)
for i,y in enumerate((1.3,1.69,2.12,2.42)):
 tube('coat hook',[(7.64,y,1.73),(7.52,y,1.73),(7.5,y,1.79)],.014,metal)
# A small household shelf above mostly empty hooks replaces the artificial coats.
cube('hall catchall shelf',7.55,1.85,1.95,.29,1.48,.035,wood)
for y in (1.23,2.42):
 cube('hall shelf bracket',7.63,y,1.81,.06,.035,.14,metal)
place('cardboard_box_01',7.53,2.23,z=1.985,scale=.42,yaw=88,name='hall_spare_bulb_box')
place('wicker_basket_01',7.53,1.46,z=1.985,scale=.8,yaw=90,name='hall_mail_basket')
place('wooden_bowl_02',7.53,1.25,z=.485,name='hall_key_bowl')
place('leather_cleaner_can',7.56,2.31,z=.145,yaw=32,name='shoe_polish')
place('vintage_flashlight',7.53,1.62,z=.485,yaw=0,scale=.7,name='hall_torch')
# A small keyring is the only object suspended from the hooks.
tube('keyring',[(7.5,1.69+.026*math.cos(i*math.pi/16),1.77+.026*math.sin(i*math.pi/16)) for i in range(33)],.002,metal)
for j in range(3):
 cube('house key',7.502+j*.003,1.683+j*.008,1.69,.004,.011,.055,metal,.002)
place('hanging_picture_frame_02',5.355,.72,z=1.33,yaw=90,scale=.65,name='hall_art')

# Study alcove, desk facing the north wall, books and papers spilling onto side ledges.
place('wooden_table_02',6.53,5.91,yaw=0,scale=1.07,name='study_desk')
st=top('wooden_table_02',1.07)
place('painted_wooden_chair_01',6.47,5.04,yaw=178,name='study_chair')
place('classic_laptop',6.5,5.91,z=st,scale=.62,skip=['stand'],name='study_laptop')
# Static angle-arm task lamp: a weighted base, paired arms and an opaque shade.
lampmetal=flat('sage task lamp enamel',(.18,.25,.2),.4,.25)
cube('desk lamp base',6.98,5.96,st,.18,.2,.035,lampmetal,.025)
for dx in (-.016,.016):
 tube('desk lamp arm',[(6.98+dx,5.96,st+.035),(7.04+dx,5.97,1.18),(6.87+dx,5.8,1.49)],.009,lampmetal)
cube('desk lamp hinge',7.04,5.97,1.165,.065,.035,.045,metal,.015)
vs=[];fs=[]
for z,rad in ((1.34,.105),(1.48,.038)):
 for i in range(48):
  a=2*math.pi*i/48;vs.append((6.87+rad*math.cos(a),5.8+rad*math.sin(a),z))
for i in range(48):fs.append((i,(i+1)%48,(i+1)%48+48,i+48))
shade=mesh('desk lamp opaque shade',vs,fs,lampmetal);shade.modifiers.new('shade rim','SOLIDIFY').thickness=.005
light('POINT',(6.87,5.8,1.325),8,col=(1,.7,.39),size=.055,name='desk warm bulb')
place('binder_notebook',6.13,5.8,z=st,only=['closed'],scale=.85,yaw=12,name='study_notebook')
for i in range(22):
 cube('desk paper pile',6.1+rng.uniform(-.012,.012),6.04+rng.uniform(-.012,.012),st+i*.0017,.19,.24,.0015,sheet,.0003)
for i in range(6):tube('pencil',[(6.14+i*.015,5.69,st+.005),(6.17+i*.015,5.84,st+.005)],.003,clothm[i%5])
place('potted_plant_04',7.7,4.43,z=1.06,scale=.8,name='window_plant')
cube('study sill',(7.63),4.85,1.02,.31,1.74,.04,trim)
for z in (1.42,1.8,2.18):
 cube('study_shelf board',6.53,6.14,z,1.78,.34,.035,wood)
 for x in (5.83,7.18):
  cube('study_shelf bracket',x,6.21,z-.17,.025,.035,.17,metal)
  cube('study_shelf bracket',x,6.1,z-.03,.025,.23,.025,metal)
 book_row(6.24,6.13,z+.037,0,.96,rng,name='study_shelf_books')
 if z==1.8:place('book_encyclopedia_set_01',6.99,6.13,z=z+.037,name='study_encyclopedias')
 else:place('wicker_basket_02',7.06,6.13,z=z+.037,scale=.76,name='study_storage')
# Shelf on the partition has folders and folded blankets, visible through the doorway.
for y in (4.05,4.93):cube('linen side',5.51,y,.12,.36,.045,1.76,wood)
cube('linen back',5.345,4.49,.12,.035,.91,1.77,wood)
for z in (.12,.52,.94,1.37,1.86):
 cube('linen shelf',5.51,4.49,z,.36,.94,.035,wood)
 if z<1.8:
  for i in range(3):folded('linen folded towels',5.51,4.46+rng.uniform(-.025,.025),z+.037+i*.057,.3,.55,clothm[(i+2)%5],50+i)
place('wicker_basket_02',5.53,4.48,z=1.895,scale=.85,yaw=90,name='linen_basket')
place('vintage_suitcase',5.61,3.48,only=['_01_'],scale=.7,yaw=85,name='hall_luggage')
place('hanging_picture_frame_03',7.68,3.79,z=1.45,yaw=-90,skip=['glass'],name='study_photo')
place('hanging_picture_frame_02',7.2,3.46,z=1.25,scale=.8,name='study_art')

# Practical visible ceiling fittings, warm illumination and gentle daylight contrast.
for x,y,z,p in ((3.0,3.8,2.85,42),(6.45,1.8,2.45,15),(6.53,4.7,2.65,12)):
 place('pull_chain_light_socket',x,y,z=z-top('pull_chain_light_socket'),name='ceiling fitting')
 cube('opaque ceiling diffuser',x,y,z-.25,.27,.27,.09,flat('milk lamp',(.8,.72,.55),.55,emit=(1,.72,.43),strength=1.6),.04)
 light('POINT',(x,y,z-.3),p,col=(1,.79,.55),size=.16,name='warm ceiling light')
# Small floor disorder stays at the edges of the connected walking area.
folded('laundry beside bed',2.26,5.18,.015,.36,.3,clothm[0],73)
folded('laundry second garment',2.29,5.16,.068,.31,.28,clothm[3],74)
place('wicker_basket_02',4.71,5.32,z=0,scale=1.15,only=['base'],name='laundry_basket')
for i in range(4):folded('basket clothes',4.71,5.31,.035+i*.053,.29,.23,clothm[i],80+i)

# Work in progress: skewed notes, a used mug, a cable and floor-side storage.
mug('study tea mug',6.91,5.66,st)
for i in range(5):
 ob=cube('loose desk note',6.34+rng.uniform(-.025,.025),5.69+rng.uniform(-.025,.025),st+i*.0018,.14,.12,.0015,sheet,.0003)
 turn_group([ob],6.34,5.69,rng.uniform(-18,18))
tube('laptop power cable',[(6.67,6.03,st+.035),(6.79,6.2,st+.01),(6.87,6.3,.65),(6.97,6.29,.31)],.004,dark)
cube('study power outlet',6.97,6.292,.25,.12,.025,.1,trim,.006)
for x in (6.945,6.995):cube('outlet slot',x,6.276,.28,.007,.005,.025,dark,.001)
for x,y,sc,yaw in ((7.2,5.94,.71,-9),(3.07,.4,.78,12)):
 place('cardboard_box_01',x,y,scale=sc,yaw=yaw,name='used_storage_box')
for i in range(5):
 place('binder_notebook',2.85+rng.uniform(-.015,.015),.74+rng.uniform(-.015,.015),z=i*top('binder_notebook',.9),only=['closed'],scale=.9,yaw=rng.uniform(-13,8),name='floor_journals')
# A reading chair pulled away from the shelves, with a notebook left on its seat.
place('painted_wooden_chair_01',2.72,1.18,yaw=-23,name='reading_chair')
bpy.context.view_layer.update()
seat=shelf_levels(2.72,1.18,.7,minz=.3,gap=.06)[0]
place('binder_notebook',2.72,1.18,z=seat,exact=['binder_notebook'],scale=.7,yaw=-13,name='reading_notes')
# Boots set down separately beyond the edge of the doormat, leaving the hall clear.
place('rubber_boots',7.11,.71,exact=['rubber_boots_dirty_l_LOD0'],scale=.84,yaw=-21,name='entry_used_boot')
place('rubber_boots',7.21,1.04,exact=['rubber_boots_dirt_r_LOD0'],scale=.84,yaw=12,name='entry_used_boot')
# Unsorted correspondence on the bookcase, and a small bowl for loose change.
place('wooden_bowl_02',1.8,.31,z=1.155,name='bookcase_change_bowl')
for i in range(8):
 ob=cube('correspondence',2.35+rng.uniform(-.02,.02),.37+rng.uniform(-.015,.015),1.155+i*.0018,.18,.11,.0016,sheet,.0003)
 turn_group([ob],2.35,.37,rng.uniform(-12,12))
# A notebook on the bench is left open to blank pages; no signage or readable labels.
place('binder_notebook',7.54,1.92,z=.485,exact=['binder_notebook'],scale=.58,yaw=90,name='hall_open_notebook')

anchors=['wardrobe','dresser','bookcase','study_shelf','linen','entrydoor','study_art','iron_bed','bed_art']
print('SCENE_MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'apartment_bedroom.blend',anchors,[.4,.45,7.35,6.0],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'apartment_bedroom',[
 ((4.6,1.15,1.5),(1.8,5.25,1.15)),
 ((2.8,4.2,1.5),(1.5,.25,1.1)),
 ((6.38,1.05,1.5),(6.5,4.9,1.15)),
 ((6.55,4.0,1.5),(6.5,6.0,1.35)),
 ((3.4,4.25,1.5),(3.45,5.98,1.35)),
 ((2.4,3.6,1.5),(1.2,5.02,.7)),
 ((6.2,3.15,1.5),(7.53,1.67,1.15))
],samples=48,threads=16)
