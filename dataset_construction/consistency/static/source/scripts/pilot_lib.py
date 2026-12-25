"""Realism pilot: shared Blender helpers. CC0 assets only (Poly Haven, ambientCG); everything writes under ROOT."""
import bpy,bmesh,json,math,glob,os,random,re
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
ROOT=Path(os.environ.get('PILOT_ROOT',Path(__file__).resolve().parents[1]));AS=Path(os.environ.get('PILOT_ASSETS',str(Path(__file__).resolve().parents[2]/'assets')))
W,H,N,FPS,LENS,SENSOR=576,320,81,16,19.,36.

def reset():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 s=bpy.context.scene;s.render.engine='CYCLES';s.render.resolution_x,s.render.resolution_y=W,H;s.render.resolution_percentage=100
 s.render.fps,s.render.fps_base=FPS,1.;s.frame_start,s.frame_end=1,N;s.view_settings.view_transform='AgX'
 return s

_mats={}
def _tex(nt,path,noncolor,mapping):
 t=nt.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(path),check_existing=True)
 if noncolor:t.image.colorspace_settings.name='Non-Color'
 t.projection='BOX';t.projection_blend=.15;nt.links.new(mapping.outputs[0],t.inputs[0]);return t
def pbr(aid,scale=2.,tint=None,rough=None,name=None,bump=.7):
 """World-scale box-projected PBR material; `scale` is metres per texture repeat. Meshes must keep world coordinates."""
 key=name or f'{aid}_{scale}_{tint}_{rough}_{bump}'
 if key in _mats:return _mats[key]
 m=bpy.data.materials.new(key);m.use_nodes=True;nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 tc=nt.nodes.new('ShaderNodeTexCoord');mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1/scale,)*3
 nt.links.new(tc.outputs['Object'],mp.inputs[0]);d=AS/'acg'/aid;f=lambda k:next(iter(sorted(d.glob(f'*_{k}.jpg'))),None)
 col=_tex(nt,f('Color'),False,mp)
 if tint:
  mx=nt.nodes.new('ShaderNodeMixRGB');mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1.;mx.inputs[2].default_value=(*tint,1)
  nt.links.new(col.outputs[0],mx.inputs[1]);nt.links.new(mx.outputs[0],b.inputs['Base Color'])
 else:nt.links.new(col.outputs[0],b.inputs['Base Color'])
 if rough is not None:b.inputs['Roughness'].default_value=rough
 elif f('Roughness'):nt.links.new(_tex(nt,f('Roughness'),True,mp).outputs[0],b.inputs['Roughness'])
 if f('Metalness'):nt.links.new(_tex(nt,f('Metalness'),True,mp).outputs[0],b.inputs['Metallic'])
 if f('Displacement'):
  bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=.012
  nt.links.new(_tex(nt,f('Displacement'),True,mp).outputs[0],bp.inputs['Height']);nt.links.new(bp.outputs[0],b.inputs['Normal'])
 _mats[key]=m;return m
def flat(name,col,rough=.5,metal=0.,emit=None,strength=0.):
 if name in _mats:return _mats[name]
 m=bpy.data.materials.new(name);m.use_nodes=True;b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
 if emit:b.inputs['Emission Color'].default_value=(*emit,1);b.inputs['Emission Strength'].default_value=strength
 _mats[name]=m;return m

def box(name,lo,hi,mat,bevel=0.):
 """Axis-aligned box in world coordinates (object at the origin, so Object texture coords equal world metres)."""
 me=bpy.data.meshes.new(name);bm=bmesh.new();x0,y0,z0=lo;x1,y1,z1=hi
 v=[bm.verts.new(p) for p in ((x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1))]
 for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):bm.faces.new([v[i] for i in f])
 bm.to_mesh(me);bm.free();me.materials.append(mat);o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
 if bevel:
  b=o.modifiers.new('bevel','BEVEL');b.width=bevel;b.segments=2;b.limit_method='ANGLE'
 return o
