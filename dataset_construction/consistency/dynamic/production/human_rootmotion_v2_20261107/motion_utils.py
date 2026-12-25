import os
import json,math,itertools,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
D=Path(os.environ.get('WORLDGPT_DYNAMIC_ROOT',str(Path(__file__).resolve().parents[2])));Q=D/'work/human_rootmotion_v2_20261107';R=Path(os.environ.get('WORLDGPT_STATIC_PAIR_ROOT',str(Path(__file__).resolve().parents[3]/'static/source/renders')))
def profile(aid):
 m=json.loads((Q/'fixed'/aid/'manifest.json').read_text());b=np.array(list(m['part_bounds'].values()));m['body_bounds']=np.stack([b[:,:,0].min(0),b[:,:,1].max(0)],1);return m
def corners(bounds):return np.array([list(itertools.product(*zip(a,b))) for a,b in bounds])
def cameras(g,p,route=None):
 T=np.array(g['transform']);rot=T[:3,:3];offset=np.array(p['root_offsets']);world=offset@rot.T+T[:3,3];center=np.array(g['target_local']);target=world+center@rot.T
 result={}
 for tag,ang in zip('AB',g['view_angles']):
  pos=target+np.array([math.sin(ang)*g['radius'],-math.cos(ang)*g['radius'],g['height']])@rot.T
  if route:
   src=json.loads((Path(route)/tag/f'camera_{tag}.json').read_text());v=np.array([f['location'] for f in src['frames']]);v-=v[0];v*=.14/max(.14,float(np.linalg.norm(v,axis=1).max()));pos=pos+v
  matrices=[]
  for a,b in zip(pos,target):matrices.append(np.array(Matrix.Translation(Vector(a))@(Vector(b)-Vector(a)).to_track_quat('-Z','Y').to_matrix().to_4x4()))
  result[tag]=dict(positions=pos,targets=target,matrices=np.array(matrices),lens=g['lens'])
 return result
def projected_ok(cams,world_corners):
 score=999.
 for cam in cams.values():
  matrices=cam['matrices'];inv=np.linalg.inv(matrices);v=np.einsum('fij,fkj->fki',inv[:,:3,:3],world_corners)+inv[:,:3,3,None].transpose(0,2,1);z=-v[:,:,2];fx=576*cam['lens']/36;u=fx*v[:,:,0]/np.maximum(z,.001)+288;vv=160-fx*v[:,:,1]/np.maximum(z,.001);a=np.stack([u.min(1),vv.min(1)],1);b=np.stack([u.max(1),vv.max(1)],1);sz=b-a;crop=np.maximum(0,np.minimum(b,[576,320])-np.maximum(a,[0,0])).prod(1)/np.maximum(.001,sz.prod(1))
  if z.min()<.3 or crop.min()<.98:return False,0
  score=min(score,float(np.maximum(sz[:,0],sz[:,1]).min()))
 return score>=95,score
def camera_clear(cams,stat):
 if len(stat)==0:return True
 for cam in cams.values():
  p=cam['positions'];hit=np.all(p[:,None]>stat[None,:,0]-.16,axis=2)&np.all(p[:,None]<stat[None,:,1]+.16,axis=2)
  if hit.any():return False
 return True
def visibility(scene,dg,cams,world_bounds,frames=(0,16,40,64,80)):
 ratios=[]
 for cam in cams.values():
  for f in frames:
   a,b=world_bounds[f];c=(a+b)/2;targets=[c,[c[0],c[1],a[2]+.08],[c[0],c[1],b[2]-.08],[a[0]+.12,c[1],c[2]],[b[0]-.12,c[1],c[2]],[c[0],a[1]+.12,c[2]],[c[0],b[1]-.12,c[2]]];origin=Vector(cam['positions'][f]);n=0
   for t in targets:
    v=Vector(t)-origin;hit,*_=scene.ray_cast(dg,origin,v.normalized(),distance=max(.001,v.length-.035));n+=not hit
   ratios.append(n/len(targets))
 return min(ratios)
