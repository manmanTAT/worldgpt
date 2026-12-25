"""Build a text-focused Chinese noodle shop, using shared scanned assets read-only."""
import os,sys,math,json,random,hashlib
from pathlib import Path
ROOT=Path(sys.argv[sys.argv.index('--')+1]).resolve();(ROOT/'scenes').mkdir(parents=True,exist_ok=True)
SOURCE=Path(__file__).resolve().parents[3]/'consistency/static'
os.environ['PILOT_ROOT']=str(ROOT);os.environ['PILOT_ASSETS']=os.environ.get('WORLDGPT_STATIC_ASSETS',str(SOURCE/'assets'))
sys.path.insert(0,str(SOURCE/'source/scripts'))
from pilot_lib import *
import pilot_lib as pl
R=random.Random(261102); s=reset();s.render.resolution_x=576;s.render.resolution_y=320
s.frame_start=1;s.frame_end=81;s.render.fps=16;s.render.fps_base=1.;s.view_settings.exposure=.4
assets=[]; texts=[]

def scanned(a,x,y,z=.16,yaw=0,width=None,height=None,scale=1,only=None,skip=None,exact=None):
    candidates=pl._load(a)['objs']
    if a=='painted_wooden_table':exact=['painted_wooden_table']
    if only:candidates=[o for o in candidates if any(t in o.name for t in only)]
    if skip:candidates=[o for o in candidates if not any(t in o.name for t in skip)]
    if exact:candidates=[o for o in candidates if o.name in exact]
    lo,hi=pl._bbox(candidates);dim=hi-lo
    if width:scale=width/dim.x
    if height:scale=height/dim.z
    obs=place(a,x,y,z,yaw,scale,name=a,only=only,skip=skip,exact=exact)
    assets.append(dict(id=a,source=str(SOURCE/'assets/ph/models'/a),location=[x,y,z],scale=scale,selected_objects=[o.name for o in candidates]))
    return obs

def rod(name,pts,r,mat):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.resolution_u=12;c.bevel_depth=r;c.bevel_resolution=3
    sp=c.splines.new('POLY');sp.points.add(len(pts)-1)
    for p,co in zip(sp.points,pts):p.co=(*co,1)
    ob=bpy.data.objects.new(name,c);s.collection.objects.link(ob);c.materials.append(mat);return ob

def cyl(name,loc,r,depth,mat,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=r,depth=depth,location=loc,rotation=rot)
    o=bpy.context.object;o.name=name;o.data.materials.append(mat)
    b=o.modifiers.new('soft machined edge','BEVEL');b.width=.003;b.segments=2
    return o

def face(name,cx,y,cz,w,h,mat):
    me=bpy.data.meshes.new(name);me.from_pydata([(cx-w/2,y,cz-h/2),(cx+w/2,y,cz-h/2),(cx+w/2,y,cz+h/2),(cx-w/2,y,cz+h/2)],[],[(0,1,2,3)])
    me.uv_layers.new()
    for loop,uv in zip(me.uv_layers.active.data,[(0,0),(1,0),(1,1),(0,1)]):loop.uv=uv
    ob=bpy.data.objects.new(name,me);s.collection.objects.link(ob);me.materials.append(mat);return ob

def writing_material(name,base,ink,rough=.8,wood=False):
    m=flat(name,base,rough).copy();m.name=name;nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    tex=nt.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(ROOT/'textures'/f'{name}_mask.png'));tex.image.colorspace_settings.name='Non-Color'
    uv=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(uv.outputs['UV'],tex.inputs[0])
    noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=7;noise.inputs['Detail'].default_value=4
    mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1,9 if wood else 1,1);nt.links.new(uv.outputs['UV'],mp.inputs[0]);nt.links.new(mp.outputs[0],noise.inputs[0])
    ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.18;ramp.color_ramp.elements[0].color=(*[v*.45 for v in base],1);ramp.color_ramp.elements[1].position=.83;ramp.color_ramp.elements[1].color=(*[v*1.4 for v in base],1);nt.links.new(noise.outputs['Fac'],ramp.inputs[0])
    mix=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(tex.outputs['Color'],mix.inputs[0]);nt.links.new(ramp.outputs[0],mix.inputs[1]);mix.inputs[2].default_value=(*ink,1);nt.links.new(mix.outputs[0],b.inputs['Base Color'])
    if wood:
        scan=nt.nodes.new('ShaderNodeTexImage');scan.image=bpy.data.images.load(str(next((AS/'acg/Wood066').glob('*_Color.jpg'))),check_existing=True);nt.links.new(uv.outputs['UV'],scan.inputs[0])
        tint=nt.nodes.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=.78;nt.links.new(ramp.outputs[0],tint.inputs[1]);nt.links.new(scan.outputs[0],tint.inputs[2]);nt.links.new(tint.outputs[0],mix.inputs[1])
    micro=nt.nodes.new('ShaderNodeTexNoise');micro.inputs['Scale'].default_value=360;micro.inputs['Detail'].default_value=2;nt.links.new(uv.outputs['UV'],micro.inputs[0])
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.24;bump.inputs['Distance'].default_value=.0008;nt.links.new(micro.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],b.inputs['Normal'])
    m['text_medium']='paint' if wood else 'chalk';return m