def wall(name,p0,p1,h,t,mat,openings=(),z0=0.,base=None,frame=None):
 """Wall along x or y from p0 to p1 with thickness t centred on the line. openings=(u0,u1,z0,z1) in metres along the wall."""
 ax=0 if abs(p1[0]-p0[0])>abs(p1[1]-p0[1]) else 1;L=abs(p1[ax]-p0[ax]);s=min(p0[ax],p1[ax]);c=p0[1-ax]
 def seg(i,u0,u1,a,b,m=mat):
  if u1-u0<1e-3 or b-a<1e-3:return
  lo,hi=[0,0,a],[0,0,b];lo[ax],hi[ax]=s+u0,s+u1;lo[1-ax],hi[1-ax]=c-t/2,c+t/2;return box(f'{name}_{i}',lo,hi,m)
 ops=sorted(openings);u=0.;i=0
 for a,b,zl,zh in ops:
  seg(i,u,a,z0,z0+h);seg(i+1,a,b,z0,zl);seg(i+2,a,b,zh,z0+h);i+=3;u=b
  if frame:
   fw=.07
   for k,(fa,fb,fl,fh) in enumerate(((a-fw,a,zl,zh+fw),(b,b+fw,zl,zh+fw),(a,b,zh,zh+fw))):
    lo,hi=[0,0,fl],[0,0,fh];lo[ax],hi[ax]=s+fa,s+fb;lo[1-ax],hi[1-ax]=c-t/2-.02,c+t/2+.02;box(f'{name}_fr{i}_{k}',lo,hi,frame)
    if zl>.05 and k==0:
     lo,hi=[0,0,zl-.05],[0,0,zl];lo[ax],hi[ax]=s+a-fw,s+b+fw;lo[1-ax],hi[1-ax]=c-t/2-.05,c+t/2+.05;box(f'{name}_sill{i}',lo,hi,frame)
 seg(i,u,L,z0,z0+h)
 if base:
  u=0.;j=0
  for a,b,zl,zh in ops+[(L,L,0,0)]:
   for sg in (-1,1):
    lo,hi=[0,0,z0],[0,0,z0+.14];lo[ax],hi[ax]=s+u,s+a;v0,v1=sorted((c+sg*t/2,c+sg*(t/2+.025)));lo[1-ax],hi[1-ax]=v0,v1
    if a-u>.02 and (zl<=.05 or True):box(f'{name}_base{j}',lo,hi,base);j+=1
   u=b
def mullions(name,p0,p1,zl,zh,mat,nx=2,nz=2,w=.035,d=.04):
 """Window bars across an opening."""
 ax=0 if abs(p1[0]-p0[0])>abs(p1[1]-p0[1]) else 1;a,b=sorted((p0[ax],p1[ax]));c=p0[1-ax]
 for i in range(1,nx):
  u=a+(b-a)*i/nx;lo,hi=[0,0,zl],[0,0,zh];lo[ax],hi[ax]=u-w/2,u+w/2;lo[1-ax],hi[1-ax]=c-d,c+d;box(f'{name}_v{i}',lo,hi,mat)
 for i in range(1,nz):
  z=zl+(zh-zl)*i/nz;lo,hi=[0,0,z-w/2],[0,0,z+w/2];lo[ax],hi[ax]=a,b;lo[1-ax],hi[1-ax]=c-d,c+d;box(f'{name}_h{i}',lo,hi,mat)

_lib={};OBST=[]
def _load(aid):
 if aid in _lib:return _lib[aid]
 paths=sorted(glob.glob(str(AS/'ph'/'models'/aid/'*.blend')))
 if not paths:raise FileNotFoundError(f'Missing model library: {aid}')
 path=paths[0]
 with bpy.data.libraries.load(path,link=False) as (src,dst):dst.objects=list(src.objects)
 allobjs=[o for o in dst.objects if o is not None]
 objs=[o for o in allobjs if o.type=="MESH" and not o.name.startswith(("wdg_","Sphere_stash")) and "_LOD1" not in o.name and "_LOD2" not in o.name]
 bpy.context.view_layer.update();pts=[]
 for o in objs:
  if o.type=='MESH':
   mw=_world(o);pts+=[mw@Vector(c) for c in o.bound_box]
 x=[p.x for p in pts];y=[p.y for p in pts];z=[p.z for p in pts]
 _lib[aid]=dict(objs=[o for o in objs if o.type=='MESH'],lo=Vector((min(x),min(y),min(z))),hi=Vector((max(x),max(y),max(z))));return _lib[aid]
def _world(o):
 """World matrix of a not-yet-linked appended object, following its parents."""
 m=o.matrix_basis.copy();p=o.parent
 if p:m=_world(p)@o.matrix_parent_inverse@m
 return m
