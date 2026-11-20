"""Neighbourhood barber: three working stations, waiting nook, linen back room."""
import sys, math, random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset();rng=random.Random(1947)
s.render.threads_mode='FIXED';s.render.threads=16;s.cycles.device='CPU'
s.view_settings.exposure=-.55;bpy.context.preferences.filepaths.save_version=0
if hasattr(bpy.context.preferences.filepaths,'use_save_preview'):bpy.context.preferences.filepaths.use_save_preview=False
H_=3.15
cream=flat('aged putty paint',(.38,.335,.25),.88)
teal=flat('worn petrol green paint',(.075,.145,.13),.78)
ceiling=flat('warm grey ceiling paint',(.48,.455,.39),.92)
tile=pbr('Tiles107',1.6,tint=(.42,.38,.30),rough=.83,bump=.22)
wood=pbr('WoodFloor062',1.8,tint=(.34,.24,.15),rough=.58,bump=.22)
stone=pbr('Marble012',1.6,tint=(.65,.65,.58),rough=.52)
trim=flat('aged ivory enamel',(.63,.61,.51),.55)
black=flat('black bakelite',(.024,.029,.025),.43)
chrome=flat('brushed nickel',(.48,.49,.47),.27,.8)
linen=pbr('Fabric030',.48,tint=(.83,.81,.71),rough=.95)
greenlinen=pbr('Fabric030',.5,tint=(.18,.29,.27),rough=.95)
mirror=flat('small silver mirrors',(.7,.73,.73),.12,.95)
lightmat=flat('warm lamp diffuser',(.94,.85,.66),.5,emit=(1,.88,.66),strength=1.4)
# Low-amplitude plaster relief and irregular staining in world coordinates.
for m in (cream,teal,ceiling):
 nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 tc=nt.nodes.new('ShaderNodeTexCoord');n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=145
 nt.links.new(tc.outputs['Object'],n.inputs['Vector'])
 bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.16;bp.inputs['Distance'].default_value=.0015
 nt.links.new(n.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs[0],b.inputs['Normal'])
# Opaque floor shader: broad mop streaks and smaller ingrained dirt, no decals or transparency.
nt=tile.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');old=b.inputs['Base Color'].links[0].from_socket
geo=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1.7;noise.inputs['Detail'].default_value=4
nt.links.new(geo.outputs['Object'],noise.inputs[0]);ramp=nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position=.24;ramp.color_ramp.elements[0].color=(.16,.135,.10,1)
ramp.color_ramp.elements[1].position=.69;ramp.color_ramp.elements[1].color=(.94,.91,.85,1)
nt.links.new(noise.outputs['Fac'],ramp.inputs[0]);mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.75
nt.links.new(old,mix.inputs[1]);nt.links.new(ramp.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],b.inputs['Base Color'])
# Enclosure: 7.6 x 9 m, rear partition with 1.8 m unobstructed doorway.
box('tile floor',(0,0,-.12),(7.6,9,0),tile)
box('ceiling',(0,0,H_),(7.6,9,H_+.12),ceiling)
wall('front',(0,0),(7.6,0),H_,.2,cream,[(.55,2.95,.65,2.72),(3.45,4.75,0,2.6),(5.25,7.05,.65,2.72)],base=teal,frame=trim)
wall('west',(0,0),(0,9),H_,.2,cream,[(6.8,8.35,1.25,2.65)],base=teal,frame=trim)
wall('east',(7.6,0),(7.6,9),H_,.2,cream,base=teal)
wall('north',(0,9),(7.6,9),H_,.2,cream,base=teal)
wall('partition',(0,6.15),(7.6,6.15),H_,.16,teal,[(2.5,4.3,0,2.48)],base=trim,frame=trim)
# Painted timber linings cover the full depth of the partition opening.
box('door left jamb',(2.50,6.035,0),(2.54,6.265,2.48),trim,.004)
box('door right jamb',(4.26,6.035,0),(4.30,6.265,2.48),trim,.004)
box('door head jamb',(2.50,6.035,2.44),(4.30,6.265,2.48),trim,.004)
# Wainscot, picture rail and ceiling cornice.
for x0,x1,y0,y1 in ((.105,.13,.12,6.06),(7.47,7.495,.12,8.88),(.12,7.48,8.865,8.89)):
 box('painted dado',(x0,y0,.14),(x1,y1,1.04),teal)
 box('dado cap',(x0-.012,y0-.012,1.04),(x1+.012,y1+.012,1.08),trim)
