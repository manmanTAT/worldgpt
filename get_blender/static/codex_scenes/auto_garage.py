"""Reworked independent garage: worn plaster, stocked tools, drums and office nook."""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *

s=reset(); rng=random.Random(124); H_=3.65
s.cycles.device='CPU'; s.render.threads_mode='FIXED'; s.render.threads=16
s.view_settings.exposure=.4
bpy.context.preferences.filepaths.save_version=0
concrete=pbr('Concrete048',3.1,tint=(.65,.64,.59),rough=.86)
brick=pbr('Plaster002',2.0,tint=(.49,.46,.39),rough=.88,bump=.16)
paint=pbr('Plaster002',2.0,tint=(.12,.21,.19),rough=.8,bump=.14)
office=pbr('Plaster002',2.0,tint=(.59,.53,.39),rough=.9,bump=.12)
ceiling=pbr('Plaster002',2.0,tint=(.40,.41,.38),bump=.12)
steel=pbr('Metal063',1.6,tint=(.24,.27,.26),rough=.65)
red=pbr('Metal063',1.5,tint=(.40,.065,.035),rough=.64)
wood=pbr('Wood066',2.,tint=(.40,.31,.23),rough=.78,bump=.22)
rubber=flat('matte rubber',(.018,.021,.019),.93)
trim=flat('grey enamel',(.14,.19,.18),.57,.3)
handle=flat('dull zinc',(.36,.38,.36),.45,.7)
paper=flat('unmarked cream paper',(.7,.68,.58),.9)

# Oil soaked into the concrete, with irregular edges and the original floor texture.
nt=concrete.node_tree; bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
orig=bs.inputs['Base Color'].links[0].from_socket
tc=nt.nodes.new('ShaderNodeTexCoord')
noise=nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=5.;noise.inputs['Detail'].default_value=4.
nt.links.new(tc.outputs['Object'],noise.inputs['Vector'])
masks=[]
for center,rad in [((-2.,3.2,0),(1.9,2.7,1)),((-3.,7.8,0),(1.6,.9,1)),((3.9,3.2,0),(1.,1.3,1)),((-.2,5.2,0),(.65,.9,1)),((-.1,2.3,0),(.35,.6,1))]:
 sub=nt.nodes.new('ShaderNodeVectorMath');sub.operation='SUBTRACT';sub.inputs[1].default_value=center;nt.links.new(tc.outputs['Object'],sub.inputs[0])
 div=nt.nodes.new('ShaderNodeVectorMath');div.operation='DIVIDE';div.inputs[1].default_value=rad;nt.links.new(sub.outputs[0],div.inputs[0])
 length=nt.nodes.new('ShaderNodeVectorMath');length.operation='LENGTH';nt.links.new(div.outputs[0],length.inputs[0])
 add=nt.nodes.new('ShaderNodeMath');add.operation='ADD';nt.links.new(length.outputs['Value'],add.inputs[0]);nt.links.new(noise.outputs['Fac'],add.inputs[1])
 ramp=nt.nodes.new('ShaderNodeMapRange');ramp.inputs['From Min'].default_value=.6;ramp.inputs['From Max'].default_value=1.5;ramp.inputs['To Min'].default_value=1.;ramp.inputs['To Max'].default_value=0
 nt.links.new(add.outputs[0],ramp.inputs[0]);masks.append(ramp.outputs[0])
mask=masks[0]
for a in masks[1:]:
 mx=nt.nodes.new('ShaderNodeMath');mx.operation='MAXIMUM';nt.links.new(mask,mx.inputs[0]);nt.links.new(a,mx.inputs[1]);mask=mx.outputs[0]
mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';nt.links.new(mask,mix.inputs[0]);nt.links.new(orig,mix.inputs[1]);mix.inputs[2].default_value=(.14,.12,.08,1);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
wear=nt.nodes.new('ShaderNodeTexNoise');wear.inputs['Scale'].default_value=1.65;wear.inputs['Detail'].default_value=5.
nt.links.new(tc.outputs['Object'],wear.inputs['Vector'])
wr=nt.nodes.new('ShaderNodeValToRGB');wr.color_ramp.elements[0].position=.24;wr.color_ramp.elements[0].color=(.38,.35,.29,1)
wr.color_ramp.elements[1].position=.73;wr.color_ramp.elements[1].color=(.94,.92,.86,1)
nt.links.new(wear.outputs['Fac'],wr.inputs[0])
wm=nt.nodes.new('ShaderNodeMixRGB');wm.blend_type='MULTIPLY';wm.inputs[0].default_value=.65
nt.links.new(mix.outputs[0],wm.inputs[1]);nt.links.new(wr.outputs[0],wm.inputs[2]);nt.links.new(wm.outputs[0],bs.inputs['Base Color'])

