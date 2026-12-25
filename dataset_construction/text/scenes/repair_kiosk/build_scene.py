"""A distinct, prop-rich open-front Chinese hardware repair shop. Sample 0004_0000."""
import sys,json,math,random
from pathlib import Path
ROOT=Path(sys.argv[sys.argv.index('--')+1]).resolve();sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shared'))
from scene_helpers import *
import scene_helpers as H
R=random.Random(441102);s=H.s;assets=H.assets;texts=H.texts
s.view_settings.exposure=.65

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
 dims={'shop_sign':(4.10,.78),'service_board':(.78,1.04),'pickup_note':(.30,.30)}
 im=bpy.data.images.load(str(ROOT/'textures'/f'{name}_mask.png'),check_existing=True)
 factor=(dims[name][0]/dims[name][1])/(im.size[0]/im.size[1])*1.14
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
  # Paint on thin steel: physically scaled scans, fading, roughness and edge wear.
  scanmap=nt.nodes.new('ShaderNodeMapping');scanmap.inputs['Scale'].default_value=(4.10/.82,.78/.82,1);scanmap.inputs['Location'].default_value=(.13,.27,0);nt.links.new(uv.outputs['UV'],scanmap.inputs[0])
  def scan(suffix):
   n=nt.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(next((AS/'acg/Metal055A').glob('*_'+suffix+'.jpg'))),check_existing=True)
   if suffix!='Color':n.image.colorspace_settings.name='Non-Color'
   nt.links.new(scanmap.outputs[0],n.inputs[0]);return n.outputs[0]
  color=scan('Color');bw=nt.nodes.new('ShaderNodeRGBToBW');nt.links.new(color,bw.inputs[0])
  fade=nt.nodes.new('ShaderNodeMapRange');fade.inputs['From Min'].default_value=.15;fade.inputs['From Max'].default_value=.66;nt.links.new(bw.outputs[0],fade.inputs[0])
  paintbase=nt.nodes.new('ShaderNodeMixRGB');paintbase.inputs[1].default_value=(.055,.115,.145,1);paintbase.inputs[2].default_value=(.27,.35,.36,1);nt.links.new(fade.outputs[0],paintbase.inputs[0])
  sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(uv.outputs['UV'],sep.inputs[0])
  def mathnode(op,a,b):
   n=nt.nodes.new('ShaderNodeMath');n.operation=op
   for i,v in enumerate([a,b]):
    if isinstance(v,(int,float)):n.inputs[i].default_value=v
    else:nt.links.new(v,n.inputs[i])
   return n.outputs[0]
  dx=mathnode('MULTIPLY',mathnode('MINIMUM',sep.outputs['X'],mathnode('SUBTRACT',1,sep.outputs['X'])),4.10)
  dz=mathnode('MULTIPLY',mathnode('MINIMUM',sep.outputs['Y'],mathnode('SUBTRACT',1,sep.outputs['Y'])),.78)
  distance=mathnode('MINIMUM',dx,dz)
  chipnoise=nt.nodes.new('ShaderNodeTexNoise');chipnoise.inputs['Scale'].default_value=45;nt.links.new(scanmap.outputs[0],chipnoise.inputs[0])
  edge=mathnode('LESS_THAN',distance,mathnode('MULTIPLY',chipnoise.outputs['Fac'],.017))
  exposed=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(edge,exposed.inputs[0]);nt.links.new(paintbase.outputs[0],exposed.inputs[1]);exposed.inputs[2].default_value=(.15,.105,.063,1);nt.links.new(exposed.outputs[0],mix.inputs[1])
  rr=nt.nodes.new('ShaderNodeMapRange');rr.inputs['To Min'].default_value=.52;rr.inputs['To Max'].default_value=.84;nt.links.new(scan('Roughness'),rr.inputs[0]);nt.links.new(rr.outputs[0],b.inputs['Roughness'])
  relief=nt.nodes.new('ShaderNodeBump');relief.inputs['Strength'].default_value=.38;relief.inputs['Distance'].default_value=.0007;nt.links.new(scan('Displacement'),relief.inputs['Height']);nt.links.new(relief.outputs[0],b.inputs['Normal'])
  b.inputs['Metallic'].default_value=.06
  wear=nt.nodes.new('ShaderNodeMapRange');wear.inputs['To Min'].default_value=.86;wear.inputs['To Max'].default_value=1;nt.links.new(bw.outputs[0],wear.inputs[0]);nt.links.new(wear.outputs[0],coverage.inputs[1])
 m['lettering_source']='built-in image generation, isolated physical-style brush/chalk/marker pigment; no procedural stroke font';return m
