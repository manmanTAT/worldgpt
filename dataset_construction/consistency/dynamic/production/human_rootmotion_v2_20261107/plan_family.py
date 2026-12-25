import bpy,sys,json,math,numpy as np,itertools,time,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from motion_utils import *
family=sys.argv[sys.argv.index('--')+1];routes=sorted(p for p in R.glob(family+'_t*') if all((p/f).exists() for f in ['geometry/scene.blend','A/camera_A.json','B/camera_B.json','geometry/cameras.npz','anchor_revisit.json']));assert routes
bpy.ops.wm.open_mainfile(filepath=str(routes[0]/'geometry/scene.blend'),load_ui=False,use_scripts=False);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();stat=[]
for ob in s.objects:
 if ob.type=='MESH' and not ob.hide_render:
  v=np.array([ob.matrix_world@Vector(c) for c in ob.bound_box]);stat.append([v.min(0),v.max(0)])
stat=np.array(stat);bounds=json.loads(s.get('pilot','{}'))['bounds'];ids=json.loads((Q/'asset_ids.json').read_text());result={};out=Q/'plans';out.mkdir(exist_ok=True)
for aid in ids:
 if (aid=='human_ranger_swim')!=(family=='harbor_pier'):continue
 p=profile(aid);body=p['body_bounds'];C=corners(body);offset=np.array(p['root_offsets']);travel=p['root_path_length_m'];water=aid=='human_ranger_swim';geos=[]
 if travel>12 and family not in ['street','loading_yard','back_alley','factory_courtyard','street_cafe_square']:continue
 x0,y0,x1,y1=bounds
 if family=='loading_yard':x0,y0,x1,y1=-15,-12,15,13
 if water:x0,y0,x1,y1=-22,-20,22,-12
 if not water:
  floors=[]
  for x in np.arange(x0+.4,x1-.3,1.1):
   for y in np.arange(y0+.4,y1-.3,1.1):
    hit,pt,n,*_=s.ray_cast(dg,Vector((x,y,.35)),Vector((0,0,-1)),distance=.7)
    if hit and n.z>.95 and -.15<pt.z<.16:floors.append((x,y,float(pt.z)))
 else:floors=[(x,y,-1.3-.35) for x in np.arange(x0,x1,2) for y in np.arange(y0,y1,2)]
 # Prefer central positions first but explore the entire supporting floor.
 floors.sort(key=lambda p:(p[0]-(x0+x1)/2)**2+(p[1]-(y0+y1)/2)**2)
 for yaw in [0,math.pi/2,math.pi,3*math.pi/2,math.pi/4,3*math.pi/4,5*math.pi/4,7*math.pi/4]:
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
   for radius in ([3.2,4.2] if water else [3.2,4.2,2.8]):
    for angles in [(-.65,.60),(-1.15,-.20),(.20,1.15)]:
     g=dict(transform=T.tolist(),ground_z=float(z),water=water,water_level=-1.3 if water else None,view_angles=list(angles),radius=radius,height=1.2,lens=20 if radius<3.6 else 24,target_local=center.tolist(),camera_policy='paired actor-follow cameras with source-trajectory perturbation')
     cams=cameras(g,p);ok,score=projected_ok(cams,v)
     if not ok or not camera_clear(cams,stat):continue
     vis=visibility(s,dg,cams,world_bounds)
     if vis<.85:continue
     vis=visibility(s,dg,cams,world_bounds,frames=range(81))
     if vis<.85:continue
     g.update(score=score,minimum_visibility=vis);geos.append(g);break
    if geos and geos[-1]['transform']==T.tolist():break
   if len(geos)>=3:break
  if len(geos)>=3:break
 result[aid]=geos;print('GEOS',family,aid,len(geos),flush=True)
 # Save partial progress for long families.
 (out/(family+'.json')).write_text(json.dumps(dict(family=family,representative=routes[0].name,routes=[r.name for r in routes],assets=result)))
print('FAMILY_DONE',family,flush=True)