def sign(name,text,cx,y,cz,w,h,base,ink,frame=True,wood=False):
    mat=writing_material(name,base,ink,wood=wood)
    box(name+'_substrate',(cx-w/2-.014,y,cz-h/2-.014),(cx+w/2+.014,y+.035,cz+h/2+.014),timber,.007)
    o=face(name+'_painted_surface',cx,y-.001,cz,w,h,mat);o['transcription']=text;o['surface_only_text']=True
    texts.append(dict(id=name,text=text,object=o.name,width_m=w,height_m=h,medium='hand-painted oil paint' if wood else 'handwritten chalk'))
    if frame:
        for xx in [cx-w/2-.025,cx+w/2+.025]:box(name+'_frame',(xx-.022,y-.016,cz-h/2-.045),(xx+.022,y+.055,cz+h/2+.045),timber,.006)
        for zz in [cz-h/2-.025,cz+h/2+.025]:box(name+'_frame',(cx-w/2-.045,y-.016,zz-.022),(cx+w/2+.045,y+.055,zz+.022),timber,.006)
    return o

plaster=pbr('Plaster003',2.1,tint=(.71,.68,.56),bump=.7)
concrete=pbr('Concrete034',1.4,tint=(.66,.66,.61))
asphalt=pbr('Asphalt033',3.2,tint=(.58,.58,.57))
brick=pbr('Bricks106A',2.2,tint=(.46,.40,.34))
timber=pbr('Wood066',1.4,tint=(.44,.32,.21))
metal=pbr('Metal055A',1.2,tint=(.48,.48,.44),rough=.65)
wood=pbr('Wood094',1.8,tint=(.42,.39,.32))
green=flat('old petrol green enamel',(.055,.16,.135),.56)
dark=flat('window shadow',(.017,.023,.023),.85)
rubber=flat('cable rubber',(.014,.013,.011),.8)
steel=flat('used stainless steel',(.38,.41,.40),.27,.85)
grout=flat('dirty recessed tile grout',(.14,.17,.155),.95)

def weathered(m):
    nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');original=b.inputs['Base Color'].links[0].from_socket
    tc=nt.nodes.new('ShaderNodeTexCoord');mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(3.2,2.0,.22);nt.links.new(tc.outputs['Object'],mp.inputs[0])
    n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=1;n.inputs['Detail'].default_value=5;n.inputs['Roughness'].default_value=.8;nt.links.new(mp.outputs[0],n.inputs[0])
    ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.38;ramp.color_ramp.elements[0].color=(0,0,0,1);ramp.color_ramp.elements[1].position=.73;ramp.color_ramp.elements[1].color=(.56,.56,.56,1);nt.links.new(n.outputs['Fac'],ramp.inputs[0])
    sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Object'],sep.inputs[0]);h=nt.nodes.new('ShaderNodeMapRange');h.inputs['From Min'].default_value=.1;h.inputs['From Max'].default_value=2.;h.inputs['To Min'].default_value=1.0;h.inputs['To Max'].default_value=.28;nt.links.new(sep.outputs['Z'],h.inputs['Value'])
    mul=nt.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY';nt.links.new(ramp.outputs[0],mul.inputs[0]);nt.links.new(h.outputs[0],mul.inputs[1])
    mx=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(mul.outputs[0],mx.inputs[0]);nt.links.new(original,mx.inputs[1]);mx.inputs[2].default_value=(.115,.105,.071,1);nt.links.new(mx.outputs[0],b.inputs['Base Color'])
weathered(plaster);weathered(concrete)

# Full shell and interior, real dimensions in metres.
box('street',(-22,-20,-.2),(22,7,-.03),asphalt)
box('pavement foundation',(-12,-2.9,-.03),(12,1,.105),concrete)
for ix in range(-13,14):
 for iy in range(4):
    x=ix*.60;y=-2.88+iy*.72;z=.143+R.uniform(-.003,.003)
    box('worn sidewalk slab',(x+.007,y+.007,.105),(x+.593,y+.711,z),concrete,.008)
