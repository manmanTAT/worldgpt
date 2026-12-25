import os
import json,itertools,collections,math,time
from pathlib import Path
import numpy as np
D=Path(os.environ.get('WORLDGPT_DYNAMIC_ROOT',str(Path(__file__).resolve().parents[2])));Q=D/'work/expansion_23x50_20261107';R=Path(os.environ.get('WORLDGPT_STATIC_PAIR_ROOT',str(Path(__file__).resolve().parents[3]/'static/source/renders')))
P=json.loads((Q/'profiles.json').read_text())
def corners(a,b):return np.array(list(itertools.product(*zip(a,b))))
def projection(pts,frame):
 inv=np.linalg.inv(frame['camera_to_world_blender']);xyz=pts@inv[:3,:3].T+inv[:3,3];z=-xyz[:,2];K=np.array(frame['K']);uv=np.stack((K[0,0]*xyz[:,0]/np.maximum(z,.001)+K[0,2],K[1,2]-K[1,1]*xyz[:,1]/np.maximum(z,.001)),1)
 return z,uv
def score_candidate(g,cams,profile):
 T=np.array(g['transform']);b=np.array(list(profile['manifest']['part_bounds'].values()));a=b[:,:,0].min((0,1));z=b[:,:,1].max((0,1));whole=corners(a,z)@T[:3,:3].T+T[:3,3]
 moving=profile['manifest']['moving_parts'];pb=profile['manifest']['part_bounds'];minsize=1e9;mincrop=1.;screen=[]
 for route in 'AB':
  okay=0
  for f in [17,41,65]:
   ar=np.array([pb[n][f-1] for n in moving]);target=corners(ar[:,0].min(0),ar[:,1].max(0))@T[:3,:3].T+T[:3,3]
   depth,uv=projection(target,cams[route]['frames'][f-1]);lo=uv.min(0);hi=uv.max(0);size=hi-lo
   area=np.maximum(0,np.minimum(hi,[576,320])-np.maximum(lo,[0,0])).prod()/max(size.prod(),1e-5)
   if depth.min()>.15 and area>.7 and max(size)>=12:okay+=1;minsize=min(minsize,max(size));mincrop=min(mincrop,area)
   screen.append([route,f,float(area),float(max(size))])
  if okay<2:return None
 allcam=np.array([f['location'] for route in 'AB' for f in cams[route]['frames']]);lo=whole.min(0);hi=whole.max(0)
 clearance=np.linalg.norm(np.maximum(np.maximum(lo-allcam,allcam-hi),0),axis=1).min()
 if clearance<.3:return None
 return {'score':float(minsize),'screen':screen,'minimum_camera_clearance':float(clearance),'lo':lo.tolist(),'hi':hi.tolist()}
results=collections.defaultdict(list);diagnostics={}
for catalog in sorted((Q/'catalog').glob('*.json')):
 c=json.loads(catalog.read_text());family=c['family'];groups=[]
 for hit in c['matches']:
  T=np.array(hit['transform']);aid=hit['asset'];found=next((g for g in groups if g['asset']==aid and np.max(np.abs(np.array(g['transform'])-T))<.0001),None)
  if found:found['removed'].append(hit['object']);found['matched_parts'].append(hit['part'])
  else:groups.append({'asset':aid,'transform':T.tolist(),'removed':[hit['object']],'matched_parts':[hit['part']],'kind':'replace_existing'})
 # Only whole-instance matches: a common handle alone cannot identify a cabinet.
 groups=[g for g in groups if len(set(g['matched_parts']))>=min(2,len(P[g['asset']]['refs']))]
 if not groups:continue
 routes=[p for p in sorted(R.glob(family+'_t*')) if (p/'geometry/scene.blend').is_file()]
 for route in routes:
  if not all((route/t/f'camera_{t}.json').exists() for t in 'AB'):continue
  cams={t:json.loads((route/t/f'camera_{t}.json').read_text()) for t in 'AB'}
  byasset=collections.defaultdict(list)
  for g in groups:
   score=score_candidate(g,cams,P[g['asset']])
   if score:byasset[g['asset']].append(dict(g,**score))
  for aid,gs in byasset.items():
   gs.sort(key=lambda g:-g['score']);results[aid].append({'id':aid+'__'+route.name,'asset':aid,'source':route.name,'family':family,'placements':gs[:4],'score':gs[0]['score'],'output':str(D/'renders'/(aid+'__'+route.name)),'batch':'expansion_23x50_20261107'})
 print('PLANNED_FAMILY',family,{aid:len(v) for aid,v in results.items()},flush=True)
(Q/'existing_candidates.json').write_text(json.dumps(dict(results)))
print('CANDIDATE_COUNTS',{aid:len(results.get(aid,[])) for aid in P},flush=True)
