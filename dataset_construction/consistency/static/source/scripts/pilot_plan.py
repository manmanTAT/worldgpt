"""Sample revisit camera pairs in a base scene, validate against the anchor81 contract thresholds, write delivery-format pairs.
usage: blender -b base.blend --python pilot_plan.py -- SCENE_ID N_PAIRS SEED OUT_ROOT"""
import bpy,sys,json,math,random,time,heapq
import numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).parent))
from pilot_lib import W,H,N,FPS,LENS,SENSOR
SID,NP,SEED,OUT=sys.argv[sys.argv.index('--')+1:][:4];NP,SEED=int(NP),int(SEED);OUT=Path(OUT);rng=random.Random(SEED)
s=bpy.context.scene;cfg=json.loads(s['pilot']);bx0,by0,bx1,by1=cfg['bounds'];FLOOR=cfg['meta'].get('floor_max',.12);CLEAR=cfg['meta'].get('clear',.32)
vl=bpy.context.view_layer;dg=bpy.context.evaluated_depsgraph_get();STEP=.15
GATE=dict(hidden=20,angle=12.,vis=.75,speed=.57,yaw=82.,clear=.22,sep=1.2,L=(1.8,2.25),first=17,ret=65)
def ray(o,d,dist=1e3):
 h,l,n,_,ob,_=s.ray_cast(dg,Vector(o),Vector(d).normalized(),distance=dist);return (h,l,ob)
def clearance(p,dirs=12,dist=2.):
 return min((lambda r:(r[1]-Vector(p)).length if r[0] else dist)(ray(p,(math.cos(a),math.sin(a),0),dist)) for a in [2*math.pi*i/dirs for i in range(dirs)])
def free(x,y):
 for dx,dy in ((0,0),(.25,0),(-.25,0),(0,.25),(0,-.25)):
  h,l,_=ray((x+dx,y+dy,1.95),(0,0,-1),3.)
  if not h or l.z>FLOOR:return False
 return clearance((x,y,1.5),8,CLEAR+.02)>=CLEAR and clearance((x,y,.6),8,.26)>=.25
t0=time.time();cells={}
nx,ny=int((bx1-bx0)/STEP)+1,int((by1-by0)/STEP)+1
for i in range(nx):
 for j in range(ny):
  if free(bx0+i*STEP,by0+j*STEP):cells[(i,j)]=1
seen={};best=[]
for c in cells:
 if c in seen:continue
 st=[c];comp=[];seen[c]=1
 while st:
  u=st.pop();comp.append(u)
  for v in ((u[0]+1,u[1]),(u[0]-1,u[1]),(u[0],u[1]+1),(u[0],u[1]-1)):
   if v in cells and v not in seen:seen[v]=1;st.append(v)
 if len(comp)>len(best):best=comp
CELLS=set(best);LIST=sorted(best);xy=lambda c:Vector((bx0+c[0]*STEP,by0+c[1]*STEP));print('free cells',len(cells),'largest',len(best),'in',round(time.time()-t0,1),'s',flush=True)
def dijkstra(src):
 d={src:0.};pv={};pq=[(0.,src)]
 while pq:
  du,u=heapq.heappop(pq)
  if du>d[u] or du>GATE['L'][1]+.3:continue
  for a in (-1,0,1):
   for b in (-1,0,1):
    v=(u[0]+a,u[1]+b)
    if (a or b) and v in CELLS:
     w=du+STEP*math.hypot(a,b)
     if w<d.get(v,1e9):d[v]=w;pv[v]=u;heapq.heappush(pq,(w,v))
 return d,pv
def path_to(pv,src,g):
 out=[g]
 while out[-1]!=src:out.append(pv[out[-1]])
 return [xy(c) for c in reversed(out)]
def resample(pts,k):
 d=[0.]
 for a,b in zip(pts,pts[1:]):d.append(d[-1]+(b-a).length)
 def at(u):
  u=min(max(u,0.),d[-1])
  for i in range(len(pts)-1):
   if u<=d[i+1]:return pts[i].lerp(pts[i+1],(u-d[i])/max(d[i+1]-d[i],1e-9))
  return pts[-1]
 return [at(d[-1]*i/(k-1)) for i in range(k)],d[-1]
