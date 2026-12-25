"""Independent small-restaurant kitchen: new geometry/layout, raw scanned props only.
Blender entry point. This file does not import or execute any previous scene recipe.
"""
import bpy,math,json,random,sys,time,hashlib,os
from pathlib import Path
from mathutils import Vector,Matrix
args=sys.argv[sys.argv.index('--')+1:];OUT=Path(args[0]);OUT.mkdir(parents=True,exist_ok=True)
AS=Path(os.environ.get('WORLDGPT_STATIC_ASSETS',str(Path(__file__).resolve().parents[3]/'consistency/static/assets')));R=random.Random(261103)
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.engine='CYCLES'
s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
s.render.resolution_x=576;s.render.resolution_y=320;s.render.resolution_percentage=100
s.render.fps=16;s.render.fps_base=1;s.frame_start=1;s.frame_end=81
s.view_settings.view_transform='AgX';s.view_settings.exposure=0
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.threads_mode='FIXED';s.render.threads=8;s.render.use_persistent_data=True
s.cycles.samples=96;s.cycles.use_denoising=True;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.015
s.cycles.max_bounces=10;s.cycles.seed=261103;s.cycles.use_animated_seed=False
s.render.use_motion_blur=False;s.render.film_transparent=False
assets=[];contacts=[];text_zones=[]

def simple(name,col,rough=.6,metal=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    return m
def scanned_material(name,asset,metres,tint=None):
    m=simple(name,(.5,.5,.5));nt=m.node_tree;b=nt.nodes.get('Principled BSDF')
    tc=nt.nodes.new('ShaderNodeTexCoord');mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1/metres,)*3;nt.links.new(tc.outputs['Object'],mp.inputs[0])
    for channel,socket in [('Color','Base Color'),('Roughness','Roughness'),('Metalness','Metallic')]:
        paths=list((AS/'acg'/asset).glob('*_'+channel+'.jpg'))
        if not paths:continue
        t=nt.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(paths[0]),check_existing=True);t.projection='BOX';t.projection_blend=.18
        if channel!='Color':t.image.colorspace_settings.name='Non-Color'
        nt.links.new(mp.outputs[0],t.inputs[0]);source=t.outputs[0]
        if channel=='Color' and tint:
            mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[2].default_value=(*tint,1);nt.links.new(source,mix.inputs[1]);source=mix.outputs[0]
        nt.links.new(source,b.inputs[socket])
    paths=list((AS/'acg'/asset).glob('*_Displacement.jpg'))
    if paths:
        t=nt.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(paths[0]),check_existing=True);t.image.colorspace_settings.name='Non-Color';t.projection='BOX';nt.links.new(mp.outputs[0],t.inputs[0])
        bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.002;bump.inputs['Strength'].default_value=.35;nt.links.new(t.outputs[0],bump.inputs['Height']);nt.links.new(bump.outputs[0],b.inputs['Normal'])
    return m
