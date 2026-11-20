"""Make appearance variant V of a planned pair: same cameras and walls, anchor geometry unchanged; new props, surface materials, tints and HDRI.
Writes OUT_ROOT/<pair>_vNN in the same layout as a planned pair, so pilot_sched.py renders it. usage: blender -b PAIR/geometry/scene.blend --python make_variant.py -- PAIR_DIR V OUT_ROOT"""
import bpy,sys,json,math,random,re,shutil,hashlib
from pathlib import Path
from mathutils import Vector
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
import pilot_lib as pl
PAIR,V,OUT=sys.argv[sys.argv.index('--')+1:][:3];PAIR=Path(PAIR);V=int(V);OUT=Path(OUT);pid=f'{PAIR.name}_v{V:02d}';d=OUT/pid
rng=random.Random(int(hashlib.md5(pid.encode()).hexdigest()[:8],16))
s=bpy.context.scene;meta=json.load(open(PAIR/'anchor_revisit.json'));AN=meta['anchor'];AS=pl.AS;CAT=json.load(open(AS/'catalog_models.json'))
P_PROP,P_MAT,P_TINT=.5,.75,.4;MAXSWAP=60;SKIP=re.compile(r'book|door|window|wall|floor|ceil|chandelier',re.I);GEN={'furniture','decorative','props','misc'}
def world_box(objs):
 pts=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box]
 return Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts))),Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
def aid_of(o):
 for m in o.data.materials:
  if m and m.use_nodes:
   for n in m.node_tree.nodes:
    if n.type=='TEX_IMAGE' and n.image:
     g=re.search(r'assets/ph/models/([^/]+)/',n.image.filepath)
     if g:return g.group(1)
# Props: consecutive objects from one place() call, recognised by trailing index and source model.
items=[]
for o in s.objects:
 g=re.fullmatch(r'(.*)_(\d+)',o.name)
 if o.type=='MESH' and g and not o.name.startswith(AN):
  a=aid_of(o)
  if a in CAT:items.append((g.group(1),a,int(g.group(2)),o))
items.sort(key=lambda t:(t[0],t[2]));groups=[]
for pre,a,i,o in items:
 if groups and groups[-1]['pre']==pre and groups[-1]['aid']==a and i==groups[-1]['last']+1:groups[-1]['objs'].append(o);groups[-1]['last']=i
 else:groups.append(dict(pre=pre,aid=a,last=i,objs=[o]))
def cands(aid,w,dp,h):
 cat=set(CAT[aid].get('categories',[]));key=cat-GEN or cat;out=[]
 for b,e in CAT.items():
  if b==aid or SKIP.search(b) or e.get('parts',1)>12 or not key&set(e.get('categories',[])):continue
  sx,sy,sz=e['size_m'];yaw=rng.choice((0,90,180,270))+rng.uniform(-12,12);c,n=abs(math.cos(math.radians(yaw))),abs(math.sin(math.radians(yaw)))
  rw,rd=sx*c+sy*n,sx*n+sy*c;sc=min(1.02*w/rw,1.02*dp/rd,1.02*h/sz,1.)
  if sc>=.6 and sc*sz>=.55*h:out.append((b,yaw,sc))
 rng.shuffle(out);return out
swapped=[];rng.shuffle(groups)
for g in groups:
 if len(swapped)>=MAXSWAP or rng.random()>P_PROP or SKIP.search(g['pre']) or SKIP.search(g['aid']):continue
 lo,hi=world_box(g['objs']);w,dp,h=hi-lo
 if max(w,dp,h)>1.1 or max(w,dp,h)<.06:continue
 c=cands(g['aid'],w,dp,h)
 if not c:continue
 b,yaw,sc=c[0];cx,cy=(lo.x+hi.x)/2,(lo.y+hi.y)/2
 for o in g['objs']:bpy.data.objects.remove(o)
 pl.place(b,cx,cy,lo.z,yaw,sc,name=g['pre']+'_sw');swapped.append((g['aid'],b))
# Surfaces: each ambientCG material moves to another of the same family, using the same maps.
acg=sorted(p.name for p in (AS/'acg').iterdir() if p.is_dir() and p.name not in('Bricks113A','PaintedPlaster016','PaintedPlaster006'))
fam=lambda a:re.match(r'[A-Za-z]+',a).group(0).replace('PaintedPlaster','Plaster');mapn=re.compile(r'_(Color|Roughness|Metalness|Displacement|NormalGL|Opacity)\.jpg$')
def maps(a):return {mapn.search(p.name).group(1):p for p in (AS/'acg'/a).glob('*.jpg') if mapn.search(p.name)}
choice={};surf=[]
for m in bpy.data.materials:
 if not (m.use_nodes and m.users):continue
 nodes=[n for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and '/assets/acg/' in n.image.filepath]
 if not nodes:continue
 a=re.search(r'assets/acg/([^/]+)/',nodes[0].image.filepath).group(1)
 if a not in choice:
  need={mapn.search(n.image.filepath).group(1) for n in nodes if mapn.search(n.image.filepath)}
  pool=[x for x in acg if x!=a and fam(x)==fam(a) and need<=set(maps(x))]
  choice[a]=rng.choice(pool) if pool and rng.random()<P_MAT else a
  if choice[a]!=a:surf.append((a,choice[a]))
 if choice[a]!=a:
  mp=maps(choice[a])
  for n in nodes:
   k=mapn.search(n.image.filepath).group(1);n.image=bpy.data.images.load(str(mp[k]),check_existing=True)
   if k!='Color':n.image.colorspace_settings.name='Non-Color'
