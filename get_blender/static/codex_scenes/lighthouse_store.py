"""Coastal keeper's stores and adjoining chart room. Deterministic CC0 scene."""
import sys, math, random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
rng=random.Random(803)
s=reset();s.view_settings.exposure=.65
bpy.context.preferences.filepaths.save_version=0
s.render.threads_mode='FIXED';s.render.threads=16;s.cycles.device='CPU'
white=flat('coastal limewash',(.72,.75,.70),.94)
nt=white.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
tex=nt.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=4.;tex.inputs['Detail'].default_value=3
ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.15;ramp.color_ramp.elements[0].color=(.47,.50,.45,1)
ramp.color_ramp.elements[1].position=.85;ramp.color_ramp.elements[1].color=(.76,.78,.72,1)
nt.links.new(tex.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs['Color'],bs.inputs['Base Color'])
bumpnode=nt.nodes.new('ShaderNodeBump');bumpnode.inputs['Strength'].default_value=.12;bumpnode.inputs['Distance'].default_value=.009
nt.links.new(tex.outputs['Fac'],bumpnode.inputs['Height']);nt.links.new(bumpnode.outputs[0],bs.inputs['Normal'])
floor=pbr('Concrete047A',2.6,tint=(.47,.49,.46),bump=.22)
wood=pbr('Planks037A',1.8,tint=(.55,.43,.29),bump=.25)
beam=pbr('WoodFloor064',2.0,tint=(.33,.29,.23),bump=.2)
blue=pbr('Wood092',1.9,tint=(.28,.43,.45),bump=.18)
rope=flat('weathered flax rope',(.39,.29,.16),.94)
nt=rope.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=180
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.3;bp.inputs['Distance'].default_value=.008
nt.links.new(noise.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs['Normal'],bs.inputs['Normal'])
metal=pbr('Metal053C',1.,tint=(.26,.27,.24),bump=.22)
paper=flat('aged chart parchment',(.61,.57,.41),.91)
ink=flat('faded chart ink',(.16,.24,.25),.88)
land=flat('muted chart land',(.35,.39,.28),.92)
brass=flat('old brass',(.30,.19,.065),.36,.72)
black=flat('dark iron',(.035,.043,.039),.65,.6)
box('store_floor',(-5.3,-.3,-.18),(6.1,7.3,0),floor)
box('store_ceiling',(-5.25,-.25,3.25),(.8,7.25,3.45),white)
box('chart_ceiling',(.8,-.25,2.95),(6.05,7.25,3.14),white)
wall('south',(-5,0),(5.8,0),3.25,.48,white,[(1.0,2.0,1.35,2.3),(4.05,5.05,1.35,2.3),(7.7,8.7,1.35,2.3)],base=blue,frame=beam)
wall('north',(-5,7),(5.8,7),3.25,.48,white,base=blue)
wall('west',(-5,0),(-5,7),3.25,.48,white,base=blue)
wall('east',(5.8,0),(5.8,7),2.95,.48,white,[(1.8,2.8,1.45,2.38),(4.6,5.6,1.45,2.38)],base=blue,frame=beam)
wall('thick_arch_partition',(.8,0),(.8,7),3.25,.5,white,[(2.1,4.25,0,2.85)],base=blue)
# Curved intrados in a thick whitewashed masonry partition.
cy=3.175;rad=1.075;spring=1.775
for j in range(24):
 a=math.pi*j/24;b=math.pi*(j+1)/24
 y0=cy+rad*math.cos(a);y1=cy+rad*math.cos(b)
 z0=spring+rad*math.sin(a);z1=spring+rad*math.sin(b)
 verts=[(x,y,z) for x in (.55,1.05) for y,z in ((y0,z0),(y1,z1),(y1,2.85),(y0,2.85))]
 me=bpy.data.meshes.new('arch stone');me.from_pydata(verts,[],[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(3,2,6,7)]);me.materials.append(white)
 ob=bpy.data.objects.new('arch masonry',me);s.collection.objects.link(ob)
for x in (-4.6,-2.5,-.4):
 box('exposed cross beam',(x-.09,.21,3.02),(x+.09,6.79,3.26),beam,.025)
 for y in (.3,6.7):box('beam corbel',(x-.14,y-.09,2.82),(x+.14,y+.09,3.1),beam,.02)