steel=simple('Brushed stainless with wiping marks',(.48,.51,.53),.3,.92)
nt=steel.node_tree;b=nt.nodes.get('Principled BSDF');tc=nt.nodes.new('ShaderNodeTexCoord');mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(7,95,3);nt.links.new(tc.outputs['Object'],mp.inputs[0])
noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=18;noise.inputs['Detail'].default_value=2;nt.links.new(mp.outputs[0],noise.inputs[0])
rr=nt.nodes.new('ShaderNodeMapRange');rr.inputs['To Min'].default_value=.19;rr.inputs['To Max'].default_value=.44;nt.links.new(noise.outputs[0],rr.inputs[0]);nt.links.new(rr.outputs[0],b.inputs['Roughness'])
smear=nt.nodes.new('ShaderNodeTexNoise');smear.inputs['Scale'].default_value=4.8;smear.inputs['Detail'].default_value=3;nt.links.new(tc.outputs['Object'],smear.inputs[0])
smix=nt.nodes.new('ShaderNodeMixRGB');smix.inputs[1].default_value=(.29,.32,.33,1);smix.inputs[2].default_value=(.49,.51,.52,1);nt.links.new(smear.outputs[0],smix.inputs[0]);nt.links.new(smix.outputs[0],b.inputs['Base Color'])
scratch=nt.nodes.new('ShaderNodeBump');scratch.inputs['Strength'].default_value=.10;scratch.inputs['Distance'].default_value=.00007;nt.links.new(noise.outputs[0],scratch.inputs['Height']);nt.links.new(scratch.outputs[0],b.inputs['Normal'])
anisotropy=b.inputs.get('Anisotropic')
if anisotropy is not None:anisotropy.default_value=.32
darksteel=simple('Blackened cast iron',(.027,.031,.029),.66,.75)
black=simple('Dark rubber seals',(.014,.018,.017),.83)
grout=scanned_material('Grey cement grout','Concrete030',1.1,(.55,.55,.5))
plaster=scanned_material('Painted warm plaster','Plaster003',2.0,(.82,.79,.70))
wood=scanned_material('Oiled utility wood','Wood066',1.2,(.63,.50,.35))
floor=scanned_material('Non-slip floor stone','Concrete042A',.8,(.37,.39,.36))
ceramic=[simple('Glazed off-white tile %d'%i,(.58+i*.013,.61+i*.012,.57+i*.014),.25+i*.02) for i in range(5)]
red=simple('Dark red valve paint',(.24,.032,.018),.42,.3)
paper=simple('Unprinted order slip',(.70,.67,.55),.85)

def cube(name,lo,hi,mat,bevel=.003):
    bpy.ops.mesh.primitive_cube_add(size=1,location=tuple((a+b)/2 for a,b in zip(lo,hi)))
    o=bpy.context.object;o.name=name;o.dimensions=tuple(b-a for a,b in zip(lo,hi));bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if mat:o.data.materials.append(mat)
    if bevel:
        m=o.modifiers.new('Fabrication edge radius','BEVEL');m.width=bevel;m.segments=3
        o.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL')
    return o
def tube(name,points,r,mat):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=2;cu.bevel_depth=r;cu.bevel_resolution=3
    sp=cu.splines.new('POLY');sp.points.add(len(points)-1)
    for p,co in zip(sp.points,points):p.co=(*co,1)
    o=bpy.data.objects.new(name,cu);s.collection.objects.link(o);cu.materials.append(mat);return o
def cylinder(name,loc,r,h,mat,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40,radius=r,depth=h,location=loc,rotation=rot);o=bpy.context.object;o.name=name;o.data.materials.append(mat)
    m=o.modifiers.new('Rounded rim','BEVEL');m.width=.002;m.segments=2
    for p in o.data.polygons:p.use_smooth=True
    return o
def mesh(name,verts,faces,mat,solid=None):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(name,me);s.collection.objects.link(o);me.materials.append(mat)
    if solid:o.modifiers.new('Sheet thickness','SOLIDIFY').thickness=solid
    return o
def vessel(name,x,y,z,r,h,mat):
    # Open pot/wok, with actual interior: no opaque cylinder lid masquerading as a bowl.
    n=64;rings=[(.46*r,0),(.75*r,.18*h),(.94*r,.65*h),(r,h),(r-.008,h),(.91*r,.65*h),(.71*r,.2*h),(.40*r,.014)]
    vv=[(x+rr*math.cos(i*math.tau/n),y+rr*math.sin(i*math.tau/n),z+zz) for rr,zz in rings for i in range(n)]
    ff=[]
    for j in range(len(rings)-1):
        for i in range(n):a=j*n+i;bb=j*n+(i+1)%n;ff.append((a,bb,bb+n,a+n))
    ff.append(tuple(range((len(rings)-1)*n,len(rings)*n)))
    o=mesh(name,vv,ff,mat)
    for p in o.data.polygons:p.use_smooth=True
    return o