H.writing_material=lettering

# Compact repair kiosk: open service hatch, side doorway, deep working interior.
tile=pbr('Tiles040',2.4,tint=(.76,.79,.74),bump=.4)
blue_plaster=pbr('Plaster004',1.1,tint=(.57,.67,.66),bump=.62)
leather=pbr('Fabric026',.16,tint=(.13,.075,.038),bump=.15)
brass=flat('tarnished key brass',(.44,.29,.10),.35,.8)
red=flat('painted door frame',(.21,.055,.035),.63)
box('street',(-18,-16,-.22),(18,9,-.04),road)
box('pavement',(-9,-2.5,-.04),(9,4,.10),concrete)
for i in range(-15,16):
 for j in range(7):box('paving slab',(i*.62+.006,-2.5+j*.64+.008,.10),(i*.62+.614,-1.868+j*.64,.14+R.uniform(-.002,.002)),concrete,.008)
for i in range(-12,13):box('kerbstone',(i*.78+.006,-2.66,-.04),(i*.78+.774,-2.51,.15),concrete,.01)
box('shop floor',(-2.35,.12,.10),(2.35,3.26,.18),concrete)
box('rear wall',(-2.45,3.08,.18),(2.45,3.33,3.55),plaster)
box('left side',(-2.45,.10,.14),(-2.23,3.30,3.55),blue_plaster)
box('right side',(2.23,.10,.14),(2.45,3.30,3.55),blue_plaster)
# Open shopfront: floor and the physical worktable remain visible.
box('left front pier',(-2.44,.03,.94),(-2.19,.22,3.49),tile,.005)
box('right front pier',(2.12,.03,.14),(2.44,.22,3.49),tile,.005)
box('header',(-2.44,.03,2.58),(2.44,.24,3.52),blue_plaster)
box('ceiling',(-2.4,.12,3.35),(2.4,3.28,3.50),wood)
box('continuous upper building',(-2.46,.10,3.50),(2.46,3.40,10.0),plaster)
# The scanned workbench is the real counter, rather than a masonry display shelf.
for x in [-2.2,2.12]:box('hatch frame',(x-.03,-.035,.96),(x+.03,.10,2.61),red,.006)
box('hatch upper frame',(-2.24,-.035,2.57),(2.16,.10,2.63),red,.006)
# Raised roller shutter cassette and four visible folded slats.
box('shutter roll',(-2.23,-.01,2.45),(2.16,.23,2.62),metal,.022)
for i in range(4):box('shutter slat',(-2.20,-.02,2.44-i*.035),(2.12,.005,2.475-i*.035),metal,.003)
box('door step',(.97,-.30,.14),(2.17,.42,.23),concrete,.015)
# Open leaf folds back beside the door, retaining a clear entrance.
# Neighbour facades use normal textured surfaces with architectural joints.
box('left neighbouring facade',(-12,.56,.14),(-2.46,3.5,10.0),plaster)
box('left tiled dado',(-8,.52,.14),(-2.46,.56,1.05),tile)
box('right neighbouring facade',(2.46,.56,.14),(12,3.5,10.0),blue_plaster)
box('right tiled dado',(2.46,.52,.14),(8,.56,1.05),tile)
box('left high window recess',(-5.0,.49,1.81),(-3.45,.53,2.70),dark)
glass=flat('dusty side glass',(.21,.29,.28),.27)
face('neighbour glass',-4.23,.48,2.26,1.48,.83,glass)
for x in [-4.99,-4.23,-3.46]:box('window frame',(x-.026,.42,1.80),(x+.026,.54,2.72),timber,.004)
for z in [1.80,2.69]:box('window rail',(-5.03,.42,z),(-3.42,.54,z+.045),timber,.004)
box('window sill',(-5.10,.27,1.75),(-3.35,.65,1.82),concrete,.008)
rod('drainpipe',[(2.73,.34,4.32),(2.73,.34,.46),(2.88,.15,.16)],.037,metal)
for z in [.6,1.6,2.8,4.0]:box('pipe fixing',(2.65,.31,z),(2.81,.48,z+.027),steel,.002)
rod('street wire',[(-8+i*.25,.22,3.83-.12*math.sin(i*math.pi/64)) for i in range(65)],.006,rubber)

