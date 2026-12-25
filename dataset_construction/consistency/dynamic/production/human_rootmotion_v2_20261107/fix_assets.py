import bpy,json,numpy as np,sys,hashlib,math
from pathlib import Path
from mathutils import Vector,Matrix
import argparse

parser = argparse.ArgumentParser(description="Regenerate a V2 human root-motion source asset.")
parser.add_argument("asset_id")
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
Q = Path(__file__).resolve().parents[2] / "assets/original_sources/rootmotion_v1"
aid = args.asset_id
if Path(aid).name != aid or not aid.startswith("human_"):
    parser.error("asset_id must be a known human asset identifier")
source = Q / "original_assets" / aid / "animated.blend"
if not source.is_file():
    parser.error(f"Missing source model: {source}")
out = args.output.resolve() / aid
out.mkdir(parents=True, exist_ok=True)
tracks = json.loads((Q / "native_root_tracks.json").read_text())
def native(lib,clip,t,cycles=False):
 d=tracks[str(lib)]['clips'][clip];ts=np.array(d['times']);v=np.array(d['positions']);dur=ts[-1]
 if cycles:
  n=math.floor(t);return n*v[-1]+np.array([np.interp((t-n)*dur,ts,v[:,k]) for k in range(3)])
 return np.array([np.interp(t,ts,v[:,k]) for k in range(3)])
idle=None
if aid=='human_sprint':
 bpy.ops.wm.open_mainfile(filepath=str(Q/'original_assets/human_jump/animated.blend'),load_ui=False,use_scripts=False);bpy.context.scene.frame_set(1);rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE');idle={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False);s=bpy.context.scene;root=next(o for o in s.objects if o.name.startswith('asset_') and o.parent is None);rig=next(o for o in s.objects if o.type=='ARMATURE');meshes=[o for o in s.objects if o.type=='MESH' and o.name.startswith('asset_')];rootbase=root.location.copy();offsets=np.zeros((81,3));poses=[];rigloc=[]
