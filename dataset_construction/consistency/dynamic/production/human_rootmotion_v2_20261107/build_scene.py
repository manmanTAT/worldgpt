import os
import bpy,json,sys,numpy as np,hashlib,shutil,itertools,time
from pathlib import Path
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).parent))
from motion_utils import cameras,visibility,corners
D=Path(os.environ.get('WORLDGPT_DYNAMIC_ROOT',str(Path(__file__).resolve().parents[2])));Q=D/'work/human_rootmotion_v2_20261107';args=sys.argv[sys.argv.index('--')+1:];B=Path(args[0]);jid=args[1];job=next(j for j in json.loads((B/'manifest.json').read_text())['groups'] if j['id']==jid);asset=D/'assets'/job['asset']/'animated.blend';P=json.loads((asset.parent/'manifest.json').read_text());assert P['root_motion_version']=='v2';out=Path(job['output']);src=Path(job['source_dir']);asset_sha=hashlib.sha256(asset.read_bytes()).hexdigest();assert asset_sha==P['asset_sha256'];input_hash=hashlib.sha256(json.dumps(dict(job=job,asset_sha256=asset_sha,contract='root_motion_v2_original_camera_1'),sort_keys=True).encode()).hexdigest()
import fcntl
locks=Q/'build_locks';locks.mkdir(exist_ok=True);lock=(locks/(jid+'.lock')).open('a+');fcntl.flock(lock,fcntl.LOCK_EX)
if (out/'motion.json').exists():
 previous=json.loads((out/'motion.json').read_text())
 assert previous['input_hash']==input_hash
 assert (out/'geometry/scene.blend').exists()
 print('BUILD_ALREADY_VALID',jid,flush=True);sys.exit(0)