H.sign('shop_sign','修鞋  配钥匙',0,-.10,3.08,4.10,.78,(.12,.22,.25),(.80,.76,.64),wood=False)
texts[-1].update(medium='hand brushed enamel letters on a painted metal sign',origin='AI-generated original brush pigment')
for x in [-1.98,1.98]:
 for z in [2.75,3.41]:cyl('sign screw',(x,-.12,z),.010,.012,steel,(math.pi/2,0,0))
# Galvanised shallow rain canopy, with underside struts and an actual gutter lip.
verts=[];faces=[]
for i in range(181):
 x=-2.60+i*5.20/180
 for y in [-.81,.30]:verts.append((x,y,3.58+.10*(y+.81)+.014*math.sin(i*math.pi/2)))
for i in range(180):faces.append((i*2,i*2+1,i*2+3,i*2+2))
me=bpy.data.meshes.new('rain hood');me.from_pydata(verts,[],faces);o=bpy.data.objects.new('corrugated kiosk hood',me);s.collection.objects.link(o);me.materials.append(metal);o.modifiers.new('steel thickness','SOLIDIFY').thickness=.003
box('gutter front lip',(-2.60,-.825,3.55),(2.60,-.80,3.60),metal,.004)
for x in [-2.22,2.22]:rod('canopy brace',[(x,.08,3.29),(x,-.72,3.58),(x,.19,3.68)],.015,metal)

# Worktop and cabinet positions allow access behind the front service ledge.
asset('painted_wooden_table',-.73,.43,.18,width=2.12)
asset('painted_wooden_cabinet',1.54,2.63,.18,height=1.08)
asset('wooden_stool_01',-.43,2.41,.18,height=.45,yaw=14)
asset('metal_toolbox',-.97,2.77,.18,width=.43,yaw=-10)
asset('vintage_suitcase',1.51,2.59,1.28,width=.61,only=['vintage_suitcase_01'])
# Back wall shelves and hanging keys, all with visible fixing points.
for z in [1.50,2.20]:
 box('back shelf',(-1.98,2.66,z),(.82,3.05,z+.04),wood,.006)
 for x in [-1.73,.57]:rod('shelf bracket',[(x,3.02,z-.24),(x,2.71,z),(x,3.02,z)],.011,steel)
for i in range(6):
 x=-1.72+i*.31
 asset('leather_cleaner_can',x,2.83,1.54,height=.17,yaw=R.uniform(-25,25))
for x in [-1.69,-1.25,-.81]:
 box('small repair supply box',(x,2.71,2.24),(x+.32,2.99,2.44),timber,.005)
box('key blank board',(-.79,3.015,1.63),(.80,3.05,2.16),wood,.004)
def key(x,y,z,mat=brass):
 pts=[(x+.015*math.cos(a),y,z+.015*math.sin(a)) for a in [j*math.tau/24 for j in range(25)]];rod('key bow',pts,.003,mat)
 box('key shaft',(x-.004,y-.003,z-.060),(x+.004,y+.003,z-.013),mat,.001)
 for j in range(3):box('key tooth',(x+.003,y-.003,z-.055+j*.011),(x+.010+R.uniform(-.002,.002),y+.003,z-.050+j*.011),mat,.0006)