def size(aid):
 d=_load(aid);return d['hi']-d['lo']
def _bbox(objs):
 pts=[_world(o)@Vector(c) for o in objs for c in o.bound_box]
 return Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts))),Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
def place(aid,x,y,z=0.,yaw=0.,scale=1.,obstacle=True,name=None,only=None,exact=None,skip=None):
 """Instance a Poly Haven model (or a subset of its parts) with its footprint centred on (x,y) and its lowest point at z. yaw in degrees."""
 d=_load(aid);objs=d["objs"]
 if only:objs=[o for o in objs if any(k in o.name for k in only)]
 if exact is not None:objs=[o for o in objs if o.name in exact]
 if skip:objs=[o for o in objs if not any(k in o.name for k in skip)]
 lo,hi=_bbox(objs);c=(lo+hi)/2
 T=Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(yaw),4,"Z")@Matrix.Scale(scale,4)@Matrix.Translation((-c.x,-c.y,-lo.z));out=[]
 for o in objs:
  q=o.copy();q.parent=None;q.matrix_world=T@_world(o);q.name=f"{name or aid}_{len(bpy.data.objects)}";bpy.context.scene.collection.objects.link(q);out.append(q)
 return out
def book_row(x,y,z,yaw,width,rng,name="books"):
 """A contiguous slice of the real book set, standing in a row of the given width."""
 d=_load("decorative_book_set_01");objs=sorted(d["objs"],key=lambda o:_world(o).translation.x);xs=[_bbox([o])[0].x for o in objs];i=rng.randrange(0,max(1,len(objs)-5));j=i
 while j+1<len(objs) and xs[j+1]-xs[i]<width:j+=1
 sel=[o.name for o in objs[i:j+1]];return place("decorative_book_set_01",x,y,z=z,yaw=yaw,exact=sel,name=name)
def shelf_levels(x,y,zmax,minz=.15,gap=.18):
 """Heights of horizontal boards under (x,y), found by casting a ray down."""
 s=bpy.context.scene;bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();z=zmax;out=[]
 while z>minz:
  h,l,*_=s.ray_cast(dg,Vector((x,y,z)),Vector((0,0,-1)),distance=z)
  if not h or l.z<minz:break
  out.append(l.z);z=l.z-gap
 return out
def fill_shelf(x,y,yaw,width,zmax,rng,extras=(),name="books"):
 """Stand books (and the odd object) on each board of a shelf centred at (x,y)."""
 for lv in shelf_levels(x,y,zmax):
  r=rng.random()
  if extras and r<.25:
   a=rng.choice(extras);place(a,x,y,z=lv,yaw=yaw+rng.uniform(-20,20),name=name)
  else:
   w=width*rng.uniform(.55,.95);a=math.radians(yaw);o=rng.uniform(-.5,.5)*(width-w);book_row(x+o*math.cos(a),y+o*math.sin(a),lv+.002,yaw,w,rng,name=name)

_FN={}
def _kit(a,n):
 k=_FN.setdefault(a,{re.sub(r'\.\d+$','',o.name):o for o in _load(a)['objs']});return k.get(n)
def kit_piece(a,n,ox,oy,z,yaw,xl=None,zc=None):
 """Move catalogue piece `n` so that its module (left edge xl, bottom zc) sits at (ox,oy,z); the kit faces -Y before yaw."""
 o=_kit(a,n)
 if o is None:return None
 lo,hi=_bbox([o]);xl=lo.x if xl is None else xl;zc=lo.z if zc is None else zc
 T=Matrix.Translation((ox,oy,z))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation((-xl,0,-zc))
 q=o.copy();q.parent=None;q.matrix_world=T@_world(o);q.name=f'{n}_{len(bpy.data.objects)}';bpy.context.scene.collection.objects.link(q);return q
