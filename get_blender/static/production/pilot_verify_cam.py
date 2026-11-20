"""Check, the way prepare_world.py does, that the saved scene's animated cameras reproduce cameras.npz. usage: blender -b scene.blend --python this -- PAIR_DIR"""
import bpy,sys,json
import numpy as np
from pathlib import Path
D=Path(sys.argv[sys.argv.index('--')+1]);E=np.load(D/'geometry'/'cameras.npz');s=bpy.context.scene;W,H=576,320;out={}
assert [s.frame_start,s.frame_end]==[1,81] and s.render.resolution_x==W and s.render.resolution_y==H and abs(s.render.fps/s.render.fps_base-16)<1e-8
for tag in 'AB':
 cam=bpy.data.objects[f'Camera_{tag}'];em=ek=0.;J=json.load(open(D/tag/f'camera_{tag}.json'))
 for f in (1,2,41,65,81):
  s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();c=cam.evaluated_get(dg)
  P=np.array(c.calc_matrix_camera(dg,x=W,y=H),float);K=np.array([[P[0,0]*W/2,0,(1-P[0,2])*W/2],[0,P[1,1]*H/2,(1+P[1,2])*H/2],[0,0,1]])
  em=max(em,float(np.abs(np.array(c.matrix_world)-E[f'{tag}_camera_to_world_blender'][f-1]).max()));ek=max(ek,float(np.abs(K-np.array(J['frames'][f-1]['K'])).max()))
 out[tag]=dict(matrix_err=em,K_err=ek)
A0,B0=E['A_camera_to_world_blender'][0],E['B_camera_to_world_blender'][0];out['first_pose_equal']=bool(np.abs(A0-B0).max()<1e-6);print('CAMCHECK',D.name,json.dumps(out),flush=True)
