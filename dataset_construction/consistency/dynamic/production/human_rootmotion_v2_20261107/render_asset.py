import os
import bpy,sys,json,hashlib,numpy as np,shutil
from pathlib import Path
from mathutils import Vector
Q=Path(os.environ.get('WORLDGPT_DYNAMIC_ROOT',str(Path(__file__).resolve().parents[2])))/'work/human_rootmotion_v2_20261107';aid=sys.argv[sys.argv.index('--')+1];out=Q/'fixed'/aid;meta=json.loads((out/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(out/'animated.blend'),load_ui=False,use_scripts=False);s=bpy.context.scene;s.frame_set(1)
offsets=np.array(meta['root_offsets'])
for ob in [o for o in s.objects if o.type=='LIGHT']:
 base=ob.location.copy();ob.animation_data_clear()
 for f,v in enumerate(offsets,1):ob.location=base+Vector(v);ob.keyframe_insert('location',frame=f)
s.frame_set(1);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out/'animated.blend'),compress=True);meta['asset_sha256']=hashlib.sha256((out/'animated.blend').read_bytes()).hexdigest();(out/'manifest.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='CUDA';p.get_devices()
for d in p.devices:d.use=d.type=='CUDA'
s.cycles.device='GPU';s.cycles.samples=16;s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.render.use_persistent_data=True;s.render.resolution_x=s.render.resolution_y=384;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
asset=[o for o in s.objects if o.type=='MESH' and o.name.startswith('asset_')];rig=next(o for o in s.objects if o.type=='ARMATURE');slots={o:list(o.data.materials) for o in asset};white=bpy.data.materials.new('White material only');white.use_nodes=True;b=white.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(.75,.75,.75,1);b.inputs['Roughness'].default_value=.8
hashes={}
for kind in ['color','white']:
 folder=out/('frames' if kind=='color' else 'white_frames');folder.mkdir(exist_ok=True)
 if kind=='white':
  for o,ms in slots.items():
   for i in range(len(ms)):o.data.materials[i]=white
 for f in range(1,82):
  s.frame_set(f);bpy.context.view_layer.update();state=np.array([list(row) for o in asset+[s.camera,rig] for row in o.matrix_world]+[list(row) for b in rig.pose.bones for row in b.matrix]);h=hashlib.sha256(state.tobytes()).hexdigest()
  if kind=='color':hashes[f]=h
  else:assert hashes[f]==h,(aid,f)
  dest=folder/f'{f:04d}.png'
  if not dest.exists():tmp=folder/f'{f:04d}.partial.png';s.render.filepath=str(tmp);bpy.ops.render.render(write_still=True);tmp.replace(dest)
 for f in [1,41,81]:shutil.copy2(folder/f'{f:04d}.png',out/(('white_' if kind=='white' else '')+f'preview_{f:04d}.png'))
(out/'paired_pose_hashes.json').write_text(json.dumps(hashes));print('ASSET_RENDERED',aid,flush=True)