box('concrete_floor',(-5.2,-.3,-.15),(5.2,9.2,0),concrete)
box('outside_apron',(-7,-6,-.18),(7,-.3,0),pbr('Concrete034',3.5))
box('roof',(-5.2,-.2,H_),(5.2,9.2,H_+.18),ceiling)
wall('north',(-5,9),(5,9),H_,.24,brick,base=trim)
wall('west',(-5,0),(-5,9),H_,.24,brick,[(2,4.2,2.1,3.15),(6,7.8,2.1,3.15)],frame=trim,base=trim)
wall('east',(5,0),(5,9),H_,.24,brick,[(6.55,8.35,1.25,2.7)],frame=trim,base=trim)
wall('front',(-5,0),(5,0),H_,.24,brick,[(.9,5.25,0,3.05)],frame=steel,base=trim)
box('west_dado',(-4.875,.12,.15),(-4.85,8.88,1.35),paint)
box('north_dado',(-4.88,8.85,.15),(1.4,8.88,1.35),paint)
box('east_dado',(4.85,.12,.15),(4.88,5.65,1.35),paint)
for y0,y1 in [(2,4.2),(6,7.8)]:
 mullions('west_window',(-5,y0),(-5,y1),2.1,3.15,trim,3,1)
 light('AREA',(-4.99,(y0+y1)/2,2.625),1,size=(y1-y0,1.05),rot=(90,0,90),portal=True,name='west_portal')
mullions('office_window',(5,6.55),(5,8.35),1.25,2.7,trim,3,2)
light('AREA',(4.98,7.45,1.975),1,size=(1.8,1.45),rot=(90,0,-90),portal=True,name='office_portal')
# The shutter is rolled above the opening; several bottom slats remain visible.
for x in [-4.18,.33]:box('shutter_guide',(x-.065,-.02,0),(x+.065,.14,3.3),steel,.015)
box('shutter_housing',(-4.25,-.02,3.23),(.4,.48,3.61),steel,.04)
for i in range(4):box('raised_shutter_slat',(-4.1,.055,2.78+i*.11),(.25,.12,2.885+i*.11),handle,.012)
box('shutter_bottom_rail',(-4.1,.02,2.75),(.25,.16,2.80),trim,.01)
light('AREA',(-1.925,-.06,1.42),1,size=(4.35,2.8),rot=(90,0,0),portal=True,name='shutter_portal')
# Rear office: two solid walls provide a genuine occluding corner and a 1.6 m doorway.
wall('office_side',(1.5,5.8),(1.5,9),2.95,.15,office,base=trim)
wall('office_front',(1.5,5.8),(5,5.8),2.95,.15,office,[(.45,2.05,0,2.3)],frame=trim,base=trim)
box('office_ceiling',(1.48,5.78,2.95),(4.88,8.88,3.05),office)
box('office_north_lining',(1.58,8.83,.15),(4.87,8.86,2.95),office)
for y in [1.2,5.4,8.5]:
 box('roof_beam',(-4.88,y-.08,3.37),(4.88,y+.08,3.65),steel,.01)
for x in [-4.7,4.7]:box('conduit',(x,.2,3.18),(x+.025,8.8,3.205),handle)
box('electrical_drop',(4.72,4.9,1.4),(4.745,4.925,3.2),handle)
place('power_box_01',4.79,4.91,z=1.25,yaw=-90,name='fusebox')

# Covered, immobile project car; the right hand aisle is over two metres wide.
place('covered_car',-1.70,3.55,yaw=2,name='covered_project_car')
# A scarred timber workbench and useful, irregularly spaced bench-top equipment.
box('workbench_top',(-4.55,8.02,.88),(-1.55,8.78,.96),wood,.025)
for x in [-4.42,-1.68]:
 for y in [8.13,8.66]:box('workbench_leg',(x-.045,y-.045,0),(x+.045,y+.045,.88),steel,.008)
