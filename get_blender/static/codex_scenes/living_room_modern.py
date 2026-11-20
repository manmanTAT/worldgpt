"""Contemporary family sitting room and open dining bay. All dimensions in metres."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
from mathutils import Matrix, Vector
NAME='living_room_modern'
s=reset(); rng=random.Random(2411)
s.render.engine='CYCLES';s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=16
s.render.resolution_x=768;s.render.resolution_y=432
s.view_settings.exposure=.65
# Carefully restrained material relief: paint is subtly granular, oak and linen tactile.
oak=flat('satin_natural_oak',(.44,.29,.15),.57)
# Furniture has continuous fine grain rather than distressed flooring boards.
nt=oak.node_tree;bs=nt.nodes.get('Principled BSDF');tc=nt.nodes.new('ShaderNodeTexCoord')
mp=nt.nodes.new('ShaderNodeVectorMath');mp.operation='MULTIPLY';mp.inputs[1].default_value=(3.,68.,9.)
nt.links.new(tc.outputs['Object'],mp.inputs[0]);grain=nt.nodes.new('ShaderNodeTexNoise');grain.inputs['Scale'].default_value=1.;grain.inputs['Detail'].default_value=3.
nt.links.new(mp.outputs[0],grain.inputs['Vector']);ramp=nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position=.18;ramp.color_ramp.elements[0].color=(.28,.16,.075,1)
ramp.color_ramp.elements[1].position=.82;ramp.color_ramp.elements[1].color=(.52,.37,.21,1)
nt.links.new(grain.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.12;bp.inputs['Distance'].default_value=.0008
nt.links.new(grain.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs['Normal'],bs.inputs['Normal'])
floor=pbr('WoodFloor040',2.,bump=.18)
rug=pbr('Carpet012',1.7,bump=.22)
# Keep fine pile relief but lift the charcoal source into a quiet oatmeal rug.
nt=rug.node_tree;bs=nt.nodes.get('Principled BSDF');source=bs.inputs['Base Color'].links[0].from_socket
mix=nt.nodes.new('ShaderNodeMixRGB');mix.inputs[0].default_value=.87;mix.inputs[2].default_value=(.57,.51,.40,1)
nt.links.new(source,mix.inputs[1]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
linen=pbr('Fabric085',1.6,tint=(.72,.64,.50),bump=.18)
clay=flat('clay_wall',(.40,.245,.175),.88)
paint=flat('warm_chalk_paint',(.71,.665,.58),.88)
ceiling=flat('ceiling_bone',(.78,.75,.68),.9)
for m in (paint,clay,ceiling):
 nt=m.node_tree; b=nt.nodes.get('Principled BSDF');tc=nt.nodes.new('ShaderNodeTexCoord');n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=165
 nt.links.new(tc.outputs['Object'],n.inputs['Vector']);bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.16;bp.inputs['Distance'].default_value=.0012;nt.links.new(n.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
black=flat('charcoal_metal',(.025,.027,.025),.48,.5)
cream=flat('stoneware_cream',(.68,.64,.52),.32)
terracotta=flat('terracotta',(.39,.13,.07),.65)
green=flat('sage_green',(.19,.27,.19),.7)
paper=flat('warm_paper',(.78,.74,.63),.8)
yellow=flat('ochre',(.68,.39,.075),.6)
blue=flat('toy_blue',(.05,.19,.29),.6)
red=flat('toy_red',(.55,.09,.065),.6)
# Primitive helpers bake transforms, keeping mesh coordinates in the world.
def bake(o):
 bpy.context.view_layer.update();o.data.transform(o.matrix_world);o.matrix_world=Matrix.Identity(4);return o
def cyl(n,loc,r,depth,mat,vertices=48):
 bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=depth,location=loc);o=bpy.context.object;o.name=n;o.data.materials.append(mat)
 for p in o.data.polygons:p.use_smooth=True
 mod=o.modifiers.new('soft manufactured edge','BEVEL');mod.width=.006;mod.segments=3
 return bake(o)
def sphere(n,loc,sc,mat):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=loc);o=bpy.context.object;o.name=n;o.scale=sc;o.data.materials.append(mat)
 for p in o.data.polygons:p.use_smooth=True
 return bake(o)
def rotate(o,center,yaw):
 M=Matrix.Translation(center)@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation(-Vector(center));o.data.transform(M);return o
def slab(n,x,y,z,w,d,h,mat,yaw=0):
 return rotate(box(n,(x-w/2,y-d/2,z),(x+w/2,y+d/2,z+h),mat,.007),(x,y,z),yaw)
def mug(n,x,y,z,mat):
 # Hollow ceramic cup with rolled rim, opaque contents.
 cyl(n+'_body',(x,y,z+.046),.037,.092,mat)
 cyl(n+'_coffee',(x,y,z+.093),.030,.002,flat('coffee',(.025,.012,.006),.3))
 bpy.ops.mesh.primitive_torus_add(major_radius=.033,minor_radius=.004,major_segments=32,minor_segments=8,location=(x,y,z+.094));o=bpy.context.object;o.name=n+'_rim';o.data.materials.append(mat);bake(o)
 bpy.ops.mesh.primitive_torus_add(major_radius=.024,minor_radius=.006,major_segments=24,minor_segments=8,location=(x+.044,y,z+.053),rotation=(math.pi/2,0,0));o=bpy.context.object;o.name=n+'_handle';o.data.materials.append(mat);bake(o)
def magazine(n,x,y,z,yaw=0,col=green):
 slab(n+'_pages',x,y,z,.215,.285,.009,paper,yaw)
 slab(n+'_cover',x,y,z+.009,.221,.29,.0015,col,yaw)
 # Abstract photographic cover blocks without any readable type.
 for i,(dx,dy,w,d) in enumerate(((-.035,.025,.10,.17),(.063,-.045,.025,.10),(.024,.099,.065,.018))):
  a=math.radians(yaw);xx=x+dx*math.cos(a)-dy*math.sin(a);yy=y+dx*math.sin(a)+dy*math.cos(a)
  slab(n+'_cover_art',xx,yy,z+.0105,w,d,.0006,(cream,terracotta,yellow)[i],yaw)
# Shell: living room has taller ceiling; dining bay is lower, behind a projecting partition.
box('oak_floor',(-.12,-.12,-.12),(10.52,7.52,0),floor)
wall('south',(0,0),(10.4,0),3.15,.22,paint,[(.85,5.25,.45,2.72),(6.9,9.65,.45,2.55)],base=oak,frame=black)
wall('west',(0,0),(0,7.4),3.15,.22,paint,[(.95,2.95,.65,2.72)],base=oak,frame=black)
wall('north',(0,7.4),(10.4,7.4),3.15,.22,clay,base=oak)
wall('east',(10.4,0),(10.4,7.4),3.15,.22,paint,base=oak)
box('living_ceiling',(-.1,-.1,3.15),(6.12,7.5,3.30),ceiling)
box('dining_ceiling',(6.12,-.1,2.92),(10.5,7.5,3.3),ceiling)
box('downstand_beam',(5.92,-.02,2.75),(6.20,7.4,3.15),paint,.012)
box('divider_solid',(5.95,5.15,0),(6.18,7.3,2.75),clay,.012)
# Oak wall battens behind the TV, thin shadow gaps.
for i in range(31):
 x=1.7+i*.107
 box('media_backing_batten',(x,7.205,.72),(x+.067,7.29,2.62),oak,.005)
for a,b in ((.85,5.25),(6.9,9.65)):
 mullions('south_window',(a,0),(b,0),.45,2.72 if a<6 else 2.55,black,3,1,w=.035)
 light('AREA',((a+b)/2,.015,1.6),1,size=(b-a,2.2),rot=(90,0,0),portal=True,name='daylight_portal')
mullions('west_window',(0,.95),(0,2.95),.65,2.72,black,2,1)
light('AREA',(.015,1.95,1.7),1,size=(2.,2.1),rot=(90,0,90),portal=True,name='west_portal')
world_hdri('abandoned_parking',.85,145)
# Soft gathered opaque linen at window edges, hanging from visible rails.
for a,b,zh in ((.75,5.35,2.88),(6.8,9.75,2.72)):
 box('curtain_track',(a,.19,zh),(b,.23,zh+.035),black,.008)
 for xstart in (a,b-.42):
  vs=[];fs=[];cols=32;rows=20
  for j in range(rows+1):
   z=.055+(zh-.065)*j/rows
   for i in range(cols+1):
    x=xstart+.42*i/cols; y=.24+.055*math.cos(i/cols*8*math.pi)+.013*math.sin(j*.7+i*.4)
    vs.append((x,y,z))
  for j in range(rows):
   for i in range(cols):k=j*(cols+1)+i;fs.append((k,k+1,k+cols+2,k+cols+1))
  me=bpy.data.meshes.new('gathered_linen');me.from_pydata(vs,[],fs);me.materials.append(linen);o=bpy.data.objects.new('linen_curtain',me);s.collection.objects.link(o)
  sol=o.modifiers.new('cloth thickness','SOLIDIFY');sol.thickness=.004
  for p in me.polygons:p.use_smooth=True
  for i in range(9):cyl('curtain_runner',(xstart+i*.05,.22,zh+.015),.013,.025,black,16)
# Sitting group and low layered rug.
box('living_rug',(1.38,3.88,.003),(4.98,6.64,.018),rug,.015)
for i in range(64):
 x=1.43+i*.055
 for y in (3.84,6.68):slab('rug_fringe',x,y,.006,.009,.085,.005,linen,rng.uniform(-8,8))
# Tailored contemporary sofas: upholstered base, loose cushions, piping and short feet.
upholstery=flat('oatmeal_woven_upholstery',(.49,.46,.39),.94)
nt=upholstery.node_tree;bs=nt.nodes.get('Principled BSDF');tc=nt.nodes.new('ShaderNodeTexCoord')
noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=220;noise.inputs['Detail'].default_value=2
nt.links.new(tc.outputs['Object'],noise.inputs['Vector']);bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.23;bp.inputs['Distance'].default_value=.0018
nt.links.new(noise.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs['Normal'],bs.inputs['Normal']);bs.inputs['Sheen Weight'].default_value=.25
seam=flat('upholstery_piping',(.32,.30,.25),.94)
def couch(prefix,cx,cy,yaw,width):
 start=set(s.objects)
 def soft(n,lo,hi,r=.06):
  o=box(prefix+n,lo,hi,upholstery,r);o.modifiers[0].segments=6
  o.modifiers.new('weighted cushion normals','WEIGHTED_NORMAL')
  return o
 soft('_base',(-width/2,-.44,.13),(width/2,.44,.37),.075)
 soft('_back',(-width/2+.10,.27,.30),(width/2-.10,.46,.91),.065)
 for x in (-width/2+.095,width/2-.095):soft('_arm',(x-.095,-.43,.25),(x+.095,.43,.72),.075)
 cw=(width-.43)/3
 for j in range(3):
  x=-cw+j*cw
  soft('_seat',(x-cw/2+.012,-.39,.36),(x+cw/2-.012,.26,.53),.065)
  soft('_back_cushion',(x-cw/2+.012,.12,.51),(x+cw/2-.012,.34,.96),.078)
  # Closed piping follows the cushion's rounded edge; all coordinates are baked.
  pts=[]
  for xx,yy,ang in ((x+cw/2-.065,.195,0),(x-cw/2+.065,.195,90),(x-cw/2+.065,-.325,180),(x+cw/2-.065,-.325,270)):
   for k in range(8):
    a=math.radians(ang+k*90/7);pts.append((xx+.035*math.cos(a),yy+.035*math.sin(a),.484))
  cu=bpy.data.curves.new(prefix+'_piping','CURVE');cu.dimensions='3D';cu.bevel_depth=.002;cu.bevel_resolution=2
  sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
  for pt,co in zip(sp.points,pts):pt.co=(*co,1)
  sp.use_cyclic_u=True;o=bpy.data.objects.new(prefix+'_seam',cu);s.collection.objects.link(o);cu.materials.append(seam)
  bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.convert(target='MESH');o.select_set(False)
 for x in (-width/2+.18,width/2-.18):
  for y in (-.30,.30):cyl(prefix+'_foot',(x,y,.075),.032,.15,black,24)
 M=Matrix.Translation((cx,cy,0))@Matrix.Rotation(math.radians(yaw),4,'Z')
 for o in set(s.objects)-start:
  if o.type=='MESH':o.data.transform(M)
couch('family_sofa',3.20,3.42,180,2.45)
couch('window_sofa',.72,5.39,90,2.12)
place('throw_pillows_01',2.72,3.45,z=.53,yaw=170,scale=.9,name='family_pillows')
place('throw_pillows_01',3.82,3.45,z=.53,yaw=195,scale=.8,exact=['throw_pillows_01_pillow01'],name='ochre_pillow')
place('throw_pillows_01',.76,5.5,z=.53,yaw=85,scale=.8,name='window_pillows')
# Plain 1.38 x .78 m oak table with solid top, recessed apron and four legs.
# Legs meet the rug at .018 m; tabletop props rest on the .448 m surface.
slab('coffee_table_top',3.02,5.20,.408,1.38,.78,.040,oak)
for x in (2.45,3.59):
 for y in (4.94,5.46):slab('coffee_table_leg',x,y,.018,.065,.065,.390,oak)
for y in (4.94,5.46):slab('coffee_table_apron',3.02,y,.33,1.14,.032,.078,oak)
for x in (2.45,3.59):slab('coffee_table_apron',x,5.20,.33,.032,.52,.078,oak)
ct=.449
magazine('weekend_magazine',2.79,5.01,ct,-12)
magazine('second_magazine',2.83,5.03,ct+.012,-4,terracotta)
mug('left_coffee',3.35,5.00,ct,cream)
place('wooden_bowl_02',3.15,5.45,z=ct,name='snack_bowl')
# A remote with distinct rubber controls, resting on the low table.
slab('remote',3.34,5.42,ct,.045,.16,.016,black,10)
for j in range(4):
 for i in range(2):cyl('remote_button',(3.328+i*.018,5.37+j*.022,ct+.018),.004,.004,cream,12)
# AV cabinet, modern matte television on an actual wall bracket, no glass screen.
# A static, assembled media unit avoids the catalogue cabinet's animated doors.
media_top=.68
for x in (2.04,4.56):
 for y in (6.72,7.13):box('media_cabinet_foot',(x-.025,y-.025,0),(x+.025,y+.025,.14),black,.006)
box('media_cabinet_bottom',(1.92,6.65,.14),(4.68,7.23,.18),oak,.009)
box('media_cabinet_top',(1.90,6.63,.64),(4.70,7.25,media_top),oak,.012)
box('media_cabinet_back',(1.92,7.20,.18),(4.68,7.23,.64),oak)
for x in (1.92,2.73,3.87,4.64):box('media_cabinet_side',(x,6.65,.18),(x+.04,7.23,.64),oak,.005)
box('media_cabinet_shelf',(2.77,6.66,.37),(3.87,7.20,.40),oak,.005)
for x in (1.94,3.91):
 box('media_cabinet_door',(x,6.625,.19),(x+.71,6.65,.625),green,.007)
 box('media_cabinet_pull',(x+.58,6.61,.52),(x+.66,6.627,.536),black,.003)
for j in range(3):magazine('media_cabinet_magazine',3.12,6.94,.18+j*.012,(-7,4,0)[j],(green,terracotta,blue)[j])
slab('media_cabinet_receiver',3.30,6.94,.40,.49,.30,.08,black)
for x in (3.13,3.18,3.23):box('receiver_button',(x,6.783,.43),(x+.012,6.790,.445),cream,.003)
box('tv_wall_mount',(3.05,7.06,1.26),(3.55,7.22,1.60),black,.02)
box('television_frame',(2.38,6.98,1.05),(4.22,7.065,2.11),black,.018)
screen=flat('matte_switched_off_screen',(.014,.021,.024),.88)
box('television_screen',(2.405,6.967,1.075),(4.195,6.98,2.085),screen,.004)
box('tv_status',(4.12,6.965,1.066),(4.127,6.967,1.069),cream)
place('potted_plant_02',2.24,6.93,z=media_top,scale=.32,name='cabinet_plant')
place('standing_picture_frame_02',4.31,6.92,z=media_top,name='family_photo')
# Bespoke shelving with books, ceramics, boxes and some empty breathing room.
def shelving(prefix,x0,x1,y0,y1,h,levels):
 box(prefix+'_back',(x0,y1-.035,.09),(x1,y1,h),clay,.005)
 for x in (x0,x1-.04):box(prefix+'_upright',(x,y0,.08),(x+.04,y1,h),oak,.007)
 for z in levels:box(prefix+'_board',(x0,y0,z-.035),(x1,y1,z),oak,.006)
 box(prefix+'_top',(x0,y0,h-.04),(x1,y1,h),oak,.008)
 return levels
# Tall shelving flanks media wall and dresses the west wall's northern corner.
shelving('bookcase',.23,1.47,6.86,7.25,2.36,[.15,.55,.96,1.37,1.78,2.17])
for j,z in enumerate((.15,.55,.96,1.37,1.78)):
 book_row(.80,7.02,z+.002,0,.77 if j%2 else .92,rng,name='bookcase_books')
 if j in (1,3):place('ceramic_vase_02',1.28,7.04,z=z,scale=.60,name='bookcase_ceramic')
# Divider shelving faces west, built with horizontal boards and segmented upright rails.
for z in (.12,.63,1.14,1.65,2.16):
 box('divider_shelf',(5.51,5.24,z-.04),(5.95,7.23,z),oak,.008)
for y in (5.24,6.23,7.19):box('divider_shelf_post',(5.51,y,.08),(5.95,y+.04,2.22),oak,.008)
for j,z in enumerate((.12,.63,1.14,1.65)):
 book_row(5.72,6.71,z+.002,-90,.64,rng,name='divider_books')
 if j%2:book_row(5.72,5.69,z+.002,-90,.51,rng,name='divider_books')
 else:place('ceramic_vase_04',5.73,5.73,z=z,scale=.70,name='divider_pottery')
# Dining face of the partition: shallow family storage replaces the blank wall.
box('partition_storage_plinth',(6.18,5.27,0),(6.49,6.62,.09),black,.006)
box('partition_storage_body',(6.18,5.24,.09),(6.53,6.65,.81),oak,.012)
for y in (5.26,5.95):
 box('partition_storage_door',(6.53,y,.12),(6.55,y+.67,.79),green,.007)
 box('partition_storage_pull',(6.55,y+.52,.62),(6.575,y+.60,.635),black,.004)
box('partition_storage_counter',(6.18,5.22,.81),(6.57,6.67,.85),oak,.012)
for z in (1.35,1.88):
 box('partition_display_shelf',(6.18,5.27,z-.035),(6.52,6.65,z),oak,.006)
 for y in (5.35,6.52):box('partition_shelf_bracket',(6.18,y,z-.17),(6.40,y+.025,z-.035),black,.004)
 book_row(6.36,6.18,z+.002,90,.60,rng,name='partition_display_books')
 place('ceramic_vase_02',6.36,5.52,z=z,scale=.65,name='partition_display_vase')
magazine('partition_magazine',6.37,5.52,.85,86,blue)
place('potted_plant_02',6.36,6.27,z=.85,scale=.34,name='partition_plant')
# Dining table, six chairs with irregularly pulled out positions.
box('dining_table_top',(7.10,3.18,.73),(9.10,4.40,.78),oak,.025)
for x in (7.22,8.98):
 for y in (3.30,4.28):box('dining_table_leg',(x-.035,y-.035,0),(x+.035,y+.035,.73),black,.008)
dt=.781
# Catalogue table's cloth extends upward, so actual uncloth tabletop is obtained by ray cast.
bpy.context.view_layer.update();hit,loc,*_=s.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((8.1,3.79,1.5)),Vector((0,0,-1)));dt=loc.z+.001
for x,y,yaw in ((7.47,2.77,178),(8.48,2.80,185),(7.46,4.83,2),(8.48,4.89,-8),(6.76,3.80,-88),(9.46,3.72,95)):
 place('dining_chair_02',x,y,yaw=yaw,scale=.94,name='dining_chairs')
# A partly cleared lunch and a child's drawing left at one end.
for x,y in ((7.51,3.43),(8.50,4.13),(7.50,4.13)):
 slab('woven_placemat',x,y,dt,.43,.32,.003,linen,rng.uniform(-5,5))
 cyl('dinner_plate',(x,y,dt+.014),.12,.018,cream)
 cyl('plate_inset',(x,y,dt+.024),.097,.003,cream)
 mug('dining_mug',x+.25,y+.02,dt,green if x>8 else cream)
 for dx in (-.16,.16):slab('cutlery',x+dx,y,dt+.004,.012,.18,.007,black)
place('wooden_bowl_01',8.15,3.80,z=dt,name='fruit_bowl')
for i,(dx,dy) in enumerate(((-.065,0),(.035,-.055),(.055,.055))):place('food_apple_01',8.15+dx,3.80+dy,z=dt+.036,yaw=i*60,scale=.86,name='fruit')
slab('drawing_paper',8.62,3.43,dt,.29,.21,.001,paper,8)
for i in range(9):slab('crayon',8.53+rng.uniform(-.12,.13),3.38+rng.uniform(-.07,.09),dt+.002,.006,.07,.006,(red,blue,yellow)[i%3],rng.uniform(-70,70))
# Low dining sideboard with a hutch, using its own storage rhythm.
box('dining_hutch_plinth',(6.67,6.75,.0),(9.99,7.24,.12),black,.008)
box('dining_hutch_body',(6.62,6.70,.12),(10.04,7.25,.84),oak,.012)
for i in range(6):
 x=6.64+i*.565
 box('dining_hutch_door',(x,6.676,.14),(x+.552,6.70,.81),oak,.008)
 box('dining_hutch_pull',(x+.42,6.658,.60),(x+.50,6.677,.616),black,.004)
box('dining_hutch_counter',(6.60,6.65,.84),(10.06,7.27,.89),oak,.014)
for z in (1.37,1.86):box('dining_hutch_shelf',(6.65,6.95,z-.04),(9.98,7.27,z),oak,.008)
for x in (6.75,8.25,9.85):box('dining_hutch_vertical',(x,7.19,.89),(x+.035,7.27,2.12),black,.005)
for z in (1.37,1.86):
 book_row(7.03,7.10,z,0,.56,rng,name='hutch_cookbooks')
 for x in (8.00,8.27,8.57):
  for j in range(rng.randint(2,4)):cyl('hutch_stacked_crockery',(x,7.09,z+.012+j*.023),.10,.022,cream)
 place('ceramic_vase_02',9.36,7.10,z=z,scale=.70,name='hutch_vases')
place('ceramic_vase_01',9.48,6.92,z=.89,scale=.85,name='sideboard_vase')
place('wicker_basket_01',7.12,6.98,z=.89,name='bread_basket')
magazine('sideboard_magazine',8.15,6.94,.89,-8)
mug('sideboard_mug',8.54,6.94,.89,terracotta)
# Tall entrance cabinet at south east, opaque panel door and coat pegs.
box('entry_cabinet',(9.86,.42,0),(10.27,1.84,2.26),oak,.014)
for y in (.44,1.14):
 box('entry_cabinet_door',(9.83,y,.10),(9.86,y+.68,2.24),green,.008)
 box('entry_cabinet_handle',(9.81,y+.52,1.05),(9.83,y+.55,1.24),black,.004)
# Flush internal entrance door with stop, frame, hinges and metal lever.
box('entrance_door_panel',(10.235,5.72,.025),(10.285,6.65,2.32),green,.008)
for y in (5.66,6.65):box('entrance_door_frame',(10.20,y,0),(10.30,y+.055,2.38),oak,.006)
box('entrance_door_lintel',(10.20,5.66,2.32),(10.30,6.705,2.38),oak,.006)
box('entrance_door_handle_plate',(10.215,5.83,.94),(10.235,5.87,1.12),black,.007)
box('entrance_door_lever',(10.16,5.845,1.045),(10.225,5.985,1.062),black,.006)
for z in (.30,1.15,2.02):box('entrance_door_hinge',(10.222,6.62,z),(10.24,6.65,z+.07),black,.004)
# Two textured, nontextual prints over the west sofa.
for j,y in enumerate((4.80,5.87)):
 box('west_art_frame',(.13,y-.37,1.43),(.20,y+.37,2.32),oak,.008)
 box('west_art_canvas',(.20,y-.33,1.47),(.206,y+.33,2.28),paper)
 for k in range(6):
  yy=y+rng.uniform(-.20,.20);zz=1.55+rng.uniform(0,.46)
  box('west_art_mark',(.206+k*.0005,yy-.07,zz),(.209+k*.0005,yy+.075,zz+.17),(green,blue,terracotta)[k%3],.03)
# East wall abstract art triptych, no words, no glass.
for j,y in enumerate((2.55,3.79,5.03)):
 box('abstract_frame',(10.22,y-.41,1.22),(10.29,y+.41,2.20),oak,.005)
 box('abstract_canvas',(10.208,y-.37,1.26),(10.22,y+.37,2.16),paper)
 for k in range(5):
  yy=y+rng.uniform(-.23,.23);zz=1.40+rng.uniform(0,.53)
  box('abstract_colour',(10.201-k*.0008,yy-.08,zz),(10.208-k*.0008,yy+.09,zz+.13),(terracotta,green,yellow,blue,clay)[k],.02)
# Window bench for toy storage, beside the connecting circulation space.
box('window_bench',(.98,.45,.12),(4.75,.97,.42),oak,.016)
for x in (1.10,2.23,3.38,4.53):box('bench_leg',(x,.49,.0),(x+.065,.92,.12),black,.005)
for x in (1.04,2.28,3.52):slab('bench_pad',x+.56,.70,.42,1.10,.47,.055,linen)
# Open fabric toy bin, with every panel explicitly supported by the bench.
box('toy_bin_bottom',(1.34,.54,.475),(1.76,.87,.49),linen,.007)
for x in (1.34,1.745):box('toy_bin_side',(x,.54,.49),(x+.015,.87,.69),linen,.006)
for y in (.54,.855):box('toy_bin_end',(1.34,y,.49),(1.76,y+.015,.69),linen,.006)
box('toy_bin_handle',(1.48,.531,.60),(1.62,.539,.626),oak,.009)
place('rubber_duck_toy',1.56,.70,z=.49,scale=.48,name='basket_duck')
magazine('bench_magazine',3.65,.72,.475,-14)
place('potted_plant_01',.47,.48,name='window_plant',scale=.85)
place('potted_plant_02',6.55,.70,name='dining_plant',scale=1.4)
place('potted_plant_02',4.38,.72,z=.475,scale=.34,name='bench_plant')
place('side_table_01',.78,3.91,name='sofa_side_table')
place('ceramic_vase_02',.72,3.91,z=top('side_table_01'),scale=.75,name='side_table_vase')
# Floor toys occupy a contained patch beside the sofa, leaving circulation clear.
place('rubber_duck_toy',4.74,3.79,z=.0,scale=.40,yaw=23,name='floor_duck')
place('dirty_football',4.87,4.22,z=.018,exact=['dirty_football_LOD0'],name='play_ball')
for i in range(15):
 x=4.55+rng.uniform(-.27,.27);y=3.95+rng.uniform(-.25,.25)
 slab('wooden_building_block',x,y,.018,.045,.055,.045,(red,blue,yellow,oak)[i%4],rng.uniform(-40,40))
# Small wooden toy train with individually supported wheels.
for j in range(3):
 x=4.10+j*.18;y=4.06
 slab('toy_train_body',x,y,.055,.15,.075,.045,(red,blue,green)[j])
 for dx in (-.045,.045):
  for dy in (-.044,.044):sphere('toy_train_wheel',(x+dx,y+dy,.041),(.024,.011,.024),black)
 if j==0:slab('train_cab',x-.035,y,.10,.055,.065,.055,yellow)
magazine('floor_magazine',1.80,4.13,.018,27,terracotta)
# Practical pendants, dining pendants hung low enough to pool light on the table.
for x,y,z,p in ((7.65,3.79,2.92,75),(8.60,3.79,2.92,75),(3.15,5.05,3.15,85)):
 place('modern_ceiling_lamp_01',x,y,z=z-top('modern_ceiling_lamp_01'),name='pendant')
 light('POINT',(x,y,z-.91),p,col=(1,.72,.45),size=.11,name='warm_pendant_light')
# Built-in shelf lights with visible warm diffusers.
em=flat('warm_diffuser',(.8,.58,.30),.6,emit=(1,.66,.32),strength=2.)
for z in (1.34,1.83):
 box('shelf_LED',(6.75,6.97,z-.009),(9.85,7.00,z),em)
 light('AREA',(8.25,6.98,z-.02),12,col=(1,.72,.45),size=(2.7,.08),name='shelf_light')
# A slender floor lamp visibly anchored beside the sofa.
cyl('floor_lamp_base',(1.30,6.28,.025),.18,.05,black)
cyl('floor_lamp_stem',(1.30,6.28,.76),.012,1.47,black)
cyl('floor_lamp_shade',(1.30,6.28,1.57),.19,.30,linen)
light('POINT',(1.30,6.28,1.40),32,col=(1,.70,.43),size=.10,name='reading_lamp')
# Main anchors include textures and distinct heights rather than lamp fixtures.
anchors=['media_cabinet','bookcase','divider_shelf','divider_books','partition_storage','partition_display','dining_hutch','family_sofa','window_sofa','entry_cabinet','abstract_frame','dining_table','entrance_door']
# Remove inherited animation containers so all scene geometry remains static.
bpy.context.view_layer.update()
for o in s.objects:
 pose=o.matrix_world.copy()
 o.animation_data_clear()
 if o.data and hasattr(o.data,'animation_data_clear'):o.data.animation_data_clear()
 o.matrix_world=pose
meta=dict(kind='interior',floor_max=.12)
s['scene_mesh_count']=sum(o.type=='MESH' for o in s.objects)
s['scene_theme']='Contemporary family living room with open plan dining'
s.render.image_settings.file_format='PNG'
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.filepaths.file_preview_type='NONE'
finish(ROOT/'out'/f'{NAME}.blend',anchors,[.35,1.15,9.75,6.70],meta)
preview(ROOT/'previews'/NAME,[
 ((5.05,1.70,1.5),(2.70,5.43,1.18)),
 ((1.82,6.05,1.5),(7.95,3.52,1.20)),
 ((6.52,1.85,1.5),(8.25,5.20,1.30)),
 ((6.70,4.48,1.5),(2.80,4.90,1.15)),
 ((3.05,6.40,1.5),(3.10,5.08,.48)),
 ((8.34,5.32,1.5),(8.12,3.87,.75)),
 ((4.51,5.90,1.5),(5.78,6.25,1.25)),
 ((8.15,5.74,1.5),(6.34,5.98,1.18)),
 ((4.60,5.75,1.5),(3.30,6.94,.71)),
],samples=48,threads=16)
