"""A working garden shed and lower potting annex. CC0, CPU, deterministic."""
import sys, math, random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
import pilot_lib as pl
s=reset(); rng=random.Random(413)
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
s.view_settings.exposure=.90
bpy.context.preferences.filepaths.save_version=0
floor=pbr('Concrete042A',2.4,tint=(.63,.59,.49),bump=.23)
clad=pbr('Planks039',1.8,tint=(.35,.43,.33),bump=.22)
wood=pbr('Planks021',1.8,tint=(.55,.43,.28),bump=.28)
roofmat=pbr('WoodFloor041',2.1,tint=(.36,.30,.22),bump=.2)
soil=pbr('Ground108',.75,tint=(.28,.22,.14),bump=.45)
metal=pbr('Metal055A',1.1,tint=(.24,.26,.23),bump=.2)
black=flat('blackened steel',(.035,.042,.032),.8,.4)
green=flat('worn green',(.13,.21,.14),.7)
# Ground-in dirt mixed into the concrete rather than floating decals.
nt=floor.node_tree; bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); old=bs.inputs['Base Color'].links[0].from_socket
tex=nt.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=1.7;tex.inputs['Detail'].default_value=5
coord=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(coord.outputs['Object'],tex.inputs['Vector'])
ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.34;ramp.color_ramp.elements[0].color=(.03,.03,.03,1);ramp.color_ramp.elements[1].position=.72;ramp.color_ramp.elements[1].color=(.70,.70,.70,1);nt.links.new(tex.outputs['Fac'],ramp.inputs[0])
mix=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(ramp.outputs[0],mix.inputs[0]);nt.links.new(old,mix.inputs[1]);mix.inputs[2].default_value=(.085,.055,.025,1);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])

def mesh(name,vs,fs,mat):
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(mat);o=bpy.data.objects.new(name,me);s.collection.objects.link(o);return o

def rod(name,a,b,r,mat):
 a,b=Vector(a),Vector(b); d=b-a
 bpy.ops.mesh.primitive_cylinder_add(vertices=10,radius=r,depth=d.length,location=(a+b)/2)
 o=bpy.context.object;o.name=name;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat)
 o.data.transform(o.matrix_world);o.matrix_world=Matrix.Identity(4);return o

def beam(name,a,b,w,h,mat):
 a,b=Vector(a),Vector(b);d=b-a
 o=box(name,(-w/2,-h/2,-d.length/2),(w/2,h/2,d.length/2),mat,.008)
 o.data.transform(Matrix.Translation((a+b)/2)@d.to_track_quat('Z','Y').to_matrix().to_4x4());return o

box('soil_stained_slab',(-5.15,-.15,-.15),(5.15,7.15,0),floor)
# Main pitched shed: ridge runs east-west; annex has a lower lean-to roof.
wall('south',(-5,0),(5,0),2.8,.18,clad,[(.55,2.35,1.25,2.48),(6.6,9.4,1.25,2.48)],frame=wood,base=wood)
wall('north',(-5,7),(5,7),2.8,.18,clad,base=wood)
wall('west',(-5,0),(-5,7),2.8,.18,clad,[(2.6,4.8,1.3,2.5)],frame=wood,base=wood)
wall('east',(5,0),(5,7),2.8,.18,clad,[(1.55,3.35,1.3,2.5),(3.7,5.9,1.3,2.5)],frame=wood,base=wood)
wall('partition',(1,0),(1,7),2.8,.16,clad,[(2.6,4.4,0,2.5)],frame=wood,base=wood)
for x in (-5,1):mesh('gable',[(x,0,2.8),(x,7,2.8),(x,3.5,4.05)],[(0,1,2)],clad)
mesh('roof_inner_south',[(-5.16,-.15,2.78),(1.10,-.15,2.78),(1.10,3.5,4.08),(-5.16,3.5,4.08)],[(0,1,2,3)],roofmat)
mesh('roof_inner_north',[(-5.16,3.5,4.08),(1.10,3.5,4.08),(1.10,7.15,2.78),(-5.16,7.15,2.78)],[(0,1,2,3)],roofmat)
mesh('annex_roof',[(1,-.15,3.15),(5.16,-.15,2.8),(5.16,7.15,2.8),(1,7.15,3.15)],[(0,1,2,3)],roofmat)
box('annex_partition_top',(1.005,0,2.79),(1.085,7,3.15),clad)
for y in (0,7):mesh('annex_fascia',[(1,y,2.8),(5,y,2.8),(1,y,3.15)],[(0,1,2)],clad)
for x in (-4.8,-3.6,-2.4,-1.2,0,.9):
 beam('rafter', (x,.03,2.72),(x,3.5,3.98),.09,.15,wood);beam('rafter',(x,3.5,3.98),(x,6.97,2.72),.09,.15,wood)
 if x in (-4.8,-2.4,0):
  beam('tie_beam',(x,.12,2.72),(x,6.88,2.72),.12,.16,wood);beam('king_post',(x,3.5,2.72),(x,3.5,3.98),.12,.12,wood)