for x in (.14,7.46):
 box('cornice',(x-.035,.1,3.01),(x+.035,8.9,3.14),trim)
for y in (.14,8.86):box('cornice',(.12,y-.035,3.01),(7.48,y+.035,3.14),trim)
for a,b in ((.55,2.95),(5.25,7.05)):
 mullions('front window',(a,0),(b,0),.65,2.72,trim,3,2)
 light('AREA',((a+b)/2,.02,1.68),1,size=(b-a,2.07),rot=(90,0,0),portal=True)
mullions('back window',(0,6.8),(0,8.35),1.25,2.65,trim,2,2)
light('AREA',(.02,7.575,1.95),1,size=(1.55,1.4),rot=(90,0,90),portal=True)
world_hdri('urban_street_01',.65,200)
# Small primitive helpers bake coordinates into meshes for consistent texture scale.
def cyl(name,x,y,z,r,h,mat):
 bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=r,depth=h,location=(x,y,z+h/2))
 o=bpy.context.object;o.name=name;o.data.materials.append(mat)
 bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 mod=o.modifiers.new('soft rim','BEVEL');mod.width=.004;mod.segments=2
 for p in o.data.polygons:p.use_smooth=True
 return o
def support_z(x,y,above):
 bpy.context.view_layer.update()
 hit,loc,*_=s.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((x,y,above)),Vector((0,0,-1)),distance=above+.05)
 assert hit, 'A prop must have a support surface'
 return loc.z+.001
def towel(x,y,z,mat=linen,angle=0,w=.34,d=.24):
 objs=[box('folded cotton towel',(x-w/2,y-d/2,z),(x+w/2,y+d/2,z+.030),mat,.008)]
 for side in (-1,1):
  yy=y+side*(d/2-.017)
  objs.append(box('towel stitched hem',(x-w/2+.012,yy-.003,z+.028),(x+w/2-.012,yy+.003,z+.031),mat,.002))
 if angle:
  R=Matrix.Rotation(angle,3,'Z');c=Vector((x,y,z))
  for o in objs:
   for v in o.data.vertices:v.co=c+R@(v.co-c)
 return objs[0]
bottlemats=[flat('sage bottle',(.17,.29,.24),.38),flat('ivory bottle',(.74,.72,.60),.42),flat('brown bottle',(.20,.09,.035),.3),flat('muted blue bottle',(.10,.19,.22),.4)]
def bottle(x,y,z,i):
 r=rng.uniform(.025,.037);h=rng.uniform(.115,.20);m=bottlemats[i%4]
 cyl('opaque grooming bottle',x,y,z,r,h,m);cyl('bottle neck',x,y,z+h,r*.48,.025,m);cyl('bottle cap',x,y,z+h+.025,r*.58,.02,black)
 if i%2==0:cyl('unprinted bottle paper band',x,y,z+h*.28,r+.0006,h*.34,trim)
 if i%3==0:
  box('pump stem',(x-.008,y-.008,z+h+.04),(x+.008,y+.008,z+h+.07),black,.004)
  box('pump nozzle',(x-.008,y-.008,z+h+.062),(x+.045,y+.008,z+h+.075),black,.004)