box('workbench_lower',(-4.48,8.08,.25),(-1.62,8.73,.30),wood,.012)
place('drill_press_01',-4.18,8.38,z=.96,yaw=5,name='bench_drill')
place('metal_toolbox',-2.05,8.38,z=.96,yaw=-7,name='bench_toolbox')
place('small_oil_can_01',-3.13,8.43,z=.96,yaw=23,name='bench_oiler')
place('Drill_01',-2.65,8.25,z=.96,yaw=70,name='hand_drill')
place('plastic_crate_03',-3.8,8.4,z=.30,yaw=-3,name='bench_spares')
place('metal_jerrycan',-2.35,8.45,z=.30,yaw=4,name='bench_jerrycan')
# Backboard: a textured eye-level anchor, with tool rails and small metal hooks.
box('tool_board',(-4.5,8.76,1.12),(-1.55,8.83,2.25),wood,.015)
for x in [-4.45,-3.55,-2.55,-1.6]:box('tool_board_frame',(x,8.70,1.12),(x+.035,8.77,2.25),steel)
for z in [1.38,1.95]:box('tool_board_rail',(-4.46,8.69,z),(-1.58,8.73,z+.025),handle)
for i in range(5):
 x=-3.6+i*.32
 box('tool_hook',(x,8.62,1.95),(x+.016,8.72,1.97),handle)
 place('adjustable_wrench',x,8.60,z=1.71,yaw=rng.uniform(-7,7),scale=.8+rng.random()*.3,name='hung_wrench')

# Two rolling drawer chests built at actual workshop scale.
def drawer_chest(name,x,y,w,body,front=-1):
 for dx in [-w/2+.13,w/2-.13]:
  for dy in [-.20,.20]:
   bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=.085,depth=.055,location=(x+dx,y+dy,.085),rotation=(math.pi/2,0,0))
   o=bpy.context.object;o.name=name+'_caster';o.data.materials.append(rubber)
 box(name+'_body',(x-w/2,y-.30,.16),(x+w/2,y+.30,1.1),body,.025)
 box(name+'_rubber_top',(x-w/2-.02,y-.32,1.10),(x+w/2+.02,y+.32,1.13),rubber,.01)
 for i in range(6):
  z=.24+i*.137
  a,b=sorted([y+front*.32,y+front*.302])
  box(name+'_drawer',(x-w/2+.04,a,z),(x+w/2-.04,b,z+.117),body,.007)
  a,b=sorted([y+front*.355,y+front*.325])
  box(name+'_pull',(x-w/2+.12,a,z+.085),(x+w/2-.12,b,z+.105),handle,.006)
drawer_chest('red_drawers',-.48,8.43,1.40,red)
place('metal_tool_chest',-.48,8.43,z=1.13,skip=['hinge'],name='upper_tool_chest')
drawer_chest('green_drawers',3.8,.55,1.5,paint,front=1)
place('metal_toolbox',3.64,.52,z=1.13,yaw=174,name='front_toolbox')

# Tall parts shelving, welding cart and a small drum storage area.
place('steel_frame_shelves_03',4.45,3.38,yaw=-90,name='parts_rack')
stock_positions=[2.63,3.20,3.83,4.32]
# Measure each compartment before dressing it: this rack has staggered shelves.
stock_levels={y:sorted(shelf_levels(4.44,y,2.4)) for y in stock_positions}
print('RACK_LEVELS',stock_levels,flush=True)
for i,y in enumerate(stock_positions):
 levels=stock_levels[y]
 for j,z in enumerate(levels[:-1]):
  aid=['oil_tin','metal_jerrycan_green','plastic_crate_01','cardboard_box_01'][(i+j)%4]
  if i==3 and aid=='cardboard_box_01':aid='oil_tin'
  if j+1<len(levels) and top(aid)>levels[j+1]-z-.055:aid='oil_tin'
  place(aid,4.44,y,z=z+.002,yaw=-90+rng.uniform(-4,4),name='shelf_stock')
place('portable_welding_cart',.65,6.65,yaw=-24,name='welder')
place('Barrel_02',-4.35,6.75,yaw=12,name='oil_drum')
place('oil_tin',-4.36,6.75,z=top('Barrel_02'),yaw=15,name='drum_oil')
place('metal_jerrycan_green',-4.41,5.95,yaw=85,name='floor_jerrycan')
place('plastic_jerrycan',-4.12,6.06,yaw=-18,name='floor_jerrycan_plastic')
place('hand_truck',.67,8.38,yaw=12,name='handtruck')
# Tyres stay upright as supplied, backed against the wall; one sits on the low rack.
for i,y in enumerate([.80,1.48,2.15]):
 place('old_tyre',-4.42,y,yaw=87+rng.uniform(-5,5),name='used_tyre')
