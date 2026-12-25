import bpy,sys,json,math,numpy as np,itertools,time,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from motion_utils import *
family=sys.argv[sys.argv.index('--')+1];routes=sorted(p for p in R.glob(family+'_t*') if all((p/f).exists() for f in ['geometry/scene.blend','A/camera_A.json','B/camera_B.json','geometry/cameras.npz','anchor_revisit.json']));assert routes
bpy.ops.wm.open_mainfile(filepath=str(routes[0]/'geometry/scene.blend'),load_ui=False,use_scripts=False);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();stat=[]
for ob in s.objects:
 if ob.type=='MESH' and not ob.hide_render:
  v=np.array([ob.matrix_world@Vector(c) for c in ob.bound_box]);stat.append([v.min(0),v.max(0)])
stat=np.array(stat);bounds=json.loads(s.get('pilot','{}'))['bounds'];ids=json.loads((Q/'asset_ids.json').read_text());result={};out=Q/'plans_swim_visual';out.mkdir(exist_ok=True)
for aid in [a for a in ids if a in ['human_ranger_swim']]:
 if (aid=='human_ranger_swim')!=(family=='harbor_pier'):continue
 p=profile(aid);body=p['body_bounds'];C=corners(body);offset=np.array(p['root_offsets']);travel=p['root_path_length_m'];water=aid=='human_ranger_swim';geos=[]
 if travel>12 and family not in ['street','loading_yard','back_alley','factory_courtyard','street_cafe_square','factory_floor']:continue
 cached=Q/'plans_original_extra'/(family+'.json')
 if not cached.exists():continue
 geos=json.loads(cached.read_text())['assets'].get(aid,{}).get('placements',[])
 result[aid]=dict(placements=geos,candidates=[]);print('GEOS',family,aid,len(geos),flush=True)
 if geos:
  Ts=np.array([g['transform'] for g in geos]);allcorn=np.einsum('gij,fkj->gfki',Ts[:,:3,:3],C)+Ts[:,None,None,:3,3];alllo=allcorn.min(2);allhi=allcorn.max(2);probe=np.arange(81);probe_c=allcorn[:,probe]
  changes=np.max(np.abs(np.diff(np.array(list(p['part_bounds'].values())),axis=1)),axis=(0,2,3));active=np.r_[changes[0],changes]>.003
  if travel>.75:active=np.r_[0,np.linalg.norm(np.diff(offset,axis=0),axis=1)]>.005
  route_order=sorted(routes,key=lambda r:('_v' in r.name,r.name))
  forced={'loading_yard':['loading_yard_t15'],'dance_studio':['dance_studio_t28_v01']}.get(family,[]);route_order.sort(key=lambda r:r.name not in forced)
  selected={j['source'] for j in json.loads((D/'work/human_ranger_8x50_20261107/manifest.json').read_text())['groups'] if j['asset']=='human_ranger_swim'}
  for route in [r for r in route_order if r.name in selected]:
   cams={};valid=[];scores=[]
   for tag in 'AB':
    raw=json.loads((route/tag/f'camera_{tag}.json').read_text());mat=np.array([f['camera_to_world_blender'] for f in raw['frames']]);pos=np.array([f['location'] for f in raw['frames']]);K=np.array([f['K'] for f in raw['frames']]);cams[tag]=dict(matrices=mat,positions=pos)
    inv=np.linalg.inv(mat[probe]);v=np.einsum('fij,gfkj->gfki',inv[:,:3,:3],probe_c)+inv[None,:,None,:3,3];z=-v[:,:,:,2];u=K[None,probe,0,0,None]*v[:,:,:,0]/np.maximum(z,.001)+K[None,probe,0,2,None];vv=K[None,probe,1,2,None]-K[None,probe,1,1,None]*v[:,:,:,1]/np.maximum(z,.001);aa=np.stack([u.min(2),vv.min(2)],2);bb=np.stack([u.max(2),vv.max(2)],2);size=bb-aa;crop=np.maximum(0,np.minimum(bb,[576,320])-np.maximum(aa,[0,0])).prod(2)/np.maximum(.001,size.prod(2));height=np.maximum(size[:,:,0],size[:,:,1]);ok=(z.min(2)>.35)&(crop>.90)&(height>35)&(height<490)
    clear=np.linalg.norm(np.maximum(np.maximum(alllo-pos[None],pos[None]-allhi),0),axis=2).min(1)>.35;ok&=clear[:,None];valid.append(ok);scores.append(np.sqrt(size.prod(2))*crop)
   ok=valid[0]&valid[1];best_window={};score=np.zeros(len(geos))
   for gi in range(len(geos)):
    for k in range(74):
     if ok[gi,k:k+8].all() and active[k:k+8].sum()>=4:
      sc=float(min(scores[0][gi,k:k+8].mean(),scores[1][gi,k:k+8].mean()))
      if sc>score[gi]:score[gi]=sc;best_window[gi]=[k,k+4,k+7]
   chosen=[]
   for gi in sorted(best_window,key=lambda i:-score[i])[:300]:
    bounds_world=np.stack([alllo[gi],allhi[gi]],1);vis=visibility(s,dg,cams,bounds_world,frames=best_window[gi])
    if vis<.71:continue
    
    if any(np.linalg.norm(np.array(c['transform'])[:2,3]-np.array(geos[gi]['transform'])[:2,3])<.5 and np.abs(np.array(c['transform'])[:2,:2]-np.array(geos[gi]['transform'])[:2,:2]).max()<.2 for c in chosen):continue
    g=dict(geos[gi],visible_probe_frames=[f+1 for f in best_window[gi]],minimum_probe_visibility=vis,score=float(score[gi]));chosen.append(g)
    if len(chosen)==4:break
   if chosen:result[aid]['candidates'].append(dict(source=route.name,placements=chosen,score=chosen[0]['score']));print('VALID',family,aid,len(result[aid]['candidates']),route.name,flush=True)
   if len(result[aid]['candidates'])>=75:break
 (out/(family+'.json')).write_text(json.dumps(dict(family=family,representative=routes[0].name,routes=[r.name for r in routes],assets=result)))
print('FAMILY_DONE',family,flush=True)
