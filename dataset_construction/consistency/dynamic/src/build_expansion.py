"""Build a checked animated replacement, preserving native hierarchy and real backgrounds."""
import bpy,sys,json,hashlib,math,itertools,time,copy,os
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from exterior import add_exterior
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "common/tools"))
from blender_paths import remap_loaded_assets
D=Path(os.environ['DYNAMIC_OUTPUT_ROOT']);Q=Path(os.environ['DYNAMIC_WORK_ROOT'])
job=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text());aid=job['asset'];out=Path(job['output'])
assert out.parent.resolve() in {(D/'train').resolve(),(D/'eval').resolve()} and job['batch']=='expansion_23x50_20261107'
p=json.loads((Q/'profiles.json').read_text())[aid];src=Path(job['source_scene'])
assert not out.exists(), 'Refuse to overwrite existing output'
assert hashlib.sha256(Path(p['asset_file']).read_bytes()).hexdigest()==p['sha256']
source_hash=hashlib.sha256((src/'geometry/scene.blend').read_bytes()).hexdigest()
assert source_hash==job['source_scene_sha256'], 'Static source scene changed'
cams={t:json.loads((src/t/f'camera_{t}.json').read_text()) for t in 'AB'}
source_cams=copy.deepcopy(cams)
if aid=='chinese_screen_panels':
 # Folding panels need clear floor behind the hinge; original room camera paths
 # can occupy that floor, so plan a fresh camera instead of discarding the space.
 extra=[];seen=set();arr=np.array(list(p['manifest']['part_bounds'].values()));native_lo=arr[:,:,0].min((0,1));native_hi=arr[:,:,1].max((0,1));moving_bounds=np.array([p['manifest']['part_bounds'][n] for n in p['manifest']['moving_parts']]);native_focus=(moving_bounds[:,:,0].min((0,1))+moving_bounds[:,:,1].max((0,1)))/2
 for original in job['placements']:
  base=np.array(original.get('reference_transform',original['transform']));key=tuple(np.round(base.ravel(),5))
  if key in seen:continue
  seen.add(key);front=base[:3,:3]@np.array([0.,-1.,0.]);front/=np.linalg.norm(front)
  native_closed=np.array([v[0] for v in p['manifest']['part_bounds'].values()]);closed_center=(native_closed[:,0].min(0)+native_closed[:,1].max(0))/2;placed_center=base[:3,:3]@closed_center+base[:3,3]
  camera_floor_offsets=[]
  for index in [0,16,40,64,80]:
   offset=np.array(source_cams['A']['frames'][index]['location'])-placed_center;offset[2]=0;camera_floor_offsets.append(offset)
  for offset in camera_floor_offsets+[front*.8,front*1.25,np.array([.8,0,0]),np.array([-.8,0,0]),np.array([0,.8,0]),np.array([0,-.8,0])]:
   g=copy.deepcopy(original);mat=base.copy();mat[:3,3]+=offset;points=np.array(list(itertools.product(*zip(native_lo,native_hi))))@mat[:3,:3].T+mat[:3,3];g.update(transform=mat.tolist(),lo=points.min(0).tolist(),hi=points.max(0).tolist(),focus=(mat[:3,:3]@native_focus+mat[:3,3]).tolist(),floor_relocated=True,adapted_clear_floor=True);extra.append(g)
 job['placements']=extra+job['placements']
def verts(ob,dg):
 ev=ob.evaluated_get(dg);mesh=ev.to_mesh();v=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get('co',v);v=v.reshape(-1,3);m=np.array(ev.matrix_world);v=v@m[:3,:3].T+m[:3,3];ev.to_mesh_clear();return v
def bvh(ob,dg):
 ev=ob.evaluated_get(dg);me=ev.to_mesh();v=[ev.matrix_world@x.co for x in me.vertices];tree=BVHTree.FromPolygons(v,[list(x.vertices) for x in me.polygons]);ev.to_mesh_clear();return tree
def bounds(ob,dg):
 ev=ob.evaluated_get(dg);v=np.array([ev.matrix_world@Vector(x) for x in ev.bound_box]);return v.min(0),v.max(0)
def cube(name,location,scale,material):
 bpy.ops.mesh.primitive_cube_add(size=1,location=location);ob=bpy.context.object;ob.name=name;ob.dimensions=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 if material:ob.data.materials.append(material)
 bevel=ob.modifiers.new('Worn structural edges','BEVEL');bevel.width=.008;bevel.segments=2
 return ob