box('tyre_shelf',(-4.8,.4,.85),(-4.05,2.55,.91),steel,.01)
for y in [.65,2.3]:
 box('tyre_shelf_upright',(-4.78,y,0),(-4.73,y+.04,.85),steel)
 box('tyre_shelf_front_leg',(-4.12,y,0),(-4.07,y+.04,.85),steel)
for y in [.78,1.45,2.12]:place('old_tyre',-4.42,y,z=.91,yaw=90+rng.uniform(-3,3),name='tyre_rack')
place('korean_fire_extinguisher_01',2.08,.35,yaw=180,name='extinguisher')

# Small office: facing the garage, with a warm desk lamp and repair manuals.
place('metal_office_desk',3.33,8.18,yaw=0,name='office_desk')
place('SchoolChair_01',3.22,7.09,yaw=176,name='office_chair')
place('industrial_pipe_lamp',4.02,8.25,z=top('metal_office_desk'),yaw=-35,name='office_desk_lamp')
place('office_notepads',3.08,8.05,z=top('metal_office_desk'),exact=['office_notepads_a4_stack'],yaw=8,name='office_papers')
place('boombox',2.74,8.03,z=top('metal_office_desk'),scale=.65,name='office_radio')
place('wooden_display_shelves_01',4.62,6.55,yaw=-90,name='office_cabinet')
fill_shelf(4.62,6.55,-90,.85,1.6,rng,name='repair_manuals')
place('cardboard_box_01',2.05,8.52,yaw=-7,name='office_archives')
place('wall_clock',2.75,8.79,z=2.17,name='office_clock')
light('POINT',(3.98,8.17,1.07),12,col=(1,.64,.31),size=.07,name='warm_desklight')
box('office_pinboard',(3.44,8.77,1.42),(4.4,8.82,2.1),wood,.015)
for i in range(3):
 x=3.53+i*.25;z=1.58+rng.uniform(-.07,.07)
 box('blank_job_sheet',(x,8.755,z),(x+.19,8.765,z+.27),paper)

world_hdri('aarfontein_dusk',1.3,130)
# Strip fixtures are attached to the roof, with visible luminous diffusers.
diffuser=flat('fluorescent diffuser',(.75,.84,.85),.5,emit=(.79,.9,1),strength=3)
for x,y in [(-2.5,2.2),(.55,4.3),(-2.2,7.2)]:
 box('strip_fixture',(x-.75,y-.11,3.51),(x+.75,y+.11,3.65),trim,.015)
 box('strip_diffuser',(x-.68,y-.085,3.49),(x+.68,y+.085,3.51),diffuser,.01)
 light('AREA',(x,y,3.46),165,col=(.81,.90,1),size=(1.35,.17),name='cool_shop_light')
box('office_light_fixture',(2.7,7.35,2.86),(3.5,7.51,2.95),trim,.01)
box('office_diffuser',(2.74,7.37,2.84),(3.46,7.49,2.86),diffuser)
light('AREA',(3.1,7.43,2.82),55,col=(1,.87,.65),size=(.72,.12),name='office_ceiling_light')


# Workshop additions: all small stock sits in trays, on boards or in wall bins.
# Baked procedural meshes retain world coordinates, as do the library box meshes.
def bake(o,mat=None):
 if mat:o.data.materials.append(mat)
 o.data.transform(o.matrix_world);o.matrix_world=Matrix.Identity(4)
 return o

def ring(name,x,y,z,major,minor,mat,rot=(0,0,0)):
 bpy.ops.mesh.primitive_torus_add(major_segments=24,minor_segments=8,location=(x,y,z),major_radius=major,minor_radius=minor,rotation=rot)
 o=bpy.context.object;o.name=name;return bake(o,mat)

def cyl(name,x,y,z,r,h,mat,verts=16):
 bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=h,location=(x,y,z+h/2))
 o=bpy.context.object;o.name=name;return bake(o,mat)