for row in range(3):
 for col in range(10):
  x=-.68+col*.142;z=2.08-row*.14
  rod('key hook',[(x,3.00,z+.022),(x,2.96,z+.022)],.003,steel);key(x,2.96,z)

top=support(-.75,.43,1.4)
asset('bench_vice_01',-1.47,.08,top,height=.22,yaw=-15)
asset('pliers',-.46,.34,top,width=.18,orient='flat',yaw=20)
asset('cross_pein_hammer',-.83,.53,top,width=.28,orient='flat',yaw=-23)
asset('small_oil_can_01',.10,.65,top,height=.17,yaw=25)
asset('leather_cleaner_can',.18,.34,top,height=.16)
# Compact manual key duplicator with motor, two jaws, guide and cutting wheel.
machine=pbr('Metal055A',.26,tint=(.13,.24,.27),rough=.62,bump=.20)
box('key cutter base',(-.28,.26,1.01),(.34,.64,1.08),machine,.004)
box('key cutter body',(.08,.43,1.08),(.32,.63,1.28),machine,.005)
cyl('motor housing',(.19,.52,1.27),.092,.23,machine,(0,math.pi/2,0))
cyl('cutting disc',(.035,.52,1.27),.086,.012,brass,(0,math.pi/2,0))
box('machine carriage',(-.24,.26,1.08),(.04,.43,1.12),steel,.006)
for x in [-.20,-.04]:
 box('key vice jaw',(x,.30,1.12),(x+.065,.37,1.18),steel,.003)
 cyl('jaw screw',(x+.032,.335,1.20),.012,.05,steel)
 rod('jaw crossbar',[(x+.006,.335,1.22),(x+.06,.335,1.22)],.004,steel)
rod('carriage lever',[(-.23,.34,1.10),(-.40,.18,1.15)],.008,steel)
cyl('lever grip',(-.40,.18,1.15),.018,.065,rubber,(0,math.pi/2,0))
rod('machine power cord',[(.30,.60,1.05),(.46,.80,.85),(.47,1.3,.21),(.70,2.9,.20),(.72,3.02,.72)],.006,rubber)
box('electrical socket',(.65,3.00,.66),(.80,3.025,.82),paper,.004)

def sole(name,x,y,z,length=.27,mat=rubber):
 # A foot-shaped repair sole lying flat, with differentiated heel and forefoot.
 outline=[(-.036,-.135),(.035,-.135),(.045,-.093),(.033,-.035),(.049,.035),(.055,.088),(.030,.133),(-.016,.145),(-.050,.113),(-.057,.055),(-.040,-.017),(-.044,-.08)]
 scale=length/.28;verts=[(x+xx*scale,y+yy*scale,z+zz) for zz in [0,.008] for xx,yy in outline];n=len(outline)
 faces=[tuple(range(n-1,-1,-1)),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);ob=bpy.data.objects.new(name,me);s.collection.objects.link(ob);me.materials.append(mat);mod=ob.modifiers.new('soft sole edge','BEVEL');mod.width=.003;mod.segments=2
for i in range(3):sole('stacked rubber sole',-.12+i*.11,.59,top+.003+i*.003)
for i in range(4):sole('leather patches',-1.04+i*.065,.04,1.013+i*.009,length=.19,mat=leather)
# Coiled thread, brushes and a small open polish tin on the front ledge.
for x in [-1.76,-1.61,-1.46]:
 cyl('thread spool', (x,.08,1.06),.026,.09,timber)
 cyl('thread wound core',(x,.08,1.06),.022,.065,paper)
