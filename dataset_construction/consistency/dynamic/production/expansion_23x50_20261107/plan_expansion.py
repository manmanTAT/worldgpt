import os
"""New assets only; existing instance replacement and explicit structural mounts."""
import json,itertools,collections,math
from pathlib import Path
import numpy as np
D=Path(os.environ.get('WORLDGPT_DYNAMIC_ROOT',str(Path(__file__).resolve().parents[2])));Q=D/'work/expansion_23x50_20261107';R=Path(os.environ.get('WORLDGPT_STATIC_PAIR_ROOT',str(Path(__file__).resolve().parents[3]/'static/source/renders')))
P=json.loads((Q/'profiles.json').read_text())
def corners(a,b):return np.array(list(itertools.product(*zip(a,b))))
def matrix(x,y,z,yaw=0,scale=1):
 c=math.cos(yaw);s=math.sin(yaw);T=np.eye(4);T[:3,:3]=scale*np.array([[c,-s,0],[s,c,0],[0,0,1]]);T[:3,3]=[x,y,z];return T.tolist()
def score(g,cams,p):
 T=np.array(g['transform']);a=np.array(list(p['manifest']['part_bounds'].values()));lo=a[:,:,0].min((0,1));hi=a[:,:,1].max((0,1));world=corners(lo,hi)@T[:3,:3].T+T[:3,3];lo=world.min(0);hi=world.max(0)
 positions=np.array([f['location'] for tag in 'AB' for f in cams[tag]['frames']]);distance=np.linalg.norm(np.maximum(np.maximum(lo-positions,positions-hi),0),axis=1)
 # Camera clearance is checked against the chosen/retimed/new route during build.
 m=np.array([p['manifest']['part_bounds'][n] for n in p['manifest']['moving_parts']]);target=(m[:,:,0].min((0,1))+m[:,:,1].max((0,1)))/2;target=T[:3,:3]@target+T[:3,3]
 dist=np.linalg.norm(positions-target,axis=1)
 if np.percentile(dist,75)>18:return None
 # View the opening face of furniture. Omnidirectional rolling/rigged actors
 # and wall/structural mounts are screened by ray visibility during build.
 if any(k in g['asset'] for k in ['cabinet','Cabinet','commode','stove','desk','crate','chest']):
  forward=T[:3,:3]@np.array([0,-1,0]);forward/=np.linalg.norm(forward);direction=positions-target
  front=direction@forward/np.linalg.norm(direction,axis=1)
  if np.mean(front>.05)<.7:return None
 return dict(score=float(100/(1+dist.mean())),lo=lo.tolist(),hi=hi.tolist(),focus=target.tolist(),minimum_camera_clearance=float(distance.min()))
