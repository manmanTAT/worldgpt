import bpy,sys,json,pathlib,time,shutil
HERE=pathlib.Path(__file__).parent;sys.path.insert(0,str(HERE))
from bpy_extras.object_utils import world_to_camera_view
out=pathlib.Path(sys.argv[sys.argv.index('--')+1]);mode=sys.argv[-1];job=json.loads((out/'job.json').read_text());build=json.loads((out/'build.json').read_text())
frames=[1,41,81] if mode=='smoke' else list(range(1,82));root=out/mode;root.mkdir(exist_ok=True);tracks={};annotations=[]
if mode=='review':frames=[{'full_0004':55,'full_0005':35,'full_0007':53}[job['scene']]]
def emit(name,color):
 m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();e=nt.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*color,1);o=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(e.outputs[0],o.inputs[0]);return m,e
def override(kind):
 if kind=='mask':neutral,_=emit('MASK WHITE',(1,1,1))
 else:
  neutral=bpy.data.materials.new('NEUTRAL CLAY');neutral.use_nodes=True;b=neutral.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.72,.72,.72,1);b.inputs['Roughness'].default_value=.8
 cache={}
 for ob in list(bpy.context.scene.objects):
  if ob.type=='LIGHT' and kind=='mask':ob.hide_render=True
  if ob.get('batch_text'):
   if kind=='white' and ob.get('batch_overlay'):ob.hide_render=True;continue
   if kind=='mask':
    ob.data=ob.data.copy();m=ob.active_material.copy();nt=m.node_tree;coverage=nt.nodes['BATCH_COVERAGE'].outputs[0]
    e=nt.nodes.new('ShaderNodeEmission');mix=nt.nodes.new('ShaderNodeMixRGB');mix.inputs[1].default_value=(1,1,1,1);mix.inputs[2].default_value=(0,0,0,1);nt.links.new(coverage,mix.inputs[0]);nt.links.new(mix.outputs[0],e.inputs[0])
    output=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    if ob.get('batch_overlay'):
     e.inputs[0].default_value=(0,0,0,1)
     for l in list(e.inputs[0].links):nt.links.remove(l)
     tr=nt.nodes.new('ShaderNodeBsdfTransparent');mx=nt.nodes.new('ShaderNodeMixShader');nt.links.new(coverage,mx.inputs[0]);nt.links.new(tr.outputs[0],mx.inputs[1]);nt.links.new(e.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],output.inputs[0])
    else:nt.links.new(e.outputs[0],output.inputs[0])
    ob.data.materials.clear();ob.data.materials.append(m);continue
  if not ob.data or not hasattr(ob.data,'materials'):continue
  # Object material overrides preserve mesh instancing (bookshop shelves share large meshes).
  for i,slot in enumerate(list(ob.material_slots)):
   m=slot.material
   ob.material_slots[i].link='OBJECT'
   if m and m.as_pointer() in cache:ob.material_slots[i].material=cache[m.as_pointer()];continue
   replacement=neutral
   b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if m and m.use_nodes else None
   if b and (b.inputs['Alpha'].is_linked or (kind=='mask' and b.inputs['Transmission Weight'].default_value>.5)):
    replacement=m.copy();nt=replacement.node_tree;outnode=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');oldb=nt.nodes[b.name]
    if kind=='mask':
     tr=nt.nodes.new('ShaderNodeBsdfTransparent')
     if b.inputs['Transmission Weight'].default_value>.5:nt.links.new(tr.outputs[0],outnode.inputs[0])
     else:
      em=nt.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(1,1,1,1);mx=nt.nodes.new('ShaderNodeMixShader');nt.links.new(oldb.inputs['Alpha'].links[0].from_socket,mx.inputs[0]);nt.links.new(tr.outputs[0],mx.inputs[1]);nt.links.new(em.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],outnode.inputs[0])
    else:
     bs=nt.nodes.new('ShaderNodeBsdfPrincipled');bs.inputs['Base Color'].default_value=(.72,.72,.72,1);bs.inputs['Roughness'].default_value=.8;nt.links.new(oldb.inputs['Alpha'].links[0].from_socket,bs.inputs['Alpha']);nt.links.new(bs.outputs[0],outnode.inputs[0])
   if m:cache[m.as_pointer()]=replacement
   ob.material_slots[i].material=replacement
  if not ob.data.materials:ob.data.materials.append(neutral)
 if kind=='mask':
  w=bpy.data.worlds.new('Mask background');w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1);bpy.context.scene.world=w