box('shoe brush block',(-1.27,-.06,1.01),(-1.08,.02,1.04),timber,.01)
for i in range(14):
 for j in range(4):rod('brush bristles',[(-1.26+i*.012,-.05+j*.018,1.04),(-1.26+i*.012,-.05+j*.018,1.065+R.uniform(-.003,.003))],.002,leather)
cyl('polish tin',(-.67,.04,1.025),.045,.028,steel)
cyl('polish surface',(-.67,.04,1.041),.039,.003,rubber)

# Outside waiting and collection area, with scanned boots arranged as real pairs.
asset('painted_wooden_bench',-3.47,-.10,.14,width=1.55,yaw=0)
seat=support(-3.47,-.13,1.0)
asset('vintage_suitcase',-3.90,-.13,seat,width=.48,only=['vintage_suitcase_02'])
for x,aid in [(-3.18,'rubber_boots_r_LOD0'),(-3.02,'rubber_boots_l_LOD0')]:asset('rubber_boots',x,-.43,.14,height=.35,exact=['rubber_boots_dirty_l_LOD0' if 'l_' in aid else 'rubber_boots_dirt_r_LOD0'],yaw=-18)
asset('wooden_stool_01',-2.55,-1.12,.14,height=.39,yaw=15)
asset('metal_toolbox',-3.44,-.02,.14,width=.43,yaw=10,skip=['lid'])
asset('painted_wooden_shelves',1.65,2.55,.18,height=1.44)
# Keep shelf contents on actual scanned support surfaces.
def shelf_levels(x,y,top):
 levels=[];cursor=top
 for _ in range(14):
  hit,loc,*_=s.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((x,y,cursor)),Vector((0,0,-1)),distance=top)
  if not hit or loc.z<.25:break
  if not levels or abs(loc.z-levels[-1])>.10:levels.append(loc.z+.003)
  cursor=loc.z-.04
 return levels
asset('vintage_suitcase',2.98,-.43,.14,width=.55,only=['vintage_suitcase_01'],yaw=-8)
asset('plastic_broom',2.59,.46,.14,height=1.10,yaw=18)
asset('dustpan',2.65,-.24,.14,width=.24,yaw=10)
asset('planter_pot_clay',-5.12,-.35,.14,height=.39)
asset('fern_02',-5.12,-.35,.49,width=.83,exact=['fern_02_b'])
asset('potted_plant_04',-4.52,.36,1.83,height=.29)
asset('wooden_bucket_01',4.19,-.11,.14,width=.34)
H.sign('service_board','换鞋底\n修拉链\n补胶。',-2.75,-.28,1.82,.78,1.04,(.020,.028,.024),(.72,.73,.65))
texts[-1].update(medium='handwritten chalk on a working service board',origin='AI-generated original chalk pigment')
for x in [-3.08,-2.42]:rod('service board hanger',[(x,.46,2.45),(x,-.28,2.36)],.004,rubber)
H.sign('pickup_note','取鞋\n请带票',2.28,-.025,1.61,.30,.30,(.75,.68,.48),(.045,.028,.017),frame=False)
texts[-1].update(medium='felt marker on a small pickup reminder',origin='AI-generated original marker pigment')
substrate=bpy.data.objects['pickup_note_substrate'];substrate.data.materials.clear();substrate.data.materials.append(paper)
for v in substrate.data.vertices:
 if v.co.y>-.024:v.co.y=-.023
for mod in substrate.modifiers:
 if mod.type=='BEVEL':mod.width=.0005