def laid(aid,x,y,z,yaw=0,scale=1,rx=90,name='loose_tool'):
 objs=place(aid,0,0,scale=scale,name=name)
 R=Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Rotation(math.radians(rx),4,'X')
 for o in objs:o.matrix_world=R@o.matrix_world
 pts=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box]
 lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)))
 hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
 T=Matrix.Translation((x-(lo.x+hi.x)/2,y-(lo.y+hi.y)/2,z-lo.z))
 for o in objs:o.matrix_world=T@o.matrix_world
 return objs

binmat=flat('faded ochre parts bins',(.31,.22,.075),.72,.15)
blue=flat('blue plastic parts trays',(.035,.10,.15),.75)
# Eye-level shallow spare-parts shelves on the office's formerly blank west wall.
box('partition_parts_bins_back',(1.385,6.02,.85),(1.42,8.73,2.42),steel,.012)
for j in range(4):
 z=.89+j*.36
 box('partition_parts_bins_shelf',(1.08,6.03,z-.035),(1.40,8.72,z),wood,.009)
 for i in range(7):
  y=6.08+i*.375+rng.uniform(-.012,.012); w=.31
  if (j,i) in [(1,5),(3,1),(0,3)]:continue
  box('parts_bin_floor',(1.10,y,z),(1.37,y+w,z+.025),binmat,.005)
  box('parts_bin_front',(1.095,y,z),(1.12,y+w,z+.13),binmat,.006)
  box('parts_bin_back',(1.35,y,z),(1.375,y+w,z+.25),binmat,.005)
  for yy in [y,y+w-.018]:box('parts_bin_side',(1.11,yy,z),(1.36,yy+.018,z+.23),binmat,.004)
  # Mixed washers, bearing races and short sockets, kept below each bin rim.
  for k in range(rng.randint(2,4)):
   xx=1.18+rng.random()*.12; yy=y+.05+rng.random()*.20
   if k%2:ring('stock_bearing',xx,yy,z+.045,.028,.012,handle)
   else:cyl('stock_socket',xx,yy,z+.025,.019,rng.uniform(.035,.085),handle)
# A second tool panel over the chest near the entrance.
box('front_tool_panel',(2.22,.145,1.37),(4.62,.20,2.56),wood,.018)
for z in [1.40,2.5]:box('front_panel_frame',(2.2,.20,z),(4.64,.24,z+.035),steel)
for i,aid in enumerate(['pipe_wrench','bolt_cutters_01','cross_pein_hammer','pliers','adjustable_wrench','flathead_screwdriver','ratchet_wrench']):
 x=2.4+i*.335;z=2.35-top(aid)
 place(aid,x,.265,z=z,yaw=180+rng.uniform(-4,4),name='front_hung_tools')
 box('front_tool_hook',(x-.008,.21,2.34),(x+.008,.31,2.36),handle,.004)
# A shallow shelf and mixed fluids below the panel.
box('front_consumables_shelf',(2.25,.17,1.34),(4.6,.42,1.38),steel,.009)
for i in range(13):
 a=['lubricant_spray','oil_tin','leather_cleaner_can'][i%3]
 place(a,2.35+i*.173,.29+rng.uniform(-.02,.02),z=1.38,yaw=rng.uniform(0,360),name='front_fluids')
# Remaining chest-top space holds a flat wrench and used consumables.
place('combination_wrench',4.18,.55,z=1.13,yaw=32,name='chest_wrench')
place('lubricant_spray',3.15,.51,z=1.13,yaw=20,name='chest_spray')
place('can_rusted',4.35,.64,z=1.13,name='chest_fastener_can')
# Extra drums clustered in the rear service area, each resting on the floor.
for a,x,y,yaw in [('barrel_03',-3.57,7.42,-7),('Barrel_01',-4.38,7.48,16),('Barrel_02',-3.65,6.62,23)]:
 place(a,x,y,yaw=yaw,name='service_oil_drum')