# Stations: catalogued chair 0.76 x 1.33 x 1.49 m, worn drawer counters 1.33 x .56 x .83 m.
anchors=[]
for i,y in enumerate((.90,3.06,5.22)):
 name=f'station_{i+1}';anchors.append(name)
 place('WoodenTable_03',7.14,y,yaw=-90,name=name)
 z=top('WoodenTable_03')
 box(name+'_worktop',(6.79,y-.70,z),(7.47,y+.70,z+.045),stone,.015);z+=.045
 place('BarberShopChair_01',5.62+(i==1)*-.10,y+.03,yaw=90+(0,-4,3)[i],name=f'barber_chair_{i+1}')
 anchors.append(f'barber_chair_{i+1}')
 box(name+'_backboard',(7.425,y-.62,1.10),(7.48,y+.62,2.25),wood,.015)
 # Only a small framed mirror, surrounded by opaque patterned wood.
 box('mirror frame',(7.39,y-.27,1.43),(7.425,y+.27,2.05),trim,.015)
 box('small mirror',(7.382,y-.235,1.465),(7.391,y+.235,2.015),mirror,.006)
 for j in range(4+i%2):bottle(7.21+rng.uniform(-.08,.06),y-.52+j*.115,z,j+i)
 towel(7.10,y+.38,z,angle=rng.uniform(-.13,.13))
 towel(7.10,y+.37,z+.031,greenlinen,angle=.06)
 box('tool tray',(6.87,y-.24,z),(7.08,y+.10,z+.015),chrome,.01)
 # Clipper with metal cutter and ribbed black handle, plus comb.
 box('hair clipper',(6.89,y-.19,z+.015),(6.955,y-.05,z+.052),black,.018)
 box('clipper teeth',(6.89,y-.05,z+.03),(6.955,y-.018,z+.045),chrome,.002)
 box('comb spine',(6.99,y-.17,z+.016),(7.02,y+.035,z+.027),black,.004)
 for j in range(15):box('comb tooth',(6.96,y-.165+j*.013,z+.016),(6.995,y-.159+j*.013,z+.024),black)
 # Warm linear wall lights with visible mounts.
 box('sconce mounting',(7.36,y-.32,2.34),(7.48,y+.32,2.42),chrome,.015)
 box('sconce diffuser',(7.32,y-.29,2.35),(7.36,y+.29,2.40),lightmat,.012)
 light('AREA',(7.27,y,2.32),18,col=(1,.81,.58),size=(.65,.16),rot=(0,-65,0),name='station light')
# Opaque painted barber pole fixed to the narrow entrance pier.
box('pole wall bracket',(4.91,.11,1.24),(5.09,.26,1.83),chrome,.015)
for j in range(12):
 cyl('painted barber pole',5.0,.27,1.26+j*.044,.075,.044,([trim,bottlemats[3],trim,flat('pole red',(.43,.055,.035),.42)])[j%4])
cyl('pole foot',5.0,.27,1.23,.09,.035,chrome)
cyl('pole crown',5.0,.27,1.788,.09,.035,chrome)
# Waiting nook, opposite the stations.
place('sofa_02',.62,2.15,yaw=90,name='waiting_sofa');anchors.append('waiting_sofa')
place('SchoolChair_01',.62,3.70,yaw=88,name='waiting_chair')
place('SchoolChair_01',.63,4.55,yaw=94,name='waiting_chair')
place('side_table_01',1.48,2.78,name='magazine_table')
place('binder_notebook',1.48,2.78,z=top('side_table_01'),only=['closed'],yaw=14,name='appointment_book')
place('potted_plant_01',.64,.62,name='window_plant')
place('hanging_picture_frame_02',.145,2.0,z=1.52,yaw=90,name='waiting_art')
place('fancy_picture_frame_01',.145,4.15,z=1.99,yaw=90,name='waiting_art')
# Checkout cabinet on the front face of partition, radio and compact tabletop frame.
place('painted_wooden_cabinet',1.17,5.73,name='checkout_cabinet');anchors.append('checkout_cabinet')
zt=top('painted_wooden_cabinet')
place('boombox',.98,5.73,z=zt,scale=.65,name='radio')
place('standing_picture_frame_01',1.64,5.91,z=zt,name='family_picture')
place('wall_clock',5.08,6.038,z=2.32,name='clock')
# Back room: shelves, towel storage and a preparation table.
place('painted_wooden_cabinet_02',.78,8.45,scale=.85,name='linen_cabinet');anchors.append('linen_cabinet')
place('steel_frame_shelves_01',6.79,8.59,name='supply_shelf');anchors.append('supply_shelf')
place('WoodenTable_03',4.85,8.57,name='prep_counter');anchors.append('prep_counter')
zt=top('WoodenTable_03')
for j in range(5):towel(4.49+.008*j,8.56,zt+j*.031,angle=rng.uniform(-.08,.08))
place('wicker_basket_01',5.10,8.52,z=zt,name='linen_basket')
place('multi_cleaner_bottle',5.40,8.65,z=zt,name='cleaner')
for lv in shelf_levels(6.79,8.59,2.25):
 if lv>1.95:continue
 for j in range(3):towel(6.52,8.58,lv+.003+j*.03,greenlinen if lv<.8 else linen,angle=rng.uniform(-.05,.05))
 for j in range(3):bottle(6.92+j*.12,8.57+rng.uniform(-.06,.06),lv+.003,j)