library={}
def source_matrix(o):
    return source_matrix(o.parent)@o.matrix_parent_inverse@o.matrix_basis if o.parent else o.matrix_basis.copy()
def prop(aid,x,y,z,scale=1,yaw=0,max_size=None,flat=False):
    if aid not in library:
        f=next((AS/'ph/models'/aid).glob('*.blend'))
        with bpy.data.libraries.load(str(f),link=False) as (src,dst):dst.objects=list(src.objects)
        library[aid]=[o for o in dst.objects if o and o.type=='MESH' and not o.name.startswith(('wdg_','Sphere_stash')) and '_LOD1' not in o.name and '_LOD2' not in o.name]
    objects=library[aid];rot=Matrix.Rotation(math.radians(yaw),4,'Z')
    corners=[source_matrix(o)@Vector(c) for o in objects for c in o.bound_box]
    dims=[max(v[i] for v in corners)-min(v[i] for v in corners) for i in range(3)]
    if flat:
        thin=min(range(3),key=lambda i:dims[i]);rot=rot@(Matrix.Rotation(math.pi/2,4,'Y') if thin==0 else Matrix.Rotation(math.pi/2,4,'X') if thin==1 else Matrix.Identity(4))
    corners=[rot@v for v in corners];lo=Vector(tuple(min(v[i] for v in corners) for i in range(3)));hi=Vector(tuple(max(v[i] for v in corners) for i in range(3)))
    if max_size:scale=max_size/max(hi-lo)
    center=(lo+hi)/2;T=Matrix.Translation((x,y,z))@Matrix.Scale(scale,4)@Matrix.Translation((-center.x,-center.y,-lo.z))@rot
    placed=[]
    for source in objects:
        o=source.copy();o.parent=None;o.matrix_world=T@source_matrix(source);o.name=aid+'_%03d'%len(s.objects);s.collection.objects.link(o);placed.append(o)
    assets.append({'id':aid,'location':[x,y,z],'scale':scale,'yaw_deg':yaw,'source':str(AS/'ph/models'/aid),'bounding_size_m':list((hi-lo)*scale)})
    contacts.append({'asset':aid,'bottom_z':z,'support':'specified physical support height'})
    return z+(hi.z-lo.z)*scale

# Shell, 4.1 m wide x 5.4 m deep. A clear central aisle connects cooking, washing and prep.
cube('Slab',(-2.15,-1.2,-.16),(2.15,5.58,0),grout)
for ix in range(11):
    for iy in range(17):
        x=-2.15+ix*.4;y=-1.2+iy*.4
        cube('Anti-slip floor tile',(x+.003,y+.003,0),(x+.397,y+.397,.018),floor,.001)
cube('Left masonry',(-2.25,-.4,0),(-2.04,5.6,3.15),plaster)
cube('Right masonry',(2.04,-.4,0),(2.25,5.6,3.15),plaster)
# Rear wall has an actual high window opening, rather than a painted rectangle.
cube('Back below window',(-2.04,5.4,0),(2.04,5.62,1.78),plaster)
cube('Back lintel',(-2.04,5.4,2.72),(2.04,5.62,3.15),plaster)
cube('Back left pier',(-2.04,5.4,1.78),(-.80,5.62,2.72),plaster)
cube('Back right pier',(1.0,5.4,1.78),(2.04,5.62,2.72),plaster)
cube('Ceiling',(-2.25,-.4,3.15),(2.25,5.62,3.27),plaster)
# Tile joints are real geometry, with slight batch-to-batch variation.
for side in [-1,1]:
    x=side*2.035
    for iy in range(19):
        for iz in range(7):
            y=-.3+iy*.3;z=.035+iz*.3
            cube('Washable wall tile',(x-.008,y+.002,z),(x+.008,y+.298,z+.296),R.choice(ceramic),.0015)