for y in (1.0,3.4,5.9):box('chart ceiling joist',(1.05,y-.075,2.79),(5.57,y+.075,2.98),beam,.02)
for a,b in ((-4,-3),(-.95,.05),(2.7,3.7)):
 mullions('small south window',(a,0),(b,0),1.35,2.3,blue,2,2)
 light('AREA',((a+b)/2,.03,1.82),1,size=(b-a,.95),rot=(90,0,0),portal=True,name='daylight portal')
for a,b in ((1.8,2.8),(4.6,5.6)):
 mullions('east window',(5.8,a),(5.8,b),1.45,2.38,blue,2,2)
 light('AREA',(5.77,(a+b)/2,1.92),1,size=(b-a,.93),rot=(90,0,-90),portal=True,name='east daylight portal')
world_hdri('aristea_wreck',1.0,125)
# Mesh helpers keep all vertices in scene coordinates.
def curve(name,pts,r,mat):
 cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=1;cu.bevel_depth=r;cu.bevel_resolution=2
 sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
 for v,p in zip(sp.points,pts):v.co=(*p,1)
 ob=bpy.data.objects.new(name,cu);s.collection.objects.link(ob);ob.data.materials.append(mat)
 bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.convert(target='MESH');ob.select_set(False)
 return ob

def cyl(name,xyz,r,d,mat,rot=(0,0,0)):
 bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=r,depth=d,location=xyz,rotation=rot)
 o=bpy.context.object;o.name=name;o.data.materials.append(mat);bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);o.select_set(False);return o

def coil(x,y,z,r=.22,turns=5):
 pts=[]
 for i in range(turns*100):
  t=i/100*2*math.pi;rr=r-.022*i/100
  pts.append((x+rr*math.cos(t),y+rr*math.sin(t),z+.013+.0015*math.sin(t*3)))
 curve('coiled hemp rope',pts,.011,rope)

def crate(name,x,y,z,w=.67,d=.44,h=.37,yaw=0):
 obs=[]
 for ix in (-1,1):
  for iy in (-1,1):obs.append(box(name+'_corner',(x+ix*(w/2-.035)-.025,y+iy*(d/2-.035)-.025,z),(x+ix*(w/2-.035)+.025,y+iy*(d/2-.035)+.025,z+h),wood,.004))
 for k in range(4):
  zz=z+.025+k*(h-.03)/4
  for sign in (-1,1):
   obs.append(box(name+'_long slat',(x-w/2,y+sign*d/2-.014,zz),(x+w/2,y+sign*d/2+.014,zz+(h-.07)/4),wood,.004))
   obs.append(box(name+'_end slat',(x+sign*w/2-.014,y-d/2,zz),(x+sign*w/2+.014,y+d/2,zz+(h-.07)/4),wood,.004))
 for k in range(5):obs.append(box(name+'_bottom',(x-w/2+k*w/5,y-d/2,z),(x-w/2+(k+.9)*w/5,y+d/2,z+.025),wood,.003))
 if yaw:
  T=Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation((-x,-y,0))
  for ob in obs:ob.data.transform(T)
 return z+h

