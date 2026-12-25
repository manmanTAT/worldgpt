"""A distinct, prop-rich open-front Chinese hardware repair shop. Sample 0003_0000."""
import sys,json,math,random
from pathlib import Path
ROOT=Path(sys.argv[sys.argv.index('--')+1]).resolve();sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shared'))
from scene_helpers import *
import scene_helpers as H
R=random.Random(331102);s=H.s;assets=H.assets;texts=H.texts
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
plaster=pbr('Plaster004',.95,tint=(1.0,.91,.77),bump=.75)
for node in plaster.node_tree.nodes:
 if node.type=='BUMP':node.inputs['Distance'].default_value=.006
# Coarse scanned relief plus fine sand grain, retaining an intact plaster surface.
nt=plaster.node_tree
mapping=next(n for n in nt.nodes if n.type=='MAPPING')
grain=nt.nodes.new('ShaderNodeTexNoise');grain.inputs['Scale'].default_value=145;grain.inputs['Detail'].default_value=2;nt.links.new(mapping.outputs[0],grain.inputs[0])
bp=next(n for n in nt.nodes if n.type=='BUMP');fine=nt.nodes.new('ShaderNodeBump');fine.inputs['Strength'].default_value=.35;fine.inputs['Distance'].default_value=.0007;nt.links.new(grain.outputs['Fac'],fine.inputs['Height']);nt.links.new(bp.outputs['Normal'],fine.inputs['Normal']);nt.links.new(fine.outputs['Normal'],next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED').inputs['Normal'])
wall_base=pbr('Plaster004',2.0,tint=(.52,.60,.54),bump=.25)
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
 factor=1.50 if name=='shop_sign' else 1.08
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
  dye=nt.nodes.new('ShaderNodeMixRGB');dye.blend_type='MULTIPLY';dye.inputs[0].default_value=1;nt.links.new(scan.outputs[0],dye.inputs[1]);dye.inputs[2].default_value=(.82,.72,.52,1)
  oldpaint=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(surviving.outputs[0],oldpaint.inputs[0]);nt.links.new(scan.outputs[0],oldpaint.inputs[1]);nt.links.new(dye.outputs[0],oldpaint.inputs[2]);nt.links.new(oldpaint.outputs[0],mix.inputs[1])
  wear=nt.nodes.new('ShaderNodeMapRange');wear.inputs['From Min'].default_value=.04;wear.inputs['From Max'].default_value=.27;wear.inputs['To Min'].default_value=.32;wear.inputs['To Max'].default_value=.94;nt.links.new(bw.outputs[0],wear.inputs[0]);nt.links.new(wear.outputs[0],coverage.inputs[1])
  roughmap=scanmap_image('Roughness');rr=nt.nodes.new('ShaderNodeMapRange');rr.inputs['To Min'].default_value=.55;rr.inputs['To Max'].default_value=.95;nt.links.new(roughmap.outputs[0],rr.inputs[0]);nt.links.new(rr.outputs[0],b.inputs['Roughness'])
  relief=scanmap_image('Displacement');bb=nt.nodes.new('ShaderNodeBump');bb.inputs['Strength'].default_value=.65;bb.inputs['Distance'].default_value=.004;nt.links.new(relief.outputs[0],bb.inputs['Height']);nt.links.new(bb.outputs[0],b.inputs['Normal'])
 m['lettering_source']='built-in image generation, isolated physical-style brush/chalk/marker pigment; no procedural stroke font';return m
H.writing_material=lettering

# Shallow neighbourhood storefront with a pavement fruit stall under a fabric canopy.
box('street',(-16,-14,-.22),(16,8,-.045),road)
box('pavement',(-9,-2.5,-.045),(9,4,.12),concrete,.008)
for i in range(-15,16):
 for j in range(7):box('individual paving slab',(i*.56+.006,-2.5+j*.57+.006,.12),(i*.56+.554,-1.936+j*.57,.151+R.uniform(-.002,.002)),concrete,.007)
for i in range(-12,13):box('kerb',(i*.7+.008,-2.68,-.04),(i*.7+.69,-2.51,.16),concrete,.009)
box('old shop facade',(-6.5,2.52,.15),(6.5,2.78,4.8),plaster,.007)
box('painted wall base',(-6.5,2.48,.15),(6.5,2.53,.73),wall_base)
box('wall base coping',(-6.5,2.44,.72),(6.5,2.54,.77),concrete,.006)
box('facade horizontal joint',(-6.5,2.49,3.88),(6.5,2.52,3.90),wall_base,.002)
box('recessed doorway',(-3.25,2.46,.15),(-1.95,2.49,2.48),dark)
asset('rollershutter_door',-2.60,2.47,.16,height=2.23,exact=['rollershutter_door'])
box('door lintel',(-3.35,2.30,2.44),(-1.84,2.72,2.58),concrete,.012)
box('door threshold',(-3.35,2.10,.15),(-1.84,2.72,.23),concrete,.01)
box('window recess',(.55,2.44,1.5),(2.33,2.49,2.63),dark)
glass=flat('dusty window',(.21,.26,.23),.32)
face('glass',1.44,2.42,2.07,1.76,1.1,glass)
for x in [.56,1.44,2.32]:box('window upright',(x-.024,2.36,1.48),(x+.024,2.46,2.65),timber,.004)
for z in [1.49,2.05,2.63]:box('window rail',(.54,2.36,z),(2.35,2.46,z+.04),timber,.004)
box('window sill',(.42,2.24,1.43),(2.46,2.66,1.50),concrete,.01)
rod('rain downpipe',[(3.58,2.28,4.7),(3.58,2.28,.65),(3.73,2.17,.18)],.04,metal)
for z in [.6,1.8,3.4]:box('pipe clamp',(3.49,2.25,z),(3.67,2.36,z+.035),steel,.003)
rod('utility cable',[(-6.5+i*.25,2.24,3.8-.18*math.sin(i*math.pi/52)) for i in range(53)],.008,rubber)

# Canvas canopy uses a real woven fabric scan, sagging seams and a scalloped valance.
canvas_red=pbr('Fabric030',1.7,tint=(.36,.085,.045),bump=.35)
canvas_cream=pbr('Fabric030',1.7,tint=(.66,.59,.43),bump=.35)
for x in [-2.9,2.95]:
 rod('canopy front pole',[(x,-1.50,.15),(x,-1.5,3.10)],.027,metal)
 rod('canopy side beam',[(x,-1.5,3.10),(x,2.25,3.55)],.024,metal)
 rod('triangular brace',[(x,-1.50,2.64),(x,-.92,3.17)],.015,metal)
rod('canopy front rail',[(-2.95,-1.5,3.10),(3.0,-1.5,3.10)],.027,metal)
for stripe in range(18):
 verts=[];faces=[];x0=-2.99+stripe*.334
 for j in range(21):
  y=-1.60+j*3.88/20;z=3.10+(y+1.6)*.118-.065*math.sin(math.pi*j/20)
  verts.extend([(x0,y,z),(x0+.334,y,z+.005)])
 for j in range(20):faces.append((2*j,2*j+1,2*j+3,2*j+2))
 me=bpy.data.meshes.new('woven stripe');me.from_pydata(verts,[],faces);o=bpy.data.objects.new('canopy fabric stripe',me);s.collection.objects.link(o);me.materials.append(canvas_red if stripe%2==0 else canvas_cream);o.modifiers.new('fabric thickness','SOLIDIFY').thickness=.002
 mat=canvas_red if stripe%2==0 else canvas_cream
 verts=[(x0,-1.606,3.1),(x0+.334,-1.606,3.1)]+[(x0+.334*(1-k/12),-1.611,2.94-.035*math.sin(math.pi*k/12)) for k in range(13)]
 me=bpy.data.meshes.new('valance');me.from_pydata(verts,[],[tuple(range(len(verts)))]);o=bpy.data.objects.new('weathered canopy valance',me);s.collection.objects.link(o);me.materials.append(mat)
H.sign('shop_sign','时令水果',-.05,-1.67,2.72,2.90,.60,(.5,.44,.31),(.055,.022,.012),wood=True)
texts[-1].update(medium='practical hand brushed shop sign',origin='AI-generated original brush pigment')
for x in [-1.28,1.18]:rod('sign suspension',[(x,-1.63,3.07),(x,-1.66,3.02)],.004,steel)

def counter(name,x,y,w,d,z):
 for xx in [x-w/2+.08,x+w/2-.08]:
  for yy in [y-d/2+.06,y+d/2-.06]:box(name+' leg',(xx-.035,yy-.035,.15),(xx+.035,yy+.035,z),timber,.006)
 box(name+' top',(x-w/2,y-d/2,z-.055),(x+w/2,y+d/2,z),wood,.008)
 box(name+' apron',(x-w/2,y-d/2+.01,z-.21),(x+w/2,y-d/2+.04,z-.06),timber,.005)
counter('front display',-.4,-.65,4.25,.77,.83)
counter('rear stepped display',-.4,.18,4.25,.72,1.13)
counter('weighing table',2.36,1.04,1.12,.74,.98)

def fruit_tray(name,x,y,z,fruit,width=.90,depth=.61):
 box(name+' tray bottom',(x-width/2,y-depth/2,z),(x+width/2,y+depth/2,z+.024),wood,.004)
 for xx in [x-width/2,x+width/2-.018]:box(name+' side',(xx,y-depth/2,z),(xx+.018,y+depth/2,z+.13),timber,.004)
 for yy in [y-depth/2,y+depth/2-.018]:box(name+' slat',(x-width/2,yy,z+.035),(x+width/2,yy+.018,z+.12),timber,.003)
 # Each layer rests on the previous fruit; small position, yaw and size variations.
 for layer in range(2):
  for ix in range(7-layer):
   for iy in range(4-layer):
    xx=x+(ix-(6-layer)/2)*.114+R.uniform(-.01,.01);yy=y+(iy-(3-layer)/2)*.115+R.uniform(-.009,.009)
    kwargs=dict(width=R.uniform(.095,.112),yaw=R.uniform(-180,180))
    if fruit=='food_pears_asian_01':kwargs['exact']=['food_pears_asian_01_'+R.choice('abcde')]
    asset(fruit,xx,yy,z+.027+layer*.080,**kwargs)

fruit_tray('apple front',-1.55,-.65,.83,'food_apple_01')
fruit_tray('pear front',-.47,-.65,.83,'food_pears_asian_01')
fruit_tray('apple rear',-1.55,.18,1.13,'food_apple_01')
fruit_tray('pear rear',-.47,.18,1.13,'food_pears_asian_01')
# Banana bunches sit in shallow wicker baskets, not in an implausible spherical pile.
for y,z in [(-.65,.83),(.18,1.13)]:
 asset('wicker_basket_01',.66,y,z,width=.91)
 for ix in range(3):
  for iy in range(2):asset('bananas',.40+ix*.23,y-.12+iy*.24,z+.075,width=.20,yaw=R.uniform(-30,30),exact=['bananas_bunch'])
for name,text,x in [('apple_price','苹果\n5元/斤',-1.55),('pear_price','梨\n4元/斤',-.47),('banana_price','香蕉\n3元/斤',.66)]:
 H.sign(name,text,x,-1.065,1.08,.45,.43,(.70,.58,.33),(.018,.012,.008),frame=False)
 texts[-1].update(medium='broad marker on reused tan card',origin='AI-generated original handwriting')
 rod('price card peg',[(x,-1.04,.88),(x,-1.04,1.32)],.006,timber)
 box('card clip',(x-.018,-1.079,1.27),(x+.018,-1.05,1.315),steel,.002)

# Reserve stock in scanned ventilated crates and weathered cartons.
for x,y,h,aid in [(-2.65,.9,3,'plastic_crate_02'),(-2.62,1.60,2,'plastic_crate_01'),(1.58,.14,2,'plastic_crate_03'),(-1.63,1.63,2,'cardboard_box_01'),(-.84,1.8,2,'wooden_crate_02')]:
 zz=.15
 for k in range(h):
  obs=asset(aid,x+R.uniform(-.025,.025),y,zz,width=.62,yaw=R.uniform(-5,5),skip=['lid'] if aid=='wooden_crate_02' else None)
  bpy.context.view_layer.update();zz=pl._bbox(obs)[1].z+.002
for x in [-1.65,-.45,.70]:asset('plastic_crate_02',x,-.54,.15,width=.65,yaw=R.uniform(-4,4))
asset('wicker_basket_01',1.43,-.65,.83,width=.43)
for ix in range(3):
 for iy in range(2):asset('lemon',1.31+ix*.12,-.71+iy*.12,.88,width=.095,yaw=R.uniform(0,360))
asset('wicker_basket_01',-3.49,-.91,.15,width=.70)
for ix in range(4):
 for iy in range(3):asset('lemon',-3.69+ix*.13,-1.03+iy*.12,.20,width=.10,yaw=R.uniform(0,360))
asset('hand_truck',-3.70,.59,.15,height=1.25,yaw=-20)
asset('wooden_crate_01',-3.76,.30,.19,width=.59,exact=['wooden_crate_01'])
asset('folding_wooden_stool',1.46,1.61,.15,height=.47,yaw=13)
asset('plastic_broom',3.4,2.09,.15,height=1.16,yaw=-15)
asset('dustpan',3.45,1.83,.15,width=.28,yaw=20)
asset('wooden_bucket_01',3.36,.17,.15,width=.36)
asset('planter_pot_clay',4.18,1.50,.15,height=.46)
asset('fern_02',4.18,1.50,.56,width=1.15,exact=['fern_02_b'])
asset('potted_plant_04',1.62,2.27,1.51,height=.37)
asset('cardboard_box_01',3.51,.92,.15,width=.51,yaw=-12)
asset('plastic_crate_03',-4.40,1.91,.15,width=.64,yaw=12)
asset('plastic_crate_03',-4.40,1.91,.50,width=.64,yaw=8)

# Small mechanical scale: enamel body, steel tray, dial and needle, with no invented labels.
enamel=flat('worn pale scale enamel',(.32,.41,.36),.53)
box('scale base',(2.08,.79,.98),(2.62,1.25,1.055),enamel,.025)
box('scale body',(2.18,.88,1.04),(2.51,1.21,1.33),enamel,.045)
cyl('scale dial rim',(2.35,.855,1.23),.132,.028,steel,(math.pi/2,0,0))
cyl('scale dial face',(2.35,.837,1.23),.119,.006,paper,(math.pi/2,0,0))
for k in range(41):
 a=math.radians(-135+270*k/40);r=.106;rr=.090 if k%5==0 else .099
 rod('dial graduation',[(2.35+r*math.sin(a),.831,1.23+r*math.cos(a)),(2.35+rr*math.sin(a),.831,1.23+rr*math.cos(a))],.0014,dark)
rod('scale needle',[(2.35,.829,1.23),(2.28,.829,1.30)],.0025,dark)
box('scale steel pan',(2.08,.83,1.34),(2.62,1.23,1.36),steel,.025)
for x in [2.08,2.60]:box('scale pan lip',(x,.83,1.35),(x+.02,1.23,1.385),steel,.006)
asset('food_apple_01',2.34,1.02,1.36,width=.10,yaw=30)
# Folded sacks and twine on the weighing counter.
sack=pbr('Fabric026',.35,tint=(.61,.53,.38),bump=.3)
for i in range(4):box('folded packing cloth',(2.04,.49,1.0+i*.012),(2.48,.72,1.01+i*.012),sack,.007)
for i in range(5):rod('twine spool',[(2.72+.033*math.cos(j*math.tau/32),.94+.033*math.sin(j*math.tau/32),1.00+i*.008) for j in range(33)],.005,timber)
box('storm drain',(3.10,-2.36,.151),(3.72,-2.06,.157),dark)
for i in range(13):box('drain grille',(3.11+i*.046,-2.35,.157),(3.125+i*.046,-2.07,.167),metal,.002)

world_hdri('urban_street_01',.72,110)
fill=light('AREA',(0,-4,4.2),400,(1,.94,.84),size=4.5,name='soft street daylight');fill.rotation_euler=(Vector((0,.6,1.0))-fill.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('Camera_animation',bpy.data.cameras.new('Camera_animation'));s.collection.objects.link(cam);cam.data.lens=42;cam.data.sensor_width=36;cam.data.clip_start=.05;cam.data.clip_end=150;cam.rotation_mode='QUATERNION'
track=[]
for f in range(1,82):
 t=(f-1)/80;t=t*t*(3-2*t);loc=Vector((3.8,-9.7,3.65)).lerp(Vector((1.15,-9.05,3.13)),t);target=Vector((-.10,.40,1.55)).lerp(Vector((-.05,.45,1.51)),t)
 cam.location=loc;cam.rotation_quaternion=(target-loc).to_track_quat('-Z','Y');cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);track.append(dict(frame=f,location=list(loc),target=list(target),quaternion=list(cam.rotation_quaternion)))
s.camera=cam;s.frame_set(1);s.cycles.samples=96;s.cycles.use_denoising=True;s.cycles.max_bounces=10
s['project']='0003_0000 Neighbourhood fruit stall';s['white_policy']='Strict white clay; surface lettering and colour/normal/roughness textures removed; foliage silhouette alpha only; neutral camera background.'
for im in bpy.data.images:
 if im.filepath:im.filepath=bpy.path.abspath(im.filepath,library=im.library)
bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
missing=[im.filepath for im in bpy.data.images if im.source=='FILE' and not im.packed_file and not Path(im.filepath).exists()]
assert not missing,missing
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'scenes/fruit_stall_textured.blend'),compress=True)
manifest=dict(scene='fruit_stall',sample_id='0003_0000',seed=331102,units='metres',text=texts,assets=assets,objects=len(s.objects),white_policy=s['white_policy'],lettering_method='built-in imagegen original transparent brush and marker handwriting; preserved alpha',animation=dict(camera='Camera_animation',frames=81,fps=16,resolution=[576,320],duration_seconds=81/16,lens_mm=42,track=track))
(ROOT/'scene_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
print('BUILD_DONE',len(s.objects),'asset instances',len(assets),'asset types',len({a['id'] for a in assets}),flush=True)