for ix in range(14):
    for iz in range(6):
        x=-2.04+ix*.292;z=.035+iz*.29
        cube('Rear splash tile',(x+.002,5.378,z),(x+.288,5.397,z+.286),R.choice(ceramic),.0015)
for side in [-1,1]:cube('Coved tile base',(side*2.01-.025,-.3,.018),(side*2.01+.025,5.4,.12),grout,.015)
# Cooking-wall grime is localized to the splash zone, not spread uniformly over the room.
for ob in list(s.objects):
    if ob.name.startswith('Washable wall tile') and ob.location.x<0 and 1.45<ob.location.y<3.15 and .8<ob.location.z<1.95:
        m=ob.active_material.copy();m.name='Heat and oil aged splash tile';ob.data.materials[0]=m;nt=m.node_tree;bs=nt.nodes['Principled BSDF']
        n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=7;n.inputs['Detail'].default_value=4
        co=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(co.outputs['Generated'],n.inputs[0]);mix=nt.nodes.new('ShaderNodeMixRGB')
        mix.inputs[1].default_value=(.51,.52,.43,1);mix.inputs[2].default_value=(.67,.69,.63,1);nt.links.new(n.outputs[0],mix.inputs[0]);nt.links.new(mix.outputs[0],bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=.43
glass=simple('Clear kitchen window',(.96,.985,1),.025);glass.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=1
cube('Window glass',(-.78,5.48,1.8),(.98,5.49,2.70),glass,.001)
for x in [-.81,.10,1.01]:cube('Window steel vertical',(x-.023,5.34,1.75),(x+.023,5.47,2.75),steel)
for z in [1.76,2.74]:cube('Window steel rail',(-.83,5.34,z-.025),(1.03,5.47,z+.025),steel)
cube('Window sill',(-.9,5.24,1.72),(1.1,5.5,1.77),ceramic[1],.005)

# Left cookline: welded two-burner range, open wok, stockpot, controls, exhaust canopy.
cube('Range carcass',(-2.0,1.48,.20),(-1.18,3.05,.80),steel,.014)
cube('Range top',(-2.02,1.46,.80),(-1.15,3.07,.85),steel,.008)
cube('Stove rear splash',(-2.02,1.45,.84),(-1.98,3.08,1.2),steel,.004)
for x in [-1.91,-1.29]:
    for y in [1.62,2.91]:cylinder('Range adjustable foot',(x,y,.11),.035,.20,steel)
for j,y in enumerate([1.87,2.64]):
    cylinder('Burner black bowl',(-1.57,y,.858),.22,.025,darksteel)
    for a in [0,math.pi/2]:
        dx,dy=.23*math.cos(a),.23*math.sin(a);tube('Heavy pan support',[(-1.57-dx,y-dy,.885),(-1.57+dx,y+dy,.885)],.012,darksteel)
    cylinder('Control dial',(-1.135,y,.67),.040,.026,black,(0,math.pi/2,0))
    cube('Dial indicator',(-1.116,y-.003,.68),(-1.112,y+.003,.70),paper,.001)
vessel('Seasoned iron wok',-1.57,1.87,.894,.255,.14,darksteel)
tube('Wok handle',[(-1.36,1.87,1.00),(-1.05,1.87,1.05)],.020,black)
vessel('Stock pot',-1.57,2.64,.894,.225,.32,steel)
for yy in [2.38,2.90]:tube('Pot loop handle',[(-1.67,yy,.99),(-1.67,yy,1.09),(-1.47,yy,1.09),(-1.47,yy,.99)],.012,steel)
# Rectangular canopy with sloping capture volume and visible removable filters.
verts=[(-2.02,1.28,1.98),(-.97,1.28,1.98),(-.97,3.27,1.98),(-2.02,3.27,1.98),(-2.02,1.44,2.47),(-1.37,1.44,2.47),(-1.37,3.11,2.47),(-2.02,3.11,2.47)]
mesh('Folded exhaust canopy',verts,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],steel,.002)
for y in [1.43+i*.065 for i in range(27)]:tube('Grease baffle', [(-1.93,y,2.03),(-1.32,y,2.27)],.014,steel)
cube('Hood front drip lip',(-1.00,1.28,1.96),(-.965,3.27,2.01),steel,.004)
cube('Extraction duct',(-1.92,2.01,2.44),(-1.44,2.61,3.15),steel,.005)
for z in [2.60,2.99]:cube('Duct seam collar',(-1.94,1.99,z),(-1.42,2.63,z+.022),steel,.003)
tube('Gas line',[(-2.0,.9,.24),(-1.99,3.18,.24),(-1.76,3.18,.24),(-1.76,3.18,.70)],.014,steel)
cylinder('Gas valve',(-1.75,3.18,.42),.032,.03,red,(0,math.pi/2,0))