for i in range(-10,11):box('curbstone',(i*.8+.007,-3.04,-.02),(i*.8+.792,-2.88,.145),concrete,.012)
box('shop floor',(-3.1,-.08,.08),(3.1,3.5,.16),pbr('Tiles107',1.1,tint=(.7,.7,.62)))
wall('shop front',(-3.15,0),(3.15,0),6.5,.27,plaster,openings=[(.55,3.18,1.0,2.9),(3.70,5.62,.16,2.94)],z0=.15,frame=green)
box('left wall',(-3.30,-.02,.16),(-3.14,3.5,6.65),brick)
box('right wall',(3.14,-.02,.16),(3.32,3.5,6.65),brick)
box('rear wall',(-3.3,3.45,.16),(3.3,3.7,6.65),plaster)
box('interior ceiling',(-3.3,.13,3.02),(3.3,3.7,3.14),plaster)
# Neighbouring walls avoid an isolated stage-like facade.
neighbour_plaster=pbr('PaintedPlaster017',2.3,tint=(.58,.55,.45));weathered(neighbour_plaster)
box('neighbour left',(-9,.05,0),(-3.32,4,7.4),neighbour_plaster)
box('neighbour right',(3.33,.08,0),(9,4,7.1),pbr('Plaster004',2.8,tint=(.67,.60,.48)))
# Tiled wainscot with true joints; naturally imperfect glaze colours.
tilemats=[flat('aged green tile '+str(i),(.17+i*.006,.235+i*.005,.20+i*.005),.31+i*.025) for i in range(6)]
for a,b in [(-3.14,.54),(2.50,3.14)]:
 box('tile bedding',(a,-.153,.16),(b,-.139,.93),grout)
 for row in range(5):
  x=a
  while x<b-.03:
   width=min(.298,b-x-.004)
   if width>0:box('glazed wall tile',(x+.003,-.167,.17+row*.151),(x+width,-.152,.315+row*.151),R.choice(tilemats),.002)
   x+=.302
# Windows with timber mullions and actual interior behind glass.
glass=flat('dusty window glass',(.71,.78,.73),.07);pr=next(n for n in glass.node_tree.nodes if n.type=='BSDF_PRINCIPLED');pr.inputs['Transmission Weight'].default_value=.94;pr.inputs['IOR'].default_value=1.46
box('window glass',(-2.57,-.018,1.04),(-.01,.001,2.86),glass)
for x in [-2.59,-1.31,-.01]:box('window mullion',(x-.026,-.2,.98),(x+.026,-.10,2.91),green,.005)
box('window crossbar',(-2.62,-.20,2.14),(.02,-.10,2.19),green,.005)
box('projecting sill',(-2.69,-.32,.965),(.06,.06,1.02),concrete,.012)
box('door threshold',(.51,-.25,.14),(2.53,.21,.20),concrete,.016)
# Open door set inward along the right jamb.
box('open door leaf',(2.41,.18,.20),(2.48,1.72,2.91),green,.008)
for z in [.4,1.1,1.8,2.5]:box('door inset panel',(2.398,.32,z),(2.412,1.57,z+.24),wood,.005)
rod('door handle',[(2.37,.43,1.25),(2.33,.43,1.25),(2.33,.43,1.48),(2.37,.43,1.48)],.014,steel)

# Main lettering and physical supports.
sign('shop_sign','老李面馆',0,-.25,3.65,5.35,1.136,(.19,.038,.021),(.79,.66,.40),wood=True)
for x in [-2.52,2.52]:
 for z in [3.19,4.11]:cyl('rusted sign screw',(x,-.273,z),.012,.012,metal,(math.pi/2,0,0))
sign('handmade','手工',2.88,-.23,1.98,.35,.90,(.23,.04,.021),(.78,.64,.40),wood=True)
# An A-frame chalkboard below the window, with rear feet and hinge.
sign('menu','今日\n牛肉面 18元\n鸡蛋面 12元\n加蛋 2元',-1.0,-1.17,1.22,.98,1.372,(.019,.034,.027),(.76,.79,.71))
for x in [-1.54,-.46]:
 rod('blackboard front leg',[(x,-1.15,.15),(x,-1.15,2.02)],.024,timber)
 rod('blackboard back leg',[(x,-.50,.15),(x,-1.08,1.99)],.025,timber)
 rod('blackboard spreader',[(x,-1.15,.65),(x,-.68,.65)],.008,metal)
box('chalk ledge',(-1.54,-1.25,.47),(-.45,-1.15,.50),timber,.006)
chalk=flat('chalk stick',(.72,.73,.68),.99);rod('half used chalk',[(-.62,-1.22,.514),(-.56,-1.22,.514)],.006,chalk)

# Shallow corrugated rain hood; geometry corrugations are retained in clay.
verts=[];faces=[]
for i in range(241):
 x=-3.26+i*6.52/240
 for y in [-.85,.22]:verts.append((x,y,4.36+(y+.85)*.12+.015*math.sin(i*math.pi/2)))
