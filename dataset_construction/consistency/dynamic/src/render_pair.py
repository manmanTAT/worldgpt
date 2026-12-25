"""Render one pilot pair (colour and clay for A and B). usage: blender -b pair/geometry/scene.blend --python pilot_render.py -- PAIR_DIR DEVICE COLOR_SAMPLES WHITE_SAMPLES [FRAMES]"""
import bpy,sys,json,time
from pathlib import Path
sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parents[3]/'common/tools'))
from blender_paths import remap_loaded_assets
remap_loaded_assets()
a=sys.argv[sys.argv.index('--')+1:];D=Path(a[0]);DEV=a[1];CS,WS=int(a[2]),int(a[3]);FR=[int(x) for x in a[4].split(',')] if len(a)>4 else list(range(1,82))
s=bpy.context.scene;p=bpy.context.preferences.addons['cycles'].preferences
if DEV!='CPU':
 p.compute_device_type=DEV;p.get_devices()
 for d in p.devices:d.use=d.type==DEV
 s.cycles.device='GPU'
else:
 s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=32
s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=576,320,100;s.render.use_persistent_data=True;s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.use_adaptive_sampling=True;s.cycles.seed=810031;s.cycles.use_animated_seed=False
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.use_motion_blur=False;s.cycles.texture_limit_render='OFF'
clay=bpy.data.materials.new('neutral_clay');clay.use_nodes=True;b=next(n for n in clay.node_tree.nodes if n.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(.68,.68,.68,1);b.inputs['Roughness'].default_value=.8
# Leaf cutouts keep only their alpha silhouette in the clay pass; no colour or normal texture enters it.
cut={}
# The animated clock hands must remain visible behind the clock's glass in clay.
clock_glass=bpy.data.materials.new('neutral_clear_clock_glass');clock_glass.use_nodes=True
cn=clock_glass.node_tree;cn.nodes.clear();co=cn.nodes.new('ShaderNodeOutputMaterial');ct=cn.nodes.new('ShaderNodeBsdfTransparent');ct.inputs[0].default_value=(1,1,1,1);cn.links.new(ct.outputs[0],co.inputs['Surface'])
def white_material(m):
 if m and m.name.startswith('vintage_grandfather_clock_01_glass'):return clock_glass
 if not m or not m.use_nodes:return clay
 pr=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
 if not pr or not pr.inputs['Alpha'].is_linked:return clay
 if m.name not in cut:
  c=m.copy();c.name='clay '+m.name;nt=c.node_tree;al=nt.nodes[pr.name].inputs['Alpha'].links[0].from_socket;sh=nt.nodes.new('ShaderNodeBsdfPrincipled');sh.inputs['Base Color'].default_value=(.68,.68,.68,1);sh.inputs['Roughness'].default_value=.8;nt.links.new(al,sh.inputs['Alpha'])
  o=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
  for k in ('Volume','Displacement'):
   for l in list(o.inputs[k].links):nt.links.remove(l)
  nt.links.new(sh.outputs['BSDF'],o.inputs['Surface']);cut[m.name]=c
 return cut[m.name]
clock_hand_clay=clay.copy();clock_hand_clay.name='neutral_clock_hand_clay';clock_hand_clay.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.28,.28,.28,1)
clock_hand_meshes={o.data.as_pointer() for o in s.objects if o.name in ['asset_vintage_grandfather_clock_01_MinuteHand','asset_vintage_grandfather_clock_01_HourHand']}
slots={o.data.as_pointer():(o.data,list(o.data.materials)) for o in s.objects if o.data is not None and hasattr(o.data,'materials')}
def set_white(on):
 for dat,ms in slots.values():
  for i,m in enumerate(ms):dat.materials[i]=(clock_hand_clay if dat.as_pointer() in clock_hand_meshes else white_material(m)) if on else m
  if not ms:
   if on and not len(dat.materials):dat.materials.append(clay)
   elif not on and len(dat.materials):dat.materials.clear()
# The clay pass must not show the HDRI through windows: camera rays see neutral grey, lighting is unchanged.
w=s.world;nt=w.node_tree;out=next(n for n in nt.nodes if n.type=='OUTPUT_WORLD');src=out.inputs[0].links[0].from_socket
lp=nt.nodes.new('ShaderNodeLightPath');gate=nt.nodes.new('ShaderNodeMath');gate.operation='MULTIPLY';nt.links.new(lp.outputs['Is Camera Ray'],gate.inputs[0])
grey=nt.nodes.new('ShaderNodeBackground');grey.inputs[0].default_value=(.18,.18,.18,1);grey.inputs[1].default_value=.8;mix=nt.nodes.new('ShaderNodeMixShader');nt.links.new(gate.outputs[0],mix.inputs[0]);nt.links.new(src,mix.inputs[1]);nt.links.new(grey.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],out.inputs[0])
T={}
for kind,smp,th,bn in (('color',CS,.02,12),('white',WS,.06,4)):
 s.cycles.samples=smp;s.cycles.adaptive_threshold=th;s.cycles.max_bounces=bn;set_white(kind=='white');gate.inputs[1].default_value=0. if kind=='color' else 1.;t0=time.time()
 for tag in 'AB':
  s.camera=bpy.data.objects[f'Camera_{tag}'];out_=D/tag/f'render_{tag}_{kind}';out_.mkdir(parents=True,exist_ok=True)
  for f in FR:
   fp=out_/f'{f:04d}.png'
   if fp.exists():continue
   s.frame_set(f);temporary=fp.with_name(fp.stem+'.partial.png');s.render.filepath=str(temporary);bpy.ops.render.render(write_still=True);temporary.replace(fp)
 T[kind]=round(time.time()-t0,1)
json.dump(dict(device=DEV,color_samples=CS,white_samples=WS,frames=len(FR),seconds=T),open(D/'render_timing.json','w'),indent=1);print('RENDER_DONE',D.name,T,flush=True)