place('metal_trash_can',7.12,6.91,scale=.62,skip=['rust'],name='lidded_hamper')
place('cardboard_box_01',5.99,8.46,yaw=-9,name='delivery_box')
place('bleach_bottle',7.14,8.16,name='floor_cleaner')
place('hanging_picture_frame_03',1.70,8.88,z=1.6,skip=['glass'],name='back_frame')
# Fluorescent ceiling fittings, with cooler light in the rear room.
for x,y,power in ((3.6,2.25,135),(3.6,4.75,120),(3.8,7.62,145)):
 box('ceiling batten',(x-.65,y-.16,3.04),(x+.65,y+.16,3.15),trim,.025)
 box('ceiling diffuser',(x-.60,y-.12,3.015),(x+.60,y+.12,3.055),lightmat,.018)
 light('AREA',(x,y,3.00),power,col=(.85,.92,1) if y>6 else (1,.94,.81),size=(1.2,.24),name='ceiling practical')
# Narrow threshold and a textured mat, both flat enough to walk across.
mat=pbr('Carpet016',1.25,tint=(.16,.20,.18))
box('entry mat',(3.43,.12,.001),(4.77,1.02,.012),mat,.015)
# Lower rear ceiling and an exposed boxed service run distinguish the utility room.
box('back room dropped ceiling',(.11,6.27,2.84),(7.49,8.89,3.14),ceiling)
# Move the rear practical down to meet its new ceiling.
for o in list(s.objects):
 if o.name.startswith(('ceiling batten','ceiling diffuser')):
  if min(v.co.y for v in o.data.vertices)>7: 
   for v in o.data.vertices:v.co.z-=.31
 if o.type=='LIGHT' and o.location.y>7 and o.name.startswith('ceiling practical'):o.location.z-=.31
box('service bulkhead',(.12,6.28,2.62),(7.48,6.55,2.84),teal)
for y in (1.65,4.1):box('shallow ceiling beam',(.12,y,2.98),(7.48,y+.12,3.15),trim,.008)
# Built-in rear wall shelf boards; all supplies sit exactly on the board tops.
for lev in (1.36,1.87,2.37):
 box('prep_wall_storage',(2.15,8.51,lev-.045),(5.68,8.88,lev),wood,.007)
 for x in (2.35,3.85,5.45):
  box('shelf wall bracket',(x-.025,8.79,lev-.24),(x+.025,8.88,lev),black,.004)
  box('shelf bracket arm',(x-.025,8.52,lev-.055),(x+.025,8.86,lev-.035),black)
 for j in range(9):
  if j==4:continue
  bottle(3.77+j*.19+rng.uniform(-.026,.026),8.65+rng.uniform(-.045,.06),lev,j+int(lev*10))
 for j in range(3):
  for k in range(3+j%2):towel(2.42+j*.43,8.68,lev+k*.03,greenlinen if j%2 else linen,angle=rng.uniform(-.06,.06),w=.34,d=.28)
for lev in (1.36,1.87):
 place('cardboard_box_01',4.53,8.68,z=lev,scale=.26,yaw=rng.uniform(-7,7),name='small_supply_pack')
# Crate tucked under the preparation counter's shelf area at the wall.
place('plastic_crate_02',3.64,8.58,scale=.85,yaw=-4,name='bottle_return_crate')
for j in range(5):
 x=3.46+j*.075;bottle(x,8.57,support_z(x,8.57,.18),j)