for i in range(240):faces.append((i*2,i*2+1,i*2+3,i*2+2))
me=bpy.data.meshes.new('corrugated rain hood');me.from_pydata(verts,[],faces);ob=bpy.data.objects.new('corrugated rain hood',me);s.collection.objects.link(ob);me.materials.append(metal)
sol=ob.modifiers.new('sheet thickness','SOLIDIFY');sol.thickness=.002
for x in [-2.9,0,2.9]:rod('hood brace',[(x,-.1,3.99),(x,-.75,4.32),(x,.02,4.46)],.018,metal)
rod('gutter',[(-3.27,-.86,4.32),(3.22,-.86,4.32),(3.34,-.6,4.28),(3.37,-.3,3.9),(3.37,-.3,.24)],.046,metal)
for z in [.4,1.7,2.9,4.0]:box('pipe clamp',(3.30,-.36,z),(3.43,-.26,z+.035),steel,.005)
# Upper-storey windows and ageing domestic details.
for x in [-1.65,1.53]:
 box('upper window recess',(x-.69,-.146,4.84),(x+.69,-.136,6.09),dark)
 for dx in [-.72,0,.72]:box('upper window frame',(x+dx-.025,-.21,4.79),(x+dx+.025,-.135,6.13),green,.004)
 for z in [4.80,5.40,6.10]:box('upper frame rail',(x-.73,-.21,z),(x+.73,-.135,z+.04),green,.004)
 for dx in [-.36,.36]:
  face('upper glass',x+dx,-.16,5.47,.65,1.19,glass)
  for zz in [4.95+j*.09 for j in range(12)]:box('blind slat',(x+dx-.31,-.149,zz),(x+dx+.31,-.13,zz+.065),wood,.002)
 box('upper sill',(x-.80,-.31,4.75),(x+.80,.03,4.81),concrete,.007)
scanned('exterior_aircon_unit',3.98,-.25,3.10,width=.88,skip=['rusted'])
rod('air conditioner drain',[(4.17,-.20,3.10),(4.21,-.23,2.8),(4.30,-.23,.2)],.014,green)
for k in range(3):
 pts=[(-5+i*.22,-.21-k*.045,4.68+.12*k-.20*math.sin(i/46*math.pi)) for i in range(47)]
 rod('sagging utility wire',pts,.008, rubber)

# Scanned objects for grounded imperfections and believable microgeometry.
scanned('painted_wooden_table',-1.04,1.15,.16,height=.74)
scanned('painted_wooden_stool',-.10,1.55,.16,height=.46,yaw=18)
scanned('painted_wooden_stool',-2.08,.82,.16,height=.46,yaw=-14)
scanned('plastic_monobloc_chair_01',2.74,-.83,.147,height=.79,yaw=-26)
scanned('pot_enamel_01',1.02,2.15,1.00,width=.43)
scanned('vintage_electric_kettle',1.94,2.12,1.00,height=.28,yaw=20)
scanned('wooden_bowl_01',1.45,2.00,1.00,width=.20)
box('kitchen worktop',(.50,1.75,.95),(2.50,2.45,1.00),steel,.014)
for x in [.57,2.43]:
 for y in [1.83,2.38]:rod('worktop leg',[(x,y,.16),(x,y,.96)],.024,steel)
# Plain slatted crates avoid the printed brand lettering present on the library
# plastic crate scan. All legible scene lettering remains hand-authored.
for idx,(cx,cy,z) in enumerate([(-2.70,-.58,.147),(-2.68,-.57,.492)]):
 for xx in [-.245,.245]:
  for yy in [-.19,.19]:box('crate corner post',(cx+xx-.016,cy+yy-.016,z),(cx+xx+.016,cy+yy+.016,z+.34),timber,.003)
 for row in range(3):
  zz=z+.025+row*.103
  for yy in [-.20,.20]:box('crate long slat',(cx-.26,cy+yy-.009,zz),(cx+.26,cy+yy+.009,zz+.074),wood,.004)
  for xx in [-.26,.26]:box('crate short slat',(cx+xx-.009,cy-.195,zz),(cx+xx+.009,cy+.195,zz+.074),wood,.004)
 for j in range(5):box('crate base slat',(cx-.25+j*.102,cy-.195,z+.006),(cx-.16+j*.102,cy+.195,z+.025),wood,.003)
 for xx in [-.235,.235]:
  for row in range(3):cyl('crate nail',(cx+xx,cy-.212,z+.06+row*.103),.003,.003,metal,(math.pi/2,0,0))
