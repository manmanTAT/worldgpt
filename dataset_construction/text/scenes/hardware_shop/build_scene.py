"""A distinct, prop-rich open-front Chinese hardware repair shop. Sample 0002_0000."""
import sys,json,math,random
from pathlib import Path
ROOT=Path(sys.argv[sys.argv.index('--')+1]).resolve();sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shared'))
from scene_helpers import *
import scene_helpers as H
R=random.Random(221102);s=H.s;assets=H.assets;texts=H.texts
s.view_settings.exposure=.35

def asset(a,x,y,z=.16,yaw=0,height=None,width=None,scale=1,exact=None,only=None,skip=None,orient=None,lean=0):
 obs=pl._load(a)['objs']
 if a=='painted_wooden_table':exact=['painted_wooden_table']
 if exact:obs=[o for o in obs if o.name in exact]
 if only:obs=[o for o in obs if any(t in o.name for t in only)]
 if skip:obs=[o for o in obs if not any(t in o.name for t in skip)]
 assert obs,a
 lo,hi=pl._bbox(obs);dim=hi-lo;basis=Matrix.Identity(4)
 if orient:
  thin=min(range(3),key=lambda i:dim[i]);long=max(range(3),key=lambda i:dim[i]);remaining=next(i for i in range(3) if i not in [thin,long])
  mapping={thin:1,long:2,remaining:0} if orient=='wall' else {thin:2,long:0,remaining:1}
  basis=Matrix.Identity(4)
  for i in range(3):
   for j in range(3):basis[i][j]=0
  for src,dst in mapping.items():basis[dst][src]=1
  if basis.determinant()<0:basis[mapping[thin]][thin]=-1
 rot=Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Rotation(math.radians(lean),4,'Y')@basis
 points=[rot@pl._world(o)@Vector(c) for o in obs for c in o.bound_box]
 lo=Vector(tuple(min(v[i] for v in points) for i in range(3)));hi=Vector(tuple(max(v[i] for v in points) for i in range(3)));dim=hi-lo
 if height:scale=height/dim.z
 if width:scale=width/dim.x
 center=(lo+hi)/2;transform=Matrix.Translation((x,y,z))@Matrix.Scale(scale,4)@Matrix.Translation((-center.x,-center.y,-lo.z))@rot
 placed=[]
 for source in obs:
  o=source.copy();o.parent=None;o.matrix_world=transform@pl._world(source);o.name=f'{a}_{len(s.objects)}';s.collection.objects.link(o);placed.append(o)
 assets.append(dict(id=a,source=str(AS/'ph/models'/a),location=[x,y,z],scale=scale,yaw=yaw,orient=orient,lean=lean,selected_objects=[o.name for o in obs]))
 return placed

def support(x,y,z):
 bpy.context.view_layer.update();hit,loc,*_=s.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((x,y,z+.02)),Vector((0,0,-1)),distance=z)
 assert hit,(x,y,z);return loc.z+.002

timber=pbr('Wood066',1.4,tint=(.42,.34,.23),bump=.4);H.timber=timber
wood=pbr('Wood094',1.5,tint=(.48,.40,.28),bump=.4)
brick=pbr('Bricks109A',2.2,tint=(.58,.43,.30),bump=.7)
plaster=pbr('PaintedPlaster016',2.35,tint=(.82,.77,.65),bump=.65)
concrete=pbr('Concrete042A',1.8,tint=(.58,.56,.49),bump=.45)
road=pbr('Asphalt031',3.0,tint=(.5,.49,.46))
metal=pbr('Metal055A',.85,tint=(.40,.43,.41),rough=.57)
steel=flat('worn steel',(.32,.35,.34),.32,.8)
green=flat('old shop enamel',(.065,.13,.105),.58)
dark=flat('recess black',(.012,.015,.014),.95)
rubber=flat('old rubber',(.018,.016,.014),.8)
paper=flat('yellowed paper',(.66,.61,.44),.94)