def facade(a,ox,oy,yaw,bays,name,back=None,rows=('01','02'),z0=.12):
 """A building front. bays lists (ground door kind, upper window kind) per column; a 6 m garage spans two upper columns."""
 R=Matrix.Rotation(math.radians(yaw),3,'Z');cur=0.;top=z0+3*(1+len(rows))
 for door,win in bays:
  wn=f'wall_{door}';wo=_kit(a,wn)
  if wo is None:
   wn='wall_standard_standard_01';wo=_kit(a,wn);door=None
  lo,hi=_bbox([wo]);width=round(hi.x-lo.x,1);v=R@Vector((cur,0,0));x,y=ox+v.x,oy+v.y
  kit_piece(a,wn,x,y,z0,yaw)
  if door:kit_piece(a,door,x,y,z0,yaw,xl=lo.x,zc=lo.z)
  for c in range(int(round(width/3))):
   v=R@Vector((cur+3.*c,0,0));x,y=ox+v.x,oy+v.y
   z=z0+3.
   for r in rows:
    wn=f'wall_{win}_{r}';wo=_kit(a,wn)
    if wo is None:kit_piece(a,'wall_standard_standard_01',x,y,z,yaw)
    else:
     wl,_=_bbox([wo]);kit_piece(a,wn,x,y,z,yaw);kit_piece(a,f'{win}_{r}',x,y,z,yaw,xl=wl.x,zc=wl.z)
    z+=3.
   for n in ('cornice_standard_standard_01','cornice03_standard_standard_01'):
    if kit_piece(a,n,x,y,z,yaw):break
   kit_piece(a,'crown_standard_standard_01',x,y,z+.15,yaw)
  cur+=width
 if back is not None:
  e=R@Vector((cur,0,0));f=R@Vector((0,.4,0));q=R@Vector((0,3.,0));xs=[ox+f.x,ox+e.x+f.x,ox+q.x,ox+e.x+q.x];ys=[oy+f.y,oy+e.y+f.y,oy+q.y,oy+e.y+q.y]
  box(name+'_back',(min(xs),min(ys),0),(max(xs),max(ys),top),back)
 return cur

def top(aid,scale=1.):return size(aid).z*scale

def world_hdri(hid,strength=1.,rot=0.):
 s=bpy.context.scene;w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;nt=w.node_tree;bg=nt.nodes['Background'];bg.inputs[1].default_value=strength
 tc=nt.nodes.new('ShaderNodeTexCoord');mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Rotation'].default_value[2]=math.radians(rot)
 e=nt.nodes.new('ShaderNodeTexEnvironment');e.image=bpy.data.images.load(str(AS/'ph'/'hdri'/f'{hid}.hdr'))
 nt.links.new(tc.outputs['Generated'],mp.inputs[0]);nt.links.new(mp.outputs[0],e.inputs[0]);nt.links.new(e.outputs[0],bg.inputs[0])
def light(kind,loc,power,col=(1,.93,.82),size=.1,rot=None,portal=False,name='lamp'):
 l=bpy.data.lights.new(name,kind);l.energy=power;l.color=col
 if kind=='AREA':
  l.size=size[0] if isinstance(size,tuple) else size
  if isinstance(size,tuple):l.shape='RECTANGLE';l.size_y=size[1]
  if portal:l.cycles.is_portal=True
 else:l.shadow_soft_size=size
 o=bpy.data.objects.new(name,l);o.location=loc
 if rot:o.rotation_euler=[math.radians(a) for a in rot]
 bpy.context.scene.collection.objects.link(o);return o

def finish(out,anchors,bounds,meta):
 """Save the base scene. `anchors` are object-name prefixes the planner may revisit."""
 s=bpy.context.scene;s['pilot']=json.dumps(dict(anchors=anchors,bounds=bounds,meta=meta))
 for im in bpy.data.images:
  if im.filepath:im.filepath=bpy.path.abspath(im.filepath,library=im.library)
 bpy.ops.wm.save_as_mainfile(filepath=str(out),relative_remap=False,compress=True);print('SAVED',out,'objects',len(s.objects),flush=True)

def preview(out,poses,samples=48,threads=32,clay=False):
 """Render still previews on CPU for look development."""
 if os.environ.get('PILOT_SKIP_PREVIEW')=='1':return
 s=bpy.context.scene;s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=threads;s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.max_bounces=8
 cam=bpy.data.objects.new('prev',bpy.data.cameras.new('prev'));s.collection.objects.link(cam);cam.data.lens=LENS;cam.data.sensor_width=SENSOR;s.camera=cam
 for i,(loc,tgt) in enumerate(poses):
  cam.location=loc;cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler();s.render.filepath=str(out)+f'_{i}.png';s.render.image_settings.file_format='PNG'
  bpy.ops.render.render(write_still=True)
 s.collection.objects.unlink(cam)