for y in (.2,1.5,2.8,4.1,5.4,6.8):beam('lean_to_rafter',(1,y,3.07),(4.95,y,2.74),.10,.13,wood)
# Studs, skirtings and narrow battens give the shell construction detail.
for x in [-4.8+i*.61 for i in range(17)]:
 for y in (.105,6.895):
  if y<1 and (-4.52<x<-2.58 or 1.53<x<4.47):continue
  box('wall_stud',(x-.025,y-.025,.12),(x+.025,y+.025,2.72),wood,.006)
for y in [.3+i*.6 for i in range(11)]:
 for x in (-4.895,4.895):
  if (x<0 and 2.55<y<4.85) or (x>0 and 1.5<y<5.95):continue
  box('side_stud',(x-.025,y-.025,.1),(x+.025,y+.025,2.72),wood,.005)
for x0,x1 in ((-4.45,-2.65),(1.6,4.4)):
 mullions('south_open_frame',(x0,0),(x1,0),1.25,2.48,wood,3,2)
 light('AREA',((x0+x1)/2,.01,1.86),1,size=(x1-x0,1.23),rot=(90,0,0),portal=True)
for x,a,b,rz in ((-5,2.6,4.8,90),(5,1.55,3.35,-90),(5,3.7,5.9,-90)):
 mullions('side_open_frame',(x,a),(x,b),1.3,2.5,wood,3,2)
 light('AREA',(x,(a+b)/2,1.9),1,size=(b-a,1.2),rot=(90,0,rz),portal=True)
world_hdri('cannon',1.05,135)
# Opaque double entrance doors on the south wall.
for j in range(12):
 x=-2.20+j*.195;box('entry_door_plank',(x,.105,.035),(x+.188,.17,2.35),wood,.007)
for z in (.35,1.92):box('entry_door_strap',(-2.18,.175,z),(.1,.195,z+.045),black,.006)
for x in (-1.09,-.94):rod('door_pull',(x,.23,1.04),(x,.23,1.25),.015,black)
beam('entry_door_brace',(-2.1,.18,.44),(-1.15,.18,1.87),.07,.045,wood)
beam('entry_door_brace',(-.95,.18,1.87),(.03,.18,.44),.07,.045,wood)

# Catalog shelves are placed then ray-cast to find actual top surfaces.
def pot(x,y,z,sc=1,yaw=None,name='clay_pots',plant=False):
 place('planter_pot_clay',x,y,z=z,scale=sc,yaw=rng.uniform(-180,180) if yaw is None else yaw,name=name)
 if plant:
  # A nursery cutting sits in compost inside the pot.
  bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=.103*sc,depth=.018*sc,location=(x,y,z+.174*sc));o=bpy.context.object;o.name='pot_compost';o.data.materials.append(soil)
  place('shrub_sorrel_01',x,y,z=z+.18*sc,exact=['shrub_sorrel_01_'+rng.choice('abcdef')],scale=sc*3.3,yaw=rng.uniform(0,360),name='cuttings')

tray_tops={}
def tray(x,y,z,n=1):
 tray_tops[(round(x,3),round(y,3))]=z+(n-1)*.049+.052
 for k in range(n):place('seeding_tray_01',x,y,z=z+k*.049,yaw=rng.uniform(-5,5),name='seed_trays')

anchors=[]
for i,x in enumerate((-4.02,-2.45,-.88)):
 name='north_pot_shelf_'+str(i);anchors.append(name)
 place('wooden_bookshelf_worn',x,6.55,name=name)
 for lev in sorted(shelf_levels(x,6.55,2.15)):
  for j in range(4):
   xx=x-.45+j*.3+rng.uniform(-.037,.037);sc=rng.uniform(.59,.96)
   if rng.random()<.18:
    tray(xx,6.47,lev,rng.randint(1,4));continue
   if rng.random()<.12:continue
   yy=6.48+rng.uniform(-.045,.045)
   pot(xx,yy,lev,sc,plant=rng.random()<.20)
   if rng.random()<.45:pot(xx,yy,lev+.10*sc,sc*.88)