def lettering(name,base,ink,rough=.8,wood=False):
 m=flat(name,base,rough).copy();m.name=name;nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 uv=nt.nodes.new('ShaderNodeTexCoord');mapping=nt.nodes.new('ShaderNodeMapping');mapping.vector_type='POINT'
 # Preserve the generated lettering proportions; main sign has unpainted side margins.
 factor=1.90 if name=='shop_sign' else 1.10
 mapping.inputs['Scale'].default_value=(factor,1.14,1);mapping.inputs['Location'].default_value=((1-factor)/2,-.07,0);nt.links.new(uv.outputs['UV'],mapping.inputs[0])
 tex=nt.nodes.new('ShaderNodeTexImage');tex.name='LETTERING_RGBA';tex['mask_channel']='ALPHA';tex.image=bpy.data.images.load(str(ROOT/'textures'/f'{name}_mask.png'));tex.extension='CLIP';nt.links.new(mapping.outputs[0],tex.inputs[0])
 coverage=nt.nodes.new('ShaderNodeMath');coverage.name='TEXT_COVERAGE';coverage.operation='MULTIPLY';coverage.inputs[1].default_value=1;nt.links.new(tex.outputs['Alpha'],coverage.inputs[0])
 noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=7;noise.inputs['Detail'].default_value=4;nt.links.new(uv.outputs['UV'],noise.inputs[0])
 back=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(noise.outputs['Fac'],back.inputs[0]);back.inputs[1].default_value=(*[c*.55 for c in base],1);back.inputs[2].default_value=(*[c*1.2 for c in base],1)
 lum=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(tex.outputs['Color'],lum.inputs[0]);variation=nt.nodes.new('ShaderNodeMapRange');variation.inputs['From Max'].default_value=.3;variation.inputs['To Min'].default_value=.95;variation.inputs['To Max'].default_value=.62;nt.links.new(lum.outputs[0],variation.inputs[0])
 paint=nt.nodes.new('ShaderNodeMixRGB');paint.blend_type='MULTIPLY';paint.inputs[0].default_value=1;paint.inputs[1].default_value=(*ink,1);nt.links.new(variation.outputs[0],paint.inputs[2])
 mix=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(coverage.outputs[0],mix.inputs[0]);nt.links.new(back.outputs[0],mix.inputs[1]);nt.links.new(paint.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],b.inputs['Base Color'])
 micro=nt.nodes.new('ShaderNodeTexNoise');micro.inputs['Scale'].default_value=240;nt.links.new(uv.outputs['UV'],micro.inputs[0]);bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.0004;bump.inputs['Strength'].default_value=.2;nt.links.new(micro.outputs[0],bump.inputs['Height']);nt.links.new(bump.outputs[0],b.inputs['Normal'])
 if name=='shop_sign':
  # Genuine scanned peeling painted boards supply colour variation, wear,
  # roughness and surface relief. Green is a dye on the surviving paint layer.
  scanmap=nt.nodes.new('ShaderNodeMapping');scanmap.inputs['Scale'].default_value=(2.5,.65,1);scanmap.inputs['Location'].default_value=(.18,.20,0);nt.links.new(uv.outputs['UV'],scanmap.inputs[0])
  def scanmap_image(suffix):
   n=nt.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(next((AS/'acg/Planks039').glob('*_'+suffix+'.jpg'))),check_existing=True)
   if suffix!='Color':n.image.colorspace_settings.name='Non-Color'
   nt.links.new(scanmap.outputs[0],n.inputs[0]);return n
  scan=scanmap_image('Color');bw=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(scan.outputs[0],bw.inputs[0])
  surviving=nt.nodes.new('ShaderNodeMapRange');surviving.inputs['From Min'].default_value=.035;surviving.inputs['From Max'].default_value=.22;surviving.inputs['To Max'].default_value=.98;nt.links.new(bw.outputs[0],surviving.inputs[0])
  dye=nt.nodes.new('ShaderNodeMixRGB');dye.blend_type='MULTIPLY';dye.inputs[0].default_value=1;nt.links.new(scan.outputs[0],dye.inputs[1]);dye.inputs[2].default_value=(.13,.26,.17,1)
  oldpaint=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(surviving.outputs[0],oldpaint.inputs[0]);nt.links.new(scan.outputs[0],oldpaint.inputs[1]);nt.links.new(dye.outputs[0],oldpaint.inputs[2]);nt.links.new(oldpaint.outputs[0],mix.inputs[1])
  wear=nt.nodes.new('ShaderNodeMapRange');wear.inputs['From Min'].default_value=.04;wear.inputs['From Max'].default_value=.27;wear.inputs['To Min'].default_value=.32;wear.inputs['To Max'].default_value=.94;nt.links.new(bw.outputs[0],wear.inputs[0]);nt.links.new(wear.outputs[0],coverage.inputs[1])
  roughmap=scanmap_image('Roughness');rr=nt.nodes.new('ShaderNodeMapRange');rr.inputs['To Min'].default_value=.55;rr.inputs['To Max'].default_value=.95;nt.links.new(roughmap.outputs[0],rr.inputs[0]);nt.links.new(rr.outputs[0],b.inputs['Roughness'])
  relief=scanmap_image('Displacement');bb=nt.nodes.new('ShaderNodeBump');bb.inputs['Strength'].default_value=.65;bb.inputs['Distance'].default_value=.004;nt.links.new(relief.outputs[0],bb.inputs['Height']);nt.links.new(bb.outputs[0],b.inputs['Normal'])
 m['lettering_source']='built-in image generation, isolated physical-style brush/chalk/marker pigment; no procedural stroke font';return m