def bench(name,x0,y0,w,d,h=.88):
    cube(name+' worktop',(x0,y0,h-.035),(x0+w,y0+d,h),steel,.009)
    for x in [x0+.045,x0+w-.045]:
        for y in [y0+.045,y0+d-.045]:
            cube(name+' square tube leg',(x-.017,y-.017,.045),(x+.017,y+.017,h-.04),steel,.004)
            cylinder(name+' rubber foot',(x,y,.04),.023,.045,black)
    cube(name+' undershelf',(x0+.03,y0+.03,.24),(x0+w-.03,y0+d-.03,.264),steel,.004)
    return h
# Right preparation bench: a substantial work surface, wall upstand, shelf and tools.
h=bench('Prep bench',1.27,1.12,.72,2.05)
cube('Prep upstand',(1.96,1.12,h),(2.01,3.17,1.02),steel)
board=prop('wooden_cutting_board',1.60,1.78,h+.002,yaw=90,max_size=.45,flat=True)
prop('fish_knife',1.65,1.89,board+.002,yaw=24,max_size=.24,flat=True)
prop('yellow_onion',1.54,1.65,board+.002,yaw=35)
prop('food_ginger_01',1.46,1.79,board+.002,max_size=.13,flat=True,yaw=20)
prop('wooden_bowl_01',1.61,2.43,h+.002,max_size=.28)
prop('wooden_spoon',1.64,2.70,h+.002,max_size=.26,yaw=70)
prop('pot_enamel_01',1.63,1.36,h+.002,max_size=.25)
# Two stainless wall shelves, with support brackets and restrained practical stock.
for z in [1.48,1.94]:
    cube('Prep wall shelf',(1.71,1.14,z),(2.02,3.18,z+.022),steel,.004)
    for y in [1.25,2.1,3.07]:tube('Shelf bracket',[(2.00,y,z-.25),(1.73,y,z),(2.00,y,z)],.009,steel)
for j,y in enumerate([1.34,1.61,1.88,2.15,2.42,2.69,2.96]):
    vessel('Small steel ingredient pot',1.86,y,1.505,.09,.12,steel)
    if j%2==0:cylinder('Ingredient container lid',(1.86,y,1.633),.095,.009,steel)
for y in [1.40,1.78,2.16,2.55]:
    vessel('Nested mixing bowl',1.86,y,1.965,.13,.09,steel)
    vessel('Nested mixing bowl rim',1.86,y,1.99,.13,.09,steel)
prop('plastic_crate_02',1.62,1.55,.268,max_size=.50)
prop('plastic_crate_01',1.62,2.42,.268,max_size=.40)