def smooth(pts,it=30):
 pts=list(pts)
 for _ in range(it):pts=[pts[0]]+[(pts[i-1]+pts[i]*2+pts[i+1])/4 for i in range(1,len(pts)-1)]+[pts[-1]]
 return pts
def profile(n,ramp=.22):
 """Monotone 0..1 over n frames with a trapezoidal velocity."""
 u=np.linspace(0,1,n);r=ramp;v=np.minimum(np.minimum(u/r,1),(1-u)/r);c=np.cumsum(v);c=(c-c[0])/(c[-1]-c[0]);return c
ANCH={}
for pre in cfg['anchors']:
 ob=[o for o in s.objects if o.type=='MESH' and o.name.startswith(pre)]
 pts=[]
 for o in ob:
  m=o.matrix_world;v=o.data.vertices
  for k in rng.sample(range(len(v)),min(len(v),400)):pts.append(m@v[k].co)
 if len(pts)>=30:ANCH[pre]=pts
print('anchors',{k:len(v) for k,v in ANCH.items()},flush=True)
TAN=(SENSOR/2)/LENS;TANV=TAN*H/W
def c2w(p,yaw,pitch):
 """Blender camera-to-world for a heading (yaw, radians, 0=+Y, CCW) and pitch, no roll."""
 fwd=Vector((-math.sin(yaw)*math.cos(pitch),math.cos(yaw)*math.cos(pitch),math.sin(pitch)));right=fwd.cross(Vector((0,0,1))).normalized();up=right.cross(fwd)
 m=Matrix.Identity(4)
 for i in range(3):m[i][0],m[i][1],m[i][2],m[i][3]=right[i],up[i],-fwd[i],p[i]
 return m
def visible(M,pts):
 pos=M.translation;inv=M.inverted();n=0
 for q in pts:
  c=inv@q
  if c.z>=-.05 or abs(c.x/-c.z)>TAN*.985 or abs(c.y/-c.z)>TANV*.985:continue
  d=q-pos;h,l,_=ray(pos,d,d.length+.1)
  if h and (l-q).length<.07:n+=1
 return n/max(len(pts),1)
def route(start,g,pv,src,c,eye,sign,peak):
 pts,L=resample(smooth(path_to(pv,src,g)),81)
 if not GATE['L'][0]<=L<=GATE['L'][1]:return None
 pr=profile(N);P=[]
 raw=[]
 for u in pr:
  raw.append(u*(N-1))
 P=[pts[min(int(x),N-2)].lerp(pts[min(int(x)+1,N-1)],x-int(x)) for x in raw]
 oo=np.zeros(N);up=profile(29);dn=profile(29)
 oo[12:41]=up;oo[40:69]=1-dn;oo[69:]=0
 Ms=[];yaws=[];pitches=[]
 for t,p in enumerate(P):
  e=Vector((p.x,p.y,eye));d=c-e;y0=math.atan2(-d.x,d.y);pit=math.atan2(d.z,math.hypot(d.x,d.y));w=float(oo[t])
  y=y0+sign*math.radians(peak)*w;pt=pit*(1-w)+math.radians(2.)*w;Ms.append(c2w(e,y,pt));yaws.append(y);pitches.append(pt)
 return Ms,np.unwrap(np.array(yaws)),np.array(pitches)
def check(Ms,yaws,pts):
 loc=np.array([tuple(m.translation) for m in Ms]);sp=np.linalg.norm(np.diff(loc,axis=0),axis=1)*FPS
 if sp.max()>GATE['speed']:return None,'speed %.2f'%sp.max()
 fw=np.array([tuple(-m.col[2].to_3d()) for m in Ms]);ang=np.degrees(np.arccos(np.clip((fw[1:]*fw[:-1]).sum(1),-1,1)))*FPS
 if ang.max()>GATE['yaw']:return None,'yaw %.1f'%ang.max()
 if min(clearance(tuple(m.translation),8,.5) for m in Ms[::4])<GATE['clear']:return None,'clearance'
 if visible(Ms[GATE['first']-1],pts)<GATE['vis'] or visible(Ms[0],pts)<GATE['vis'] or visible(Ms[GATE['ret']-1],pts)<GATE['vis'] or visible(Ms[-1],pts)<GATE['vis']:return None,'anchor visibility'
 vis=[visible(m,pts) for m in Ms];run=best_=0
 for v in vis:
  run=run+1 if v<.02 else 0;best_=max(best_,run)
 if best_<GATE['hidden']:return None,'hidden %d'%best_
 return dict(hidden_consecutive_frames=best_,visible=[round(v,3) for v in vis],travel_m=float(sp.sum()/FPS),max_speed_m_s=float(sp.max()),max_rotation_3d_deg_s=float(ang.max())),None