errors=[]
for placement in job['placements']:
 try:
  cams=copy.deepcopy(source_cams);route_windows={}
  bpy.ops.wm.open_mainfile(filepath=str(src/'geometry/scene.blend'),load_ui=False,use_scripts=False);s=bpy.context.scene;s.frame_set(1)
  remap_loaded_assets()
  for im in bpy.data.images:
   if im.filepath:im.filepath=bpy.path.abspath(im.filepath)
  # Match source geometry rather than assuming appearance variants have identical furniture.
  for name in placement['removed']:assert s.objects.get(name), 'Missing replacement part: '+name
  if placement['kind']=='replace_existing':
   refs={r['name']:r for r in p['refs']}
   for name,part in placement.get('source_check_pairs',zip(placement['removed'],placement['matched_parts'])):
    expected=np.array(placement.get('reference_transform',placement['transform']))@np.array(refs[part]['matrix']);assert np.max(np.abs(np.array(s.objects[name].matrix_world)-expected))<.002,'Replacement transform changed'
  material=next((o.active_material for o in s.objects if o.type=='MESH' and o.active_material and any(k in (o.name+' '+o.active_material.name).lower() for k in ['steel','metal','gate','iron'])),None)
  for name in placement['removed']:bpy.data.objects.remove(s.objects[name],do_unlink=True)
  if placement['kind']=='replace_gate':
   # This empty returned pallet sits directly in the gate swing; clear the full
   # pallet assembly, not individual boards, in this scene copy.
   for ob in list(s.objects):
    if ob.name=='returned pallet' or ob.name.startswith('returned pallet.'):bpy.data.objects.remove(ob,do_unlink=True)
  exterior_objects=add_exterior(s,placement['kind'])
  T=Matrix(placement['transform']);kind=placement['kind'];supports=[]
  if kind=='replace_gate':
   for sign in [-1,1]:
    supports.append(cube('Dynamic gate post', (sign*1.43,-5.84,1.43),(.08,.09,2.86),material))
    for z in [.12,1.45,2.82]:supports.append(cube('Dynamic gate side rail',(sign*1.73,-5.84,z),(.52,.06,.055),material))
    for x in [1.6,1.74,1.88]:supports.append(cube('Dynamic gate infill',(sign*x,-5.84,1.47),(.025,.035,2.75),material))
  if kind=='supported_gantry':
   for x,y in itertools.product([-6.09,6.09],[-2.85,.76]):
    top=T@(Vector((x,y,-.767))+Vector(placement.get('normalization_offset',[0,0,0])));dg=bpy.context.evaluated_depsgraph_get();hit,pt,n,_,ob,_=s.ray_cast(dg,Vector((top.x,top.y,.4)),Vector((0,0,-1)),distance=1.)
    assert hit and abs(pt.z)<.15,'Gantry footing lacks level ground'
    supports.append(cube('Dynamic gantry column',(top.x,top.y,(top.z+pt.z)/2),(.22,.22,top.z-pt.z),material))
    supports.append(cube('Dynamic gantry baseplate',(top.x,top.y,pt.z+.015),(.42,.42,.03),material))
  if kind=='wall_mount':
   origin=Vector(placement['mount_position']);normal=Vector(placement['mount_normal']);dg=bpy.context.evaluated_depsgraph_get();hit,pt,n,_,ob,_=s.ray_cast(dg,origin+normal*.05,-normal,distance=.08)
   assert hit and ob.name==placement['support_object'],'Camera mount is not attached to selected wall'
  with bpy.data.libraries.load(p.get('placement_asset_file',p['asset_file']),link=False) as (a,b):b.objects=list(p['import_objects'])
  imported={ob.name:ob for ob in b.objects if ob};assert len(imported)==len(p['import_objects'])
  for ob in imported.values():s.collection.objects.link(ob)
  root=bpy.data.objects.new('Dynamic placement '+aid,None);s.collection.objects.link(root);root.matrix_world=T
  for name in p['roots']:
   ob=imported[name];ob.parent=root;ob.matrix_parent_inverse=Matrix.Identity(4)
  s.frame_set(1);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
  actor=set(imported.values());moving=[imported[n] for n in p['manifest']['moving_parts'] if imported[n].type in ['MESH','CURVE']];assert moving
  if placement.get('floor_relocated'):
   points=np.concatenate([verts(o,dg) for o in actor if o.type in ['MESH','CURVE']]);bottom=float(points[:,2].min());center=points[points[:,2]<bottom+.012].mean(0)
   # Ignore the actor itself while checking ground contact.
   for o in actor:o.hide_set(True)
   bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();hit,pt,n,_,ob,_=s.ray_cast(dg,Vector((center[0],center[1],bottom+.18)),Vector((0,0,-1)),distance=.3)
   for o in actor:o.hide_set(False)
   bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
   assert hit and abs(pt.z-bottom)<.06,'Relocated actor is not supported by floor'
  statics=[ob for ob in s.objects if ob.type=='MESH' and not ob.hide_render and ob not in actor]
  # Clear only small loose props intersecting the planned motion envelope. Architecture and furniture stay intact.
  cleared=[];pl=np.array(placement['lo']);ph=np.array(placement['hi'])
  for ob in list(statics):
   ol,oh=bounds(ob,dg);size=oh-ol
   if np.all(np.minimum(ph,oh)-np.maximum(pl,ol)>.005) and max(size)<1.1 and any(k in ob.name.lower() for k in ['hung_tools','fluid','bottle','can_','cup','jar','paper','book','loose','clutter']):
    cleared.append(ob.name);statics.remove(ob);bpy.data.objects.remove(ob,do_unlink=True)
  bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
  # Reject blocked placements before spending time on camera planning.
  pre_bounds={o:bounds(o,dg) for o in statics};pre_trees={};pre_baseline={}
  for frame in [1,21,41,61,81]:
   s.frame_set(frame);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
   checking=[o for o in actor if o.type in ['MESH','CURVE']] if frame==1 and (kind!='replace_existing' or placement.get('floor_relocated')) else moving
   for ob in checking:
    vl,vh=bounds(ob,dg);tree=None
    for other,(sl,sh) in pre_bounds.items():
     if not np.all(np.minimum(vh,sh)-np.maximum(vl,sl)>.005):continue
     if tree is None:tree=bvh(ob,dg)
     if other not in pre_trees:pre_trees[other]=bvh(other,dg)
     count=len(tree.overlap(pre_trees[other]));key=(ob.name,other.name)
     if frame==1:pre_baseline[key]=count if kind=='replace_existing' and not placement.get('floor_relocated') else 0
     assert count<=pre_baseline.get(key,0)+8,'Motion preflight blocked by '+other.name+' at '+str(frame)
  # Prefer a full original trajectory. If it hides the moving object, retime a
  # visible section of that same collision-free path instead of inventing an
  # unchecked camera position. Test closed, open and returned poses.
  windows=[(0,80)]+[(max(0,c-12),min(80,c+12)) for c in [12,24,40,56,68]]
  scores={tag:{window:[] for window in windows} for tag in 'AB'};pose_points={}
  for frame in [1,41,81]:
   s.frame_set(frame);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();vv=np.concatenate([verts(o,dg) for o in moving if 'wire' not in o.name and (aid!='covered_car' or o.name=='asset_covered_car')]);vv=vv[np.linspace(0,len(vv)-1,32,dtype=int)];pose_points[frame]=vv
   for tag in 'AB':
    for window in windows:
     for index in [window[0],sum(window)//2,window[1]]:
      origin=Vector(source_cams[tag]['frames'][index]['location']);hits=0
      for point in vv:
       delta=Vector(point)-origin;hit,pt,n,_,ob,_=s.ray_cast(dg,origin,delta.normalized(),distance=delta.length+.01);hits+=bool(hit and ob in actor and (pt-Vector(point)).length<.06)
      scores[tag][window].append(hits/len(vv))
  def path_clear(tag,window):
   positions=np.array([f['location'] for f in source_cams[tag]['frames'][window[0]:window[1]+1]]);distance=np.linalg.norm(np.maximum(np.maximum(np.array(placement['lo'])-positions,positions-np.array(placement['hi'])),0),axis=1);return distance.min()>=.32
  valid_windows={t:[w for w,values in scores[t].items() if min(values)>.15 and path_clear(t,w)] for t in 'AB'}
  if all(valid_windows.values()):
   for tag in 'AB':
    chosen=max(valid_windows[tag],key=lambda w:((w[1]-w[0]),min(scores[tag][w])));route_windows[tag]=list(chosen)
    for f,index in enumerate(np.linspace(*chosen,81)):
     a=int(index);b=min(80,a+1);u=index-a;cams[tag]['frames'][f]['location']=((1-u)*np.array(source_cams[tag]['frames'][a]['location'])+u*np.array(source_cams[tag]['frames'][b]['location'])).tolist()
  else:
   # Some source trajectories never see this newly moving prop. Plan a short
   # ground-supported dolly in the existing environment and check its clearance.
   center=np.array(placement['focus']);route=None;s.frame_set(41);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
   view_seed=int(hashlib.sha256(job['id'].encode()).hexdigest()[:8],16);radii=[2.,3.,4.5,6.];shift=(view_seed//997)%4;radii=radii[shift:]+radii[:shift];angles=np.linspace(0,2*math.pi,16,endpoint=False)+2*math.pi*(view_seed%997)/997
   for radius,angle in itertools.product(radii,angles):
    origin=center+np.array([radius*math.cos(angle),radius*math.sin(angle),0]);origin[2]=1.55;tangent=np.array([-math.sin(angle),math.cos(angle),0]);ends=[origin+tangent*u for u in [-.3,0,.3]]
    clear=True
    for point in ends:
     distance=np.linalg.norm(np.maximum(np.maximum(np.array(placement['lo'])-point,point-np.array(placement['hi'])),0))
     if distance<.32:clear=False;break
     hit,pt,n,_,ob,_=s.ray_cast(dg,Vector((point[0],point[1],2.4)),Vector((0,0,-1)),distance=2.8)
     if not hit or abs(pt.z)>.2 or n.z<.8 or ob in actor:clear=False;break
     for axis in [Vector(v) for v in [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]]:
      if s.ray_cast(dg,Vector(point),axis,distance=.3)[0]:clear=False;break
     if not clear:break
    if not clear:continue
    for frame in [41,1,81]:
     s.frame_set(frame);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
     for point in ends:
      hits=0
      for target in pose_points[frame]:
       delta=Vector(target)-Vector(point);hit,pt,n,_,ob,_=s.ray_cast(dg,Vector(point),delta.normalized(),distance=delta.length+.01);hits+=bool(hit and ob in actor and (pt-Vector(target)).length<.06)
      if hits/len(pose_points[frame])<=.2:clear=False;break
     if not clear:break
    if clear:route=(origin,tangent);break
   assert route is not None,'No collision-free visible camera route'
   origin,tangent=route;route_windows={'policy':'new checked ground-supported dolly','center':origin.tolist(),'tangent':tangent.tolist()}
   for tag,offset in [('A',-.04),('B',.04)]:
    for f,u in enumerate(np.linspace(-.24,.24,81)):cams[tag]['frames'][f]['location']=(origin+tangent*(u+offset)).tolist()
  s.frame_set(1);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
  sb={o:bounds(o,dg) for o in statics};trees={};baseline={};initial={};displacement={};visibility={t:[] for t in 'AB'};samples={}
  lo=np.array(placement['lo']);hi=np.array(placement['hi']);focus=Vector(placement['focus'])
  if kind!='replace_existing' or placement.get('floor_relocated'):
   for ob in actor:
    if ob.type not in ['MESH','CURVE'] or ob.hide_render:continue
    ol,oh=bounds(ob,dg);tree=None
    for other,(sl,sh) in sb.items():
     if not np.all(np.minimum(oh,sh)-np.maximum(ol,sl)>.005):continue
     if tree is None:tree=bvh(ob,dg)
     if other not in trees:trees[other]=bvh(other,dg)
     assert len(tree.overlap(trees[other]))<=8,'Installed asset intersects '+other.name
  # Check support geometry against static obstacles; floor contact at zero is permitted.
  for support in supports:
   sl,sh=bounds(support,dg)
   for ob,(ol,oh) in sb.items():
    if ob in supports or oh[2]<.06:continue
    overlap=np.minimum(sh,oh)-np.maximum(sl,ol)
    if np.all(overlap>.02):assert not bvh(support,dg).overlap(bvh(ob,dg)), 'Structural support intersects '+ob.name
  for f in range(1,82):
   if f in [1,21,41,61,81]:print('CHECK_FRAME',job['id'],f,flush=True)
   s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();points=[]
   for ob in moving:
    v=verts(ob,dg);assert len(v)>0;sample=v[np.linspace(0,len(v)-1,min(48,len(v)),dtype=int)];initial.setdefault(ob.name,sample.copy());displacement[ob.name]=max(displacement.get(ob.name,0),float(np.linalg.norm(sample-initial[ob.name],axis=1).max()))
    if 'wire' not in ob.name and (aid!='covered_car' or ob.name=='asset_covered_car'):points.append(v)
    # Triangle intersection checks across the complete animation, allowing only contacts already present when closed.
    vl,vh=v.min(0),v.max(0);dynamic_tree=None
    reflo,refhi=p['manifest']['part_bounds'][ob.name][f-1];refpts=np.array(list(itertools.product(*zip(reflo,refhi))));mat=np.array(T);refpts=refpts@mat[:3,:3].T+mat[:3,3]
    assert np.all(vl>=refpts.min(0)-.006) and np.all(vh<=refpts.max(0)+.006),'Imported animation differs from approved asset: '+ob.name
    for other,(ol,oh) in sb.items():
     if not np.all(np.minimum(vh,oh)-np.maximum(vl,ol)>.004):continue
     if other not in trees:trees[other]=bvh(other,dg)
     if dynamic_tree is None:dynamic_tree=bvh(ob,dg)
     overlaps=len(dynamic_tree.overlap(trees[other]));key=(ob.name,other.name)
     if f==1:baseline[key]=overlaps if kind=='replace_existing' and not placement.get('floor_relocated') else 0
     assert overlaps<=baseline.get(key,0)+8, 'Moving part intersects '+other.name+' at '+str(f)
   points=np.concatenate(points);points=points[np.linspace(0,len(points)-1,min(64,len(points)),dtype=int)];samples[f]=points
   for tag in 'AB':
    origin=Vector(cams[tag]['frames'][f-1]['location']);visible=0
    for point in points:
     delta=Vector(point)-origin;hit,pt,n,_,ob,_=s.ray_cast(dg,origin,delta.normalized(),distance=delta.length+.01)
     visible+=bool(hit and ob in actor and (pt-Vector(point)).length<.06)
    visibility[tag].append(visible/len(points))
    if f in [17,65]:assert visibility[tag][-1]>.15,'Actor occluded at required observation in '+tag
    assert sum(v<=.15 for v in visibility[tag])<=20,'Actor occluded for too much of '+tag
  assert max(displacement.values())>.005,'Animation lost during import'
  for tag in 'AB':assert np.mean(np.array(visibility[tag])>.15)>.75 and min(visibility[tag][16],visibility[tag][64])>.15, 'Actor occluded in '+tag
  # Retain safe source trajectories; reframe the newly moving object and export matching camera calibration.
  s.render.resolution_x=576;s.render.resolution_y=320;s.render.resolution_percentage=100;s.render.fps=16;s.frame_start=1;s.frame_end=81
  exports={};npz={'frame_numbers':np.arange(1,82),'timestamps_seconds':np.arange(81)/16};pixel_sizes=[]
  boxpoints=np.array(list(itertools.product(*zip(lo,hi))))
  for tag in 'AB':
   cam=s.objects['Camera_'+tag];cam.animation_data_clear();cam.data=cam.data.copy();cam.data.animation_data_clear();cam.constraints.clear();cam.parent=None;cam.rotation_mode='QUATERNION';cam.data.sensor_width=36;cam.data.sensor_fit='HORIZONTAL';cam.data.shift_x=0;cam.data.shift_y=0
   ratios=[]
   for f in range(1,82):
    origin=Vector(cams[tag]['frames'][f-1]['location']);q=(focus-origin).to_track_quat('-Z','Y');rot=np.array(q.to_matrix());v=(samples[f]-np.array(origin))@rot;assert np.min(-v[:,2])>.2
    ratios.append(np.max(np.abs(v[:,:2])/(-v[:,2,None]),axis=0))
   ratio=np.percentile(ratios,90,axis=0);lens=max(14.,min(85.,36*.43/max(ratio[0],.01),36*(320/576)*.43/max(ratio[1],.01)));lens=float(lens);cam.data.lens=lens
   rows=[]
   for f in range(1,82):
    s.frame_set(f);cam.location=cams[tag]['frames'][f-1]['location'];cam.rotation_quaternion=(focus-cam.location).to_track_quat('-Z','Y');cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);bpy.context.view_layer.update();m=np.array(cam.matrix_world);cv=m@np.diag([1,-1,-1,1]);inv=np.linalg.inv(cv);fx=lens/36*576;v=samples[f]@inv[:3,:3].T+inv[:3,3];xy=v[:,:2]/v[:,2,None]*fx;pixel_sizes.append(float(np.ptp(xy,axis=0).max()));direction=np.array(focus)-np.array(cam.location);yaw=math.degrees(math.atan2(-direction[0],direction[1]));pitch=math.degrees(math.atan2(direction[2],np.linalg.norm(direction[:2])))
    assert np.mean((abs(xy[:,0])<280)&(abs(xy[:,1])<155))>.65,'Too much of animated object cropped'
    rows.append(dict(frame=float(f),timestamp_seconds=(f-1)/16,location=list(cam.location),lens_mm=lens,sensor_width_mm=36,K=[[fx,0,288],[0,fx,160],[0,0,1]],camera_to_world_blender=m.tolist(),camera_to_world_cv=cv.tolist(),world_to_camera_cv=inv.tolist(),yaw_deg=yaw,pitch_deg=pitch,roll_deg=0.))
   exports[tag]=dict(world_id=job['id'],width=576,height=320,fps=16,frames=rows)
   for key in ['camera_to_world_blender','location','yaw_deg','pitch_deg']:npz[tag+'_'+key]=np.array([r[key] for r in rows])
  assert np.percentile(pixel_sizes,10)>=45,'Moving object too small in image'
  camera_error=0.
  for f in range(1,82):
   s.frame_set(f);bpy.context.view_layer.update()
   for tag in 'AB':camera_error=max(camera_error,float(np.max(np.abs(np.array(s.objects['Camera_'+tag].matrix_world)-exports[tag]['frames'][f-1]['camera_to_world_blender']))))
  assert camera_error<1e-5
  break
 except Exception as e:errors.append(str(e));print('PLACEMENT_REJECTED',job['id'],str(e),flush=True)
else:raise RuntimeError('No valid placement: '+str(errors))
(out/'geometry').mkdir(parents=True)
for tag in 'AB':(out/tag).mkdir();(out/tag/f'camera_{tag}.json').write_text(json.dumps(exports[tag]))
np.savez_compressed(out/'geometry/cameras.npz',**npz)
(out/'anchor_revisit.json').write_text(json.dumps(dict(world_id=job['id'],anchor=aid,anchor_center=list(focus),first_observation_frame=17,revisit_frame=65,metrics={t:dict(visible=visibility[t]) for t in 'AB'},camera_policy=route_windows.get('policy','source path section retimed and reframed')+'; first/revisit observations exported without a hidden-interval claim')))
s.frame_set(1);s.camera=s.objects['Camera_A'];s['dynamic_asset']=aid;s['batch_job_id']=job['id'];bpy.context.preferences.filepaths.save_version=0;bpy.ops.file.pack_all()
missing=[im.filepath for im in bpy.data.images if im.source=='FILE' and not im.packed_file and im.filepath and not Path(bpy.path.abspath(im.filepath)).exists()];assert not missing,missing
bpy.ops.wm.save_as_mainfile(filepath=str(out/'geometry/scene.blend'),compress=True)
meta=dict(job=job['id'],asset=aid,source=job['source'],source_scene=str(src),source_scene_sha256=source_hash,asset_sha256=p['sha256'],input_hash=hashlib.sha256((source_hash+p['sha256']+json.dumps(placement,sort_keys=True)).encode()).hexdigest(),placement=placement,exterior_objects=exterior_objects,source_path_windows=route_windows,cleared_small_props=cleared,native_hierarchy_preserved=not bool(p.get("baked_world_space_accessories")),native_rig_preserved=True,baked_world_space_accessories=p.get("baked_world_space_accessories",[]),vertex_displacement_m=displacement,visibility=visibility,minimum_projected_extent_px=min(pixel_sizes),camera_max_abs_error=camera_error,camera_files_copied_verbatim=False,collision_check='81 frames; new triangle intersections against static scene, closed-pose contacts retained',build_passed=True,frames=81,fps=16,resolution=[576,320],rejections=errors)
(out/'motion.json').write_text(json.dumps(meta,indent=2));print('BUILD_PASSED',job['id'],flush=True)