scanned('planter_pot_clay',3.65,-1.38,.147,height=.34)
scanned('shrub_03',3.65,-1.38,.43,height=.75,only=['_a_'])
scanned('metal_trash_can',-7.25,-.49,.147,height=.62,only=['rust'])
scanned('broom',-3.03,-.35,.15,height=1.27) if (AS/'ph/models/broom').exists() else None
scanned('plastic_thermos',.08,-.50,1.02,height=.35)
box('self service shelf',(-.20,-.68,.96),(.39,-.22,1.02),timber,.007)
sign('self_service','自取',.12,-.215,1.37,.30,.1875,(.037,.042,.033),(.75,.77,.67),frame=False)
for x in [-.12,.30]:rod('shelf bracket',[(x,-.21,.77),(x,-.57,.95),(x,-.21,.95)],.009,metal)
# A closed neighbouring shop shutter, inset into a weathered surround.
box('neighbour shutter frame',(-6.6,-.12,.17),(-3.65,-.02,3.0),metal,.008)
shutter=pbr('Metal063',1.7,tint=(.43,.47,.43),rough=.76)
for i in range(33):box('rolling shutter slat',(-6.51,-.145,.20+i*.082),(-3.74,-.095,.274+i*.082),shutter,.007)
rod('shutter handle',[(-5.34,-.18,.52),(-5.34,-.21,.52),(-5.05,-.21,.52),(-5.05,-.18,.52)],.012,metal)
sign('repair_sign','修车',-5.15,-.16,3.38,2.12,.813,(.085,.12,.10),(.76,.66,.45),wood=True)
# The neighbouring shop is a full facade: window reveals, lintels, plinth,
# an older rain hood and exposed masonry repairs give the left side structure.
neighbor_frame=pbr('Wood094',1.1,tint=(.25,.24,.18))
for x in [-5.10,-7.75]:
 box('neighbour upper reveal',(x-.68,-.055,4.80),(x+.68,.052,6.27),dark,.008)
 for dx in [-.71,0,.71]:box('neighbour window stile',(x+dx-.027,-.13,4.76),(x+dx+.027,.04,6.32),neighbor_frame,.005)
 for z in [4.76,5.31,6.29]:box('neighbour window rail',(x-.73,-.13,z),(x+.73,.04,z+.046),neighbor_frame,.005)
 for dx in [-.35,.35]:
  face('neighbour window glass',x+dx,-.085,5.52,.64,1.41,glass)
  curtain=box('faded curtain',(x+dx-.31,-.06,4.88),(x+dx+.31,-.045,6.20),pbr('Fabric026',.7,tint=(.40,.34,.24)))
 box('neighbour deep sill',(x-.82,-.26,4.70),(x+.82,.08,4.77),concrete,.014)
 box('neighbour window lintel',(x-.80,-.08,6.33),(x+.80,.09,6.44),concrete,.012)
box('neighbour floor band',(-9,-.04,4.18),(-3.32,.12,4.29),concrete,.009)
box('neighbour cornice',(-9,-.14,6.95),(-3.32,.18,7.11),concrete,.015)
box('party wall pier',(-3.52,-.08,.16),(-3.33,.15,6.92),brick,.008)
for x in [-6.70,-3.59]:box('shutter masonry jamb',(x-.08,-.05,.16),(x+.08,.10,3.86),concrete,.01)
box('repair rain hood',(-6.77,-.63,3.90),(-3.48,.08,3.94),metal,.008)
for x in [-6.50,-3.76]:rod('repair hood bracket',[(x,.02,3.55),(x,-.57,3.9),(x,.02,3.9)],.015,metal)
rod('old repair shop downpipe',[(-6.94,-.14,6.9),(-6.94,-.14,4.1),(-6.86,-.18,3.85),(-6.86,-.18,.24)],.037,metal)
for z in [.65,2.2,4.8,6.4]:box('old pipe strap',(-7.00,-.19,z),(-6.88,-.09,z+.03),metal,.003)
scanned('old_tyre',-5.94,-.51,.147,width=.55,yaw=11)
# Irregular areas of exposed old masonry; these are shallow surface repairs,
# not randomly scattered floating props.
for i,(x,z,w,h) in enumerate([(-3.77,4.56,.23,.18),(-6.53,.50,.25,.23),(-4.16,6.60,.36,.13),(-7.14,3.10,.30,.23)]):
 verts=[(x-w,.043,z-h),(x-w*.76,.041,z+h*.65),(x-w*.15,.042,z+h),(x+w*.77,.041,z+h*.72),(x+w,.043,z-h*.31),(x+w*.23,.042,z-h)]
 me=bpy.data.meshes.new('broken plaster outline');me.from_pydata(verts,[],[tuple(range(6))]);o=bpy.data.objects.new('exposed masonry patch',me);s.collection.objects.link(o);me.materials.append(brick);o['surface_decal']=True