# Additional lower tray cabinet against south partition.
place('drawer_cabinet',.40,1.12,yaw=-90,name='seed_cabinet');anchors.append('seed_cabinet')
place('garden_sprinkler_01',.4,1.18,z=top('drawer_cabinet'),yaw=85,name='sprinkler')
# North partition face gets a wall hose and a tool rack.
box('hose_mount',(.79,4.74,.9),(.9,5.38,2.07),wood,.014)
place('garden_hose_wall_mounted_01',.65,5.06,z=.94,yaw=-90,name='wall_hose');anchors.append('wall_hose')
place('ladder_sectioned_01',.58,6.25,yaw=-90,name='folded_ladder')
# Custom generously proportioned potting benches with lower stock shelves.
def bench(name,x0,y0,x1,y1,h=.94):
 for x in (x0+.07,x1-.07):
  for y in (y0+.07,y1-.07):box(name+'_leg',(x-.045,y-.045,0),(x+.045,y+.045,h-.045),wood,.006)
 for z in (.20,h-.055):
  for i in range(4):
   yy=y0+(y1-y0)/4*i;box(name+'_board',(x0,yy,z),(x1,yy+(y1-y0)/4-.006,z+.055),wood,.008)
 box(name+'_apron',(x0,y0,h-.19),(x1,y0+.05,h-.055),wood,.006)
 return h
bench('west_repair_bench',-4.82,2.75,-4.08,4.8)
bench('potting_north',1.32,6.03,4.78,6.81)
bench('potting_east',4.04,1.5,4.80,5.88)
bench('south_trays',1.65,.20,4.50,.87)
# Broad splashboard at eye height, including two shallow shelves.
box('potting_backboard',(1.34,6.825,.95),(4.77,6.86,1.95),wood,.012);anchors.append('potting_backboard')
for z in (1.38,1.94):
 box('potting_wall_shelf',(1.38,6.53,z),(4.72,6.84,z+.04),wood,.006)
 for x in (1.6,3.,4.5):beam('shelf_bracket',(x,6.82,z-.20),(x,6.54,z),.03,.03,black)
 for j in range(10):
  xx=1.55+j*.32+rng.uniform(-.032,.032)
  if z>1.5 and j==7:continue
  if j in (2,6):
   tray(xx,6.67,z+.04,rng.randint(2,4));continue
  pot(xx,6.69+rng.uniform(-.025,.025),z+.04,rng.uniform(.60,.94),plant=(z<1.5 and j%3==0))
for j in range(9):
 x=1.55+j*.36
 if j<4:tray(x,6.29,.94,rng.randint(1,4))
 else:pot(x,6.32,.94,rng.uniform(.85,1.1),plant=j%3==0)
place('garden_gloves_01',2.60,6.66,z=.94,yaw=28,name='used_gloves')
place('trowel_01',3.35,6.65,z=.94,yaw=-73,name='potting_trowel')
place('watering_can_metal_01',4.36,5.53,z=.94,scale=1.4,yaw=55,name='watering_cans')
place('compost_bag_02',4.42,4.75,z=.94,yaw=-18,name='opened_compost')
for y in (1.85,2.30,2.78,3.22,3.70):
 for x in (4.23,4.58):tray(x,y,.94,rng.choice((1,1,2,3)))
for j in range(9):
 x=1.84+j*.3;tray(x,.49,.94,rng.randint(1,4))
for x,y in ((1.75,6.4),(2.6,6.4),(3.6,6.4),(4.4,2.2),(4.4,3.25)):
 place('compost_bag_02',x,y,z=.255,yaw=rng.uniform(-20,20),scale=.85,name='underbench_compost')
# Freestanding short timber propagation rack makes an occluding island.
def rack():
 x0,x1,y0,y1=-2.8,-.92,3.75,4.40
 for x in (x0,x1):
  for y in (y0,y1):box('island_rack_post',(x-.035,y-.035,0),(x+.035,y+.035,1.62),wood,.005)
 for z in (.22,.69,1.18):
  for j in range(4):box('island_rack_slat',(x0-.03,y0+j*.165,z),(x1+.03,y0+j*.165+.15,z+.045),wood,.006)
  for j in range(6):
   x=x0+.16+j*.31
   if z<1:pot(x,4.04,z+.045,rng.uniform(.8,.98))
   else:
    tray(x,3.92,z+.045);tray(x,4.20,z+.045)
 beam('island_rack_brace',(x0,4.43,.25),(x1,4.43,1.57),.05,.03,wood)