travel=aid in ['human_walk','human_sprint','human_crouch_walk','human_push','human_roll','human_ranger_slide','human_ranger_swim'];contact_lock=aid in ['human_walk','human_sprint','human_crouch_walk','human_push'];policy='native_root_motion' if travel else 'intentional_stationary_action'
for f in range(1,82):
 t=(f-1)/16;sample_f=float(f);mixweight=None
 if aid=='human_sprint':
  # A short native-speed burst fits real scene corridors; cadence and travel are retimed together.
  if t<.28:sample_f=1.;mixweight=t/.28
  elif t<2.78:sample_f=1+(t-.28)/2.5*(3/7*80)
  elif t<3.18:sample_f=1+3/7*80;mixweight=1-(t-2.78)/.4
  else:sample_f=1.;mixweight=0.
  offsets[f-1]=native(1,'Sprint_Loop',min(3,max(0,(t-.28)/2.5*3)),True)
 elif aid in ['human_walk','human_crouch_walk','human_push']:
  clip,cycles={'human_walk':('Walk_Loop',4),'human_crouch_walk':('Crouch_Fwd_Loop',3),'human_push':('Push_Loop',2)}[aid];offsets[f-1]=native(1,clip,(f-1)/80*cycles,True)
 elif aid=='human_roll':
  cycle=min(1,int(t//2.5));phase=t-cycle*2.5;offsets[f-1]=cycle*native(1,'Roll',1.466667)+native(1,'Roll',max(0,min(1.466667,phase-.35)))
 elif aid=='human_ranger_swim':
  d=tracks['1']['clips']['Swim_Fwd_Loop']['times'][-1];offsets[f-1]=native(1,'Swim_Fwd_Loop',(f-1)/80*round(5/d),True)
 elif aid=='human_ranger_slide':
  a=tracks['2']['clips']['Slide_Start']['times'][-1];b=tracks['2']['clips']['Slide_Loop']['times'][-1];c=tracks['2']['clips']['Slide_Exit']['times'][-1];u=t-.3
  if u<=a:offsets[f-1]=native(2,'Slide_Start',max(0,u))
  elif u<=a+b:offsets[f-1]=native(2,'Slide_Start',a)+native(2,'Slide_Loop',u-a)
  else:offsets[f-1]=native(2,'Slide_Start',a)+native(2,'Slide_Loop',b)+native(2,'Slide_Exit',max(0,min(c,u-a-b-.15)))
 s.frame_set(int(sample_f),subframe=sample_f-int(sample_f));bpy.context.view_layer.update();p={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
 if mixweight is not None:
  u=max(0,min(1,mixweight));u=u*u*(3-2*u);p={n:idle[n].lerp(v,u) for n,v in p.items()}
 poses.append(p);rigloc.append(rig.location.copy())
rig.animation_data_clear()
for f,p in enumerate(poses,1):
 s.frame_set(f);rig.location=rigloc[f-1]
 for n,mat in p.items():
  b=rig.pose.bones[n];b.rotation_mode='QUATERNION';b.matrix_basis=mat;b.keyframe_insert('location',frame=f);b.keyframe_insert('rotation_quaternion',frame=f);b.keyframe_insert('scale',frame=f)
 rig.keyframe_insert('location',frame=f)
if aid=='human_sprint':
 for f in range(1,82):
  s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();zmin=999
  for ob in meshes:
   ev=ob.evaluated_get(dg);me=ev.to_mesh();zmin=min(zmin,min((ev.matrix_world@v.co).z for v in me.vertices));ev.to_mesh_clear()
  rig.location.z+=max(0,-zmin);rig.keyframe_insert('location',frame=f)
feet=[]
for f in range(1,82):
 s.frame_set(f);bpy.context.view_layer.update();feet.append([list(rig.matrix_world@rig.pose.bones[n].head) for n in ['ball_l','ball_r']])
feet=np.array(feet);native_offsets=offsets.copy();contact_pairs=[]
if contact_lock:
 # Lock the toe during consecutive low support samples. During flight, use authored root velocity.
 thresholds=feet[:,:,2].min(0)+.025
 for i in range(1,81):
  ds=native_offsets[i]-native_offsets[i-1];prev=feet[i-1];cur=feet[i];ok=(prev[:,2]<thresholds)&(cur[:,2]<thresholds);ids=np.flatnonzero(ok)
  if len(ids):
   # Prefer the lower support toe, avoiding averaging a lifting foot into the planted contact.
   k=int(ids[np.argmin(np.maximum(prev[ids,2],cur[ids,2]))]);ds[:2]=prev[k,:2]-cur[k,:2];contact_pairs.append((i,k))
  offsets[i]=offsets[i-1]+ds
offsets[:,2]=0
root.animation_data_clear()
for f,p in enumerate(offsets,1):root.location=rootbase+Vector(p);root.keyframe_insert('location',frame=f)
for ob in [root,rig]:
 for layer in ob.animation_data.action.layers:
  for strip in layer.strips:
   for bag in strip.channelbags:
    for fc in bag.fcurves:
     for k in fc.keyframe_points:k.interpolation='LINEAR'
parts={o.name:[] for o in meshes};first={};changes={};low=999.;pose_loop_error=0.;feet_world=[]
for f in range(1,82):
 s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();feet_world.append([list(rig.matrix_world@rig.pose.bones[n].head) for n in ['ball_l','ball_r']])
 for ob in meshes:
  ev=ob.evaluated_get(dg);me=ev.to_mesh();v=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',v);v=v.reshape(-1,3);m=np.array(ev.matrix_world);v=v@m[:3,:3].T+m[:3,3];ev.to_mesh_clear();assert np.isfinite(v).all();parts[ob.name].append([v.min(0).tolist(),v.max(0).tolist()]);low=min(low,float(v[:,2].min()));sample=v[::max(1,len(v)//300)];first.setdefault(ob.name,sample.copy());changes[ob.name]=max(changes.get(ob.name,0),float(np.linalg.norm(sample-first[ob.name],axis=1).max()))
  if f==81:pose_loop_error=max(pose_loop_error,float(np.linalg.norm(sample-offsets[-1]-first[ob.name],axis=1).max()))
distance=float(np.linalg.norm(np.diff(offsets,axis=0),axis=1).sum());assert (distance>.75) if travel else distance<1e-6
fw=np.array(feet_world);slips=[float(np.linalg.norm(fw[i,k,:2]-fw[i-1,k,:2])) for i,k in contact_pairs];assert not slips or max(slips)<1e-4
assert low>-.025,(aid,low)
# Track the moving actor for the asset preview, retaining a visible one-metre checker grid.
cam=s.camera;original_cam=cam.location.copy()
for f,p in enumerate(offsets,1):cam.location=original_cam+Vector(p);cam.keyframe_insert('location',frame=f)
floor=next((o for o in s.objects if o.name=='Preview floor'),None)
if floor:
 mat=floor.data.materials[0];nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');tex=nt.nodes.new('ShaderNodeTexChecker');coord=nt.nodes.new('ShaderNodeTexCoord');mapping=nt.nodes.new('ShaderNodeVectorMath');mapping.operation='SCALE';mapping.inputs[3].default_value=.5;nt.links.new(coord.outputs['Object'],mapping.inputs[0]);nt.links.new(mapping.outputs[0],tex.inputs['Vector']);tex.inputs['Scale'].default_value=2;tex.inputs['Color1'].default_value=(.28,.32,.36,1);tex.inputs['Color2'].default_value=(.57,.61,.65,1);nt.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
s.frame_set(1);s['root_motion_version']='v2';s['root_motion_policy']=policy;s.frame_start=1;s.frame_end=81;s.render.fps=16;bpy.context.preferences.filepaths.save_version=0;bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'animated.blend'),compress=True)
old=json.loads((source.parent/'manifest.json').read_text());old.update(asset=aid,asset_sha256=hashlib.sha256((out/'animated.blend').read_bytes()).hexdigest(),root_motion_version='v2',root_motion_policy=policy,root_offsets=offsets.tolist(),root_path_length_m=distance,root_net_displacement_m=float(np.linalg.norm(offsets[-1]-offsets[0])),native_root_path_length_m=float(np.linalg.norm(np.diff(native_offsets,axis=0),axis=1).sum()),native_root_provenance={k:dict(filename=v['filename'],sha256=v['sha256']) for k,v in tracks.items()},foot_contact_samples=len(slips),maximum_support_toe_slip_m=max(slips,default=0),foot_lock_applied=contact_lock,part_bounds=parts,max_vertex_displacement_m=changes,minimum_z=low,loop_error_m=None,pose_loop_error_m=pose_loop_error,world_space_loop=False if travel else True,selection_approved=True,visual_review_passed=False,build_passed=True,frames=81,fps=16,source_before_fix=str(source),source_before_fix_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
old['feet_world']=fw.tolist()
(out/'manifest.json').write_text(json.dumps(old,ensure_ascii=False,indent=2));(out/'verification.json').write_text(json.dumps(dict(passed=True,scope='root_motion_geometry_all_81_frames',root_motion_version='v2',asset_sha256=old['asset_sha256'],root_path_length_m=distance,maximum_support_toe_slip_m=max(slips,default=0),frames=81,fps=16,preview_verified=False),indent=2));print('FIXED',aid,distance,max(slips,default=0),flush=True)
