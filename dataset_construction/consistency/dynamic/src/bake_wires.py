"""Bake exact integer-frame wire geometry; preserve the lamp's native armature."""
import bpy,json,os
import numpy as np
from pathlib import Path
from mathutils import Matrix
Q=Path(os.environ['DYNAMIC_WORK_ROOT']);P=json.loads((Q/'profiles.json').read_text());p=P['desk_lamp_arm_01'];bpy.ops.wm.open_mainfile(filepath=p['asset_file'],use_scripts=False);s=bpy.context.scene
names=[n for n in p['import_objects'] if 'wire' in n and s.objects[n].type in ['MESH','CURVE']];frames={n:[] for n in names};mats={}
for f in range(1,82):
 s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 for n in names:
  ev=s.objects[n].evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles();v=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',v);m=np.array(ev.matrix_world);v=v.reshape(-1,3)@m[:3,:3].T+m[:3,3];indices=np.array([list(t.vertices) for t in me.loop_triangles],dtype=np.int64).ravel();indices=indices if len(indices) else np.repeat(np.arange(len(v)),3);frames[n].append(v[indices].astype(np.float32))
  if f==1:mats[n]=list(me.materials)
  ev.to_mesh_clear()
for n in names:
 maximum=max(len(v) for v in frames[n]);padded=[np.concatenate([v,np.repeat(v[-1:],maximum-len(v),axis=0)]) for v in frames[n]]
 old=s.objects[n];old.name=n+'_unplaced_original';old.hide_render=True;old.hide_set(True)
 me=bpy.data.meshes.new(n+'_baked_mesh');me.from_pydata(padded[0].tolist(),[],[(i,i+1,i+2) for i in range(0,maximum,3)]);me.update()
 for m in mats[n]:me.materials.append(m)
 ob=bpy.data.objects.new(n,me);s.collection.objects.link(ob);ob.matrix_world=Matrix.Identity(4);ob.shape_key_add(name='Native frame 1');me.shape_keys.use_relative=False
 for i,v in enumerate(padded[1:],start=1):
  key=ob.shape_key_add(name='Native frame '+str(i+1));key.interpolation='KEY_LINEAR';key.data.foreach_set('co',v.ravel())
 for f in range(1,82):me.shape_keys.eval_time=(f-1)*10;me.shape_keys.keyframe_insert('eval_time',frame=f)
 if n not in p['roots']:p['roots'].append(n)
s.frame_set(1);dest=Q/'desk_lamp_placement.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
p['placement_asset_file']=str(dest);p['baked_world_space_accessories']=names
(Q/'profiles.json').write_text(json.dumps(P));print('BAKED',names,flush=True)