# Colour: hue and brightness shift on scanned props, so the anchor and kept props change too.
for m in bpy.data.materials:
 if not (m.use_nodes and m.users) or rng.random()>P_TINT:continue
 nt=m.node_tree;b=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
 if not b or not b.inputs['Base Color'].is_linked:continue
 src=b.inputs['Base Color'].links[0].from_socket;hs=nt.nodes.new('ShaderNodeHueSaturation');hs.inputs['Hue'].default_value=.5+rng.uniform(-.05,.05);hs.inputs['Saturation'].default_value=rng.uniform(.8,1.2);hs.inputs['Value'].default_value=rng.uniform(.75,1.15)
 nt.links.new(src,hs.inputs['Color']);nt.links.new(hs.outputs[0],b.inputs['Base Color'])
# Sky: another HDRI at the same mean brightness, turned at random.
w=s.world.node_tree;e=next(n for n in w.nodes if n.type=='TEX_ENVIRONMENT');bg=w.nodes['Background'];mapping=next(n for n in w.nodes if n.type=='MAPPING')
def mean(img):
 img.scale(64,32);a=np.empty(len(img.pixels),np.float32);img.pixels.foreach_get(a);return float(a.reshape(-1,4)[:,:3].mean())
old=e.image.filepath;oldm=mean(bpy.data.images.load(old,check_existing=False));hs=sorted(p for p in (AS/'ph'/'hdri').glob('*.hdr') if str(p)!=old);hid=rng.choice(hs)
newm=mean(bpy.data.images.load(str(hid),check_existing=False));e.image=bpy.data.images.load(str(hid),check_existing=False);bg.inputs[1].default_value*=min(max(oldm/max(newm,1e-3),.3),3.);mapping.inputs['Rotation'].default_value[2]=rng.uniform(0,2*math.pi)
# Route check: the anchor must still be visible at the key frames from both cameras.
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();ob=[o for o in s.objects if o.type=='MESH' and o.name.startswith(AN)];pts=[]
for o in ob:
 v=o.data.vertices
 for k in rng.sample(range(len(v)),min(len(v),120)):pts.append(o.matrix_world@v[k].co)
pts=rng.sample(pts,min(150,len(pts)));TAN=(pl.SENSOR/2)/pl.LENS;TV=TAN*pl.H/pl.W
def fr(M):
 from mathutils import Matrix
 M=Matrix(M);pos=M.translation;inv=M.inverted();seen=frame=0
 for q in pts:
  c=inv@q
  if c.z>=-.05 or abs(c.x/-c.z)>TAN*.985 or abs(c.y/-c.z)>TV*.985:continue
  frame+=1;u=q-pos;h,l,_n,_i,_o,_m=s.ray_cast(dg,pos,u.normalized(),distance=u.length+.1);seen+=bool(h and (l-q).length<.07)
 return seen/max(frame,1),frame
vis={}
for t in 'AB':
 fj=json.load(open(PAIR/t/f'camera_{t}.json'))['frames']
 vis[t]=[round(fr(fj[k-1]['camera_to_world_blender'])[0],2) for k in (17,65)]
# A prop never grows past its old box, so this only catches a swap that hides the anchor.
if min(min(v) for v in vis.values())<.35:
 print('VARIANT_REJECT',pid,vis,flush=True);(pl.ROOT/'logs/rej').mkdir(exist_ok=True);(pl.ROOT/'logs/rej'/pid).touch();sys.exit(0)
(d/'geometry').mkdir(parents=True,exist_ok=True)
for t in 'AB':
 (d/t).mkdir(exist_ok=True);shutil.copy(PAIR/t/f'camera_{t}.json',d/t/f'camera_{t}.json')
shutil.copy(PAIR/'geometry/cameras.npz',d/'geometry/cameras.npz')
meta.update(world_id=pid,variant=dict(base=PAIR.name,index=V,props=swapped,surfaces=surf,hdri=hid.stem,anchor_visibility=vis));json.dump(meta,open(d/'anchor_revisit.json','w'),indent=1)
bpy.ops.file.make_paths_absolute();bpy.ops.wm.save_as_mainfile(filepath=str(d/'geometry/scene.blend'),copy=True,relative_remap=False,compress=True)
print('VARIANT_DONE',pid,'props',len(swapped),'of',len(groups),'surfaces',surf,'hdri',hid.stem,'vis',vis,flush=True)