place('small_oil_can_01',-3.55,7.42,z=top('barrel_03'),yaw=115,name='drum_pump_can')
place('can_rusted',-4.38,7.48,z=top('Barrel_01'),name='drum_funnel_can')
# Workshop trolley on the east side, leaving the central lane clear.
place('tool_cart',4.20,1.48,yaw=-90,name='service_trolley')
# Ray-cast the trolley's true tray floor, not its raised rim.
tray=shelf_levels(4.20,1.48,1.2)[0]
place('screwdrivers_02',4.2,1.12,z=tray+.002,yaw=73,name='trolley_screwdrivers')
place('combination_wrench',4.19,1.47,z=tray+.002,yaw=18,name='trolley_wrench')
laid('pliers',4.2,1.81,tray+.002,25,name='trolley_pliers')
place('oil_tin',4.35,1.65,z=tray+.002,yaw=-12,name='trolley_oil')
# Bench-top tools and shallow parts dishes fill the working areas between machines.
place('bench_vice_01',-3.65,8.13,z=.96,yaw=0,name='bench_vice')
place('screwdrivers_02',-2.9,8.13,z=.96,yaw=80,name='bench_screwdrivers')
place('combination_wrench',-2.40,8.16,z=.96,yaw=-13,name='bench_spanner')
for x in [-3.45,-3.25,-2.75]:
 place('lubricant_spray',x,8.65,z=.96,yaw=rng.uniform(0,360),name='bench_sprays')
laid('cross_pein_hammer',-1.77,8.13,.96,70,name='bench_hammer')
# Different length tools on the lower tool rail, with physical hooks.
for i,aid in enumerate(['pipe_wrench','pliers','ratchet_wrench','flathead_screwdriver','cross_pein_hammer']):
 x=-3.55+i*.34;z=1.60-top(aid)
 place(aid,x,8.64,z=z,yaw=rng.uniform(-9,9),name='lower_hung_tool')
 box('lower_hook',(x-.007,8.62,1.59),(x+.007,8.75,1.61),handle)
# Two small sorting trays and greasy washers on the back chest.
for x in [-1.00,.04]:
 box('sorting_tray',(x-.13,8.19,1.13),(x+.13,8.40,1.15),blue,.012)
 for yy in [8.19,8.39]:box('tray_lip',(x-.13,yy,1.15),(x+.13,yy+.01,1.19),blue)
 for xx in [x-.13,x+.12]:box('tray_lip',(xx,8.20,1.15),(xx+.01,8.39,1.19),blue)
 for k in range(7):ring('loose_washer',x+rng.uniform(-.09,.09),8.23+rng.random()*.13,1.155,.014,.004,handle)
# Increase shelf stock without enlarging any asset; supports are measured above.
for i,y in enumerate(stock_positions):
 for j,z in enumerate(stock_levels[y][:-1]):
  for k in range(2):
   place(['lubricant_spray','can_rusted','leather_cleaner_can'][(i+j+k)%3],4.15,y-.20+k*.13,z=z+.002,yaw=rng.uniform(0,360),name='rack_small_stock')
# Horizontal stacks of tyres at the entrance, clear of the shutter and main aisle.
for i in range(4):laid('old_tyre',1.10+rng.uniform(-.025,.025),.62+rng.uniform(-.025,.025),i*.16,yaw=i*19,rx=90,name='stacked_tyres')
place('old_tyre',1.63,.57,yaw=12,name='spare_tyre')
# Floor disorder stays against walls: empty crates, broom, coils and a mechanic's stool.
place('metal_stool_02',-3.03,7.45,yaw=24,name='mechanic_stool')
place('plastic_crate_03',-4.35,4.65,yaw=87,name='returns_crate')
place('plastic_crate_03',-4.35,4.65,z=top('plastic_crate_03'),yaw=89,name='returns_crate_stack')
place('wooden_broom',4.70,5.28,yaw=-90,name='shop_broom')
for i in range(5):ring('coiled_air_hose',-4.28,3.25,.016+i*.018,.22+i*.012,.009,rubber)
# Narrow wall pipe supports and outlet boxes prevent blank, unfinished wall runs.
for y in [1.5,4.5,7.7]:
 box('west_wall_pier',(-4.88,y-.055,0),(-4.76,y+.055,3.37),paint,.008)
for y in [2.0,4.6,7.5]:
 box('conduit_clip',(4.69,y,3.16),(4.77,y+.04,3.23),trim,.005)
# Desk: irregular paper piles, a ledger, small fastener sample and manuals.
place('binder_notebook',3.47,7.96,z=top('metal_office_desk'),yaw=-9,exact=['binder_notebook_closed'],name='office_ledger')
for i in range(5):
 place('office_notepads',3.74+rng.uniform(-.015,.015),8.45,z=top('metal_office_desk')+i*.019,exact=['office_notepads_a4_stack'],yaw=4+i*2,name='office_work_orders')