# Thin procedural runoff decals, attached to sill edges. Hidden in strict clay.
stain=bpy.data.materials.new('rain runoff at sill');stain.use_nodes=True;nt=stain.node_tree;b=nt.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(.035,.031,.019,1);b.inputs['Roughness'].default_value=1
uv=nt.nodes.new('ShaderNodeTexCoord');mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(6,.6,1);nt.links.new(uv.outputs['UV'],mp.inputs[0]);n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=4;n.inputs['Detail'].default_value=3;nt.links.new(mp.outputs[0],n.inputs[0])
ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.45;ramp.color_ramp.elements[0].color=(0,0,0,1);ramp.color_ramp.elements[1].position=.72;ramp.color_ramp.elements[1].color=(.44,.44,.44,1);nt.links.new(n.outputs['Fac'],ramp.inputs[0]);sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(uv.outputs['UV'],sep.inputs[0]);mul=nt.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY';nt.links.new(ramp.outputs[0],mul.inputs[0]);nt.links.new(sep.outputs['Y'],mul.inputs[1]);nt.links.new(mul.outputs[0],b.inputs['Alpha'])
for x in [-5.1,-7.75]:
 o=face('rain marks below neighbour sill',x,.039,4.40,1.58,.58,stain);o['surface_decal']=True
scanned('utility_box_02',4.95,-.22,.16,height=.85)
# A few small discarded paper scraps with curled edges.
paper=pbr('Paper005',.3,tint=(.52,.48,.35))
for i in range(8):
 x=R.uniform(-4.1,4.4);y=R.uniform(-2.8,-1.8);z=.151;w=R.uniform(.025,.065)
 me=bpy.data.meshes.new('curled scrap');me.from_pydata([(x-w,y-.02,z),(x+w,y-.027,z+.003),(x+w*.6,y+.035,z+.012),(x-w*.8,y+.028,z+.002)],[],[(0,1,2,3)]);o=bpy.data.objects.new('paper litter',me);s.collection.objects.link(o);me.materials.append(paper)
# Small fasteners and wall repairs, with physical edge thickness.
for x,z in [(-2.85,2.6),(2.76,2.6)]:cyl('wall fastener',(x,-.17,z),.01,.02,metal,(math.pi/2,0,0))
# Dust, chips and irregular shallow mortar patches at the foot of the facade.
chipmat=pbr('Concrete030',.8,tint=(.51,.50,.40))
for i in range(23):
 x=R.uniform(-3.1,3.1)
 if .48<x<2.52:continue
 z=R.uniform(.17,.38);w=R.uniform(.025,.14);h=R.uniform(.01,.045)
 pts=[(x-w,-.171,z),(x-w*.7,-.172,z+h),(x+w*.4,-.171,z+h*.72),(x+w,-.172,z-h*.4),(x,-.171,z-h)]
 me=bpy.data.meshes.new('tile chip');me.from_pydata(pts,[],[(0,1,2,3,4)]);ob=bpy.data.objects.new('chipped glaze',me);s.collection.objects.link(ob);me.materials.append(chipmat);ob['surface_decal']=True
# A drain at the curb.
box('drain recess',(1.6,-2.86,.145),(2.18,-2.50,.15),dark)
for i in range(12):box('drain grate',(1.61+i*.047,-2.85,.150),(1.625+i*.047,-2.51,.159),metal,.003)

# Functional prop groups from the scanned library, independently sized.
# Seating and a used table outside the noodle shop; the doorway stays clear.
table_z=.147;table_height=.73;table_top=table_z+table_height
scanned('round_wooden_table_01',1.63,-1.70,table_z,height=table_height)
scanned('folding_wooden_stool',.89,-2.10,.147,height=.43,yaw=15)
scanned('painted_wooden_stool',2.39,-2.12,.147,height=.45,yaw=-21)
scanned('tea_set_01',1.82,-1.52,table_top,scale=1.,exact=['tea_set_01_teapot_01','tea_set_01_teapot_01_lid'])
scanned('tea_set_01',1.30,-1.48,table_top,scale=1.,exact=['tea_set_01_cup_small_01'])
scanned('tea_set_01',1.94,-1.92,table_top,scale=1.,exact=['tea_set_01_cup_small_02'])
ceramic=flat('warm off-white ceramic',(.70,.70,.61),.22)
blue=flat('blue ceramic rim',(.025,.08,.15),.22)
def bowl(cx,cy,z,r=.105):
 # Revolved inner and outer profile: open vessel with real wall thickness.
 profile=[(.044,0),(.047,.009),(.063,.015),(.09,.055),(r,.079),(r-.005,.079),(.085,.052),(.057,.019),(.033,.016),(0,.016)]
 verts=[];faces=[]
 for rad,zz in profile:
  for i in range(48):
   a=2*math.pi*i/48;verts.append((cx+rad*math.cos(a),cy+rad*math.sin(a),z+zz))
 for j in range(len(profile)-1):
  for i in range(48):faces.append((j*48+i,j*48+(i+1)%48,(j+1)*48+(i+1)%48,(j+1)*48+i))
 me=bpy.data.meshes.new('ceramic noodle bowl');me.from_pydata(verts,[],faces);ob=bpy.data.objects.new('ceramic noodle bowl',me);s.collection.objects.link(ob);me.materials.append(ceramic);me.materials.append(blue)
 for p in me.polygons:p.use_smooth=True;p.material_index=1 if p.index//48==4 else 0
 return ob
