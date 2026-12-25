"""Verify all 81 saved camera poses and intrinsics. usage: blender -b scene.blend --python this -- PAIR_DIR"""
import bpy,sys,json
import numpy as np
from pathlib import Path
D=Path(sys.argv[sys.argv.index('--')+1]);E=np.load(D/'geometry'/'cameras.npz');s=bpy.context.scene;W,H=576,320;out={}
assert [s.frame_start,s.frame_end]==[1,81] and s.render.resolution_x==W and s.render.resolution_y==H and s.render.resolution_percentage==100 and abs(s.render.fps/s.render.fps_base-16)<1e-8
assert s.render.pixel_aspect_x==s.render.pixel_aspect_y==1.
for tag in 'AB':
 cam=bpy.data.objects[f'Camera_{tag}'];em=ek=0.;J=json.load(open(D/tag/f'camera_{tag}.json'))
 assert len(J['frames'])==81 and [J['width'],J['height'],J['fps']]==[W,H,16]
 for f in range(1,82):
  s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();c=cam.evaluated_get(dg)
  P=np.array(c.calc_matrix_camera(dg,x=W,y=H),float);K=np.array([[P[0,0]*W/2,0,(1-P[0,2])*W/2],[0,P[1,1]*H/2,(1+P[1,2])*H/2],[0,0,1]])
  actual=np.array(c.matrix_world);expected=E[f'{tag}_camera_to_world_blender'][f-1];record=J['frames'][f-1]
  assert np.isfinite(actual).all() and np.isfinite(expected).all() and np.isfinite(K).all()
  assert np.isfinite(np.array(record['camera_to_world_blender'])).all() and np.isfinite(np.array(record['K'])).all()
  em=max(em,float(np.abs(actual-expected).max()),float(np.abs(actual-np.array(record['camera_to_world_blender'])).max()));ek=max(ek,float(np.abs(K-np.array(record['K'])).max()),float(np.abs(K-np.array([[304,0,288],[0,304,160],[0,0,1]])).max()))
 assert em<1e-4 and ek<1e-3, f'{tag}: camera mismatch matrix={em} K={ek}'
 out[tag]=dict(matrix_err=em,K_err=ek)
A0,B0=E['A_camera_to_world_blender'][0],E['B_camera_to_world_blender'][0];out['first_pose_equal']=bool(np.abs(A0-B0).max()<1e-6)
assert out['first_pose_equal'], 'A/B first camera poses differ'
out['checked_frames_per_camera']=81
print('CAMCHECK',D.name,json.dumps(out),flush=True)