anchors.append('prep_wall_storage')
# Additional stocked rack faces into the back room, anchored to the partition.
place('wooden_bookshelf_worn',5.63,6.57,yaw=180,name='rear_linen_rack');anchors.append('rear_linen_rack')
for lv in shelf_levels(5.63,6.57,2.1):
 if lv>2.:continue
 for j in range(2):
  for k in range(4+j):towel(5.28+j*.43,6.57,lv+k*.03+.002,greenlinen if j else linen,angle=rng.uniform(-.06,.06))
 for k in range(3):bottle(6.04,6.43+k*.12,lv+.002,k)
# Refill the existing tall rack more generously, leaving its front edge clear.
for lv in shelf_levels(6.79,8.59,2.25):
 if lv>1.95:continue
 for j in range(3):bottle(6.90+j*.12,8.73,lv+.002,j+2)
 for k in range(3,7):towel(6.52,8.58,lv+.003+k*.03,greenlinen if lv<.8 else linen,angle=rng.uniform(-.06,.06))
# Low folding bench below the rear window, with baskets and laundry.
box('laundry bench',(.16,6.85,.69),(.76,8.20,.74),wood,.012)
for y in (6.94,8.10):
 for x in (.23,.68):box('bench leg',(x-.035,y-.035,0),(x+.035,y+.035,.69),teal,.005)
place('wicker_basket_02',.46,7.80,z=.74,only=['base'],name='clean_laundry')
basket_floor=support_z(.46,7.78,.90)
for k in range(4):towel(.46,7.78,basket_floor+k*.03,w=.24,d=.17,angle=.06)
for k in range(6):towel(.47,7.19,.74+k*.03,greenlinen,angle=rng.uniform(-.09,.09),w=.38,d=.27)
place('plastic_crate_02',.48,7.8,z=.015,scale=.8,yaw=90,name='laundry_crate')
place('wooden_broom',7.32,7.65,yaw=-90,name='broom')
for x,y,yw in ((2.10,8.55,2),(2.53,8.5,-12),(6.79,7.04,8)):
 place('cardboard_box_01',x,y,yaw=yw,scale=.85,name='refill_carton')
place('cardboard_box_01',2.10,8.55,z=top('cardboard_box_01',.85),yaw=-3,scale=.72,name='refill_carton')
# Magazines: thin, uneven paper stacks with coloured geometric covers, no lettering.
paper=flat('aged magazine edges',(.55,.51,.39),.95)
covermats=[flat('ochre cover',(.29,.14,.045),.68),flat('blue cover',(.055,.14,.17),.73),flat('brick cover',(.31,.07,.04),.75)]
def magazine(x,y,z,ang,i):
 parts=[]
 parts.append(box('magazine pages',(x-.13,y-.18,z),(x+.13,y+.18,z+.008),paper,.002))
 parts.append(box('magazine cover',(x-.134,y-.183,z+.008),(x+.134,y+.183,z+.010),covermats[i%3]))
 parts.append(box('cover picture',(x-.10,y-.08,z+.010),(x+.09,y+.14,z+.011),bottlemats[(i+1)%4]))
 for k in range(3):parts.append(box('cover graphic',(x-.10,y-.15+k*.012,z+.010),(x+.06-k*.02,y-.145+k*.012,z+.011),paper))
 R=Matrix.Rotation(ang,3,'Z');c=Vector((x,y,z))
 for o in parts:
  for v in o.data.vertices:v.co=c+R@(v.co-c)
for i in range(7):magazine(1.49+rng.uniform(-.02,.02),2.77+rng.uniform(-.015,.015),.55+.010*i,rng.uniform(-.15,.15),i)
# Existing appointment book moves to checkout, freeing the magazine table.
for o in s.objects:
 if o.name.startswith('appointment_book'):o.location+=Vector((-.13,3.03,top('painted_wooden_cabinet')-.55))