# Exterior light and interior practical tube.
asset('industrial_caged_sconce',1.55,.00,2.32,height=.27,exact=['industrial_caged_sconce_a'])
lampmat=flat('lamp diffuser',(.65,.61,.49),.5,emit=(1,.86,.65),strength=3)
box('interior lamp housing',(-.60,1.68,3.21),(.65,1.84,3.27),metal,.008)
box('interior light diffuser',(-.56,1.70,3.20),(.61,1.82,3.215),lampmat,.006)
light('AREA',(0,1.78,3.18),28,(1,.91,.80),size=(1.1,.13),name='workshop practical light')
box('drain',(-4.0,-2.36,.14),(-3.4,-2.03,.146),dark)
for i in range(12):box('drain grille',(-3.99+i*.048,-2.35,.146),(-3.975+i*.048,-2.04,.157),metal,.002)
# Additional working storage and support structure, anchored to real work surfaces.
leather_actual=pbr('Leather030',.22,tint=(.20,.105,.05),bump=.22)
asset('drawer_cabinet',.60,.39,.18,height=.85)
box('counter extension',(.34,-.04,1.025),(.91,.80,1.065),wood,.006)
asset('drawer_cabinet',-1.46,2.69,.18,height=1.25)
asset('desk_lamp_arm_01',-1.27,.67,top,height=.42,yaw=10)
asset('lubricant_spray',-.34,.70,top,height=.18,yaw=140)
asset('leather_cleaner_can',-.06,.69,top,height=.15,yaw=-45)
asset('small_oil_can_01',.52,.63,1.065,height=.16,yaw=40)
asset('vintage_hand_drill',-1.32,.29,top,width=.24,orient='flat',yaw=-25)
asset('wooden_hammer_01',-1.01,.13,top,width=.24,orient='flat',yaw=28)
asset('metal_toolbox',-1.24,.25,.18,width=.48,yaw=8)
asset('cardboard_box_01',-.36,.41,.18,width=.44,yaw=-13)
asset('plastic_crate_03',.18,1.64,.18,width=.54,yaw=-4)
asset('cardboard_box_01',1.53,1.88,.18,width=.40,yaw=8)
asset('vintage_suitcase',-.70,2.79,.18,width=.57,only=['vintage_suitcase_02'],yaw=-8)
asset('painted_wooden_chair_01',-.46,1.47,.18,height=.84,yaw=-23)
# Leather belts hang in loops from a horizontal rail, adding real vertical storage.
rod('belt storage rail',[(1.04,2.91,2.55),(2.06,2.91,2.55)],.014,steel)
for i in range(7):
 x=1.12+i*.13;length=.60+.07*(i%4);pts=[]
 for j in range(26):
  q=j/25;pts.append((x+.018*math.sin(q*math.pi*1.4),2.83+.035*math.cos(q*math.pi),2.52-q*length))
 for j in range(25):
  a,b=pts[j],pts[j+1];w=.026
  me=bpy.data.meshes.new('leather belt strip');me.from_pydata([(a[0]-w/2,a[1],a[2]),(a[0]+w/2,a[1],a[2]),(b[0]+w/2,b[1],b[2]),(b[0]-w/2,b[1],b[2])],[],[(0,1,2,3)]);ob=bpy.data.objects.new('hanging leather belt',me);s.collection.objects.link(ob);me.materials.append(leather_actual);ob.modifiers.new('leather thickness','SOLIDIFY').thickness=.002
 rod('belt buckle',[(x-.016,2.86,2.48),(x+.016,2.86,2.48),(x+.016,2.86,2.52),(x-.016,2.86,2.52),(x-.016,2.86,2.48)],.0025,brass)
# Bundled laces and small open parts trays, with controlled local disorder.
for i in range(5):
 x=-1.60+i*.12;y=.64
 for k in range(3):rod('shoe lace bundle',[(x+.035*math.cos(j*math.tau/32),y+.015*math.sin(j*math.tau/32),top+.006+k*.003) for j in range(33)],.0015,paper if i%2 else rubber)
for x in [-.71,-.49]:
 box('parts tray base',(x,.20,top),(x+.18,.37,top+.012),metal,.003)
 for y in [.20,.36]:box('parts tray rim',(x,y,top),(x+.18,y+.01,top+.04),metal,.002)
 for i in range(11):
  xx=x+.02+R.random()*.14;yy=.22+R.random()*.12
  cyl('shoe tack',(xx,yy,top+.016),.003,.011,steel,rot=(R.random(),R.random(),0))