# Three substantial salt-worn timber racks along the back of the store.
for rack,x in enumerate((-3.85,-2.04,-.23)):
 name=f'store_rack_{rack}'
 for xx in (x-.78,x+.78):
  for yy in (6.12,6.65):box(name+'_upright',(xx-.045,yy-.045,0),(xx+.045,yy+.045,2.43),blue,.012)
 for j in range(8):box(name+'_backboard',(x-.8+j*.20,6.66,.08),(x-.61+j*.20,6.70,2.38),wood,.004)
 for lv in (.16,.69,1.22,1.77,2.34):box(name+'_shelf',(x-.84,6.06,lv-.055),(x+.84,6.72,lv),wood,.008)
 for lv in (.16,.69):
  for off in (-.41,.39):
   if rack==0 and lv==.69 and off>0:
    place('metal_jerrycan_green',x+off,6.4,z=lv,scale=.82,yaw=-12,name='lamp oil supply')
    continue
   crate('rack rope crate',x+off,6.39,lv,w=.65,d=.44,h=.34,yaw=rng.uniform(-3,3))
   if rng.random()<.6:coil(x+off,6.39,lv+.035,.17,4)
 for off in (-.56,-.18,.23,.59):
  a=rng.choice(['Lantern_01','wooden_lantern_01','wooden_bucket_01','fishermans_hat'])
  sc=.8 if a=='wooden_bucket_01' else (.78 if a=='wooden_lantern_01' else 1.)
  place(a,x+off,6.37,z=1.22,yaw=rng.uniform(-18,18),scale=sc,name='shelf equipment')
 for off in (-.55,.03,.54):
  if rack==1:place('Lantern_01' if off<.2 else 'small_oil_can_01',x+off,6.38,z=1.77,yaw=rng.uniform(-20,20),scale=1.25 if off<.2 else 1.,name='lantern reserve')
  else:
   cyl('rope spool core',(x+off,6.37,1.93),.075,.3,wood)
   for zz in (1.79,2.07):cyl('rope spool flange',(x+off,6.37,zz),.14,.035,wood)
   for k in range(13):
    pts=[(x+off+.112*math.cos(t*2*math.pi/48),6.37+.112*math.sin(t*2*math.pi/48),1.82+k*.018) for t in range(49)]
    curve('twine wound on spool',pts,.009,rope)
 for off in (-.45,.40):
  if rack!=1 or off<0:place('fishermans_hat',x+off,6.4,z=2.34,yaw=rng.uniform(-40,40),name='spare fishing hats')
# West wall safety gear above a long bench.
for y in (2.0,3.42,4.84):
 box('safety mounting board',(-4.75,y-.53,1.02),(-4.66,y+.53,2.3),blue,.01)
 box('safety peg',(-4.67,y-.025,2.03),(-4.43,y+.025,2.08),brass,.005)
 place('lifebuoy' if y!=3.42 else 'life_jacket',-4.48,y,z=1.16,yaw=90,name='safety_gear')
box('west_bench_top',(-4.7,1.2,.64),(-4.06,5.55,.71),wood,.02)
for y in (1.38,3.35,5.35):
 for x in (-4.58,-4.17):box('bench leg',(x-.045,y-.045,0),(x+.045,y+.045,.64),beam,.008)
place('wooden_crate_02',-4.36,2.,z=.71,yaw=90,scale=.8,name='bench_chest')
place('fishermans_hat',-4.35,3.20,z=.71,yaw=32,name='hat left on bench')
coil(-4.37,4.0,.71,.23,6)
place('wooden_bucket_01',-4.35,5.1,z=.71,name='bucket on bench')
place('rubber_boots',-4.4,4.9,exact=['rubber_boots_dirty_l_LOD0','rubber_boots_dirt_r_LOD0'],yaw=90,name='boots under bench')
# South side crate piles, buoy and entrance door.
for x,y,levels in ((-3.5,.65,3),(-2.60,.62,2),(-2.2,1.24,1),(-.45,.66,2)):
 for j in range(levels):
  z=crate('supply_crates',x+.018*j,y+.014*j,j*.39,w=.76,d=.49,h=.39,yaw=rng.uniform(-4,4))
  if j==levels-1:
   coil(x,y,z-.30,.18,4)
