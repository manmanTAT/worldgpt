"""Build a text-focused Chinese noodle shop, using shared scanned assets read-only."""
import os,sys,math,json,random,hashlib
from pathlib import Path
ROOT=Path(sys.argv[sys.argv.index('--')+1]).resolve()
SOURCE=Path(__file__).resolve().parents[3]/'consistency/static'
os.environ['PILOT_ROOT']=str(ROOT);os.environ['PILOT_ASSETS']=os.environ.get('WORLDGPT_STATIC_ASSETS',str(SOURCE/'assets'))
sys.path.insert(0,str(SOURCE/'source/scripts'))
(ROOT/'scenes').mkdir(parents=True,exist_ok=True)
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