H.writing_material=lettering

# A complete open-front shell, with an interior and neighbouring street fabric.
box('road',(-18,-15,-.22),(18,8,-.05),road)
box('raised pavement',(-10,-2.8,-.06),(10,1.1,.11),concrete)
for i in range(-13,14):
 for j in range(4):box('worn paving slab',(i*.61+.006,-2.8+j*.70+.008,.11),(i*.61+.604,-2.108+j*.70,.15+R.uniform(-.003,.003)),concrete,.008)
for i in range(-10,11):box('curbstone',(i*.8+.008,-2.96,-.03),(i*.8+.792,-2.80,.155),concrete,.012)
box('interior floor',(-3.2,-.1,.08),(3.2,4.4,.16),concrete,.005)
box('back masonry',(-3.3,4.18,.16),(3.3,4.43,4.35),brick)
box('back plaster',(-3.12,4.14,1.18),(3.12,4.18,3.27),plaster)
box('left wall',(-3.35,-.12,.16),(-3.12,4.42,4.32),brick)
box('right wall',(3.12,-.12,.16),(3.35,4.42,4.32),brick)
box('front left pier',(-3.35,-.22,.16),(-2.94,.10,4.28),plaster,.008)
box('front right pier',(2.46,-.22,.16),(3.35,.10,4.28),plaster,.008)
box('front header',(-3.35,-.22,3.12),(3.35,.20,4.38),brick,.008)
box('ceiling',(-3.32,.14,3.37),(3.32,4.42,3.51),wood)
for y in [.3,2.1,4.0]:box('ceiling joist',(-3.20,y-.07,3.18),(3.20,y+.07,3.37),timber,.008)
for x in [-2.91,2.42]:box('roller shutter guide',(x-.034,-.24,.16),(x+.034,-.11,3.12),metal,.005)
box('rolled shutter cassette',(-2.94,-.29,2.91),(2.48,.1,3.13),metal,.015)
for i in range(4):box('raised shutter slat',(-2.89,-.30,2.89-i*.055),(2.39,-.26,2.94-i*.055),metal,.007)
box('threshold',(-2.94,-.34,.14),(2.46,.12,.20),concrete,.012)
box('neighbour left',(-7.5,.0,.0),(-3.36,4.0,4.0),plaster)
box('neighbour right',(3.36,.0,.0),(7.5,4.0,4.4),brick)
box('neighbour plinth right',(3.36,-.025,.15),(7.5,.02,1.14),concrete)
# A high neighbour window, projecting sill and conduit break the side wall.
box('side window recess',(3.85,-.035,2.10),(5.32,-.02,2.91),dark)
glass=flat('old side glass',(.40,.48,.43),.12);pr=next(n for n in glass.node_tree.nodes if n.type=='BSDF_PRINCIPLED');pr.inputs['Transmission Weight'].default_value=.6
for x in [3.84,4.58,5.32]:box('side window frame',(x-.023,-.09,2.07),(x+.023,.02,2.95),green,.004)
for z in [2.07,2.92]:box('side window rail',(3.82,-.09,z),(5.35,.02,z+.04),green,.004)
face('side window pane',4.58,-.045,2.51,1.42,.78,glass)
box('side sill',(3.74,-.22,2.02),(5.44,.06,2.08),concrete,.008)
rod('downpipe',[(3.54,-.32,4.28),(3.54,-.32,2.9),(3.62,-.34,2.7),(3.62,-.34,.23)],.041,metal)
for z in [.6,1.9,3.6]:box('pipe strap',(3.48,-.38,z),(3.63,-.26,z+.032),steel,.003)