for i in range(4):magazine(1.06,4.82,.001+.010*i,.12+i*.045,i+1)
# Wall magazine ledges behind the waiting chairs.
for z in (1.18,1.47):
 box('magazine ledge',(.14,3.35,z),(.35,4.80,z+.035),wood,.006)
 box('magazine ledge lip',(.32,3.35,z+.025),(.35,4.80,z+.11),teal,.005)
 for j in range(6):
  yy=3.40+j*.22;hh=z+.28+rng.uniform(-.02,.02)
  box('waiting magazine pages',(.278,yy,z+.035),(.293,yy+.18,hh),paper,.002)
  box('waiting magazine cover',(.293,yy,z+.035),(.296,yy+.18,hh),covermats[j%3])
  box('magazine cover photo',(.296,yy+.025,z+.13),(.297,yy+.15,hh-.025),bottlemats[(j+1)%4])
  for k in range(2):box('magazine cover detail',(.296,yy+.025,z+.112-k*.015),(.297,yy+.12,z+.116-k*.015),paper)
# More modest art frames form an uneven neighbourhood gallery.
place('hanging_picture_frame_03',.15,3.07,z=1.89,yaw=90,skip=['glass'],name='waiting_gallery')
place('fancy_picture_frame_01',.15,5.32,z=1.72,yaw=90,scale=.65,name='waiting_gallery')
place('hanging_picture_frame_02',5.95,6.035,z=1.70,scale=.72,name='partition_gallery')
# Small shelving between station backboards, with stock and shaving cups.
for y in (1.99,4.14):
 for z in (1.17,1.70):
  box('station product ledge',(7.19,y-.35,z-.035),(7.47,y+.35,z),wood,.006)
  for j in range(5):
   if j==3 and z<1.5:continue
   bottle(7.30+rng.uniform(-.025,.025),y-.27+j*.13+rng.uniform(-.018,.018),z,j+int(z*10))
# Rolled neck strips and shaving brushes on the broad counter fronts.
for i,y in enumerate((.9,3.06,5.22)):
 z=top('WoodenTable_03')+.045
 cyl('neck strip roll',7.18,y+.61,z,.055,.07,linen)
 cyl('brush handle',6.92,y+.20,z,.025,.07,wood)
 cyl('shaving brush bristles',6.92,y+.20,z+.07,.032,.04,trim)
# A rubber standing mat and a few hair clippings at each working station.
rubber=pbr('Carpet016',.8,tint=(.10,.12,.10),bump=.16)
hair=flat('swept dark hair',(.036,.023,.013),1)
for y in (.9,3.06,5.22):
 box('worn standing mat',(6.28,y-.58,.001),(6.75,y+.58,.009),rubber,.02)
 for k in range(37):
  x=5.85+rng.uniform(-.36,.40);yy=y+rng.uniform(-.48,.48)
  # short flattened opaque strands rest on the tile.
  o=box('hair clipping',(x,yy,.0005),(x+rng.uniform(.008,.025),yy+.001,.0012),hair)
  R=Matrix.Rotation(rng.uniform(-3,3),3,'Z');c=Vector((x,yy,0))
  for v in o.data.vertices:v.co=c+R@(v.co-c)
# Service counter sundries and supplies staged for tomorrow.
for j in range(4):bottle(.72+j*.12,5.53,top('painted_wooden_cabinet'),j)
for i in range(3):magazine(1.59,5.53,top('painted_wooden_cabinet')+.01*i,.04,i)
print('BARBERSHOP_MESHES',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'barbershop.blend',anchors,[.32,.32,7.28,8.68],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'barbershop',[
 ((2.6,1.15,1.5),(6.4,4.2,1.35)),
 ((4.1,5.55,1.5),(1.0,1.7,1.25)),
 ((3.20,4.00,1.5),(3.7,8.5,1.35)),
 ((3.15,7.0,1.5),(6.0,8.6,1.25)),
 ((5.85,7.8,1.5),(1.0,7.7,1.45)),
 ((5.85,3.95,1.5),(7.22,3.12,1.13)),
 ((3.65,7.15,1.5),(3.75,8.70,1.6)),
 ((4.15,8.02,1.5),(5.70,6.56,1.23)),
 ((3.15,3.95,1.5),(1.14,5.68,1.30))
],samples=48,threads=16)
