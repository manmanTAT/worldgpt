"""Extend door views with real source-scene architecture and textured ground."""
import bpy,math,json,os
from pathlib import Path
from mathutils import Matrix,Vector
def add_exterior(scene,kind):
 if kind not in ['replace_gate','replace_doorway']:return []
 if scene.get('dynamic_exterior_version')==3:return []
 for ob in list(scene.objects):
  if ob.name.startswith('Exterior context ') or ob.name.startswith('Exterior textured ground'):bpy.data.objects.remove(ob,do_unlink=True)
 original=list(scene.objects);added=[]
 if kind=='replace_gate':
  transform=Matrix.Translation((0,-12,0))@Matrix.Rotation(math.pi,4,'Z')
  selected=[o for o in original if o.type=='MESH' and min((o.matrix_world@Vector(c)).y for c in o.bound_box)>5.2]
  ground=scene.objects.get('yard asphalt');ground_material=ground.active_material if ground else None
  ground_center=(0,-19,-.085);ground_size=(40,28,.16)
 else:
  catalog=json.loads((Path(os.environ['DYNAMIC_DATA_ROOT'])/'factory_courtyard.json').read_text())
  root=Path(os.environ['DYNAMIC_STATIC_ROOT'])
  matches=[root/s/catalog['source']/'geometry/scene.blend' for s in ('train','eval') if (root/s/catalog['source']/'geometry/scene.blend').is_file()]
  assert len(matches)==1, ('Missing exterior source',catalog['source'])
  source=matches[0]
  facade=[o for o in catalog['objects'] if o['bounds'][0][1]>5.2]
  with bpy.data.libraries.load(str(source),link=False) as (a,b):b.objects=[o['name'] for o in facade]
  selected=list(b.objects)
  for ob,entry in zip(selected,facade):ob.matrix_world=Matrix(entry['matrix'])
  transform=Matrix.Translation((0,-6,0))@Matrix.Rotation(math.pi,4,'Z')
  with bpy.data.libraries.load(str(source),link=False) as (a,b):b.objects=['yard asphalt']
  ground_material=b.objects[0].active_material;bpy.data.objects.remove(b.objects[0],do_unlink=True)
  scene['dynamic_exterior_source']=str(source)
  ground_center=(0,-9,-.085);ground_size=(32,20,.16)
 assert selected and ground_material,'Missing source architecture/material for exterior'
 for shift in ([-14,0,14] if kind=='replace_gate' else [0]):
  for ob in selected:
   copy=ob.copy();copy.data=ob.data;copy.animation_data_clear();copy.parent=None;copy.matrix_world=Matrix.Translation((shift,0,0))@transform@ob.matrix_world;copy.name='Exterior context '+ob.name;scene.collection.objects.link(copy);added.append(copy.name)
 if kind=='replace_doorway':
  for ob in selected:bpy.data.objects.remove(ob,do_unlink=True)
 bpy.ops.mesh.primitive_cube_add(size=1,location=ground_center);ground=bpy.context.object;ground.name='Exterior textured ground';ground.dimensions=ground_size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);ground.data.materials.append(ground_material)
 # Metre-scaled UV coordinates, preserving the source material without stretching.
 uv=ground.data.uv_layers.active
 if uv:
  for polygon in ground.data.polygons:
   axes=sorted(range(3),key=lambda i:abs(polygon.normal[i]))[:2]
   for loop in polygon.loop_indices:
    co=ground.data.vertices[ground.data.loops[loop].vertex_index].co;uv.data[loop].uv=(co[axes[0]],co[axes[1]])
 added.append(ground.name);scene['dynamic_exterior_version']=3;return added