# Text panels use physical-looking isolated pigment, with all masks embedded.
H.sign('shop_sign','老周五金',-.02,-.32,3.72,6.0,1.04,(.045,.12,.085),(.66,.61,.46),wood=True)
texts[-1]['medium']='broad-brush enamel signwriting';texts[-1]['origin']='AI-generated original lettering, not a photograph or font'
for x in [-2.87,2.81]:
 for z in [3.28,4.14]:cyl('old sign screw',(x,-.35,z),.013,.012,steel,(math.pi/2,0,0))
# A real corrugated rain hood, grime catching its front lip.
verts=[];faces=[]
for i in range(241):
 x=-3.5+i*7/240
 for y in [-.95,.17]:verts.append((x,y,4.40+.11*(y+.95)+.015*math.sin(i*math.pi/2)))
for i in range(240):faces.append((i*2,i*2+1,i*2+3,i*2+2))
me=bpy.data.meshes.new('roof sheet');me.from_pydata(verts,[],faces);ob=bpy.data.objects.new('corrugated shop hood',me);s.collection.objects.link(ob);me.materials.append(metal);ob.modifiers.new('sheet thickness','SOLIDIFY').thickness=.003
for x in [-3.1,0,3.1]:rod('hood support',[(x,-.15,4.05),(x,-.89,4.39),(x,.1,4.49)],.017,metal)
H.sign('service_board','工具维修\n配钥匙\n换锁芯',1.97,-1.05,1.12,1.15,.8625,(.018,.028,.022),(.72,.75,.65))
texts[-1]['medium']='shopkeeper chalk handwriting';texts[-1]['origin']='AI-generated original handwriting'
for x in [1.36,2.58]:
 rod('service board front leg',[(x,-1.03,.15),(x,-1.03,1.66)],.025,timber)
 rod('service board rear leg',[(x,-.51,.15),(x,-1.0,1.65)],.025,timber)
 rod('service board chain',[(x,-1.03,.53),(x,-.66,.53)],.005,metal)
box('chalk tray',(1.35,-1.14,.64),(2.59,-1.04,.675),timber,.005)
# Paper warning is stuck to the electrical box, not a large decorative poster.
asset('utility_box_01',2.91,-.27,1.75,height=.65)
H.sign('caution','小心\n用电',2.91,-.56,2.05,.32,.32,(.68,.62,.44),(.12,.017,.012),frame=False)
texts[-1]['medium']='red felt-tip handwriting on aged paper';texts[-1]['origin']='AI-generated original handwriting'
for x in [2.78,3.04]:box('yellowing adhesive tape',(x-.035,-.567,2.195),(x+.035,-.562,2.235),paper,.001)

