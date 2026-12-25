"""Shared low-level Blender materials, primitives and raw asset placement. No scene layout.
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
def prop(aid,x,y,z,scale=1,yaw=0,max_size=None,flat=False,book_span=None):
    if aid not in library:
        f=next((AS/'ph/models'/aid).glob('*.blend'))
        with bpy.data.libraries.load(str(f),link=False) as (src,dst):dst.objects=list(src.objects)
        library[aid]=[o for o in dst.objects if o and o.type=='MESH' and not o.name.startswith(('wdg_','Sphere_stash')) and '_LOD1' not in o.name and '_LOD2' not in o.name]
    objects=library[aid]
    if book_span is not None:
        def bounds_x(ob):
            v=[source_matrix(ob)@Vector(c) for c in ob.bound_box];return min(q.x for q in v),max(q.x for q in v)
        ordered=sorted(objects,key=lambda o:bounds_x(o)[0]);i=R.randrange(max(1,len(ordered)-7));origin=bounds_x(ordered[i])[0]
        objects=[o for o in ordered[i:] if bounds_x(o)[1]-origin<=book_span]
        if not objects:objects=[ordered[i]]
    rot=Matrix.Rotation(math.radians(yaw),4,'Z')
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