assert P['build_passed']
assert hashlib.sha256((src/'geometry/scene.blend').read_bytes()).hexdigest()==job['source_scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src/'geometry/scene.blend'),load_ui=False,use_scripts=False);s=bpy.context.scene;s.frame_set(1)
for im in bpy.data.images:
 if im.filepath:im.filepath=bpy.path.abspath(im.filepath)
# Recheck the selected trajectory against this actual source scene before importing the actor.
body=np.array(list(P['part_bounds'].values()));body=np.stack([body[:,:,0].min(0),body[:,:,1].max(0)],1);C=corners(body);stat=[]
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
for ob in s.objects:
 if ob.type=='MESH' and not ob.hide_render:
  v=np.array([ob.matrix_world@Vector(c) for c in ob.bound_box]);stat.append([v.min(0),v.max(0)])
stat=np.array(stat);source_cams={tag:json.loads((src/tag/f'camera_{tag}.json').read_text()) for tag in 'AB'};cam_data={t:dict(positions=np.array([f['location'] for f in source_cams[t]['frames']])) for t in 'AB'};placement=None
for g in job['placements']:
 T=np.array(g['transform']);v=C@T[:3,:3].T+T[:3,3];lo=v.min(1);hi=v.max(1);aa=np.minimum(lo[:-1],lo[1:]);bb=np.maximum(hi[:-1],hi[1:]);near=stat[np.all(stat[:,1]>lo.min(0)+.005,axis=1)&np.all(stat[:,0]<hi.max(0)-.005,axis=1)]
 if len(near) and (np.all(near[None,:,1]>aa[:,None]+.005,axis=2)&np.all(near[None,:,0]<bb[:,None]-.005,axis=2)).any():continue
 clear=min(float(np.linalg.norm(np.maximum(np.maximum(lo-c['positions'],c['positions']-hi),0),axis=1).min()) for c in cam_data.values())
 if clear<.35:continue
 good=True
 if not g.get('water'):
  feet=np.array(P['feet_world'])@T[:3,:3].T+T[:3,3];ground=g['ground_z']
  for ft in feet.reshape(-1,3):
   # Only a foot close to the ground needs support; a swinging foot may cross
   # a paving bevel. Test the sole footprint so millimetre bevels are not gaps.
   if ft[2]>ground+.10:continue
   support=0
   for dx,dy in [(0,0),(-.04,0),(.04,0),(0,-.04),(0,.04)]:
    hit,pt,n,*_=s.ray_cast(dg,Vector((ft[0]+dx,ft[1]+dy,ground+.25)),Vector((0,0,-1)),distance=.5)
    support+=bool(hit and n.z>.9 and abs(pt.z-ground)<.025)
   if support<3:good=False;break
 if not good:continue
 vis=visibility(s,dg,cam_data,np.stack([lo,hi],1),frames=[f-1 for f in g['visible_probe_frames']])
 if vis<.71:continue
 placement=dict(g,actual_camera_clearance=clear,actual_probe_visibility=vis);break
assert placement is not None,('No valid actual-scene placement',jid)
T=np.array(placement['transform'])
with bpy.data.libraries.load(str(asset),link=False) as (a,b):b.objects=[n for n in a.objects if n.startswith('asset_')]
col=bpy.data.collections.new('Dynamic '+job['asset']);s.collection.children.link(col)
for ob in b.objects:col.objects.link(ob)
objects=b.objects;root=bpy.data.objects.new('DynamicPlacement',None);col.objects.link(root);root.matrix_world=Matrix(T)
for ob in objects:
 if ob.parent is None:
  basis=ob.matrix_basis.copy();ob.parent=root;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=basis
meshes=[ob for ob in objects if ob.type=='MESH'];assert len(meshes)==len(P['part_bounds'])
cams={t:json.loads((src/t/f'camera_{t}.json').read_text()) for t in 'AB'};camera_error=0;bound_error=0;changes={};initial={};actual_bounds={};ground=placement['ground_z'];lowest=999;roots=[o for o in objects if o.parent==root];assert len(roots)==1;actor_root=roots[0];root_positions=[];rig=next(o for o in objects if o.type=='ARMATURE');toe_error=0
# Evaluate all 81 posed meshes after import and placement. Compare against canonical asset bounds.
for f in range(1,82):
 s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();root_positions.append(list(actor_root.matrix_world.translation));feet=np.array([list(rig.matrix_world@rig.pose.bones[n].head) for n in ['ball_l','ball_r']]);expected=np.array(P['feet_world'][f-1])@T[:3,:3].T+T[:3,3];toe_error=max(toe_error,float(np.abs(feet-expected).max()))
 for tag in 'AB':camera_error=max(camera_error,float(np.abs(np.array(s.objects['Camera_'+tag].matrix_world)-np.array(cams[tag]['frames'][f-1]['camera_to_world_blender'])).max()))
 for ob in meshes:
  ev=ob.evaluated_get(dg);me=ev.to_mesh();v=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',v);v=v.reshape(-1,3);m=np.array(ev.matrix_world);v=v@m[:3,:3].T+m[:3,3];ev.to_mesh_clear();assert np.isfinite(v).all();lowest=min(lowest,float(v[:,2].min()));sample=v[::max(1,len(v)//300)];initial.setdefault(ob.name,sample.copy());changes[ob.name]=max(changes.get(ob.name,0),float(np.linalg.norm(sample-initial[ob.name],axis=1).max()))
  # Transform back to canonical space, ensuring hierarchy and native skinning survived import.
  back=(v-T[:3,3])@T[:3,:3];box=np.array([back.min(0),back.max(0)]);bound_error=max(bound_error,float(np.abs(box-np.array(P['part_bounds'][ob.name][f-1])).max()))
  actual_bounds.setdefault(ob.name,[]).append([v.min(0).tolist(),v.max(0).tolist()])
assert bound_error<.0001,(jid,bound_error)
assert camera_error<1e-5,camera_error
assert max(changes.values())>.08,changes
assert lowest>=ground-.025,(lowest,ground)
assert toe_error<1e-4,toe_error
root_distance=float(np.linalg.norm(np.diff(np.array(root_positions),axis=0),axis=1).sum());assert abs(root_distance-P['root_path_length_m'])<.001
if P['root_motion_policy']=='native_root_motion':assert root_distance>.75
s.frame_start=1;s.frame_end=81;s.render.fps=16;s.render.fps_base=1;s.render.resolution_x=576;s.render.resolution_y=320;s.render.resolution_percentage=100;s.render.use_motion_blur=False;s.frame_set(1)
s['dynamic_asset']=job['asset'];s['dynamic_batch']=job['batch'];s['root_motion_version']='v2';bpy.context.preferences.filepaths.save_version=0;bpy.ops.file.pack_all();missing=[im.filepath for im in bpy.data.images if im.source=='FILE' and im.users and not im.packed_file];assert not missing,missing

if placement.get('water'):
 if placement.get('pool_bounds'):
  pa,pb=np.array(placement['pool_bounds']);cx,cy=(pa[:2]+pb[:2])/2;wx,wy=pb[:2]-pa[:2]
 else:cx,cy,wx,wy=0,-14.85,68,17.5
 bpy.ops.mesh.primitive_plane_add(size=2,location=(cx,cy,placement['water_level']));water=bpy.context.object;water.name='DynamicWaterSurface';water.scale=(wx/2,wy/2,1);mat=bpy.data.materials.new('Dynamic transparent water');mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.025,.19,.27,1);bs.inputs['Roughness'].default_value=.16;bs.inputs['Transmission Weight'].default_value=.35;val=mat.node_tree.nodes.new('ShaderNodeValue');val.outputs[0].default_value=.30;mat.node_tree.links.new(val.outputs[0],bs.inputs['Alpha']);noise=mat.node_tree.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=8;bum=mat.node_tree.nodes.new('ShaderNodeBump');bum.inputs['Strength'].default_value=.15;bum.inputs['Distance'].default_value=.035;mat.node_tree.links.new(noise.outputs['Fac'],bum.inputs['Height']);mat.node_tree.links.new(bum.outputs['Normal'],bs.inputs['Normal']);water.data.materials.append(mat)
 if placement.get('pool_bounds'):
  wallmat=bpy.data.materials.new('Pool blue rim');wallmat.diffuse_color=(.08,.27,.42,1);z=ground+(placement['water_level']-ground+.08)/2;h=placement['water_level']-ground+.08
  for center,scale in [((cx,pa[1]-.06,z),(wx/2+.12,.06,h/2)),((cx,pb[1]+.06,z),(wx/2+.12,.06,h/2)),((pa[0]-.06,cy,z),(.06,wy/2,h/2)),((pb[0]+.06,cy,z),(.06,wy/2,h/2))]:
   bpy.ops.mesh.primitive_cube_add(size=2,location=center);ob=bpy.context.object;ob.name='DynamicPoolRim';ob.scale=scale;ob.data.materials.append(wallmat)