result=collections.defaultdict(list)
for path in sorted((Q/'catalog').glob('*.json')):
 c=json.loads(path.read_text());family=c['family'];groups=[]
 for h in c['matches']:
  found=next((g for g in groups if g['asset']==h['asset'] and np.max(np.abs(np.array(g['transform'])-h['transform']))<.0001),None)
  if found:found['removed'].append(h['object']);found['matched_parts'].append(h['part'])
  else:groups.append(dict(asset=h['asset'],transform=h['transform'],removed=[h['object']],matched_parts=[h['part']],kind='replace_existing'))
 # Use the largest reference mesh as the instance anchor. Small repeated hinges
 # can otherwise produce false transforms matching a neighbouring hinge.
 groups=[g for g in groups if max(P[g['asset']]['refs'],key=lambda r:r['verts'])['name'] in g['matched_parts']]
 for g in groups:
  g['source_check_pairs']=list(zip(g['removed'],g['matched_parts']));g['reference_transform']=g['transform']
  p=P[g['asset']];v=np.array([b[0] for b in p['manifest']['part_bounds'].values()]);T=np.array(g['transform']);closed=corners(v[:,0].min(0),v[:,1].max(0))@T[:3,:3].T+T[:3,3];lo=closed.min(0)-.035;hi=closed.max(0)+.035
  prefixes={n.rsplit('_',1)[0] for n in g['removed']}
  g['removed']=sorted(set(g['removed']))
  for o in c['objects']:
   mid=np.mean(o['bounds'],axis=0)
   if o['name'].rsplit('_',1)[0] in prefixes and np.all(mid>=lo) and np.all(mid<=hi):g['removed'].append(o['name'])
  g['removed']=sorted(set(g['removed']));g['instance_prefixes']=sorted(prefixes);g['closed_lo']=lo.tolist();g['closed_hi']=hi.tolist()
  if g['asset']=='vintage_suitcase':
   # A static upright suitcase cannot open through the floor. Lay the approved
   # animated case flat, with its lid opening upward, in the same room.
   scale=float(abs(np.linalg.det(T[:3,:3]))**(1/3));yaw=math.atan2(T[1,0],T[0,0]);native_center=(v[:,0].min(0)+v[:,1].max(0))/2;world_center=(lo+hi)/2
   upright=np.array(matrix(0,0,0,yaw,scale));upright[:2,3]=world_center[:2]-(upright[:3,:3]@native_center)[:2];upright[2,3]=-scale*v[:,0].min(0)[2];g['transform']=upright.tolist();g['floor_relocated']=True;g['native_floor_orientation']=True
 # Nearby clear floor placements give opening furniture and rolling objects room.
 extra=[]
 for g in groups:
  if g['asset'] not in ['chinese_screen_panels','covered_car','ladder_sectioned_01','wooden_ladder','old_tyre','vintage_suitcase']:continue
  for dx,dy in [(0,.7),(0,-.7),(.7,0),(-.7,0),(0,1.25),(0,-1.25)]:
   h=dict(g);T=np.array(g['transform']);T[:3,3]+=np.array([dx,dy,0]);h['transform']=T.tolist();h['floor_relocated']=True;extra.append(h)
 groups+=extra
 if family=='gothic_library':
  removed=[o['name'] for o in c['objects'] if o['name'].startswith(('entrance leaf','entrance recessed panel','entrance handle','door ironwork'))]
  groups.append(dict(asset='large_castle_door',transform=matrix(-.042,.04,.03,math.pi,.94),removed=removed,kind='replace_doorway',support='existing stone doorway'))
 if family=='factory_courtyard':
  removed=[o['name'] for o in c['objects'] if o['name']=='yard gate backing' or o['name'].startswith('gate ')]
  groups.append(dict(asset='large_iron_gate',transform=matrix(0,-5.84,.04,math.pi,.96),removed=removed,kind='replace_gate',support='existing yard entrance with fixed steel infills'))
 if family in ['factory_courtyard','loading_yard']:
  for y in [-.5,1.,2.]:
   groups.append(dict(asset='overhead_crane',transform=matrix(0,y,5.,0,.85),removed=[],kind='supported_gantry',support='four steel columns under the original crane rails'))
  if family=='factory_courtyard':
   for y in [-.5,0.,.5,1.]:
    groups.append(dict(asset='overhead_crane',transform=matrix(0,y,4.5,0,.7),removed=[],kind='supported_gantry',support='compact gantry footprint clearing the existing pump house'))
 if family in ['factory_floor','hardware_store','modern_office','warehouse_racks','post_office']:
  bounds=c['pilot'].get('bounds')
  if bounds:
   center=np.array([(bounds[0]+bounds[2])/2,(bounds[1]+bounds[3])/2])
   for ob in c['objects']:
    lo,hi=np.array(ob['bounds']);size=hi-lo
    if 'wall' not in ob['name'].lower() or hi[2]<2.5 or lo[2]>2.:continue
    axis=0 if size[0]<.7 and size[1]>1. else 1 if size[1]<.7 and size[0]>1. else None
    if axis is None:continue
    sign=1 if center[axis]>(lo[axis]+hi[axis])/2 else -1
    normal=np.array([0.,0.,0.]);normal[axis]=sign
    yaw=math.atan2(normal[0],-normal[1])
    for u in [.25,.5,.75]:
     pos=(lo+hi)/2;pos[axis]=(hi if sign>0 else lo)[axis]+sign*.003;pos[1-axis]=lo[1-axis]+u*size[1-axis];pos[2]=2.35
     groups.append(dict(asset='security_camera_02',transform=matrix(*pos,yaw),removed=[],kind='wall_mount',support_object=ob['name'],mount_position=pos.tolist(),mount_normal=normal.tolist()))
 for g in groups:
  if g['kind']!='replace_existing':
   offset=np.array(P[g['asset']].get('manifest_bounds_offset',[0,0,0]));T=np.array(g['transform']);T[:3,3]-=T[:3,:3]@offset;g['transform']=T.tolist();g['normalization_offset']=offset.tolist()
 if not groups:continue
 for src in sorted(R.glob(family+'_t*')):
  if not (src/'geometry/scene.blend').exists():continue
  cams={tag:json.loads((src/tag/f'camera_{tag}.json').read_text()) for tag in 'AB'}
  choices=collections.defaultdict(list)
  for g in groups:
   v=score(g,cams,P[g['asset']])
   if v:choices[g['asset']].append(dict(g,**v))
  for aid,gs in choices.items():
   gs.sort(key=lambda g:-g['score']);result[aid].append(dict(id=aid+'__'+src.name,asset=aid,source=src.name,family=family,placements=gs[:24 if aid in ['chinese_screen_panels','vintage_suitcase'] else 8],score=gs[0]['score'],camera_mode='checked_actor_view',output=str(D/'renders'/(aid+'__'+src.name)),batch='expansion_23x50_20261107'))
 print('FAMILY',family,flush=True)
# Prefer different families and base trajectories before appearance variants.
ordered={}
for aid in P:
 buckets=collections.defaultdict(list)
 for j in result[aid]:buckets[j['family']].append(j)
 for family,rows in buckets.items():rows.sort(key=lambda j:('_v' in j['source'],-j['score'],j['source']))
 rows=[]
 while any(buckets.values()):
  for family in sorted(buckets):
   if buckets[family]:rows.append(buckets[family].pop(0))
 ordered[aid]=rows
plan=dict(assets=sorted(P),per_asset=50,target_groups=len(P)*50,target_videos=len(P)*200,source_root=str(R),output_root=str(D/'renders'),existing_manifest_untouched=str(D/'manifest.json'),candidates=ordered)
temporary=Q/'candidate_plan.tmp';temporary.write_text(json.dumps(plan,ensure_ascii=False));temporary.replace(Q/'candidate_plan.json')
print('COUNTS',{a:len(v) for a,v in ordered.items()},flush=True)
assert all(len(v)>=50 for v in ordered.values()),'Not enough compatible scene candidates'