rack();anchors.append('island_rack')
# Floor stock in bays, with enough open space to walk between the rooms.
for x,y,yaw in ((-4.35,.65,8),(-3.68,.67,-4),(-4.25,5.65,17)):
 place('compost_bags',x,y,exact=['compost_bags_floorstacked'],yaw=yaw,scale=.85,name='compost_stack')
place('Barrel_02',-4.49,1.58,name='blue_barrel',yaw=23);anchors.append('blue_barrel')
place('wine_barrel_01',-3.63,1.62,scale=.9,yaw=13,name='wooden_barrel');anchors.append('wooden_barrel')
place('watering_can_metal_01',-4.49,1.58,z=top('Barrel_02'),scale=1.3,yaw=25,name='barrel_can')
place('wooden_bucket_01',-3.62,2.27,yaw=-22,name='soil_bucket')
place('planter_box_02',2.54,5.53,yaw=4,name='long_planter')
place('planter_box_03',1.57,1.70,yaw=90,name='tall_planter');anchors.append('tall_planter')
place('planter_box_01',3.24,1.14,yaw=-6,name='spare_planter')
place('wooden_stool_01',3.44,4.65,yaw=23,name='potting_stool')
place('garden_gloves_01',3.44,4.65,z=top('wooden_stool_01'),yaw=51,name='stool_gloves')
place('wooden_ladder',-3.65,5.36,yaw=-12,scale=.8,name='step_ladder')
place('wooden_broom',-4.70,2.27,yaw=88,name='broom')
place('plastic_crate_01',-.25,5.9,yaw=8,name='twine_crate')
place('wooden_bucket_02',4.44,.64,z=.255,scale=.75,name='underbench_tub')
# West wall tools: pegs, rails, worn tools, handmade rake and spade silhouettes.
box('tool_board',(-4.87,.30,.95),(-4.81,2.35,2.30),wood,.008);anchors.append('tool_board')
for y in (.48,.86,1.24,1.65,2.05):
 rod('tool_peg',(-4.81,y,1.96),(-4.65,y,1.96),.014,black)
for aid,y,z in (('wooden_axe',.55,1.34),('wooden_axe_02',.92,1.25),('pipe_wrench',1.3,1.55),('adjustable_wrench',1.63,1.70)):
 place(aid,-4.70,y,z=z,yaw=90,name='hanging_tools')
# Long-handled garden tools rest on floor and sit within wall clips.
for y in (5.05,5.40,5.76,6.10):
 rod('garden_tool_handle',(-4.72,y,.32),(-4.76,y,2.05),.021,wood)
 box('tool_wall_clip',(-4.85,y-.055,1.72),(-4.71,y+.055,1.77),black,.005)
 if y<5.6:
  box('spade_blade',(-4.77,y-.12,.035),(-4.70,y+.12,.34),metal,.035)
  rod('spade_step',(-4.71,y-.14,.34),(-4.71,y+.14,.34),.017,metal)
 else:
  rod('rake_crossbar',(-4.72,y-.20,.16),(-4.72,y+.20,.16),.02,metal)
  for j in range(8):rod('rake_tine',(-4.72,y-.18+j*.05,.16),(-4.53,y-.18+j*.05,.045),.007,metal)
# Repair bench dressing.
place('metal_toolbox',-4.44,4.42,z=.94,yaw=90,name='toolbox')
place('garden_gloves_01',-4.42,3.67,z=.94,yaw=-30,name='repair_gloves')
place('trowel_01',-4.38,3.19,z=.94,yaw=60,name='repair_trowel')
place('fishermans_hat',-4.44,2.98,z=.94,yaw=90,name='garden_hat')
place('wooden_crate_02',-4.44,4.17,z=.255,scale=.55,yaw=90,name='repair_crate')
# Practical fittings hang from visible roof beams.
for x,y,z in ((-2.4,2.2,3.52),(-2.4,5.3,3.38),(3.04,2.8,2.98),(3.04,5.4,2.98)):
 place('hanging_industrial_lamp',x,y,z=z-top('hanging_industrial_lamp',.55),scale=.55,name='shed_pendant')
 light('POINT',(x,y,z-.72),85 if x<0 else 55,col=(1,.81,.57),size=.16,name='warm_bulb')
 rod('pendant_flex',(x,y,z),(x,y,z+.06),.008,black)