# Deep rear sink has an open recess; drainer slopes into a drain, pipes remain visible.
bench('Sink frame',-.72,4.62,2.55,.73,.88)
# Remove the generic solid top; build a real opening using four strips instead.
ob=bpy.data.objects.get('Sink frame worktop');bpy.data.objects.remove(ob,do_unlink=True)
for lo,hi in [((-.72,4.62,.85),(1.83,4.69,.88)),((-.72,5.28,.85),(1.83,5.35,.88)),((-.72,4.69,.85),(-.55,5.28,.88)),((.31,4.69,.85),(1.83,5.28,.88))]:cube('Sink top rim',lo,hi,steel,.006)
mesh('Deep pressed sink',[(-.55,4.69,.865),(.31,4.69,.865),(.31,5.28,.865),(-.55,5.28,.865),(-.48,4.76,.61),(.24,4.76,.61),(.24,5.21,.61),(-.48,5.21,.61)],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],steel,.002)
cylinder('Sink drain',(-.12,4.99,.612),.036,.004,darksteel)
for x in [.43+i*.1 for i in range(13)]:tube('Drainer rib',[(x,4.74,.884),(x,5.23,.884)],.003,steel)
tube('Gooseneck faucet',[(-.12,5.30,.89),(-.12,5.30,1.19),(-.12,5.27,1.27),(-.12,5.11,1.29),(-.12,5.02,1.24),(-.12,5.02,1.17)],.016,steel)
for x in [-.28,.04]:cylinder('Tap handle',(x,5.29,.93),.035,.02,steel)
tube('Sink waste pipe',[(-.12,4.99,.60),(-.12,4.99,.39),(-.12,5.1,.31),(-.12,5.24,.36),(-.12,5.38,.36)],.025,steel)
prop('metal_jug',.64,4.97,.886,max_size=.27)
prop('pot_enamel_01',1.19,5.02,.886,max_size=.22,yaw=-14)
prop('multi_cleaner_bottle',1.68,5.19,.886,max_size=.22)
prop('plastic_bottle_gallon',1.20,4.97,.268,max_size=.26)

# Upright cold cabinet with split doors, gasket gaps, handles, hinges and ventilation.
cube('Cold cabinet body',(-2.0,3.52,.10),(-1.10,4.63,2.04),steel,.028)
for z0,z1 in [(.25,1.06),(1.09,1.93)]:
    cube('Fridge gasket',(-1.105,3.55,z0),(-1.079,4.60,z1),black,.006)
    cube('Fridge door',(-1.078,3.57,z0+.014),(-1.037,4.58,z1-.014),steel,.016)
    tube('Fridge handle',[(-1.02,3.72,z0+.14),(-.96,3.72,z0+.14),(-.96,3.72,z1-.14),(-1.02,3.72,z1-.14)],.015,steel)
    for z in [z0+.10,z1-.10]:cube('Fridge hinge',(-1.065,4.52,z-.027),(-1.025,4.60,z+.027),steel,.003)
for i in range(18):cube('Compressor ventilation slot',(-1.035,3.61+i*.05,.13),(-1.03,3.632+i*.05,.20),black,.001)
for x in [-1.9,-1.2]:
    for y in [3.64,4.50]:cylinder('Fridge foot',(x,y,.065),.032,.10,black)

# Near entrance: order pass, dish shelf, cleaning items and safety equipment.
bench('Landing counter',-2.0,.03,.75,1.06)
prop('vintage_electric_kettle',-1.64,.42,.882,max_size=.27)
for i in range(7):vessel('Stacked service bowl',-1.6,.83,.885+i*.018,.105,.055,ceramic[3])
prop('plastic_crate_01',-1.63,.52,.268,max_size=.42)
prop('korean_fire_extinguisher_01',1.77,.30,.02,max_size=.53)
prop('plastic_broom',1.86,3.88,.02,max_size=1.16,yaw=170)
prop('dustpan',1.70,4.03,.02,max_size=.30,yaw=12)
prop('cardboard_box_01',-1.63,4.94,.02,max_size=.42,yaw=4)
# Floor drain across wet zone; narrow slits keep the walking surface continuous.
cube('Floor channel',(-.72,3.89,.018),(.84,4.04,.024),darksteel,.003)
for i in range(42):cube('Drain grate bar',(-.71+i*.036,3.895,.024),(-.695+i*.036,4.035,.03),steel,.001)
# Utility infrastructure at plausible heights.
for x,y in [(2.015,1.08),(2.015,3.23)]:
    cube('Sealed electrical outlet',(x-.06,y-.07,1.10),(x+.01,y+.07,1.24),ceramic[2],.009)
    tube('Surface conduit',[(1.99,y,1.24),(1.99,y,2.45),(1.99,4.7,2.45)],.009,steel)
