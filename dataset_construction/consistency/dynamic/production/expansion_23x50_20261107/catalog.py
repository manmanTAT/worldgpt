import os
import bpy,sys,json,hashlib,itertools
from pathlib import Path
import numpy as np
from mathutils import Vector
D=Path(os.environ.get('WORLDGPT_DYNAMIC_ROOT',str(Path(__file__).resolve().parents[2])));Q=D/'work/expansion_23x50_20261107';R=Path(os.environ.get('WORLDGPT_STATIC_PAIR_ROOT',str(Path(__file__).resolve().parents[3]/'static/source/renders')))
Q.mkdir(parents=True,exist_ok=True)
args=sys.argv[sys.argv.index('--')+1:]
def fp(mesh):
 v=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get('co',v)
 return hashlib.sha256(np.round(v,5).tobytes()).hexdigest()
def box(ob):
 v=np.array([ob.matrix_world@Vector(c) for c in ob.bound_box]);return [v.min(0).tolist(),v.max(0).tolist()]
if args[0]=='assets':
 index=json.loads((D/'assets/library_index.json').read_text())['assets'];old={j['asset'] for j in json.loads((D/'manifest.json').read_text())['groups']}
 profiles={}
 for aid in sorted(set(index)-old):
  file=D/'assets'/aid/'animated.blend';manifest=json.loads((file.parent/'manifest.json').read_text());verify=json.loads((file.parent/'verification.json').read_text())
  assert verify['passed'] and manifest['build_passed'] and manifest['animation_verified']
  actual=hashlib.sha256(file.read_bytes()).hexdigest();assert actual==index[aid]['asset_sha256']==manifest['asset_sha256']==verify['asset_sha256']
  bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
  parts=set(manifest['part_bounds']);included=set()
  for name in parts:
   ob=s.objects.get(name);assert ob is not None,name
   included.add(ob)
   while ob.parent:ob=ob.parent;included.add(ob)
  # All non-preview objects in the asset hierarchy, including hidden rig helpers.
  roots=[ob for ob in included if ob.parent is None]
  def walk(ob):
   included.add(ob)
   for child in ob.children:walk(child)
  for ob in roots:walk(ob)
  # Follow constraint/modifier targets that may live beside the root hierarchy.
  for _ in range(5):
   before=len(included)
   for ob in list(included):
    for constraint in list(ob.constraints)+([c for b in ob.pose.bones for c in b.constraints] if ob.type=='ARMATURE' else []):
     target=getattr(constraint,'target',None)
     if target:included.add(target)
    for modifier in ob.modifiers:
     target=getattr(modifier,'object',None)
     if target:included.add(target)
    if ob.parent:included.add(ob.parent)
   if len(included)==before:break
  assert not any(ob.type in ['CAMERA','LIGHT'] for ob in included)
  refs=[]
  for name in sorted(parts):
   ob=s.objects[name]
   if ob.type=='MESH':refs.append({'name':name,'verts':len(ob.data.vertices),'hash':fp(ob.data),'matrix':np.array(ob.matrix_world).tolist()})
  profiles[aid]={'asset_file':str(file),'sha256':actual,'manifest':manifest,'refs':refs,'import_objects':sorted(ob.name for ob in included),'roots':sorted(ob.name for ob in included if ob.parent not in included)}
  print('ASSET_PROFILE',aid,len(included),profiles[aid]['roots'],flush=True)
 (Q/'profiles.json').write_text(json.dumps(profiles,ensure_ascii=False))
elif args[0]=='scene':
 P=json.loads((Q/'profiles.json').read_text());refs={};counts=set()
 for aid,p in P.items():
  for ref in p['refs']:refs.setdefault(ref['hash'],[]).append((aid,ref));counts.add(ref['verts'])
 families={}
 for p in sorted(R.iterdir()):
  if p.is_dir() and (p/'geometry/scene.blend').exists():families.setdefault(p.name.split('_t')[0],p)
 out=Q/'catalog';out.mkdir(exist_ok=True)
 for family in args[1:]:
  src=families[family];dest=out/(family+'.json')
  if dest.exists():continue
  bpy.ops.wm.open_mainfile(filepath=str(src/'geometry/scene.blend'),load_ui=False,use_scripts=False);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
  rows=[];matches=[]
  for ob in s.objects:
   if ob.type!='MESH' or ob.hide_render:continue
   row={'name':ob.name,'bounds':box(ob),'matrix':np.array(ob.matrix_world).tolist(),'verts':len(ob.data.vertices)}
   if row['verts'] in counts:
    h=fp(ob.data);row['hash']=h
    for aid,ref in refs.get(h,[]):
     T=np.array(ob.matrix_world)@np.linalg.inv(ref['matrix']);matches.append({'asset':aid,'part':ref['name'],'object':ob.name,'transform':T.tolist()})
   rows.append(row)
  data={'family':family,'source':src.name,'pilot':json.loads(s.get('pilot','{}')),'objects':rows,'matches':matches}
  dest.write_text(json.dumps(data));print('SCENE_CATALOG',family,len(rows),len(matches),flush=True)