# Small compost crumbs collect near work surfaces and storage, leaving broad aisles.
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1);o=bpy.context.object;crumbmesh=o.data.copy();bpy.data.objects.remove(o,do_unlink=True);crumbmesh.materials.append(soil)
for i in range(210):
 if i<135:
  x,y=rng.choice(((-4.12,3.4),(-3.9,.85),(4.02,4.7),(3.3,5.85),(2.2,1.13)))
  x+=rng.uniform(-.5,.5);y+=rng.uniform(-.42,.42);z=0
 else:x=rng.uniform(2.7,4.45);y=rng.uniform(6.12,6.73);z=.94
 r=rng.uniform(.004,.024);q=bpy.data.objects.new('spilled_compost',crumbmesh);s.collection.objects.link(q);q.location=(x,y,z+r*.24);q.scale=(r,r*.7,r*.24);q.rotation_euler[2]=rng.random()*6.28
# Extra odds and ends stay in storage zones.
for x,y in ((-.25,6.30),(-.20,5.64),(1.6,5.74)):
 pot(x,y,0,rng.uniform(1.1,1.4));pot(x,y,.12,1.0)
place('watering_can_metal_01',-3.63,1.62,z=top('wine_barrel_01',.9),scale=1.3,yaw=75,name='spare_can')
# Recently potted starts and nursery plugs in selected seed-tray cells.
for y in (1.85,2.30,2.78,3.22):
 for x in (4.23,4.58):
  for dx,dy in ((-.055,-.05),(.052,.05),(-.052,.05)):
   place('shrub_sorrel_01',x+dx,y+dy,z=tray_tops[(round(x,3),round(y,3))],exact=['shrub_sorrel_01_'+rng.choice('abcdef')],scale=1.6,yaw=rng.uniform(0,360),name='nursery_seedlings')
for x,y,sc in ((3.34,6.32,.65),(4.08,6.32,.72)):
 place('shrub_03',x,y,z=1.10,exact=['shrub_03_a_LOD0'],scale=sc,yaw=rng.uniform(0,360),name='rooted_cuttings')
# Broad dirt scuffs are part of the floor material; several boards and spare stakes lean in a corner.
for j in range(9):
 x=1.35+j*.033
 beam('bamboo_stake',(x,6.83,.26),(x+.06,6.83,1.19+rng.uniform(-.10,.12)),.012,.012,wood)
place('fishermans_hat',3.82,6.67,z=1.98,scale=.7,yaw=30,name='shelf_hat')
# A shallow tool rail on the potting-room partition, kept outside the aisle.
for z in (1.50,1.98):box('annex_tool_rail',(1.10,4.75,z),(1.15,6.53,z+.06),wood,.006)
for y in (4.93,5.29,5.66,6.07):rod('annex_peg',(1.15,y,2.01),(1.27,y,2.01),.014,black)
for aid,y,z in (('wooden_axe_03',4.93,1.39),('pipe_wrench',5.29,1.62),('adjustable_wrench',5.66,1.77)):
 place(aid,1.23,y,z=z,yaw=-90,name='annex_hand_tools')
# Subdivide broad flat boards so the planner can sample their textured faces.
for name in ('potting_backboard','tool_board'):
 ob=bpy.data.objects.get(name);bm=bmesh.new();bm.from_mesh(ob.data)
 bmesh.ops.subdivide_edges(bm,edges=list(bm.edges),cuts=5,use_grid_fill=True)
 bm.to_mesh(ob.data);bm.free()
# No animation or transparent architectural surfaces.
s['mesh_count']=sum(o.type=='MESH' for o in s.objects)
print('SCENE_MESHES',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'garden_shed.blend',anchors,[-4.65,.30,4.65,6.65],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'garden_shed',[
 ((-3.3,2.65,1.5),(-1.5,5.8,1.45)),
 ((-1.0,2.9,1.5),(-4.35,1.7,1.30)),
 ((2.2,2.85,1.5),(3.65,6.45,1.30)),
 ((3.45,5.3,1.5),(2.25,.45,1.25)),
 ((-2.45,4.95,1.5),(-2.45,6.5,1.25)),
 ((3.15,4.85,1.5),(3.35,6.4,1.10)),
 ((2.72,2.7,1.5),(4.40,2.8,1.04)),
 ],samples=48,threads=16)