book_row(2.67,8.49,top('metal_office_desk'),0,.32,rng,name='desk_manuals')
place('office_notepads',3.0,7.81,z=top('metal_office_desk'),exact=['office_notepads_sticky_stack'],yaw=13,name='office_notes')
# Office side wall gets shallow archive ledges, leaving a clear path to the chair.
for z in [1.48,1.95]:
 box('office_archive_ledge',(1.60,7.40,z),(1.93,8.60,z+.035),wood,.008)
 book_row(1.77,8.0,z+.035,90,.68,rng,name='office_reference_books')
 for y in [7.52,8.45]:box('office_shelf_bracket',(1.59,y,z-.17),(1.9,y+.025,z),trim)
# Modest dark scuffs at floor level, rather than repeated high-contrast wall damage.
for i in range(28):
 y=rng.uniform(.3,8.6);z=rng.uniform(.18,.6)
 box('west_dado_scuff',(-4.848,y,z),(-4.846,y+rng.uniform(.015,.11),z+rng.uniform(.002,.008)),trim)


# A wall-mounted loop of air line and spare drive belts, supported by steel hooks.
for y,r in [(2.95,.23),(3.58,.18)]:
 for j in range(3):ring('hung_drive_belt',-4.80+j*.014,y,1.58,r+j*.009,.009,rubber,rot=(0,math.pi/2,0))
 box('belt_hook',(-4.87,y-.012,1.58+r),(-4.73,y+.012,1.60+r),handle,.004)
# Low irregular cloth folds; each rag's perimeter rests on its supporting surface.
ragmat=pbr('Fabric083',.45,tint=(.19,.23,.25),rough=.98,bump=.18)
def rag(name,x,y,z,w,d):
 n=9;verts=[];faces=[]
 for j in range(n):
  for i in range(n):
   u=i/(n-1);v=j/(n-1)
   lift=.025*math.sin(math.pi*u)*math.sin(math.pi*v)*(1+.7*math.sin(u*23+v*17))
   verts.append((x+(u-.5)*w+.014*math.sin(v*17),y+(v-.5)*d+.01*math.sin(u*13),z+lift))
 for j in range(n-1):
  for i in range(n-1):
   a=j*n+i;faces.append((a,a+1,a+n+1,a+n))
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(ragmat)
 o=bpy.data.objects.new(name,me);s.collection.objects.link(o)
 sol=o.modifiers.new('cloth thickness','SOLIDIFY');sol.thickness=.001
rag('bench_wiping_rag',-2.91,8.45,.962,.34,.23)
rag('used_floor_rag',-3.97,5.22,.003,.38,.26)
# A small wall cabinet above the bench's open tool chest.
box('rear_spares_cabinet',(-1.12,8.56,2.08),(.18,8.84,2.66),paint,.018)
for x in [-1.10,-.47]:
 box('rear_cabinet_door',(x,8.53,2.10),(x+.60,8.56,2.64),steel,.012)
 box('rear_cabinet_handle',(x+.51,8.50,2.27),(x+.53,8.53,2.47),handle,.006)
# Stacked clean filter cartons on the cabinet are tucked below the beam.
for x,y,w in [(-.83,8.69,.25),(-.24,8.68,.28)]:
 box('filter_carton',(x-w/2,y-.11,2.66),(x+w/2,y+.11,2.82),paper,.007)
anchors=['rear_spares_cabinet','partition_parts_bins','front_tool_panel','covered_project_car','workbench','tool_board','bench_drill','red_drawers','upper_tool_chest','green_drawers','parts_rack','welder','office_desk','office_cabinet','tyre_rack']
print('MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'auto_garage.blend',anchors,[-4.65,.35,4.65,8.65],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'auto_garage',[
 ((.6,1.35,1.5),(-1.0,7.25,1.35)),
 ((.15,7.5,1.5),(-1.5,1.0,1.35)),
 ((-3.5,6.05,1.5),(3.3,6.5,1.3)),
 ((2.13,6.22,1.5),(3.6,8.25,1.6)),
 ((2.95,3.3,1.5),(4.45,3.4,1.3)),
 ((-3.65,4.8,1.5),(-4.27,1.2,1.15)),
 ((1.1,2.65,1.5),(3.8,.55,1.1)),
 ((-2.9,6.9,1.5),(-3.,8.4,1.45)),
 ((2.8,2.,1.5),(3.4,.5,1.55)),
 ((-1.55,6.45,1.5),(-4.05,7.30,1.05)),
 ((-.42,6.30,1.5),(1.3,7.35,1.55)),
 ],samples=48,threads=16)