def cam_json(Ms,yaws,pitches,sid):
 K=[[W*LENS/SENSOR,0,W/2],[0,W*LENS/SENSOR,H/2],[0,0,1.]];fr=[];cv=Matrix(((1,0,0,0),(0,-1,0,0),(0,0,-1,0),(0,0,0,1)))
 for t,m in enumerate(Ms):
  mc=m@cv;fr.append(dict(frame=float(t+1),timestamp_seconds=t/FPS,location=list(m.translation),lens_mm=LENS,sensor_width_mm=SENSOR,K=K,camera_to_world_blender=[list(r) for r in m],camera_to_world_cv=[list(r) for r in mc],world_to_camera_cv=[list(r) for r in mc.inverted()],yaw_deg=math.degrees(yaws[t]),pitch_deg=math.degrees(pitches[t]),roll_deg=0.))
 return dict(world_id=sid,width=W,height=H,fps=FPS,frames=fr,coordinates='OpenCV x right,y down,z forward; metres; pixel centres x+.5,y+.5')
def save_pair(pid,A,B,meta):
 # Scene-building previews use a different size. Persist the training contract,
 # not the preview settings, in the geometry used for camera verification.
 s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=W,H,100
 s.render.fps,s.render.fps_base=FPS,1.;s.frame_start,s.frame_end=1,N
 s.render.pixel_aspect_x=s.render.pixel_aspect_y=1.
 d=OUT/pid;(d/'geometry').mkdir(parents=True,exist_ok=True);(d/'A').mkdir(exist_ok=True);(d/'B').mkdir(exist_ok=True);objs=[];arr={'frame_numbers':np.arange(1,N+1,dtype=np.int16),'timestamps_seconds':np.arange(N)/FPS}
 for tag,(Ms,y,pt) in (('A',A),('B',B)):
  json.dump(cam_json(Ms,y,pt,pid),open(d/tag/f'camera_{tag}.json','w'))
  cam=bpy.data.objects.new(f'Camera_{tag}',bpy.data.cameras.new(f'Camera_{tag}'));cam.data.lens=LENS;cam.data.sensor_width=SENSOR;cam.data.sensor_fit='HORIZONTAL';s.collection.objects.link(cam);objs.append(cam)
  for t,m in enumerate(Ms):
   cam.matrix_world=m;cam.keyframe_insert('location',frame=t+1);cam.rotation_mode='QUATERNION';cam.keyframe_insert('rotation_quaternion',frame=t+1)
  arr[f'{tag}_camera_to_world_blender']=np.array([np.array(m) for m in Ms]);arr[f'{tag}_location']=np.array([tuple(m.translation) for m in Ms]);arr[f'{tag}_yaw_deg']=np.degrees(y);arr[f'{tag}_pitch_deg']=np.degrees(pt)
 np.savez_compressed(d/'geometry'/'cameras.npz',**arr);s.camera=objs[0]
 json.dump(meta,open(d/'anchor_revisit.json','w'),indent=1)
 bpy.ops.wm.save_as_mainfile(filepath=str(d/'geometry'/'scene.blend'),copy=True,relative_remap=False,compress=True)
 for c in objs:
  dat=c.data;bpy.data.objects.remove(c);bpy.data.cameras.remove(dat)