# Workbench: each small object rests on an actual scanned supporting surface.
bench=asset('painted_wooden_table',-1.34,.76,.16,height=.83)
bench_top=max((o.matrix_world@Vector(c)).z for o in bench for c in o.bound_box)
asset('bench_vice_01',-2.07,.50,support(-2.07,.50,bench_top),height=.27,yaw=180)
asset('old_drill_press',-.64,1.0,support(-.64,1.0,bench_top),height=.82,yaw=0)
asset('hand_plane_no4',-1.42,.55,support(-1.42,.55,bench_top),width=.30,yaw=12)
asset('garden_gloves_01',-1.40,1.0,support(-1.40,1.0,bench_top),width=.21,yaw=-18)
asset('small_oil_can_01',-.93,.45,support(-.93,.45,bench_top),height=.18,yaw=14)
asset('combination_wrench',-1.90,.95,support(-1.90,.95,bench_top),width=.29,orient='flat',yaw=-8)
asset('metal_tool_chest',-1.51,.79,.16,height=.47,yaw=0)
asset('folding_wooden_stool',-1.45,-.55,.15,height=.43,yaw=18)
asset('metal_stool_01',-.20,1.86,.16,height=.63,yaw=-20)

# Storage across the back, with tools hung at usable heights.
asset('steel_frame_shelves_01',-2.41,3.66,.16,height=2.26)
asset('drawer_cabinet',1.32,3.77,.16,height=1.88)
asset('steel_frame_shelves_02',2.53,3.65,.16,height=2.10)
box('wall tool board',(-1.71,4.055,1.38),(.48,4.11,2.92),wood,.006)
for i in range(5):box('tool rail',(-1.77,3.98,1.42+i*.31),(.54,4.055,1.46+i*.31),timber,.003)
wall_tools=[('handsaw_wood',-1.39,2.18,.56),('rusted_hacksaw',-.82,2.35,.42),('cross_pein_hammer',-.30,2.40,.32),('adjustable_wrench',.15,2.38,.31),('wooden_hammer_01',-1.38,1.58,.32),('vintage_hand_drill',-.83,1.55,.44),('pliers',-.28,1.68,.23),('screwdriver',.16,1.68,.25)]
for aid,x,z,h in wall_tools:
 asset(aid,x,3.92,z,height=h,orient='wall',lean=R.uniform(-7,7))
 rod('bent tool hook',[(x,4.04,z+h-.02),(x,3.87,z+h-.02),(x,3.87,z+h+.02)],.006,steel)
for aid,x,z,h in [('pliers',-1.13,1.42,.22),('screwdriver',-.55,1.40,.27),('adjustable_wrench',.05,1.40,.24),('combination_wrench',-1.10,2.16,.27),('wooden_hammer_01',-.54,2.06,.28)]:
 asset(aid,x,3.90,z,height=h,orient='wall',lean=R.uniform(-9,9))
 rod('extra tool hook',[(x,4.04,z+h-.02),(x,3.85,z+h-.02),(x,3.85,z+h+.02)],.005,steel)
# Stock boxes sized to actual shelf surfaces found by vertical ray casts.
def tray(name,x,y,z,w=.42,d=.30,h=.14):
 box(name+' base',(x-w/2,y-d/2,z),(x+w/2,y+d/2,z+.016),wood,.003)
 for yy in [y-d/2,y+d/2]:box(name+' side',(x-w/2,yy-.008,z),(x+w/2,yy+.008,z+h),wood,.003)
 for xx in [x-w/2,x+w/2]:box(name+' end',(xx-.008,y-d/2,z),(xx+.008,y+d/2,z+h),wood,.003)
 for j in range(10):
  cx=x+R.uniform(-w*.37,w*.37);cy=y+R.uniform(-d*.33,d*.33)
  cyl('loose hex fastener',(cx,cy,z+.035),.012,.025,steel)