bowl(1.34,-1.88,table_top)
for dy in [-.016,.016]:rod('used chopsticks',[(1.20,-1.9+dy,table_top+.083),(1.49,-1.88+dy,table_top+.083)],.0028,timber)
# Cup of chopsticks beside the thermos, and a small dish rack on the back wall.
cyl('bamboo chopstick holder',(.28,-.47,1.085),.042,.13,timber)
for i in range(13):
 a=R.random()*math.tau;rr=R.uniform(.005,.032);x=.28+rr*math.cos(a);y=-.47+rr*math.sin(a)
 rod('spare chopstick',[(x,y,1.04),(x+R.uniform(-.025,.025),y+R.uniform(-.025,.025),1.27+R.uniform(-.02,.03))],.0025,timber)
scanned('painted_wooden_shelves',2.66,2.94,.16,height=1.78,yaw=180)
for z in [1.47,1.88]:
 box('wall crockery shelf',(.53,2.99,z),(2.33,3.34,z+.035),timber,.006)
 for x in [.65,2.20]:rod('crockery shelf bracket',[(x,3.34,z-.21),(x,3.02,z),(x,3.34,z)],.008,metal)
 for x in [.78,1.13,1.48,1.83]:
  for j in range(3):bowl(x,3.14,z+.036+j*.023,r=.10)