place('ocean_buoy',-.2,5.13,scale=.67,yaw=-13,name='stored_beacon_buoy')
place('wooden_bucket_02',-1.1,5.47,scale=.8,name='rigging tub')
coil(-1.1,5.47,.05,.19,5)
place('wooden_lantern_01',-2.60,.62,z=.78,name='lantern on crates')
box('entry_door',(-4.745,.43,0),(-4.67,1.36,2.38),blue,.015)
for y in (.44,.65,.86,1.07,1.28):box('door vertical joint',(-4.664,y,.06),(-4.657,y+.009,2.34),beam)
for z in (.4,1.85):box('door strap',(-4.65,.45,z),(-4.63,1.30,z+.055),black,.004)
cyl('door brass handle',(-4.59,1.2,1.06),.045,.12,brass,(0,math.pi/2,0))
# Map room cabinet, work desk, chart table, and wall chart drawers.
place('drawer_cabinet',1.78,6.43,yaw=0,name='instrument_cabinet')
place('wooden_table_02',3.48,6.30,yaw=0,name='radio_desk')
rt=top('wooden_table_02')
place('vintage_radio_transceiver',3.4,6.32,z=rt,yaw=0,name='keepers_radio')
place('Lantern_01',3.92,6.23,z=rt,name='desk storm lantern')
place('metal_stool_02',3.28,5.48,yaw=17,name='radio stool')
place('wooden_bucket_01',4.87,6.39,name='map room bucket')
place('wooden_lantern_01',1.8,6.42,z=top('drawer_cabinet'),name='cabinet lantern')
# Solid timber chart table, built in world metres.
box('chart_table_top',(3.0,2.0,.87),(4.48,4.3,.96),wood,.025)
for x in (3.11,4.37):
 for y in (2.12,4.18):box('chart_table_leg',(x-.055,y-.055,0),(x+.055,y+.055,.87),beam,.014)
box('chart_table_lower',(3.06,2.06,.22),(4.42,4.24,.27),wood,.012)
for x,y in ((3.48,2.53),(3.66,3.67)):
 crate('table stowed crate',x,y,.27,w=.72,d=.61,h=.4,yaw=2)
place('folding_wooden_stool',4.95,3.82,yaw=-18,name='chart stool')
place('fishermans_hat',4.95,3.82,z=top('folding_wooden_stool'),yaw=38,name='hat on stool')
# Charts are muted geometry markings, with no readable signage or labels.
def chart(name,x,y,z,w,h,vertical=False):
 def P(u,v,d=0):return (x+u,y-d,z+v) if vertical else (x+u,y+v,z+d)
 if vertical:box(name,(x-w/2,y,z-h/2),(x+w/2,y+.018,z+h/2),paper,.002)
 else:box(name,(x-w/2,y-h/2,z-.003),(x+w/2,y+h/2,z),paper,.002)
 for i in range(1,9):
  u=-w/2+w*i/9;curve(name+' meridian',[P(u,-h*.46,.0015),P(u,h*.46,.0015)],.0008,ink)
 for i in range(1,7):
  v=-h/2+h*i/7;curve(name+' latitude',[P(-w*.46,v,.0015),P(w*.46,v,.0015)],.0008,ink)
 for k in range(4):
  pts=[]
  for i in range(65):
   v=-h*.46+i*h*.92/64;u=w*(-.22+.12*math.sin(i*.105+k*.11)+.035*math.sin(i*.49)) + k*.022
   pts.append(P(u,v,.0025))
  curve(name+' coastline',pts,.002 if k==0 else .0009,ink)
 for k in range(6):
  u=w*rng.uniform(.08,.38);v=h*rng.uniform(-.35,.35)
  pts=[P(u+.026*math.cos(i*math.pi/12),v+.055*math.sin(i*math.pi/12),.002) for i in range(25)]
  curve(name+' islands',pts,.0015,land)
chart('table coastal chart',3.7,3.07,.964,1.1,1.49)
place('seadogs_compass',3.97,2.48,z=.97,yaw=20,name='brass compass')
place('vintage_binocular',3.38,3.82,z=.96,yaw=-18,name='old binocular')
place('Lantern_01',4.17,4.05,z=.96,scale=1.1,name='chart lantern')
place('Camera_01',3.29,2.20,z=.96,yaw=6,name='keeper camera')
for k in range(3):
 cyl('rolled chart',(4.28,2.65+k*.15,1.0),.035,.62,paper,(0,math.pi/2,0))
