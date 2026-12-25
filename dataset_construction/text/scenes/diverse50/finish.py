import bpy,sys,json
from pathlib import Path
a=sys.argv[sys.argv.index('--')+1:];out=Path(a[0]);name=a[1]
bpy.ops.wm.open_mainfile(filepath=str(out/(name+'.blend')),load_ui=False)
assert json.loads((out/'visibility_qa.json').read_text())['passed'],'Cannot finish a scene with failed visibility'
s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=4
p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='CUDA';p.get_devices()
for d in p.devices:d.use=d.type=='CUDA'
s.cycles.device='GPU'
for f in [1,81]:
    if (out/f'preview_{f:04d}.png').exists():continue
    s.frame_set(f);s.render.filepath=str(out/f'preview_{f:04d}.png');bpy.ops.render.render(write_still=True)
s.frame_set(41);s.render.filepath=str(out/'renders/frame_')
bpy.context.preferences.filepaths.use_relative_paths=False;bpy.context.preferences.filepaths.save_version=0
sources=[im for im in bpy.data.images if im.source=='FILE'];assert all(im.packed_file or im.packed_files for im in sources)
bpy.ops.wm.save_as_mainfile(filepath=str(out/(name+'.blend')),compress=True,relative_remap=False)
(out/'complete.json').write_text(json.dumps({'frames':[1,41,81],'full_render_enabled':False,'qa_passed':json.loads((out/'visibility_qa.json').read_text())['passed']}))