for i in range(7):sole('uneven stacked spare soles',-.92+R.uniform(-.02,.02),.68+R.uniform(-.03,.03),top+.004+i*.009,length=.24+R.uniform(-.025,.025),mat=leather_actual if i%3 else rubber)
# Small cloth draped over the bench edge, rather than a rigid rectangular placeholder.
cloth=pbr('Fabric026',.45,tint=(.35,.33,.27),bump=.22)
verts=[];faces=[]
for i in range(19):
 for j in range(17):
  x=-1.92+i*.024;y=.10+j*.024;drop=max(0,(-1.79-x))*2.0;z=top+.009-drop+.009*math.sin(i*.9+j*.4)
  verts.append((x,y,z))
for i in range(18):
 for j in range(16):
  a=i*17+j;faces.append((a,a+1,a+18,a+17))
me=bpy.data.meshes.new('work cloth');me.from_pydata(verts,[],faces);ob=bpy.data.objects.new('draped work cloth',me);s.collection.objects.link(ob);me.materials.append(cloth);ob.modifiers.new('cloth thickness','SOLIDIFY').thickness=.001
for poly in me.polygons:poly.use_smooth=True
# Construction detail: mortar fillets, sill drip grooves and localized runoff marks.
for x in [-2.43,2.13]:box('frame perimeter caulk',(x-.008,-.025,.18),(x+.008,.005,2.56),dark,.001)
def grime(name,cx,y,cz,w,h,strength=.16):
 m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;b=nt.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(.10,.085,.058,1);b.inputs['Roughness'].default_value=.97
 uv=nt.nodes.new('ShaderNodeTexCoord');n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=8;n.inputs['Detail'].default_value=3;nt.links.new(uv.outputs['UV'],n.inputs[0]);mul=nt.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=strength;nt.links.new(n.outputs['Fac'],mul.inputs[0]);nt.links.new(mul.outputs[0],b.inputs['Alpha'])
 o=face(name,cx,y,cz,w,h,m);o['surface_decal']=True
grime('subtle pipe runoff',2.73,.515,1.37,.16,2.45,.16)
grime('low wall road splash left',-4.60,.515,.28,3.0,.27,.14)
grime('threshold contact dirt',1.57,-.301,.185,1.16,.07,.18)


for ob in list(s.objects):
 if ob.name.startswith('shop_sign_frame'):
  ob.data.materials.clear();ob.data.materials.append(metal)
  for v in ob.data.vertices:
   # Narrow framing in x for uprights, z for horizontal members.
   if 'frame' in ob.name:pass
for x in [-1.80,-.60,.60,1.80]:
 for z in [2.74,3.42]:cyl('sign mounting bolt',(x,-.124,z),.007,.010,steel,(math.pi/2,0,0))
for x in [2.16,2.40]:
 for z in [1.48,1.74]:box('paper corner tape',(x-.025,-.031,z-.013),(x+.025,-.027,z+.013),paper,.0007)
for x in [-.23,.27]:
 for y in [.30,.60]:cyl('machine foot screw',(x,y,1.085),.006,.009,steel)
for i in range(7):box('motor ventilation slot',(.306,.475+i*.013,1.23),(.309,.481+i*.013,1.29),dark,.001)


# Folded thin sheet, not a solid timber slab. Keep the four-corner lettering face.
for ob in list(s.objects):
 if ob.name.startswith(('shop_sign_substrate','shop_sign_frame','sign screw','sign mounting bolt')):bpy.data.objects.remove(ob,do_unlink=True)
fold=pbr('Metal055A',.82,tint=(.23,.37,.40),rough=.66,bump=.25)
rust=flat('small fastener oxidation',(.16,.085,.037),.84)
for z in [2.681,3.461]:
 box('sign steel folded return',(-2.06,-.101,z),(2.06,-.071,z+.0014),fold,.0005)
 box('sign rolled lip',(-2.06,-.104,z-.004),(2.06,-.100,z+.004),fold,.001)