# Physical paper and board areas reserved for later lettering work. No fake headline text.
cube('Order rail backing',(1.99,.95,1.52),(2.02,1.10,1.85),wood,.003)
for j in range(3):
    o=cube('Blank order slip',(1.976,.97+j*.045,1.55-j*.02),(1.979,1.02+j*.045,1.79-j*.02),paper,.0005)
    text_zones.append({'object':o.name,'intended_text':'kitchen order ticket','status':'blank for scene-first preview'})

# A cloth draped over the prep-table edge, with explicit folds and thin fabric geometry.
cloth=simple('Laundered blue cotton towel',(.12,.21,.23),.95)
nt=cloth.node_tree;bs=nt.nodes['Principled BSDF'];tex=nt.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=420
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.25;bp.inputs['Distance'].default_value=.0004;nt.links.new(tex.outputs[0],bp.inputs['Height']);nt.links.new(bp.outputs[0],bs.inputs['Normal'])
vv=[];ff=[];nx=32;ny=24
for i in range(nx+1):
    u=i/nx
    if u<.54:x=1.54-u*.50;z=.887
    else:x=1.27-.027*math.sin((u-.54)/.46*math.pi/2);z=.887-(u-.54)*.47
    for j in range(ny+1):
        v=j/ny;fold=.007*math.sin(v*math.pi*7+u*.5)
        vv.append((x+(fold if u>=.54 else 0),2.84+v*.28,z+(fold if u<.54 else 0)))
for i in range(nx):
    for j in range(ny):k=i*(ny+1)+j;ff.append((k,k+1,k+ny+2,k+ny+1))
o=mesh('Draped working towel',vv,ff,cloth,.001)
for p in o.data.polygons:p.use_smooth=True
# Practical hanging utensils occupy the backsplash, not the main walking aisle.
tube('Utensil wall rail',[(-1.99,.35,1.48),(-1.99,1.1,1.48)],.010,steel)
for y in [.48,.72,.96]:
    tube('Utensil hook',[(-1.99,y,1.48),(-1.91,y,1.48),(-1.91,y,1.43)],.004,steel)
    tube('Ladle handle',[(-1.90,y,1.45),(-1.90,y,1.19)],.006,steel)
    vessel('Hanging ladle bowl',-1.90,y,1.13,.045,.035,steel)
# A floor mat marks the standing position, with an actual raised rib pattern.
cube('Non-slip cook mat',(-1.02,1.45,.022),(-.46,2.85,.030),black,.014)
for j in range(35):cube('Mat rib',(-1.00,1.47+j*.039,.030),(-.48,1.483+j*.039,.035),black,.001)

def area(name,loc,target,energy,color,size):
    data=bpy.data.lights.new(name,'AREA');data.energy=energy;data.color=color;data.shape='RECTANGLE';data.size=size[0];data.size_y=size[1]
    o=bpy.data.objects.new(name,data);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    o.visible_camera=False;o.visible_transmission=False;o.visible_glossy=False
    return o
