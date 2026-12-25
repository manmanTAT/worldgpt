import bpy,sys,json,math,numpy as np,itertools,time,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from motion_utils import *
family=sys.argv[sys.argv.index('--')+1];routes=sorted(p for p in R.glob(family+'_t*') if all((p/f).exists() for f in ['geometry/scene.blend','A/camera_A.json','B/camera_B.json','geometry/cameras.npz','anchor_revisit.json']));assert routes
bpy.ops.wm.open_mainfile(filepath=str(routes[0]/'geometry/scene.blend'),load_ui=False,use_scripts=False);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();stat=[]
for ob in s.objects:
 if ob.type=='MESH' and not ob.hide_render:
  v=np.array([ob.matrix_world@Vector(c) for c in ob.bound_box]);stat.append([v.min(0),v.max(0)])
stat=np.array(stat);bounds=json.loads(s.get('pilot','{}'))['bounds'];ids=json.loads((Q/'asset_ids.json').read_text());result={};out=Q/'plans_original_extra';out.mkdir(exist_ok=True)
for aid in [a for a in ids if a in ['human_sprint','human_roll','human_ranger_slide','human_ranger_swim']]:
 if (aid=='human_ranger_swim')!=(family=='harbor_pier'):continue
 p=profile(aid);body=p['body_bounds'];C=corners(body);offset=np.array(p['root_offsets']);travel=p['root_path_length_m'];water=aid=='human_ranger_swim';geos=[]
 if travel>12 and family not in ['street','loading_yard','back_alley','factory_courtyard','street_cafe_square','factory_floor']:continue
 x0,y0,x1,y1=bounds
 if family=='loading_yard':x0,y0,x1,y1=-15,-12,15,13
 if water:x0,y0,x1,y1=-22,-20,22,-6.8
 if not water:
  floors=[]
  for x in np.arange(x0+.4,x1-.3,1.1):
   for y in np.arange(y0+.4,y1-.3,1.1):
    hit,pt,n,*_=s.ray_cast(dg,Vector((x,y,.35)),Vector((0,0,-1)),distance=.7)
    if hit and n.z>.95 and -.15<pt.z<.16:floors.append((x,y,float(pt.z)))
 else:floors=[(x,y,-1.3-.35) for x in np.arange(x0,x1,2) for y in np.arange(y0,y1,2)]
 # Prefer central positions first but explore the entire supporting floor.
 floors.sort(key=lambda p:hashlib.sha256(f'{family}:{p[0]:.3f}:{p[1]:.3f}'.encode()).hexdigest())
 for yaw in [k*math.pi/8 for k in range(16)]:
  yaw_count=0
  rot=np.array([[math.cos(yaw),-math.sin(yaw),0],[math.sin(yaw),math.cos(yaw),0],[0,0,1]]);rel=C@rot.T
  if travel>8 and ((rel[:,:,0].max()-rel[:,:,0].min()>x1-x0+2) or (rel[:,:,1].max()-rel[:,:,1].min()>y1-y0+2)):continue
  mid=(offset[0]+offset[-1])/2@rot.T
  for x,y,z in floors:
   shift=np.array([x,y,z+.006-body[:,:,2].min()])-np.array([mid[0],mid[1],0]);v=rel+shift;a=v.min(1);b=v.max(1);lo=a.min(0);hi=b.max(0)
   near=stat[np.all(stat[:,1]>lo+.005,axis=1)&np.all(stat[:,0]<hi-.005,axis=1)]
   if len(near):
    aa=np.minimum(a[:-1],a[1:]);bb=np.maximum(b[:-1],b[1:]);hit=np.all(near[None,:,1]>aa[:,None]+.005,axis=2)&np.all(near[None,:,0]<bb[:,None]-.005,axis=2)
    if hit.any():continue
   # Foot support follows the full route, not just the initial root position.
   good=True
   if not water:
    feet=np.array(p['feet_world'])@rot.T+shift
    for f in range(0,81,8):
     for foot in feet[f]:
      hit,pt,n,*_=s.ray_cast(dg,Vector((foot[0],foot[1],z+.25)),Vector((0,0,-1)),distance=.5)
      if not hit or n.z<.9 or abs(pt.z-z)>.04:good=False;break
     if not good:break
   if not good:continue
   T=np.eye(4);T[:3,:3]=rot;T[:3,3]=shift;center=((body[:,0]+body[:,1])/2-offset).mean(0);world_bounds=np.stack([a,b],1)
   geos.append(dict(transform=T.tolist(),ground_z=float(z),water=water,water_level=-1.3 if water else None));yaw_count+=1
   if yaw_count>=40:break
 result[aid]=dict(placements=geos,candidates=[]);print('GEOS',family,aid,len(geos),flush=True)
 if geos:
  Ts=np.array([g['transform'] for g in geos]);allcorn=np.einsum('gij,fkj->gfki',Ts[:,:3,:3],C)+Ts[:,None,None,:3,3];alllo=allcorn.min(2);allhi=allcorn.max(2);probe=np.arange(0,81,4);probe_c=allcorn[:,probe]
  changes=np.max(np.abs(np.diff(np.array(list(p['part_bounds'].values())),axis=1)),axis=(0,2,3));active=np.r_[changes[0],changes]>.003
  if travel>.75:active=np.r_[0,np.linalg.norm(np.diff(offset,axis=0),axis=1)]>.005
  route_order=sorted(routes,key=lambda r:('_v' in r.name,r.name))
  forced={'loading_yard':['loading_yard_t15'],'dance_studio':['dance_studio_t28_v01']}.get(family,[]);route_order.sort(key=lambda r:r.name not in forced)
  for route in route_order:
   cams={};valid=[];scores=[]
   for tag in 'AB':
    raw=json.loads((route/tag/f'camera_{tag}.json').read_text());mat=np.array([f['camera_to_world_blender'] for f in raw['frames']]);pos=np.array([f['location'] for f in raw['frames']]);K=np.array([f['K'] for f in raw['frames']]);cams[tag]=dict(matrices=mat,positions=pos)
    inv=np.linalg.inv(mat[probe]);v=np.einsum('fij,gfkj->gfki',inv[:,:3,:3],probe_c)+inv[None,:,None,:3,3];z=-v[:,:,:,2];u=K[None,probe,0,0,None]*v[:,:,:,0]/np.maximum(z,.001)+K[None,probe,0,2,None];vv=K[None,probe,1,2,None]-K[None,probe,1,1,None]*v[:,:,:,1]/np.maximum(z,.001);aa=np.stack([u.min(2),vv.min(2)],2);bb=np.stack([u.max(2),vv.max(2)],2);size=bb-aa;crop=np.maximum(0,np.minimum(bb,[576,320])-np.maximum(aa,[0,0])).prod(2)/np.maximum(.001,size.prod(2));height=np.maximum(size[:,:,0],size[:,:,1]);ok=(z.min(2)>.35)&(crop>.82)&(height>(42 if travel>8 else 60))&(height<490)
    clear=np.linalg.norm(np.maximum(np.maximum(alllo-pos[None],pos[None]-allhi),0),axis=2).min(1)>.35;ok&=clear[:,None];valid.append(ok);scores.append(height)
   ok=valid[0]&valid[1];segments=np.zeros(len(geos),int);best_window={};score=np.zeros(len(geos))
   for gi in range(len(geos)):
    for k in range(len(probe)-2):
     if ok[gi,k:k+3].all() and active[probe[k]:probe[k+2]+1].sum()>=5:
      sc=float(min(scores[0][gi,k:k+3].mean(),scores[1][gi,k:k+3].mean()))
      if sc>score[gi]:score[gi]=sc;best_window[gi]=[int(probe[k]),int(probe[k+1]),int(probe[k+2])]
   chosen=[]
   for gi in sorted(best_window,key=lambda i:-score[i])[:30]:
    bounds_world=np.stack([alllo[gi],allhi[gi]],1);vis=visibility(s,dg,cams,bounds_world,frames=best_window[gi])
    if vis<.71:continue
    g=dict(geos[gi],visible_probe_frames=[f+1 for f in best_window[gi]],minimum_probe_visibility=vis,score=float(score[gi]));chosen.append(g)
    if len(chosen)==2:break
   if chosen:result[aid]['candidates'].append(dict(source=route.name,placements=chosen,score=chosen[0]['score']));print('VALID',family,aid,len(result[aid]['candidates']),route.name,flush=True)
   if len(result[aid]['candidates'])>=75:break
 (out/(family+'.json')).write_text(json.dumps(dict(family=family,representative=routes[0].name,routes=[r.name for r in routes],assets=result)))
print('FAMILY_DONE',family,flush=True)