for kind in (['mask'] if mode=='maskcheck' else ['grain'] if mode=='review' else ['grain','mask'] if mode=='smoke' else ['grain','white','mask']):
 bpy.ops.wm.open_mainfile(filepath=str(out/'scene.blend'),load_ui=False);s=bpy.context.scene
 s.render.engine='CYCLES';s.render.resolution_x=576;s.render.resolution_y=320;s.render.resolution_percentage=100;s.render.fps=16;s.render.fps_base=1
 s.render.threads_mode='FIXED';s.render.threads=4;s.render.use_persistent_data=True;s.render.use_motion_blur=False;s.render.film_transparent=False
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='BW' if kind=='mask' else 'RGB';s.render.image_settings.color_depth='8'
 pref=bpy.context.preferences.addons['cycles'].preferences;pref.compute_device_type='CUDA';pref.get_devices()
 for d in pref.devices:d.use=d.type=='CUDA'
 assert any(d.use for d in pref.devices);s.cycles.device='GPU';s.cycles.samples={'grain':80,'white':24,'mask':8}[kind];s.cycles.use_denoising=kind!='mask';s.cycles.use_animated_seed=False;s.cycles.seed=job['seed'];s.cycles.use_adaptive_sampling=kind!='mask';s.cycles.adaptive_threshold=.018;s.cycles.max_bounces=8 if kind=='grain' else 4;s.cycles.transparent_max_bounces=64
 if kind!='grain':override(kind)
 if kind=='mask':
  # These emissions encode labels, not illumination. Sampling millions of white
  # foliage triangles as mesh lights is unnecessary and can dominate CPU time.
  for mat in bpy.data.materials:mat.cycles.emission_sampling='NONE'
  s.cycles.use_light_tree=False;s.cycles.max_bounces=0
 if kind!='grain':s.render.use_compositing=False;s.render.use_sequencer=False
 if kind=='mask':s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1;s.render.dither_intensity=0
 if kind=='white':
  bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out/'white.blend'),compress=True,relative_remap=False)
 target=root/kind;target.mkdir(exist_ok=True);tracks[kind]=[]
 for f in frames:
  s.frame_set(f);bpy.context.view_layer.update();tracks[kind].append({'frame':f,'time':(f-1)/16,'camera_to_world':[list(x) for x in s.camera.matrix_world],'lens_mm':s.camera.data.lens,'sensor_width_mm':s.camera.data.sensor_width})
  if kind=='grain':
   panels=[]
   for r in build['slots']:
    from mathutils import Matrix,Vector
    F=Matrix(r['frame']);uv=[world_to_camera_view(s,s.camera,F@Vector((x*r['width_m']/2,y*r['height_m']/2,0))) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    panels.append({'id':r['id'],'text':r['text'],'font':r['artwork']['font_family'],'quad_pixels':[[p.x*576,(1-p.y)*320] for p in uv]})
   annotations.append({'frame':f,'text':panels})
  fp=target/f'{f:04d}.png'
  if mode=='maskcheck' and not fp.exists() and (out/'full/mask'/fp.name).exists():shutil.copy2(out/'full/mask'/fp.name,fp)
  if mode=='full' and kind=='mask' and not fp.exists() and (out/'maskcheck/mask'/fp.name).exists():shutil.copy2(out/'maskcheck/mask'/fp.name,fp)
  if not fp.exists():s.render.filepath=str(fp);bpy.ops.render.render(write_still=True)
  (out/'progress.json').write_text(json.dumps({'mode':mode,'kind':kind,'frame':f}))
reference=tracks.get('grain',tracks.get('mask'));assert all(x==reference for x in tracks.values())
(root/'metadata.json').write_text(json.dumps({'id':job['id'],'frames':frames,'fps':16,'resolution':[576,320],'camera':reference,'annotations':annotations,'camera_matches_all_passes':True,'camera_repair':build.get('camera_repair'),'mask':'visible glyphs black, nontext white; alpha silhouettes and glass visibility retained','job':job},ensure_ascii=False,indent=2))
print('RENDER_DONE',job['id'],mode,flush=True)