for folder in ['A','B','geometry']:(out/folder).mkdir(parents=True,exist_ok=True)
for name in ['A/camera_A.json','B/camera_B.json','geometry/cameras.npz','anchor_revisit.json']:shutil.copy2(src/name,out/name)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'geometry/scene.blend'),compress=True)
motion=dict(asset=job['asset'],source_scene=str(src),source_scene_sha256=job['source_scene_sha256'],asset_sha256=asset_sha,build_passed=True,frames=81,fps=16,placement=placement,camera_max_abs_error=camera_error,canonical_bounds_max_abs_error=bound_error,max_vertex_displacement_m=changes,minimum_world_z=lowest,part_bounds=actual_bounds,textures_packed=True,all_81_frames_checked=True,input_hash=input_hash,built=time.time())
motion.update(root_motion_version='v2',root_motion_policy=P['root_motion_policy'],root_world_positions=root_positions,root_world_path_length_m=root_distance,canonical_toe_max_abs_error=toe_error,maximum_support_toe_slip_m=P['maximum_support_toe_slip_m'],camera_policy='source A/B trajectories unchanged',source_camera_files_identical=True,water_added=placement.get('water',False))
tmp=out/'motion.json.tmp';tmp.write_text(json.dumps(motion,ensure_ascii=False,indent=2));tmp.replace(out/'motion.json');print('BUILD_DONE',jid,flush=True)