import os
OFFSET=int(os.environ.get('PLAN_OFFSET','0'))
MAX_SECONDS=float(os.environ.get('PLAN_MAX_SECONDS','3000'))
MAX_ATTEMPTS=int(os.environ.get('PLAN_MAX_ATTEMPTS','6000'))
made=0;attempt=0;fails={};names=list(ANCH);t0=time.time();used={};MAXUSE=max(1,NP//3+1);MINW=.14;starts=[]
while made<NP and attempt<MAX_ATTEMPTS and (MAX_SECONDS<=0 or time.time()-t0<MAX_SECONDS):
 attempt+=1;an=names[(made+attempt)%len(names)];pts_all=ANCH[an];c=sum(pts_all,Vector())/len(pts_all)
 near=[q for q in LIST if 1.5<=(Vector((xy(q).x,xy(q).y,c.z))-c).length<=4.2]
 if not near:continue
 src=rng.choice(near);p0=xy(src);dist=(Vector((p0.x,p0.y,c.z))-c).length
 if not 1.5<=dist<=4.2:continue
 eye=rng.uniform(1.42,1.62);d0=c-Vector((p0.x,p0.y,eye));M0=c2w(Vector((p0.x,p0.y,eye)),math.atan2(-d0.x,d0.y),math.atan2(d0.z,math.hypot(d0.x,d0.y)))
 if used.get(an,0)>=MAXUSE:continue
 if any(a_==an and (p0-q_).length<.6 for a_,q_ in starts):continue
 if abs(math.degrees(math.atan2(c.z-eye,math.hypot(c.x-p0.x,c.y-p0.y))))>12:fails['pitch']=fails.get('pitch',0)+1;continue
 pts=[q for q in rng.sample(pts_all,min(220,len(pts_all))) if visible(M0,[q])>0]
 if len(pts)<16:fails['start vis']=fails.get('start vis',0)+1;continue
 pts=pts[:63];c=sum(pts,Vector())/len(pts);d0=c-Vector((p0.x,p0.y,eye));M0=c2w(Vector((p0.x,p0.y,eye)),math.atan2(-d0.x,d0.y),math.atan2(d0.z,math.hypot(d0.x,d0.y)));inv=M0.inverted();uv=[(lambda q_:(q_.x/-q_.z,q_.y/-q_.z))(inv@q) for q in pts]
 if (max(a for a,_ in uv)-min(a for a,_ in uv))/(2*TAN)<MINW or visible(M0,pts)<GATE['vis']:fails['small']=fails.get('small',0)+1;continue
 d,pv=dijkstra(src);goals=[g for g,v in d.items() if GATE['L'][0]+.05<=v<=GATE['L'][1]-.02]
 if len(goals)<2:continue
 rng.shuffle(goals);got={}
 for g in goals[:30]:
  gp=xy(g);v0=Vector((p0.x-c.x,p0.y-c.y,0));v1=Vector((gp.x-c.x,gp.y-c.y,0))
  if v0.length<.1 or v1.length<1.2 or v1.length>4.4:continue
  if math.degrees(v0.angle(v1))<GATE['angle']+1:continue
  sign=1 if len(got)==0 else -1
  if got and (gp-got['A'][3]).length<GATE['sep']:continue
  r=route(p0,g,pv,src,c,eye,rng.choice((1,-1)),rng.uniform(100,108))
  if r is None:continue
  m,why=check(r[0],r[1],pts)
  if why:fails[why.split()[0]]=fails.get(why.split()[0],0)+1;continue
  got['AB'[len(got)]]=(r,m,g,gp)
  if len(got)==2:break
 if len(got)<2:continue
 made+=1;used[an]=used.get(an,0)+1;starts.append((an,p0.copy()));pid=f'{SID}_t{made+OFFSET:02d}';ra,ma,ga,_=got['A'];rb,mb,gb,_=got['B']
 save_pair(pid,ra,rb,dict(world_id=pid,anchor=an,anchor_center=list(c),first_observation_frame=GATE['first'],revisit_frame=GATE['ret'],metrics=dict(A=ma,B=mb),thresholds=GATE,attempt=attempt))
 print('PAIR',pid,an,'hiddenA',ma['hidden_consecutive_frames'],'hiddenB',mb['hidden_consecutive_frames'],'t',round(time.time()-t0,1),flush=True)
print('PLAN_DONE',SID,'made',made,'attempts',attempt,'fails',fails,'sec',round(time.time()-t0),flush=True)
if made<NP and os.environ.get('PLAN_REQUIRE_COUNT')=='1':
 raise RuntimeError(f'Planner produced {made}/{NP} pairs; do not treat this as a complete run.')