curve('chart parallel ruler',[(3.44,2.91,.972),(3.91,3.02,.972)],.014,wood)
# North chart display framed, flanked by cabinets and instrument shelf.
box('wall_chart_back',(2.56,6.69,1.28),(4.52,6.75,2.65),blue,.014)
chart('wall navigation chart',3.54,6.68,1.96,1.79,1.2,True)
box('east instrument shelf',(5.08,3.0,1.05),(5.55,4.2,1.11),wood,.009)
for y in (3.12,4.08):box('instrument shelf bracket',(5.4,y-.02,.82),(5.54,y+.02,1.06),black,.01)
place('vintage_spacecraft_instrument',5.33,3.58,z=1.11,yaw=-90,name='weather_instrument')
place('seadogs_compass',5.3,4.03,z=1.11,yaw=-90,name='spare compass')
# Low chart drawers against south wall and dressed upper surface.
box('chart_drawers_body',(4.27,.31,0),(5.49,1.0,1.17),blue,.02)
for j in range(8):
 z=.08+j*.132
 box('chart_drawers_front',(4.32,1.005,z),(5.44,1.035,z+.116),wood,.007)
 for x in (4.55,5.2):curve('chart drawer pull',[(x-.04,1.04,z+.05),(x-.04,1.08,z+.05),(x+.04,1.08,z+.05),(x+.04,1.04,z+.05)],.008,brass)
place('binoculars',4.65,.67,z=1.17,yaw=12,name='survey binoculars')
place('wooden_lantern_01',5.19,.66,z=1.17,name='reserve wooden lantern')
# Partition boards and equipment on both faces, leaving broad arch clear.
box('pegboard_store',(.42,.45,1.22),(.53,1.74,2.26),wood,.012)
place('life_jacket',.29,1.08,z=1.22,yaw=-90,name='partition_lifejacket')
box('chart_partition_shelf',(1.05,4.75,1.02),(1.47,5.77,1.09),wood,.008)
place('wooden_lantern_01',1.27,5.36,z=1.09,yaw=90,name='arch lantern shelf')
# Practical lamps have real wall-mounted fixtures; no invisible area fills.
for x,y,yaw,power in ((-4.64,3.4,90,115),(.39,5.2,-90,95),(5.46,3.6,-90,85),(2.1,6.67,0,65)):
 place('industrial_wall_lamp',x,y,z=2.40,yaw=yaw,name='bulkhead light')
 a=math.radians(yaw);light('POINT',(x+.16*math.sin(a),y-.16*math.cos(a),2.57),power,col=(1,.75,.48),size=.095,name='warm bulkhead bulb')
# Visible ceiling practicals, attached to underside of beams.
for x,y,ceilz,power in ((-2.5,3.4,3.02,135),(3.6,3.4,2.79,95)):
 cyl('pendant ceiling rose',(x,y,ceilz-.025),.09,.05,black)
 curve('pendant cord',[(x,y,ceilz-.05),(x,y,ceilz-.33)],.012,black)
 cyl('pendant shade',(x,y,ceilz-.34),.20,.07,blue)
 bulb=flat('warm opal bulb',(.85,.68,.4),.4,emit=(1,.68,.32),strength=4)
 cyl('opaque pendant diffuser',(x,y,ceilz-.388),.12,.035,bulb)
 light('POINT',(x,y,ceilz-.43),power,col=(1,.83,.61),size=.13,name='pendant light')
# Salt-worn threshold and small disordered coils remain at the edges of the floor.
coil(-3.38,1.37,.003,.26,6)
place('rubber_boots',1.58,.62,z=.026,exact=['rubber_boots_r_LOD0','rubber_boots_l_LOD0'],yaw=21,name='chart room boots')
box('boot tray',(1.17,.32,.002),(2.0,1.0,.025),metal,.025)
# Work in progress: service tins, logbooks, rope bundles and spare chart rolls.
for x,y,z in ((-3.19,6.14,1.22),(-2.08,6.16,1.77),(-.92,6.22,2.34),(-4.37,4.46,.71)):
 place('oil_tin',x,y,z=z,yaw=rng.uniform(-25,25),name='maintenance oil tins')
for x,y in ((-3.52,6.19),(-3.38,6.22),(-.35,6.2),(-.2,6.18)):
 place('cleaner_tin_01',x,y,z=1.77,yaw=rng.uniform(-30,30),name='brass polish tins')
# Two full-sized spare fuel cans sit beneath the bench.
for y in (2.9,3.23):place('metal_jerrycan_green',-4.35,y,yaw=90,name='bench lamp oil can')
# Tied hanging mooring line on a visible iron peg.
box('rope hanging peg',(-4.73,5.65,2.31),(-4.42,5.70,2.36),black,.008)
for k in range(9):
 pts=[(-4.48+.009*k,5.67+(.16+.003*k)*math.sin(i*math.pi/32),1.82+.52*math.cos(i*math.pi/32)) for i in range(65)]
 curve('hanging mooring rope',pts,.014,rope)