levels=shelf_levels(-2.41,3.66,2.55,minz=.3,gap=.16)
for j,z in enumerate(levels):
 if z<2.35:
  tray('stock bin',-2.63,3.63,z+.003,w=.34,d=.32,h=.15)
  if j%2:asset('small_oil_can_01',-2.16,3.63,z+.004,height=.19,yaw=17)
  else:asset('wooden_bucket_01',-2.14,3.63,z+.004,height=.25)
levels2=shelf_levels(2.53,3.65,2.5,minz=.3,gap=.17)
for j,z in enumerate(levels2):
 if z<2.2:
  if j%2:asset('plastic_container',2.53,3.66,z+.003,width=.39)
  else:tray('small parts bin',2.53,3.66,z+.003,w=.38,d=.30,h=.14)
# A glass-free sales counter with open parts bins and hardware on its top.
counter=asset('wooden_display_shelves_01',1.35,.67,.16,height=1.12)
top=max((o.matrix_world@Vector(c)).z for o in counter for c in o.bound_box)
tray('counter bolts',1.17,.64,top+.003,w=.31,d=.25,h=.12)
tray('counter nuts',1.53,.64,top+.003,w=.28,d=.25,h=.12)
asset('plastic_thermos',1.17,3.59,2.05,height=.27)
asset('vintage_hand_drill',.91,3.54,2.05,height=.32)

# Outside stock and practical street clutter, leaving the entry aisle open.
asset('wooden_ladder_02',-3.99,.04,.15,height=1.83,yaw=-8)
asset('hand_truck',-5.06,-.56,.15,height=1.16,yaw=18)
asset('wooden_bucket_01',-3.53,-.85,.15,height=.40)
asset('metal_jerrycan_green',-4.72,-1.20,.15,height=.42,yaw=8)
asset('old_military_compressor',-3.63,-1.55,.15,height=.57,yaw=90)
for i in range(6):
 x=-3.60+i*.085;rod('timber offcut',[(x,-.27,.15),(x-.10,-.04,1.65+R.uniform(-.24,.25))],.026,timber)
asset('worn_metal_rack',4.45,.15,.15,height=1.60,yaw=0)
for z in shelf_levels(4.45,.15,1.85,minz=.3,gap=.18):
 if z<1.7:tray('outside parts box',4.45,.12,z+.003,w=.43,d=.29,h=.16)
asset('tire_pump',3.78,-.75,.15,height=.59,yaw=-12)
asset('plastic_broom',3.2,.37,.16,height=1.20,yaw=5)
asset('dustpan',3.32,-.45,.15,width=.25,yaw=20)
asset('planter_pot_clay',5.24,-.75,.15,height=.39)
asset('fern_02',5.24,-.75,.51,width=.8,exact=['fern_02_b'])
asset('potted_plant_04',4.75,-.10,2.08,height=.31)
asset('metal_trash_can',-6.09,-.34,.15,height=.59,only=['rust'])
asset('security_camera_01',-2.76,-.37,2.55,width=.16,yaw=15)
# Hanging coils, a trailing cable, and a plug socket make working use legible.
for k,(cx,cz) in enumerate([(-2.75,1.85),(2.17,2.43)]):
 for ring in range(4):
  r=.19+ring*.014;pts=[(cx+r*math.cos(t),3.84-ring*.012,cz+r*math.sin(t)) for t in [j*math.tau/64 for j in range(65)]];rod('hung cable coil',pts,.009,rubber)
 rod('coil hook',[(cx,4.03,cz+.27),(cx,3.75,cz+.27)],.008,metal)