scanned('wooden_cutting_board',.69,2.01,1.002,width=.32,yaw=-12)
scanned('wooden_spoon',2.22,1.95,1.002,scale=.85,yaw=22)
scanned('wicker_basket_01',1.74,2.98,.17,width=.47)
for i in range(7):scanned('yellow_onion',1.62+(i%3)*.09,2.91+(i//3)*.075,.205+(.035 if i>5 else 0),height=.08,yaw=R.randrange(360))
# A preparation basket atop the plain crates.
scanned('wicker_basket_01',-2.67,-.57,.835,width=.42,yaw=8)
for i in range(8):scanned('yellow_onion',-2.81+(i%4)*.082,-.64+(i//4)*.10,.87,height=R.uniform(.065,.083),yaw=R.randrange(360))
# Leaned cleaning tools and richer plants, away from the menu.
scanned('plastic_broom',3.03,-.39,.147,height=1.2,yaw=-12)
scanned('dustpan',3.16,-.79,.147,width=.25,yaw=16)
scanned('planter_pot_clay',4.33,-.92,.147,height=.37)
scanned('fern_02',4.33,-.92,.49,width=.75,exact=['fern_02_b'])
scanned('potted_plant_04',-2.20,-.20,4.82,height=.30)
scanned('potted_plant_04',2.11,-.20,4.82,height=.26)
# Repair shop tools, mobile bench and used parts.
cart=scanned('tool_cart',-4.75,-.75,.147,width=.95,yaw=0)
cart_top=max((o.matrix_world@Vector(c)).z for o in cart for c in o.bound_box)
def support_height(x,y,z):
 bpy.context.view_layer.update();hit,loc,*_=s.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((x,y,z+.03)),Vector((0,0,-1)),distance=z)
 if not hit:raise RuntimeError('Missing supporting surface')
 return loc.z
scanned('metal_toolbox',-4.52,-.73,support_height(-4.52,-.73,cart_top)+.002,width=.30,yaw=-7)
scanned('combination_wrench',-5.02,-.85,support_height(-5.02,-.85,cart_top)+.002,scale=.75,yaw=30)
scanned('tire_pump',-3.66,-.74,.147,height=.59,yaw=8)
scanned('rusted_wheel_rim_01',-5.64,-.31,.147,width=.43,yaw=-8)
scanned('hand_truck',-6.48,-.55,.147,height=1.15,yaw=12)
scanned('folding_wooden_stool',-4.16,-1.64,.147,height=.40,yaw=-25)
for i in range(3):
 pts=[(-3.79+(.22+i*.014)*math.cos(t),-1.19+(.13+i*.012)*math.sin(t),.158+i*.008) for t in [j*math.tau/64 for j in range(65)]]
 rod('coiled air hose',pts,.009,rubber)
rod('pump hose lead',[(-3.68,-.77,.24),(-3.70,-.90,.17),(-3.80,-1.08,.16)],.009,rubber)
# A shallow, faded canvas sunshade with real ribs and a slightly uneven hem.
canvas_a=pbr('Fabric026',.65,tint=(.42,.47,.35),rough=.94)
canvas_b=pbr('Fabric026',.65,tint=(.73,.66,.49),rough=.94)
for fabric,col in [(canvas_a,(.14,.22,.16)),(canvas_b,(.65,.57,.40))]:
 nt=fabric.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=45;n.inputs['Detail'].default_value=2
 mx=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(n.outputs['Fac'],mx.inputs[0]);mx.inputs[1].default_value=(*[v*.75 for v in col],1);mx.inputs[2].default_value=(*col,1);nt.links.new(mx.outputs[0],b.inputs['Base Color'])
for i in range(32):
 x0=-2.80+i*.175;x1=x0+.175
 verts=[]
 for x in [x0,x1]:
  for j in range(9):
   t=j/8;verts.append((x,-.18-.80*t,3.08-.16*t-.028*math.sin(math.pi*t)))
 faces=[(j,j+1,10+j,9+j) for j in range(8)]
 me=bpy.data.meshes.new('awning canvas');me.from_pydata(verts,[],faces);o=bpy.data.objects.new('faded striped canvas awning',me);s.collection.objects.link(o);me.materials.append(canvas_a if i%4<2 else canvas_b)
 so=o.modifiers.new('cloth thickness','SOLIDIFY');so.thickness=.002
 box('canvas valance',(x0,-.987,2.84+.009*math.sin(i)),(x1,-.978,2.925),canvas_a if i%4<2 else canvas_b,.002)
for x in [-2.8,0,2.8]:rod('awning rib',[(x,-.15,3.08),(x,-.98,2.92)],.011,metal)
rod('awning front rail',[(-2.83,-.99,2.923),(2.83,-.99,2.923)],.012,metal)

world_hdri('shanghai_bund',.7,120)
# Large soft sky portal and warm kitchen light, physically placed.
light('AREA',(0,1.6,2.86),38,(1,.82,.63),size=1.2,name='kitchen ceiling lamp')
bulb=flat('warm opal bulb',(.8,.69,.46),.3,emit=(1,.74,.42),strength=2)
cyl('ceiling lamp diffuser',(0,1.6,2.91),.16,.03,bulb)
cam_specs=[('overview',(6.2,-11.8,3.9),(0,-.05,2.55),48),('front',(.3,-10.8,3.0),(0,-.1,2.4),46),('lettering_detail',(-3.6,-5.2,2.5),(-1.0,-.45,1.45),52)]
for name,loc,target,lens in cam_specs:
 ob=bpy.data.objects.new(name,bpy.data.cameras.new(name));s.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler();ob.data.lens=lens;ob.data.clip_start=.05;ob.data.clip_end=120
cam=bpy.data.objects.new('Camera_animation',bpy.data.cameras.new('Camera_animation'));s.collection.objects.link(cam);cam.data.lens=40;cam.data.sensor_width=36;cam.data.clip_start=.05;cam.data.clip_end=120;cam.rotation_mode='QUATERNION'
camera_track=[]
for f in range(1,82):
 u=(f-1)/80;u=u*u*(3-2*u)
 loc=Vector((3.5,-12.6,2.85)).lerp(Vector((.35,-11.8,2.65)),u);target=Vector((-1.25,-.1,2.10)).lerp(Vector((-1.05,-.25,2.08)),u)
 cam.location=loc;cam.rotation_quaternion=(target-loc).to_track_quat('-Z','Y');cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f)
 camera_track.append(dict(frame=f,location=list(loc),target=list(target),quaternion=list(cam.rotation_quaternion)))
s.camera=cam;s.frame_set(1);s.cycles.samples=96;s.cycles.use_denoising=True;s.cycles.max_bounces=10
s['project']='Text-first realism pilot: Lao Li noodle shop';s['white_policy']='Strict diffuse clay. No painted/chalk text, colour, normal or roughness maps.'
for im in bpy.data.images:
 if im.filepath:im.filepath=bpy.path.abspath(im.filepath,library=im.library)
# Make the sample self-contained; library source remains untouched.
bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
missing=[im.filepath for im in bpy.data.images if im.source=='FILE' and not im.packed_file and not Path(im.filepath).exists()]
if missing:
 for o in s.objects:
  for slot in o.material_slots:
   m=slot.material
   if m and m.use_nodes:
    for n in m.node_tree.nodes:
     if n.type=='TEX_IMAGE' and n.image and n.image.filepath in missing:print('MISSING_REFERENCE',o.name,m.name,n.image.filepath,flush=True)
 raise RuntimeError('Missing active image assets: '+repr(missing))
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'scenes/noodle_shop_textured.blend'),compress=True)
manifest=dict(scene='noodle_shop_rich_v2',seed=261102,units='metres',text=texts,assets=assets,cameras=[dict(name=n,location=l,target=t,lens_mm=f) for n,l,t,f in cam_specs],animation=dict(camera='Camera_animation',frames=81,fps=16,resolution=[576,320],duration_seconds=81/16,track=camera_track),reference_helpers=str(SOURCE/'scripts/pilot_lib.py'),white_policy=s['white_policy'],objects=len(s.objects))
(ROOT/'scene_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
print('BUILD_DONE',len(s.objects),flush=True)