curve('loose bench rope end',[(-4.37,4.23,.725),(-4.20,4.31,.726),(-4.10,4.34,.72),(-4.04,4.37,.66),(-4.03,4.43,.31)],.012,rope)
# Cabinet shelves are ray-measured so the logbooks rest on real boards.
levels=shelf_levels(1.78,6.43,1.86)
print('CABINET_SHELVES',levels,flush=True)
for lv in levels:
 if 1.0<lv<1.86:
  book_row(1.59,6.44,lv+.002,0,.53,rng,name='keeper logbooks')
  place('portable_searchlight',2.15,6.4,z=lv+.002,name='spare searchlight')
place('binder_notebook',3.18,4.00,z=.96,exact=['binder_notebook_closed'],yaw=16,name='weather log on table')
place('binder_notebook',4.43,.62,z=1.17,exact=['binder_notebook_closed'],yaw=-12,name='drawer logbook')
# Supplementary shelf with rolled survey charts on the partition's chart-room face.
box('chart roll shelf',(1.06,.42,1.6),(1.50,1.63,1.66),blue,.012)
for y in (.56,.72,.87,1.04,1.21,1.39,1.52):
 cyl('stored rolled survey',(1.29,y,1.695),.035,.37,paper,(0,math.pi/2,0))
for y in (.52,1.5):box('chart shelf support',(1.07,y-.025,1.39),(1.44,y+.025,1.60),beam,.008)
place('wooden_bucket_01',1.34,1.45,scale=.85,name='chart roll bucket')
for i in range(5):cyl('vertical spare chart',(1.27+(i%2)*.11,1.39+(i//2)*.08,.345),.032,.64,paper)
# Eliminate broad mirror/transmission materials from imported assets.
for m in bpy.data.materials:
 if m.use_nodes:
  for n in m.node_tree.nodes:
   if n.type=='BSDF_PRINCIPLED':
    if 'Transmission Weight' in n.inputs:n.inputs['Transmission Weight'].default_value=0
    if 'Roughness' in n.inputs and not n.inputs['Roughness'].is_linked:n.inputs['Roughness'].default_value=max(.27,n.inputs['Roughness'].default_value)
# Freeze inherited rig controls from CC0 source assets at the current pose.
bpy.context.view_layer.update()
poses={o:o.matrix_world.copy() for o in s.objects}
for o in s.objects:
 o.animation_data_clear()
 for c in list(o.constraints):o.constraints.remove(c)
 o.matrix_world=poses[o]
 if o.data and hasattr(o.data,'animation_data_clear'):o.data.animation_data_clear()
 if o.type=='MESH' and o.data.shape_keys:o.data.shape_keys.animation_data_clear()
for m in bpy.data.materials:
 m.animation_data_clear()
 if m.node_tree:m.node_tree.animation_data_clear()
print('STATIC_AUDIT',sum(o.type=='MESH' for o in s.objects),sum(bool(o.animation_data) for o in s.objects),flush=True)
anchors=['store_rack_0','store_rack_1','store_rack_2','safety_gear','bench_chest','supply_crates','stored_beacon_buoy','instrument_cabinet','keepers_radio','chart_drawers','wall_chart_back','partition_lifejacket']
finish(ROOT/'out'/'lighthouse_store.blend',anchors,[-4.62,.3,5.42,6.66],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'lighthouse_store',[
 ((-3.55,1.85,1.5),(-1.45,5.65,1.36)),
 ((-.98,4.54,1.5),(-4.05,2.15,1.35)),
 ((1.78,2.02,1.5),(4.13,4.5,1.3)),
 ((4.91,5.72,1.5),(1.7,2.5,1.35)),
 ((-2.03,4.82,1.5),(-2.03,6.4,1.45)),
 ((2.1,3.10,1.5),(3.75,3.18,.97)),
 ((2.7,4.72,1.5),(3.01,6.36,1.36)),
 ((2.56,2.35,1.5),(3.8,.63,1.14)),
],samples=48,threads=16)