w=bpy.data.worlds.new('Overcast ambient sky');w.use_nodes=True;s.world=w;nt=w.node_tree
env=nt.nodes.new('ShaderNodeTexEnvironment');env.image=bpy.data.images.load(str(AS/'ph/hdri/overcast_soil_puresky.hdr'));nt.links.new(env.outputs[0],nt.nodes['Background'].inputs[0]);nt.nodes['Background'].inputs[1].default_value=.25
area('Window daylight',(.12,5.65,2.30),(-.2,2.1,.9),65,(.80,.89,1), (1.55,.80))
area('Open doorway daylight',(.4,-.9,2.3),(0,2.5,1.1),35,(.9,.95,1),(2,2.3))
diff=simple('Fluorescent diffuser',(.75,.78,.70),.5);pr=diff.node_tree.nodes['Principled BSDF'];pr.inputs['Emission Color'].default_value=(.85,1,.85,1);pr.inputs['Emission Strength'].default_value=2
for y in [1.35,3.68]:
    cube('Ceiling light housing',(-.61,y-.12,3.04),(.61,y+.12,3.12),steel,.01)
    cube('Ceiling fluorescent diffuser',(-.56,y-.085,3.025),(.56,y+.085,3.045),diff,.01)
    area('Ceiling practical', (0,y,3.01),(0,y,0),75,(1,.94,.80),(1.10,.17))
area('Hood task light',(-1.53,2.24,1.965),(-1.55,2.24,.8),20,(1,.91,.77),(.35,1.3))

sys.path.insert(0,str(Path(__file__).parent))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shared'))
from exterior_context import build_exterior
exterior=build_exterior(globals(),5.4,'kitchen')
camdata=bpy.data.cameras.new('Kitchen camera');cam=bpy.data.objects.new('Kitchen camera',camdata);s.collection.objects.link(cam);s.camera=cam
camdata.lens=24;camdata.sensor_width=36;camdata.clip_start=.04;camdata.clip_end=100;cam.rotation_mode='QUATERNION'
track=[]
for f in range(1,82):
    t=(f-1)/80;t=t*t*(3-2*t)
    p=Vector((.65,-1.0,1.62)).lerp(Vector((.20,-.35,1.58)),t);target=Vector((-.15,3.15,1.30)).lerp(Vector((.12,3.35,1.25)),t)
    cam.location=p;cam.rotation_quaternion=(target-p).to_track_quat('-Z','Y');cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f)
    track.append({'frame':f,'location':list(p),'target':list(target)})
s.frame_set(1);bpy.context.view_layer.update()
for im in bpy.data.images:
    if im.filepath:im.filepath=bpy.path.abspath(im.filepath,library=im.library)
bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
missing=[im.filepath for im in bpy.data.images if im.source=='FILE' and not im.packed_file and not Path(im.filepath).exists()]
if missing:raise RuntimeError('Missing textures: '+str(missing))
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'kitchen_scene.blend'),compress=True)
manifest={'scene':'Independent small restaurant kitchen','recipe':'New procedural shell, kitchen equipment, layout and camera; raw Poly Haven/ambientCG assets only. No previous scene recipe imported.','dimensions_m':[4.1,5.4,3.15],'assets':assets,'contact_placements':contacts,'text_zones':text_zones,'objects':len(s.objects),'camera_track':track,'resolution':[576,320],'fps':16,'timeline_frames':81,'rendered_frames':[1,41,81],'scope':'scene modeling/material/lighting preview only; no full sequence or videos','script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
(OUT/'scene_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
pref=bpy.context.preferences.addons['cycles'].preferences;pref.compute_device_type='CUDA';pref.get_devices()
for d in pref.devices:d.use=d.type=='CUDA'
if not any(d.use for d in pref.devices):raise RuntimeError('No CUDA device available')
s.cycles.device='GPU'
for f in [1,41,81]:
    s.frame_set(f);s.render.filepath=str(OUT/f'preview_{f:04d}.png');bpy.ops.render.render(write_still=True)
    (OUT/'progress.json').write_text(json.dumps({'state':'preview','frame':f,'full_render_enabled':False}))
(OUT/'progress.json').write_text(json.dumps({'state':'preview_complete','frames':[1,41,81],'full_render_enabled':False}))
print('KITCHEN_PREVIEW_COMPLETE',OUT,flush=True)