rod('drill power lead',[(-.64,1.12,1.13),(-.40,1.32,.78),(-.35,1.30,.18),(.10,1.7,.17),(.70,2.2,.17),(.80,3.9,.18),(.80,4.06,.83)],.009,rubber)
box('old socket',(.71,4.0,.74),(.89,4.08,.89),paper,.006)
for x in [.76,.83]:box('socket hole',(x-.006,3.996,.79),(x+.006,4.0,.82),dark)
for k in range(2):rod('street utility wire',[(-7+i*.25,-.12-k*.025,4.03+.10*k-.14*math.sin(i*math.pi/56)) for i in range(57)],.006,rubber)
for z in [.5,1.4,2.6]:box('wall repair patch',(3.31,-.234,z),(3.38,-.226,z+.13),concrete,.002)
box('street drain',(2.75,-2.77,.15),(3.38,-2.43,.156),dark)
for i in range(13):box('grate bar',(2.76+i*.047,-2.76,.156),(2.775+i*.047,-2.44,.166),metal,.002)

# Soft ambient daylight plus practical interior light, with genuine occlusion.
world_hdri('urban_street_01',.65,55)
fill=light('AREA',(0,-3.5,4.7),300,(.91,.95,1.0),size=4.0,name='open sky fill');fill.rotation_euler=(Vector((0,2,1.3))-fill.location).to_track_quat('-Z','Y').to_euler()
lampmat=flat('aged fluorescent diffuser',(.75,.70,.55),.5,emit=(1,.85,.63),strength=3)
for x in [-1.55,1.2]:
 box('fluorescent metal housing',(x-.48,2.0,3.14),(x+.48,2.18,3.21),metal,.012)
 box('fluorescent diffuser',(x-.43,2.025,3.128),(x+.43,2.155,3.142),lampmat,.009)
 light('AREA',(x,2.10,3.11),72,(1,.85,.65),size=(.85,.15),name='shop practical light')

cam=bpy.data.objects.new('Camera_animation',bpy.data.cameras.new('Camera_animation'));s.collection.objects.link(cam);cam.data.lens=42;cam.data.sensor_width=36;cam.data.clip_start=.05;cam.data.clip_end=150;cam.rotation_mode='QUATERNION'
track=[]
for f in range(1,82):
 t=(f-1)/80;t=t*t*(3-2*t);loc=Vector((4.8,-10.7,2.80)).lerp(Vector((2.25,-10.0,2.58)),t);target=Vector((-.10,.70,1.97)).lerp(Vector((-.15,.85,1.90)),t)
 cam.location=loc;cam.rotation_quaternion=(target-loc).to_track_quat('-Z','Y');cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);track.append(dict(frame=f,location=list(loc),target=list(target),quaternion=list(cam.rotation_quaternion)))
s.camera=cam;s.frame_set(1);s.cycles.samples=96;s.cycles.use_denoising=True;s.cycles.max_bounces=10
s['project']='0002_0000 Lao Zhou hardware repair shop';s['white_policy']='Strict white clay; all surface lettering and colour/normal/roughness textures removed; foliage silhouette alpha only.'
for im in bpy.data.images:
 if im.filepath:im.filepath=bpy.path.abspath(im.filepath,library=im.library)
bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
missing=[im.filepath for im in bpy.data.images if im.source=='FILE' and not im.packed_file and not Path(im.filepath).exists()]
assert not missing,missing
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'scenes/hardware_shop_textured.blend'),compress=True)
manifest=dict(scene='hardware_shop',sample_id='0002_0000',seed=221102,units='metres',text=texts,assets=assets,objects=len(s.objects),white_policy=s['white_policy'],lettering_method='built-in image generation, transparent physical-style pigment textures; original procedural handwriting rejected and not used',animation=dict(camera='Camera_animation',frames=81,fps=16,resolution=[576,320],duration_seconds=81/16,lens_mm=42,track=track))
(ROOT/'scene_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
print('BUILD_DONE',len(s.objects),'asset instances',len(assets),'asset types',len({a['id'] for a in assets}),flush=True)