for x in [-2.061,2.060]:
 box('sign side folded return',(x,-.101,2.681),(x+.0014,-.071,3.462),fold,.0005)
 box('sign side rolled lip',(x-.004,-.104,2.681),(x+.004,-.100,3.462),fold,.001)
for x in [-1.96,0,1.96]:
 box('sign concealed wall fixing',(x-.035,-.074,2.70),(x+.035,.045,3.43),steel,.003)
 for z in [2.73,3.43]:
  cyl('sign bolt washer',(x,-.104,z),.012,.003,rust,(math.pi/2,0,0))
  cyl('sign bolt head',(x,-.108,z),.006,.005,steel,(math.pi/2,0,0))
  box('screwdriver slot',(x-.004,-.111,z-.001),(x+.004,-.110,z+.001),dark,.0002)

world_hdri('urban_street_01',.45,175)
sun=light('SUN',(0,0,8),2.2,(1,.95,.88),name='late afternoon daylight');sun.rotation_euler=(math.radians(33),math.radians(-22),math.radians(-28));sun.data.angle=.075
fill=light('AREA',(-2,-3.0,4.2),30,(.88,.94,1),size=3,name='daylight at hatch');fill.rotation_euler=(Vector((0,1.8,1.4))-fill.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('Camera_animation',bpy.data.cameras.new('Camera_animation'));s.collection.objects.link(cam);cam.data.lens=36;cam.data.sensor_width=36;cam.data.clip_start=.05;cam.data.clip_end=150;cam.rotation_mode='QUATERNION'
track=[]
for f in range(1,82):
 t=(f-1)/80;t=t*t*(3-2*t);loc=Vector((-2.65,-7.1,1.95)).lerp(Vector((-1.12,-6.85,1.86)),t);target=Vector((-.36,.65,1.78)).lerp(Vector((-.32,.65,1.76)),t)
 cam.location=loc;cam.rotation_quaternion=(target-loc).to_track_quat('-Z','Y');cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);track.append(dict(frame=f,location=list(loc),target=list(target),quaternion=list(cam.rotation_quaternion)))
s.camera=cam;s.frame_set(1);s.cycles.samples=96;s.cycles.use_denoising=True;s.cycles.max_bounces=10
s['project']='0004_0000 Shoe repair and key cutting kiosk';s['white_policy']='Strict white clay; all surface lettering and colour/normal/roughness textures removed; foliage silhouette alpha only; neutral camera background.'
for im in bpy.data.images:
 if im.filepath:im.filepath=bpy.path.abspath(im.filepath,library=im.library)
bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
missing=[im.filepath for im in bpy.data.images if im.source=='FILE' and not im.packed_file and not Path(im.filepath).exists()]
assert not missing,missing
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'scenes/repair_kiosk_textured.blend'),compress=True)
manifest=dict(scene='repair_kiosk',sample_id='0004_0000',seed=441102,units='metres',text=texts,assets=assets,objects=len(s.objects),white_policy=s['white_policy'],revision='v4 user-selected painted sheet metal sign: faded blue-grey enamel, physically scaled scans, folded steel edges and six visible fasteners; full-width open workshop',reference_layout='https://www.hunantoday.cn/news/xhn/201706/16852487.html',lettering_method='built-in imagegen original transparent brush, chalk and marker handwriting; preserved alpha',materials=dict(facade='Tiles040 terrazzo tiles with grout; Plaster004 rough intact plaster',sign='v4 painted folded sheet steel: 1.4 mm thickness, 30 mm return, six washers and bolts, physically scaled Metal055A scans, local faded paint and restrained edge oxidation'),animation=dict(camera='Camera_animation',frames=81,fps=16,resolution=[576,320],duration_seconds=81/16,lens_mm=36,track=track))
(ROOT/'scene_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
print('BUILD_DONE',len(s.objects),'asset instances',len(assets),'asset types',len({a['id'] for a in assets}),flush=True)

