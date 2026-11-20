"""A working service alley: apartment fire escapes, factory receiving bays and fenced stores."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); bpy.context.preferences.filepaths.save_version=0; bpy.context.preferences.filepaths.file_preview_type='NONE'; rng=random.Random(431); s.view_settings.exposure=1.0
s.render.threads_mode='FIXED';s.render.threads=16;s.cycles.device='CPU'
brick=pbr('Bricks105',2.1,tint=(.66,.51,.43),bump=.22)
next(n for n in brick.node_tree.nodes if n.type=='MAPPING').inputs['Scale'].default_value.z=2/2.1
factory=pbr('Bricks105',2.1,tint=(.53,.58,.54),bump=.22)
next(n for n in factory.node_tree.nodes if n.type=='MAPPING').inputs['Scale'].default_value.z=2/2.1
concrete=flat('weathered cast concrete',(.26,.28,.25),.94)
nt=concrete.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');tc=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=18;noise.inputs['Detail'].default_value=4;nt.links.new(tc.outputs['Object'],noise.inputs['Vector']);ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.12,.13,.115,1);ramp.color_ramp.elements[1].color=(.38,.39,.35,1);nt.links.new(noise.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],bs.inputs['Base Color']);bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.2;bump.inputs['Distance'].default_value=.008;nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal'])
asphalt=pbr('Asphalt031',2.7,tint=(.65,.65,.62),bump=.35)
patch=pbr('Asphalt031',1.8,tint=(.38,.39,.37),bump=.25)
steel=pbr('Metal053C',1.4,tint=(.4,.45,.4),rough=.78,bump=.16)
# Faded gray-green coating over the scanned steel, keeping visible corrosion variation.
nt=steel.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');src=bs.inputs['Base Color'].links[0].from_socket
paintmix=nt.nodes.new('ShaderNodeMixRGB');paintmix.inputs[0].default_value=.6;paintmix.inputs[2].default_value=(.26,.30,.27,1);nt.links.new(src,paintmix.inputs[1]);nt.links.new(paintmix.outputs[0],bs.inputs['Base Color'])
for link in list(bs.inputs['Metallic'].links):nt.links.remove(link)
bs.inputs['Metallic'].default_value=.35
rust=pbr('Metal053C',1.1,tint=(.48,.37,.26),bump=.25)
wood=pbr('WoodFloor061',1.9,tint=(.4,.32,.23),bump=.2)
black=flat('weathered iron',(.047,.055,.052),.78,.65)
frame=flat('old olive window paint',(.18,.21,.17),.82)
inside=flat('unlit masonry recess',(.055,.06,.052),1)
cream=flat('old window sill',(.39,.38,.32),.9)
wire=flat('galvanized wire',(.23,.26,.25),.55,.75)
paper=flat('dirty packing paper',(.29,.235,.16),1)
# Cylinders bake their transforms so all mesh coordinates remain in world space.
def rod(name,a,b,r,mat,verts=10):
 d=Vector(b)-Vector(a);bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=d.length,location=(Vector(a)+Vector(b))/2)
 o=bpy.context.object;o.name=name;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat)
 bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);return o

def fixture(x,y,z,side):
 box('bulkhead mount',(x-.14,y-.07,z-.18),(x+.14,y+.07,z+.18),black,.03)
 yy=y+side*.1
 box('opaque glowing bulkhead',(x-.1,yy-.035,z-.13),(x+.1,yy+.035,z+.13),flat('warm diffuser',(.66,.45,.23),.6,emit=(1,.64,.3),strength=2),.025)
 for zz in (-.1,0,.1):rod('lamp cage',(x-.12,yy+side*.04,z+zz),(x+.12,yy+side*.04,z+zz),.012,black)
 light('POINT',(x,yy+side*.14,z),30,(1,.68,.38),size=.16)

box('alley asphalt',(-7,-10,-.18),(28,5,0),asphalt)
for y0,y1 in ((-.45,.05),(-4.85,-4.4)):
 box('concrete drainage verge',(-1,y0,0),(24.1,y1,.045),concrete)
 for i in range(48):
  x=i*.51
  box('verge expansion joint',(x,y0,.045),(x+.008,y1,.047),black)
# Uneven flush repairs, drainage channels, and grates.
for x,y,w,h in ((2,-2.8,1.2,.6),(8,-2.4,.9,1.6),(16,-3.1,2.3,.7),(21,-1.8,1.1,1.5)):
 box('asphalt repair',(x-w/2,y-h/2,.001),(x+w/2,y+h/2,.004),patch)
for x in (3.2,10.7,18.9):
 box('drain cavity',(x-.4,-.48,.003),(x+.4,-.2,.012),black)
 for i in range(17):box('drain grate',(x-.39+i*.047,-.48,.013),(x-.37+i*.047,-.2,.025),wire)
place('water_manhole_cover',11.8,-2.8,z=-.058,name='manhole')
# Apartment: three distinct storeys with genuinely open window recesses.
for row,z in enumerate((0,3.3,6.6)):
 ops=[(x,x+1.25,z+1.02,z+2.65) for x in (1.4,5.1,8.7,12.8,16.7,20.7)]
 if row==0:ops=[(1.4,2.65,1.1,2.6),(5.1,6.35,.05,2.55),(8.7,9.95,1.1,2.6),(12.8,14.05,.05,2.55),(16.7,17.95,1.1,2.6),(20.7,21.95,.05,2.55)]
 wall('apartment', (0,.15),(24,.15),3.3,.3,brick,ops,z0=z,frame=cream)
 for a,b,lo,hi in ops:
  if lo<.1:
   box('apartment service door',(a,.01,.05),(b,.08,hi),steel,.02)
   for zz in (.25,.7,1.15,1.6,2.05):box('door pressed panel',(a+.1,-.012,zz),(b-.1,.005,zz+.3),frame,.015)
   rod('door pull',(b-.18,-.065,1.03),(b-.18,-.065,1.25),.018,black)
  else:
   box('window dark interior',(a,.94,lo),(b,1.02,hi),inside)
   box('window reveal floor',(a,.1,lo-.03),(b,1.02,lo),cream)
   box('window reveal ceiling',(a,.1,hi),(b,1.02,hi+.04),brick)
   for xx in (a,b-.04):box('window reveal side',(xx,.1,lo),(xx+.04,1.02,hi),brick)
   mullions('apartment sash',(a,.05),(b,.05),lo,hi,frame,2,2,w=.055)
   if row==0:
    for j in range(7):rod('window security bars',(a+.07+j*.18,-.09,lo),(a+.07+j*.18,-.09,hi),.013,black)
   light('AREA',((a+b)/2,.18,(lo+hi)/2),1,size=(b-a,hi-lo),rot=(90,0,0),portal=True,name='window portal')
 for zz in (z+3.15,z+3.27):box('apartment string course',(-.1,-.03,zz),(24.1,.38,zz+.08),cream)
box('apartment roof parapet',(-.1,0,9.9),(24.1,.5,10.45),brick)
box('apartment coping',(-.18,-.1,10.45),(24.18,.6,10.56),concrete)
# Factory bays vary in depth: a dogleg receiving pocket in the back half.
for a,b,y in ((0,13,-4.95),(13,20,-6.6),(20,24,-4.95)):
 ops=[(u,u+2.65,.05,2.85) for u in ([1.0,6.6] if a==0 else ([1.5] if a==13 else [.6]))]
 wall('factory ground',(a,y),(b,y),3.5,.3,factory,ops,frame=concrete)
 for j,(u,v,lo,hi) in enumerate(ops):
  x=a+u;name='shutter_'+str(a)+'_'+str(j)
  box(name+'_back',(x,y+.02,.05),(a+v,y+.09,hi),black)
  for k in range(37):
   z=.055+k*.075
   box(name+'_slat',(x+.035,y+.1,z),(a+v-.035,y+.16,z+.066),steel,.008)
  for xx in (x-.04,a+v-.025):box('roller channel',(xx,y+.07,.04),(xx+.065,y+.22,2.93),rust,.01)
  box('roller hood',(x-.12,y+.02,2.85),(a+v+.12,y+.39,3.16),steel,.04)
  rod('shutter handle',(x+1.08,y+.21,.78),(x+1.5,y+.21,.78),.022,black)
  fixture(x+1.3,y+.24,3.32,1)
 ops2=[(u,u+1.7,4.1,5.55) for u in ([1,4.8,8.6] if a==0 else ([.6,4.6] if a==13 else [1]))]
 wall('factory clerestory',(a,y),(b,y),2.7,.3,factory,ops2,z0=3.5,frame=concrete)
 for u,v,lo,hi in ops2:
  box('factory window shadow',(a+u,y-.9,lo),(a+v,y-.82,hi),inside)
  for xx in (a+u,a+v-.05):box('factory window reveal',(xx,y-.85,lo),(xx+.05,y,hi),concrete)
  box('factory sill',(a+u,y-.9,lo-.04),(a+v,y+.25,lo),concrete)
  mullions('factory window',(a+u,y+.02),(a+v,y+.02),lo,hi,black,4,3)
  light('AREA',((2*a+u+v)/2,y-.1,4.8),1,size=(v-u,hi-lo),rot=(-90,0,0),portal=True)
 box('factory coping',(a-.07,y-.3,6.2),(b+.07,y+.26,6.35),concrete)
 for x in (a+.14,b-.14):box('factory pier',(x-.16,y+.08,0),(x+.16,y+.27,6.2),factory)
for x in (13,20):wall('receiving pocket return',(x,-6.6),(x,-4.95),6.2,.25,factory)
# The two ends show a turn into another lane, not the edge of a stage.
wall('far return',(24,-6.7),(24,2.8),7,.3,factory,[(.6,2.2,4.1,5.7),(3.6,5.6,0,3.25),(6.1,7.6,4.1,5.7)],frame=concrete)
for a,b in ((-6.1,-4.5),(-.6,.9)):
 box('end window recess',(24.75,a,4.1),(24.82,b,5.7),inside)
 box('end window sill',(23.77,a,4.04),(24.82,b,4.1),concrete)
 mullions('end window',(23.98,a),(23.98,b),4.1,5.7,frame,3,2)
box('passage back',(27,-7,0),(27.3,3,8),brick)
wall('near cross street',(-5,-10),(-5,5),9,.3,brick,[(1.5,3,3.6,5.2),(5,6.5,3.6,5.2),(8.5,10,3.6,5.2),(12,13.5,3.6,5.2)],frame=cream)
for a in (-8.5,-5,-1.5,2):
 box('cross street window',(-5.65,a,3.6),(-5.59,a+1.5,5.2),inside)
 box('cross street sill',(-5.65,a,3.56),(-4.78,a+1.5,3.6),concrete)
 mullions('cross street sash',(-4.97,a),(-4.97,a+1.5),3.6,5.2,frame,2,2)
for z in (3.2,6.0,8.8):box('cross street course',(-4.89,-10,z),(-4.8,5,z+.1),cream)
for y in (-6.8,-2.2,1.5):
 box('distant service door',(-4.83,y,0),(-4.78,y+1.2,2.5),steel)
# Real fire escape modules, individually assembled using measured part bounds.
for x in (7.5,18.6):
 for level in (3.3,7.3):
  place('modular_fire_escape',x,-.86,z=level-.773,exact=['modular_fire_escape_platform_bottom'],name='escape platform')
  place('modular_fire_escape',x,-.86,z=level,exact=['modular_fire_escape_railing_bottom'],name='escape railing')
 place('modular_fire_escape',x,-.86,z=3.3,exact=['modular_fire_escape_stairs'],name='escape stair')
 place('modular_fire_escape',x+1.8,-1.54,z=.72,scale=.4,exact=['modular_fire_escape_ladder_bottom'],name='escape drop ladder')
 for xx in (x-2.1,x+2.1):
  rod('escape wall brace',(xx,-1.4,2.58),(xx,0,1.95),.04,black)
# Air-conditioning units on visible bolted brackets.
for x,z in ((2.2,3.9),(11.1,2.65),(14.7,5.1),(22.5,3.6)):
 place('exterior_aircon_unit',x,-.31,z=z,exact=['exterior_aircon_unit_rusted'],name='air conditioner')
 for xx in (x-.29,x+.29):
  box('AC wall bracket',(xx-.025,-.55,z-.055),(xx+.025,.01,z),black)
  rod('AC diagonal brace',(xx,-.5,z-.05),(xx,.0,z-.37),.018,black)
 rod('AC condensate pipe',(x+.43,-.13,z+.4),(x+.43,-.13,.18),.018,cream)
# Downpipes are in metre sections, with clamps and offsets into the drain verge.
for x,y,height,yaw in ((.55,-.14,9.8,0),(15.4,-.14,9.8,0),(23.3,-.14,9.8,0),(4.7,-4.68,6.1,180),(21,-4.68,6.1,180)):
 for k in range(int(height)):
  place('modular_metal_gutter',x,y,z=.25+k,exact=['modular_metal_gutter_section'],yaw=yaw,name='downpipe')
  if k%2==0:
   box('pipe wall clamp',(x-.11,y-.12,k+.68),(x+.11,y+.12,k+.72),black)
 place('modular_metal_gutter',x,y,z=.045,exact=['modular_metal_gutter_outlet'],yaw=yaw,name='drain shoe')
for x in range(16):place('modular_metal_gutter',.75+x*1.5,-.15,z=9.8,exact=['modular_metal_gutter'],name='apartment gutter')
# Utility cabinets: separate names give eye-level revisitable surfaces.
for i,(x,y,yaw) in enumerate(((3.6,-.3,0),(11.5,-.3,0),(22.6,-4.54,180),(10.9,-4.54,180))):
 box('cabinet concrete foot',(x-.53,y-.26,.0),(x+.53,y+.26,.16),concrete)
 place('utility_box_02',x,y,z=.16,yaw=yaw,name='utility_'+str(i))
 rod('utility feed',(x+.28,y,1.28),(x+.28,y,2.15),.024,black)
for x in (3.45,3.92,10.75,11.22):place('power_box_01',x,-.085,z=1.56,name='meter_'+str(x))
for y,z in ((-.085,2.3),(-4.7,3.8)):
 rod('service conduit',(0,y,z),(23.8,y,z),.022,black)
 for x in range(24):box('conduit clip',(x-.025,y-.05,z-.05),(x+.025,y+.05,z+.05),wire)
# Chainlink encloses one side of the receiving pocket, leaving a 2.1 m entrance.
for x in (15.8,17.8,19.8):place('modular_chainlink_fence',x,-4.98,exact=['modular_chainlink_fence_post'],name='fence post')
for x in (16.8,18.8):place('modular_chainlink_fence',x,-4.98,z=.06,exact=['modular_chainlink_fence_double'],name='chainlink')
for x,y in ((18.5,-5.65),(19.25,-5.65),(19.1,-6.15)):
 place('barrel_03',x,y,yaw=rng.uniform(-30,30),name='stored drum')
# Used shipping pallets, with staggered cement sacks and crates.
def pallet(x,y,z):
 for yy in (-.4,0,.4):box('pallet bearer',(x-.58,y+yy-.045,z),(x+.58,y+yy+.045,z+.10),wood)
 for k in range(7):box('pallet deck',(x-.57+k*.17,y-.48,z+.1),(x-.43+k*.17,y+.48,z+.145),wood)
for j in range(3):pallet(14.1,-6.0,j*.145)
for j in range(4):
 for x in (13.86,14.35):place('cement_bag',x,-5.98,z=.435+j*.18,yaw=rng.uniform(-6,6),name='cement stock')
pallet(17.0,-6.0,0)
for x,y,z in ((16.72,-6,.145),(17.28,-6,.145),(16.72,-6,.395),(17.28,-6,.395)):
 place('plastic_crate_02',x,y,z=z,yaw=rng.uniform(-3,3),name='delivery crate')
# Bins and discarded packaging concentrate along the edges, leaving the route open.
for i,(x,y) in enumerate(((.9,-.36),(4.4,-.35),(10.5,-.35),(20.5,-.36),(2.1,-4.5),(9.8,-4.5))):
 place('metal_trash_can',x,y,z=.045,only=['rust'] if i%2==0 else None,skip=None if i%2==0 else ['rust'],yaw=rng.uniform(-12,12),name='bin_'+str(i))
for x,y,sc in ((1.5,-.5,.8),(4.9,-.65,.9),(9.95,-.65,.7),(19.9,-.55,1),(21.15,-.5,.8),(2.8,-4.48,.9),(3.25,-4.38,.75),(9.2,-4.47,.9)):
 place('trashbag',x,(-.76 if y> -2 else -4.1),z=.0,scale=sc,yaw=rng.uniform(0,360),name='refuse')
for x,y in ((.4,-.68),(20,-.96),(3.3,-4.2),(14.1,-5.0)):
 place('cardboard_box_01',x,(-4.0 if -4.4<y< -3.8 else y),z=0,yaw=rng.uniform(-25,25),name='discarded carton')
place('old_tyre',23.4,-4.48,z=.045,yaw=174,name='discarded tyre')
place('rollershutter_door',23.81,-1.2,z=.04,yaw=-90,exact=['rollershutter_door'],name='end service shutter')
for i in range(32):
 x=rng.uniform(.3,23.5);y=rng.choice((rng.uniform(-.8,-.5),rng.uniform(-4.37,-4.12)))
 if i%5==0:place('can_rusted',x,y,z=.001,scale=rng.uniform(.65,1),yaw=rng.uniform(0,360),name='litter can')
 else:
  w=rng.uniform(.06,.18);h=rng.uniform(.04,.13)
  o=box('packing scrap',(x-w,y-h,.001),(x+w,y+h,.004),paper)
# Tiny low weeds rooted at cracks, irregularly scattered rather than a planted border.
leaf=flat('dusty volunteer weeds',(.12,.16,.055),.95)
for x,y in ((.25,-.4),(6.6,-.38),(12.6,-4.52),(21.9,-.45),(23.7,-4.45)):
 for j in range(12):
  a=rng.uniform(0,6.28);r=rng.uniform(.03,.15);h=rng.uniform(.045,.18)
  rod('crack weed',(x,y,.045),(x+r*math.cos(a),y+r*math.sin(a),h),.005,leaf,5)
for mat,sc,low in ((brick,.58,.52),(factory,.43,.42),(asphalt,1.1,.55)):
 nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 old=bs.inputs['Base Color'].links[0].from_socket
 tc=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=sc;noise.inputs['Detail'].default_value=3
 nt.links.new(tc.outputs['Object'],noise.inputs['Vector'])
 ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.22;ramp.color_ramp.elements[0].color=(low,low,low,1);ramp.color_ramp.elements[1].position=.78
 nt.links.new(noise.outputs['Fac'],ramp.inputs[0]);mx=nt.nodes.new('ShaderNodeMixRGB');mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1
 nt.links.new(old,mx.inputs[1]);nt.links.new(ramp.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],bs.inputs['Base Color'])
world_hdri('abandoned_tank_farm_02',.8,135)
anchors=['shutter_0_0','shutter_0_1','shutter_13_0','shutter_20_0','utility_0','utility_1','utility_2','utility_3','bin_0','bin_4','end service shutter']
# Ensure every imported mesh also stores vertices in scene coordinates.
for o in list(s.objects):
 if o.type=='MESH' and o.matrix_world!=Matrix.Identity(4):
  o.data=o.data.copy();o.data.transform(o.matrix_world);o.matrix_world=Matrix.Identity(4)
s['scene_mesh_count']=sum(o.type=='MESH' for o in s.objects)
finish(ROOT/'out'/'back_alley.blend',anchors,[.35,-4.2,23.45,-.6],dict(kind='street',floor_max=.12))
preview(ROOT/'previews'/'back_alley',[
 ((1.2,-2.3,1.5),(15,-1.8,2.5)),
 ((22.1,-2.4,1.5),(7,-1.9,2.4)),
 ((10.8,-1.9,1.5),(16.6,-5.6,1.7)),
 ((16.2,-3.6,1.5),(8.8,-.15,3.1)),
 ((3.6,-1.95,1.5),(3.6,-.12,1.35)),
 ((8.7,-2.8,1.5),(8.0,-4.8,1.5)),
 ((14.5,-4.0,1.5),(17.5,-5.9,1.1))],samples=48,threads=16)
