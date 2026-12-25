#!/usr/bin/env python3
"""Prepare each world end to end; persist only its training cache and surface slots.
Geometry, correspondence maps and memory RGB stay in memory. Blender uses a temporary
mesh archive on /dev/shm which is removed when that world finishes or raises an error.
Default: eight GPU workers dynamically claim worlds; existing final results are reused.
"""


import argparse
from contextlib import contextmanager
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

import numpy as np

BLENDER_MODE = "--export-blender" in sys.argv
if BLENDER_MODE:
    import bpy
else:
    import torch
    import torch.nn.functional as F
    import nvdiffrast.torch as dr

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 << 20), b''):
            h.update(block)
    return h.hexdigest()


def has_animation(data):
    ad = getattr(data, 'animation_data', None)
    return bool(ad and (ad.action or ad.drivers or ad.nla_tracks))


def static_smoothing_nodes(group):
    allowed = {'NodeGroupInput', 'NodeGroupOutput', 'NodeReroute', 'NodeFrame',
               'GeometryNodeSetShadeSmooth', 'GeometryNodeInputMeshEdgeAngle',
               'GeometryNodeInputEdgeSmooth', 'GeometryNodeInputShadeSmooth',
               'FunctionNodeBooleanMath', 'FunctionNodeCompare'}
    return bool(group and not has_animation(group) and
                all(n.bl_idname in allowed for n in group.nodes))


def original_animated(obj):
    current = obj
    while current is not None:
        if current.animation_data or current.constraints:
            return True
        current = current.parent
    if obj.data.shape_keys and obj.data.shape_keys.animation_data:
        return True
    return any(m.type in {'ARMATURE', 'NODES', 'MESH_SEQUENCE_CACHE',
                         'MESH_CACHE', 'CLOTH', 'SOFT_BODY', 'FLUID',
                         'SURFACE_DEFORM', 'MESH_DEFORM', 'WAVE'} for m in obj.modifiers)



def animated(obj):
    if not globals().get("STATIC_LIBRARY_CLASSIFIER", False):
        return original_animated(obj)

    current = obj
    while current is not None:
        if has_animation(current) or current.constraints:
            return True
        current = current.parent
    if has_animation(obj.data):
        return True
    if obj.data.shape_keys and has_animation(obj.data.shape_keys):
        return True
    for modifier in obj.modifiers:
        if modifier.type == 'NODES':
            if not static_smoothing_nodes(modifier.node_group):
                return True
        elif modifier.type in {'ARMATURE', 'MESH_SEQUENCE_CACHE', 'MESH_CACHE',
                               'CLOTH', 'SOFT_BODY', 'FLUID', 'SURFACE_DEFORM',
                               'MESH_DEFORM', 'WAVE'}:
            return True
    return False



def uncertain_material(obj, material_index=None):
    slots = obj.material_slots if material_index is None else [obj.material_slots[material_index]]
    for slot in slots:
        mat = slot.material
        if mat is None:
            continue
        if mat.diffuse_color[3] < .99:
            return True
        if not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type in {'BSDF_GLASS', 'BSDF_TRANSPARENT', 'BSDF_REFRACTION'}:
                return True
            if node.type == 'BSDF_PRINCIPLED':
                for name in ('Transmission Weight', 'Transmission', 'Alpha'):
                    inp = node.inputs.get(name)
                    if inp is not None and (inp.is_linked or
                        (float(inp.default_value) > .01 if name != 'Alpha'
                         else float(inp.default_value) < .99)):
                        return True
    return False


def collect(objects, deps, ids, dynamic, topology=None):
    vertices, triangles, object_ids, trusted, opaque = [], [], [], [], []
    vertex_ids, surface_ids = [], []
    base = 0
    for obj in objects:
        eo = obj.evaluated_get(deps)
        mesh = eo.to_mesh()
        try:
            if mesh is None or not len(mesh.vertices):
                if topology is not None:
                    topology.setdefault(obj.name, dict(valid=False))['valid'] = False
                continue
            co = np.empty(len(mesh.vertices) * 3, np.float32)
            mesh.vertices.foreach_get('co', co)
            co = co.reshape(-1, 3).astype(np.float64)
            mw = np.array(eo.matrix_world, np.float64)
            co = co @ mw[:3, :3].T + mw[:3, 3]
            mesh.calc_loop_triangles()
            tr = np.empty(len(mesh.loop_triangles) * 3, np.int32)
            mesh.loop_triangles.foreach_get('vertices', tr)
            tr = tr.reshape(-1, 3)
            risky = uncertain_material(obj)
            risky_faces = np.full(len(tr), risky, dtype=bool)
            if dynamic and len(obj.material_slots):
                # A transparent hair/eyelash slot must not invalidate opaque body faces.
                materials = np.empty(len(tr), np.int32)
                mesh.loop_triangles.foreach_get('material_index', materials)
                risks = np.array([uncertain_material(obj, i) for i in range(len(obj.material_slots))])
                known = (materials >= 0) & (materials < len(risks))
                risky_faces = np.ones(len(tr), dtype=bool)
                risky_faces[known] = risks[materials[known]]
            vertices.append(co)
            triangles.append(tr + base)
            object_ids.append(np.full(len(tr), ids[obj.name], np.int32))
            stable = False
            if dynamic and topology is not None:
                # Check polygon connectivity separately from Blender's tessellation:
                # deformed quads may flip a diagonal without changing mesh topology.
                loops = np.empty(len(mesh.loops), np.int32)
                mesh.loops.foreach_get('vertex_index', loops)
                sizes = np.empty(len(mesh.polygons), np.int32)
                mesh.polygons.foreach_get('loop_total', sizes)
                if obj.name not in topology:
                    topology[obj.name] = dict(valid=True, vertices=len(co), triangles=tr.copy(),
                        loops=loops, sizes=sizes, stable_triangles=np.ones(len(tr), dtype=bool),
                        vertex_start=sum(v.get('vertices', 0) for v in topology.values()),
                        surface_start=sum(len(v.get('triangles', [])) for v in topology.values()))
                item = topology[obj.name]
                item['valid'] &= (item.get('vertices') == len(co)
                                  and np.array_equal(item.get('loops'), loops)
                                  and np.array_equal(item.get('sizes'), sizes)
                                  and item.get('triangles', np.empty((0, 3))).shape == tr.shape)
                stable = item['valid']
                if stable:
                    # Only consistently triangulated patches provide exact barycentric transport.
                    item['stable_triangles'] &= (item['triangles'] == tr).all(axis=1)
                vertex_ids.append(np.arange(len(co), dtype=np.int32) + item['vertex_start']
                                  if stable else np.full(len(co), -1, np.int32))
                surface_ids.append(np.arange(len(tr), dtype=np.int32) + item['surface_start']
                                   if stable else np.full(len(tr), -1, np.int32))
            trusted.append((~risky_faces & (not dynamic or stable)).astype(np.uint8))
            opaque.append((~risky_faces).astype(np.uint8))
            base += len(co)
        finally:
            eo.to_mesh_clear()
    return dict(
        vertices=np.concatenate(vertices) if vertices else np.zeros((0, 3), np.float64),
        triangles=np.concatenate(triangles) if triangles else np.zeros((0, 3), np.int32),
        object_ids=np.concatenate(object_ids) if object_ids else np.zeros(0, np.int32),
        trusted=np.concatenate(trusted) if trusted else np.zeros(0, np.uint8),
        opaque=np.concatenate(opaque) if opaque else np.zeros(0, np.uint8),
        vertex_ids=np.concatenate(vertex_ids) if vertex_ids else np.full(base, -1, np.int32),
        surface_ids=np.concatenate(surface_ids) if surface_ids else np.full(sum(len(t) for t in triangles), -1, np.int32))

class GPUScene:

    def __init__(self, folder, edge_pixels=2, normal_cos=0.9, plane_tol=0.0005, dynamic_memory=True):
        self.folder = Path(folder)
        self.device = torch.device('cuda')
        if not torch.cuda.is_available():
            raise RuntimeError('CUDA required; no CPU mask fallback')
        self.edge_pixels = edge_pixels
        self.normal_cos = normal_cos
        self.plane_tol = plane_tol
        self.meta = load_geometry_meta(self.folder)
        self.dynamic_memory = dynamic_memory
        self.dynamic_supported = self.meta.get('dynamic_supported_ids', []) if dynamic_memory else []
        self.unstable_surfaces = self.meta.get('dynamic_unstable_surface_ids', [])
        self.packed = self.folder.is_file()
        self.cache_keys = set()
        if self.packed:
            with np.load(self.folder, allow_pickle=False) as archive:
                self.cache_keys = set(archive.files)
        with open_geometry_arrays(self.folder, 'cameras') as data:
            (self.W, self.H) = (int(data['width']), int(data['height']))
            self.origin = np.median(data['centers'], axis=0).astype(np.float64)
            translate = np.eye(4)
            translate[:3, 3] = self.origin
            self.clips = torch.as_tensor(data['clip'] @ translate, dtype=torch.float64, device=self.device)
            self.centers = torch.as_tensor(data['centers'] - self.origin, dtype=torch.float32, device=self.device)
        self.count = len(self.clips)
        self.static = self.load_mesh(self.folder, 'static')
        self.context = dr.RasterizeCudaContext()
        self.frames = []
        (yy, xx) = torch.meshgrid(torch.arange(self.H, device=self.device), torch.arange(self.W, device=self.device), indexing='ij')
        (self.xx, self.yy) = (xx.float(), yy.float())
        self.screen = torch.stack(((self.xx + 0.5) * 2 / self.W - 1, 1 - (self.yy + 0.5) * 2 / self.H, torch.zeros_like(self.xx), torch.ones_like(self.xx)), -1)

    def load_mesh(self, path, section):
        with open_geometry_arrays(path, section) as d:
            result = dict(vertices=torch.as_tensor(d['vertices'] - self.origin, dtype=torch.float32, device=self.device), triangles=torch.as_tensor(d['triangles'], dtype=torch.int32, device=self.device), objects=torch.as_tensor(d['object_ids'], dtype=torch.int32, device=self.device), trusted=torch.as_tensor(d['trusted'].astype(bool), device=self.device), opaque=torch.as_tensor(d['opaque'].astype(bool), device=self.device))
            result['surface_ids'] = torch.full_like(result['objects'], -1)
            if section.startswith('dynamic_'):
                supported = torch.isin(result['objects'], torch.tensor(self.dynamic_supported, device=self.device))
                result['trusted'] &= supported
                if self.dynamic_supported:
                    result['surface_ids'] = torch.as_tensor(d['surface_ids'], device=self.device)
                    if self.unstable_surfaces:
                        result['trusted'] &= ~torch.isin(result['surface_ids'], torch.tensor(self.unstable_surfaces, device=self.device))
                    result['surface_ids'] = torch.where(result['trusted'], result['surface_ids'], -1)
            return result

    def load_motion(self):
        """CPU vertex trajectories, shared by A/B; only one source frame is staged on GPU.

        Mesh identity is checked over the complete clip before any correspondences are used.
        World-space slots remain static-only; these trajectories are for RGB memory.
        """
        if not self.dynamic_supported:
            return None
        count = self.meta['dynamic_vertex_count']
        triangle_count = self.meta['dynamic_surface_count']
        triangles = np.zeros((triangle_count, 3), dtype=np.int64)
        vertices = []
        for index in range(self.count):
            with open_geometry_arrays(self.folder, 'dynamic_%06d' % index) as data:
                ids = data['vertex_ids']
                frame = np.zeros((count, 3), dtype=np.float64)
                good = ids >= 0
                frame[ids[good]] = data['vertices'][good]
                if index == 0:
                    surfaces = data['surface_ids']
                    good_surface = (surfaces >= 0) & np.isin(data['object_ids'], self.dynamic_supported)
                    triangles[surfaces[good_surface]] = ids[data['triangles'][good_surface]]
                vertices.append(torch.from_numpy(frame))
        return dict(vertices=vertices, triangles=torch.as_tensor(triangles, device=self.device),
                    cached_frame=None, cached_vertices=None)

    def raster(self, index):
        mesh = self.static
        section = 'dynamic_%06d' % index
        exists = section + '__vertices' in self.cache_keys if self.packed else (self.folder / (section + '.npz')).is_file()
        if exists:
            d = self.load_mesh(self.folder, section)
            mesh = dict(vertices=torch.cat((mesh['vertices'], d['vertices'])), triangles=torch.cat((mesh['triangles'], d['triangles'] + len(mesh['vertices']))), objects=torch.cat((mesh['objects'], d['objects'])), trusted=torch.cat((mesh['trusted'], d['trusted'])), opaque=torch.cat((mesh['opaque'], d['opaque'])), surface_ids=torch.cat((mesh['surface_ids'], d['surface_ids'])))
        (xyz, tri) = (mesh['vertices'], mesh['triangles'])
        clip = self.clips[index].float()
        vh = F.pad(xyz, (0, 1), value=1)
        positions = (vh @ clip.T)[None].contiguous()
        chunk_size = 4_000_000 if len(tri) > 16_000_000 else len(tri)
        best = ids = None
        for offset in range(0, len(tri), chunk_size):
            block, _ = dr.rasterize(self.context, positions,
                                    tri[offset:offset + chunk_size].contiguous(),
                                    resolution=[self.H, self.W], grad_db=False)
            block = block[0]
            hit = block[..., 3] > 0
            block_ids = torch.where(hit, block[..., 3].long() - 1 + offset, -1)
            if best is None:
                best, ids = block, block_ids
            else:
                replace = hit & ((ids < 0) | (block[..., 2] < best[..., 2]))
                best = torch.where(replace[..., None], block, best)
                ids = torch.where(replace, block_ids, ids)
        raster = best.flip(0).contiguous()
        ids = ids.flip(0).contiguous()
        tid = ids.clamp_min(0)
        # Only raster-hit triangles contribute to pixel normals. Deduplicate
        # their IDs so work is bounded by the number of pixels.
        visible_triangles, pixel_to_triangle = torch.unique(tid, return_inverse=True)
        tv = xyz[tri[visible_triangles].long()]
        normal_tri = F.normalize(torch.cross(tv[:, 1] - tv[:, 0], tv[:, 2] - tv[:, 0], dim=-1), dim=-1)
        normals = normal_tri[pixel_to_triangle]
        inv = torch.linalg.inv(self.clips[index]).float()
        near = self.screen @ inv.T
        near = near[..., :3] / near[..., 3:4]
        cam = self.centers[index]
        ray = near - cam
        vertex = xyz[tri[tid, 0].long()]
        denominator = (ray * normals).sum(-1)
        safe_denominator = torch.where(denominator.abs() > 1e-10, denominator, torch.ones_like(denominator))
        distance = ((vertex - cam) * normals).sum(-1) / safe_denominator
        position = cam + ray * distance[..., None]
        projected = F.pad(position, (0, 1), value=1) @ clip.T
        depth = projected[..., 3]
        ndc = projected[..., :3] / depth[..., None].clamp_min(1e-08)
        x = (ndc[..., 0] + 1) * self.W / 2 - 0.5
        y = (1 - ndc[..., 1]) * self.H / 2 - 0.5
        error = torch.maximum((x - self.xx).abs(), (y - self.yy).abs())
        valid = (ids >= 0) & (denominator.abs() > 1e-10) & (distance > 0)
        valid &= torch.isfinite(position).all(-1) & (error < 0.1)
        objects = torch.where(valid, mesh['objects'][tid], -1)
        trusted = valid & mesh['trusted'][tid]
        opaque = valid & mesh['opaque'][tid]
        return dict(position=position, normal=normals, valid=valid, objects=objects, safe=trusted, depth=depth, opaque=opaque, surface_ids=torch.where(trusted, mesh['surface_ids'][tid], -1), identity_error=error[trusted].max() if trusted.any() else torch.tensor(0.0))

    def prepare(self):
        for i in range(self.count):
            self.frames.append(self.raster(i))
            if i % 10 == 0 or i == self.count - 1:
                print('GPU_RASTER', i, self.count, flush=True)

    def project(self, points, index):
        clip = self.clips[index].float()
        q = F.pad(points, (0, 1), value=1) @ clip.T
        ndc = q[:, :3] / q[:, 3:].clamp_min(1e-08)
        x = (ndc[:, 0] + 1) * self.W / 2 - 0.5
        y = (1 - ndc[:, 1]) * self.H / 2 - 0.5
        return (q, ndc, x, y)

def load_geometry_meta(path):
    path = Path(path)
    if path.is_dir():
        return json.loads((path / 'meta.json').read_text())
    with np.load(path, allow_pickle=False) as data:
        return json.loads(data['meta_json'].tobytes().decode('utf-8'))

class _GeometrySection:

    def __init__(self, archive, section):
        (self.archive, self.prefix) = (archive, section + '__')

    def __getitem__(self, key):
        return self.archive[self.prefix + key]

@contextmanager
def open_geometry_arrays(path, section):
    path = Path(path)
    if path.is_dir():
        with np.load(path / (section + '.npz'), allow_pickle=False) as data:
            yield data
    else:
        with np.load(path, allow_pickle=False) as data:
            yield _GeometrySection(data, section)

def npy_bytes(array):
 stream=io.BytesIO();np.save(stream,array,allow_pickle=False);return stream.getvalue()
def blender_export():
 global STATIC_LIBRARY_CLASSIFIER
 root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
 STATIC_LIBRARY_CLASSIFIER = root.name.startswith('pair_gothic_library_')
 print('STATIC_LIBRARY_CLASSIFIER', STATIC_LIBRARY_CLASSIFIER, flush=True)
 output=Path(sys.argv[sys.argv.index('--')+2]).resolve()
 # bench_prep generalization: any world root directly under the bench directory.
 assert root.parent == TEMP_ROOT.resolve() and root.name.startswith("pair_") and (root/"geometry").is_dir()
 assert output.parent==root/'geometry' and output.name=='gpu_scene.pending.npz'
 if output.exists():raise RuntimeError('Pending cache already exists; inspect rather than overwrite')
 sys.path.insert(0, str(CONSTRUCTION / "common/tools"))
 from blender_paths import remap_loaded_assets
 bpy.ops.wm.open_mainfile(filepath=str(root/'geometry/scene.blend'),load_ui=False,use_scripts=False)
 remap_loaded_assets()
 W,H,count,first=576,320,81,1
 expected=np.load(root/'geometry/cameras.npz',allow_pickle=False)
 assert np.array_equal(expected['frame_numbers'],np.arange(1,82))
 candidates=[]
 seen=[]
 for trial in bpy.data.scenes:
  if [trial.frame_start,trial.frame_end]!=[first,count]:continue
  if abs(trial.render.fps/trial.render.fps_base-16)>=1e-8:continue
  # pilot_render.py overrides the saved authoring size (often 768x432).
  # Reproduce its actual 576x320 render settings in this temporary process.
  # The complete camera trajectory and intrinsics are still checked below.
  trial.render.resolution_x=W;trial.render.resolution_y=H
  trial.render.resolution_percentage=100
  bpy.context.window.scene=trial
  bpy.context.view_layer.update()
  cameras=[obj for obj in trial.objects if obj.type=='CAMERA'
           and obj.name in bpy.context.view_layer.objects]
  seen.append((trial.name,[obj.name for obj in cameras]))
  errors={route:{obj.name:[0.,0.] for obj in cameras} for route in ('A','B')}
  for index in (0,1,40,80):
   trial.frame_set(first+index);bpy.context.view_layer.update()
   deps=bpy.context.evaluated_depsgraph_get()
   for obj in cameras:
    cam=obj.evaluated_get(deps)
    if cam.data.type!='PERSP':continue
    P=np.array(cam.calc_matrix_camera(
      deps,x=W,y=H,scale_x=trial.render.pixel_aspect_x,
      scale_y=trial.render.pixel_aspect_y),np.float64)
    world=np.array(cam.matrix_world,np.float64)
    K=np.array([[P[0,0]*W/2,0,(1-P[0,2])*W/2],
                [0,P[1,1]*H/2,(1+P[1,2])*H/2],[0,0,1]])
    for route in ('A','B'):
     pair=errors[route][obj.name]
     pair[0]=max(pair[0],float(np.abs(
       world-expected[route+'_camera_to_world_blender'][index]).max()))
     pair[1]=max(pair[1],float(np.abs(K-expected[route+'_K'][index]).max()))
  matches=[]
  for cam_a in cameras:
   for cam_b in cameras:
    if cam_a.name==cam_b.name:continue
    ea,eb=errors['A'][cam_a.name],errors['B'][cam_b.name]
    if ea[0]<1e-5 and eb[0]<1e-5 and ea[1]<1e-3 and eb[1]<1e-3:
     matches.append((sum(ea)+sum(eb),cam_a.name,cam_b.name))
  if matches:
   _,name_a,name_b=min(matches)
   matched={'A':name_a,'B':name_b}
   priority=0 if trial.name=='Anchor81_Color' else 1 if 'color' in trial.name.lower() else 2
   candidates.append((priority,trial.name,trial,matched))
 if not candidates:
  raise RuntimeError(f'No scene/camera pair matches cameras.npz: {seen}')
 _,_,scene,camera_names=min(candidates,key=lambda item:(item[0],item[1]))
 bpy.context.window.scene=scene
 scene.frame_set(first);bpy.context.view_layer.update()
 print('SCENE_CAMERA_MATCH',root.name,scene.name,camera_names,flush=True)
 def visible_meshes():
  names=set()
  def walk(c,hidden=False):
   hidden=hidden or c.hide_render
   if not hidden:names.update(o.name for o in c.objects)
   for child in c.children:walk(child,hidden)
  walk(scene.collection)
  return sorted([o for o in scene.objects if o.type=='MESH' and not o.hide_render and o.name in names and o.name in bpy.context.view_layer.objects],key=lambda o:o.name)
 meshes=visible_meshes();assert meshes
 names=[o.name for o in meshes];ids={n:i for i,n in enumerate(names)}
 # The Blender worker reads a temporary copy, so use the source type passed by the launcher.
 force_static_world = os.environ.get('WORLDGPT_WORLD_IS_STATIC') == '1'
 if force_static_world:
  static=list(meshes);moving=[]
 else:
  static=[o for o in meshes if not animated(o)];moving=[o for o in meshes if animated(o)]
 print('GEOMETRY_MODE', 'STATIC_WORLD_LIBRARY' if force_static_world else 'AUTO',
       'static',len(static),'dynamic',len(moving),flush=True)
 deps=bpy.context.evaluated_depsgraph_get()
 sections={r:dict(clip=[],centers=[],c2w=[],K=[]) for r in ['A','B']}
 manifest=dict(schema='pair_packed_geometry_v1',source_npz_files=3+(count if moving else 0),array_sha256={})
 topology={}
 counts={};matrix_error={r:0. for r in ['A','B']};K_error={r:0. for r in ['A','B']}
 with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as archive:
  def store(section,data):
   for key,value in data.items():
    name=section+'__'+key+'.npy';value=npy_bytes(np.asarray(value))
    archive.writestr(name,value);manifest['array_sha256'][name]=hashlib.sha256(value).hexdigest()
  geometry=collect(static,deps,ids,False);store('static',geometry)
  counts['static_vertices']=len(geometry['vertices']);counts['static_triangles']=len(geometry['triangles'])
  assert len(geometry['triangles'])>0 or moving
  del geometry
  print('PAIR_STATIC',root.name,len(static),'moving',len(moving),counts,flush=True)
  for i in range(count):
   scene.frame_set(first+i);bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
   if [o.name for o in visible_meshes()]!=names:raise RuntimeError('Animated object/collection visibility requires explicit handling')
   for route,name in camera_names.items():
    cam=scene.objects[name].evaluated_get(deps);assert cam.data.type=='PERSP'
    P=np.array(cam.calc_matrix_camera(deps,x=W,y=H,scale_x=scene.render.pixel_aspect_x,scale_y=scene.render.pixel_aspect_y),np.float64)
    world=np.array(cam.matrix_world,np.float64)
    K=np.array([[P[0,0]*W/2,0,(1-P[0,2])*W/2],[0,P[1,1]*H/2,(1+P[1,2])*H/2],[0,0,1]])
    matrix_error[route]=max(matrix_error[route],float(np.abs(world-expected[route+'_camera_to_world_blender'][i]).max()))
    K_error[route]=max(K_error[route],float(np.abs(K-expected[route+'_K'][i]).max()))
    data=sections[route]
    data['clip'].append(P@np.linalg.inv(world));data['centers'].append(world[:3,3]);data['c2w'].append(world);data['K'].append(K)
   if moving:
    dynamic=collect(moving,deps,ids,True,topology)
    store('dynamic_%06d'%i,dynamic)
    if i==0:counts.update(dynamic_vertices_per_frame0=len(dynamic['vertices']),dynamic_triangles_per_frame0=len(dynamic['triangles']))
    del dynamic
   if i%10==0 or i==count-1:print('PAIR_CAMERA_DYNAMIC',root.name,i,count,flush=True)
  assert max(matrix_error.values())<1e-5,matrix_error
  assert max(K_error.values())<1e-3,K_error
  for route,section in [('B','cameras'),('A','cameras_A')]:
   data={k:np.asarray(v,dtype=np.float64) for k,v in sections[route].items()}
   data.update(width=W,height=H,frame_start=first,frame_numbers=np.arange(1,82,dtype=np.int16),fps=16)
   store(section,data)
  meta=dict(schema='pair_geometry_v1',blend=str(root/'geometry/scene.blend'),blend_sha256=sha(root/'geometry/scene.blend'),camera_archive_sha256=sha(root/'geometry/cameras.npz'),scene=scene.name,camera=camera_names['B'],camera_sections=dict(A='cameras_A',B='cameras'),camera_names=camera_names,width=W,height=H,count=count,frame_start=first,fps=16,blender_version=bpy.app.version_string,static_objects=len(static),dynamic_objects=len(moving),dynamic_names=[o.name for o in moving],uncertain_static_objects=[o.name for o in static if uncertain_material(o)],object_names={str(v):k for k,v in ids.items()},camera_check=dict(max_c2w_abs_error=matrix_error,max_K_abs_error=K_error),counts=counts,geometry_policy='Static world positions and stable-topology barycentric dynamic surface transport; unsupported/risky surfaces occlude but do not supply memory',limitations=['Opaque raster approximation; transmissive surfaces are untrusted','Changing render visibility not supported','View-dependent lighting/reflections are not appearance correspondence evidence'])
  meta.update(geometry_mode='static_world_library' if force_static_world else 'auto',
              correspondence_schema='stable_surface_motion_v1',
              dynamic_supported_ids=[ids[name] for name,item in topology.items() if item['valid']],
              dynamic_unsupported_names=[name for name,item in topology.items() if not item['valid']],
              dynamic_unstable_surface_ids=[int(item['surface_start']+i) for item in topology.values()
                                            if item['valid'] for i in np.flatnonzero(~item['stable_triangles'])],
              dynamic_vertex_count=sum(item.get('vertices',0) for item in topology.values()),
              dynamic_surface_count=sum(len(item.get('triangles',[])) for item in topology.values()))
  archive.writestr('meta_json.npy',npy_bytes(np.frombuffer(json.dumps(meta).encode(),dtype=np.uint8)))
  archive.writestr('packing_manifest.npy',npy_bytes(np.frombuffer(json.dumps(manifest).encode(),dtype=np.uint8)))
 print('PAIR_EXPORT_DONE',root.name,'arrays',len(manifest['array_sha256']),'bytes',output.stat().st_size,flush=True)



sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data_paths import ROOT, REPO, WORLD_SOURCE, WORLD_FAILURES, discover_worlds, valid_world_name, world_problem
SOURCE = WORLD_SOURCE
OUTPUT = ROOT / "encoded"
SLOTS = ROOT / "surface_slots"
TEMP_ROOT = Path("/dev/shm/worldgpt_offline")
COUNT, WIDTH, HEIGHT = 81, 576, 320
CONSTRUCTION = Path(__file__).resolve().parents[2] / "dataset_construction"
LOCAL_CONFIG = CONSTRUCTION / "common/build.local.json"
TOOLS = json.loads(LOCAL_CONFIG.read_text(encoding="utf8")) if LOCAL_CONFIG.is_file() else {}
BLENDER = CONSTRUCTION / TOOLS.get("blender", "runtime/blender-5.2.1-linux-x64/blender")
BLENDER_LIBS = [str(CONSTRUCTION / folder) for folder in TOOLS.get("blender_library_dirs", ["runtime/lib"])]



# Blender only needs the mesh exporter above; never import torch-only helpers in Blender.
if __name__ == "__main__" and BLENDER_MODE:
    blender_export()
    raise SystemExit(0)

import fcntl
import gc
import multiprocessing as mp
import queue
import signal
import tempfile
import time
import traceback
from contextlib import redirect_stdout, redirect_stderr
from types import SimpleNamespace
from PIL import Image


PROMPT = (
    "A realistic indoor scene. Preserve the appearance shown in the reference "
    "image and follow the white geometry control video."
)


SHARED_KEYS = {
    "input_latents", "y", "reference_latents", "clip_feature",
    "height", "width", "num_frames", "cfg_scale", "cfg_merge",
    "use_gradient_checkpointing", "use_gradient_checkpointing_offload",
}


SCHEMA = "train_5s_aligned_cache_v1"


BIAS=1<<20


VOXEL=.2


FRAMES=[0]+[4*t for t in range(1,21)]


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(8 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load_camera(source, route):
    path = source / route / f"camera_{route}.json"
    with path.open(encoding="utf-8") as file:
        frames = json.load(file)["frames"]
    if len(frames) != COUNT:
        raise ValueError(f"{path}: expected {COUNT} frames, got {len(frames)}")
    numbers = np.asarray([frame["frame"] for frame in frames], dtype=np.int16)
    if not np.array_equal(numbers, np.arange(1, COUNT + 1)):
        raise ValueError(f"{path}: expected frames numbered 1..{COUNT}")
    matrices = np.asarray([frame["camera_to_world_blender"] for frame in frames],
                          dtype=np.float64)
    intrinsics = np.asarray([frame["K"] for frame in frames], dtype=np.float64)
    if matrices.shape != (COUNT, 4, 4) or intrinsics.shape != (COUNT, 3, 3):
        raise ValueError(f"{path}: invalid camera matrix shape")
    return matrices, intrinsics, numbers


def prepare_source(world, source, workspace):
    blend = source / "geometry" / "scene.blend"
    if not blend.is_file():
        raise FileNotFoundError(blend)
    cameras = {}
    for route in "AB":
        matrices, intrinsics, numbers = load_camera(source, route)
        cameras[f"{route}_camera_to_world_blender"] = matrices
        cameras[f"{route}_K"] = intrinsics
        cameras["frame_numbers"] = numbers
        # These are existing 5-second frames; no conversion or subsampling.
        first_image = source / route / f"render_{route}_white" / "0001.png"
        last_image = source / route / f"render_{route}_white" / "0081.png"
        if not first_image.is_file() or not last_image.is_file():
            raise FileNotFoundError(f"missing white frames in {source / route}")
    from PIL import Image
    with Image.open(source / "B" / "render_B_white" / "0001.png") as image:
        if image.size != (WIDTH, HEIGHT):
            raise ValueError(f"expected {WIDTH}x{HEIGHT}, got {image.size}")

    geometry_dir = workspace / "geometry"
    geometry_dir.mkdir(parents=True, exist_ok=True)
    staged_blend = geometry_dir / "scene.blend"
    if staged_blend.exists() or staged_blend.is_symlink():
        if not staged_blend.is_symlink() or staged_blend.resolve() != blend.resolve():
            raise RuntimeError(f"unexpected staged blend: {staged_blend}")
    else:
        staged_blend.symlink_to(blend)
    archive = geometry_dir / "cameras.npz"
    if archive.exists():
        with np.load(archive, allow_pickle=False) as existing:
            if set(existing.files) != set(cameras) or any(
                not np.array_equal(existing[key], value)
                for key, value in cameras.items()
            ):
                raise RuntimeError(f"camera archive differs: {archive}")
    else:
        np.savez_compressed(archive, **cameras)
    return blend, archive


def export_scene(workspace, blend, camera_archive):
    geometry_dir = workspace / "geometry"
    final = geometry_dir / "gpu_scene.npz"
    if final.exists():
        metadata = load_geometry_meta(final)
        if (metadata["blend_sha256"] != sha256(blend)
                or metadata["camera_archive_sha256"] != sha256(camera_archive)
                or metadata.get("correspondence_schema") != "stable_surface_motion_v1"
                or metadata["count"] != COUNT
                or (metadata["width"], metadata["height"]) != (WIDTH, HEIGHT)):
            raise RuntimeError(f"existing scene cache does not match inputs: {final}")
        print(f"REUSE {final}", flush=True)
        return final
    pending = geometry_dir / "gpu_scene.pending.npz"
    if pending.exists():
        raise RuntimeError(f"incomplete scene export exists: {pending}")
    if not BLENDER.is_file():
        raise FileNotFoundError(BLENDER)
    environment = os.environ.copy()
    environment["LD_LIBRARY_PATH"] = os.pathsep.join(
        path for path in [*BLENDER_LIBS, environment.get("LD_LIBRARY_PATH")] if path
    )
    command = [
        str(BLENDER), "-b", "-t", "2", "--factory-startup",
        "--disable-autoexec", "--python-exit-code", "1",
        "--python", str(Path(__file__).resolve()),
        "--", str(workspace), str(pending), "--export-blender",
    ]
    log = geometry_dir / "export.log"
    print(f"EXPORT {blend} -> {pending}; log {log}", flush=True)
    with log.open("w") as stream:
        subprocess.run(command, env=environment, stdout=stream,
                       stderr=subprocess.STDOUT, check=True)
    metadata = load_geometry_meta(pending)
    if (metadata["blend_sha256"] != sha256(blend)
            or metadata["camera_archive_sha256"] != sha256(camera_archive)):
        raise RuntimeError(f"exported scene cache mismatch: {pending}")
    pending.rename(final)
    print(f"EXPORTED {final}", flush=True)
    return final


def unproject(route, frame, pixel_y, pixel_x):
    valid = route["V"][frame]
    depth = route["D"][frame][valid]
    K = route["K"][frame]
    x = ((pixel_x[valid] + .5) - K[0, 2]) / K[0, 0] * depth
    y = ((pixel_y[valid] + .5) - K[1, 2]) / K[1, 1] * depth
    points = (route["c2w"][frame]
              @ torch.stack([x, y, depth, torch.ones_like(depth)]))[:3].T
    flat_indices = torch.nonzero(valid.flatten()).flatten()
    return points, route["O"][frame][valid], flat_indices


def project(route, frame, points, object_ids, width, height, abs_tol, rel_tol):
    K = route["K"][frame]
    camera_points = (route["w2c"][frame]
                     @ torch.cat([points, torch.ones_like(points[:, :1])], 1).T)[:3].T
    z = camera_points[:, 2]
    u = K[0, 0] * camera_points[:, 0] / z + K[0, 2] - .5
    v = K[1, 1] * camera_points[:, 1] / z + K[1, 2] - .5
    pixel_x = u.round().long()
    pixel_y = v.round().long()
    in_bounds = ((z > 1e-3) & (pixel_x >= 0) & (pixel_x < width)
                 & (pixel_y >= 0) & (pixel_y < height))
    pixel_x = pixel_x.clamp(0, width - 1)
    pixel_y = pixel_y.clamp(0, height - 1)
    source_depth = route["D"][frame][pixel_y, pixel_x]
    visible = (in_bounds & route["V"][frame][pixel_y, pixel_x]
               & (route["O"][frame][pixel_y, pixel_x] == object_ids)
               & ((z - source_depth).abs() < abs_tol + rel_tol * z))
    return visible, torch.stack([u, v], 1)


def motion_vertices(motion, frame, device):
    if motion['cached_frame'] != frame or motion['cached_vertices'].device != device:
        motion['cached_vertices'] = motion['vertices'][frame].to(device)
        motion['cached_frame'] = frame
    return motion['cached_vertices']


def surface_coordinates(route, frame, points, flat_indices):
    """Recover a material point on the target's evaluated triangle, in float64."""
    motion = route.get('motion')
    if motion is None:
        return None
    surfaces = route['surface_ids'][frame].flatten()[flat_indices].long()
    selected = torch.nonzero(surfaces >= 0).flatten()
    if not len(selected):
        return None
    triangles = motion['triangles'][surfaces[selected]]
    xyz = motion_vertices(motion, frame, points.device)[triangles]
    e0, e1, delta = xyz[:, 1]-xyz[:, 0], xyz[:, 2]-xyz[:, 0], points[selected]-xyz[:, 0]
    a, b, c = (e0*e0).sum(1), (e0*e1).sum(1), (e1*e1).sum(1)
    d, e = (delta*e0).sum(1), (delta*e1).sum(1)
    determinant = a*c-b*b
    usable = torch.isfinite(determinant) & (determinant > 1e-12*a*c)
    divisor = torch.where(usable, determinant, torch.ones_like(determinant))
    v, w = (c*d-b*e)/divisor, (a*e-b*d)/divisor
    barycentric = torch.stack([1-v-w, v, w], 1)
    usable &= torch.isfinite(barycentric).all(1) & (barycentric >= -1e-3).all(1) & (barycentric <= 1.001).all(1)
    return selected, triangles, barycentric, usable


def transport_points(points, surface, motion, frame):
    if surface is None:
        return points
    selected, triangles, barycentric, usable = surface
    result = points.clone()
    vertices = motion_vertices(motion, frame, points.device)
    result[selected] = (vertices[triangles] * barycentric[..., None]).sum(1)
    # Collapsed source triangles cannot provide a visible surface correspondence.
    xyz = vertices[triangles]
    e0, e1 = xyz[:, 1]-xyz[:, 0], xyz[:, 2]-xyz[:, 0]
    area2 = torch.cross(e0, e1, dim=1).square().sum(1)
    source_ok = area2 > 1e-12 * e0.square().sum(1) * e1.square().sum(1)
    result[selected[~(usable & source_ok)]] = float('nan')
    return result


def compute_maps(args, route_a, route_b, device):
    pixel_y, pixel_x = torch.meshgrid(
        torch.arange(args.height, device=device, dtype=torch.float64),
        torch.arange(args.width, device=device, dtype=torch.float64),
        indexing="ij",
    )
    maps = {
        key: (
            torch.full((args.frames, args.height * args.width), -1,
                       dtype=torch.int16, device=device),
            torch.zeros((args.frames, args.height * args.width, 2),
                        dtype=torch.float32, device=device),
        )
        for key in ("A", "B")
    }
    for target_frame in range(args.frames):
        points, object_ids, flat_indices = unproject(
            route_b, target_frame, pixel_y, pixel_x
        )
        count = len(flat_indices)
        if count == 0:
            continue
        surface = surface_coordinates(route_b, target_frame, points, flat_indices)
        # Search source frames in chronological order. First visible match wins.
        # B only searches strictly earlier frames. The first frame has no B history.
        for key, source, source_frames in (
            ("A", route_a, range(args.frames)),
            ("B", route_b, range(target_frame)),
        ):
            best_frame = torch.full((count,), -1, dtype=torch.long, device=device)
            best_xy = torch.zeros((count, 2), dtype=torch.float64, device=device)
            for source_frame in source_frames:
                source_points = transport_points(points, surface, source.get('motion'), source_frame)
                visible, xy = project(
                    source, source_frame, source_points, object_ids,
                    args.width, args.height, args.depth_abs_tol, args.depth_rel_tol
                )
                new = visible & (best_frame < 0)
                best_frame[new] = source_frame
                best_xy[new] = xy[new]
                if bool((best_frame >= 0).all()):
                    break
            maps[key][0][target_frame, flat_indices] = best_frame.short()
            maps[key][1][target_frame, flat_indices] = best_xy.float()
    return {
        key: (indices.view(args.frames, args.height, args.width),
              xy.view(args.frames, args.height, args.width, 2))
        for key, (indices, xy) in maps.items()
    }


def slot_route(route,origin):
 import torch
 yy,xx=torch.meshgrid(torch.arange(320,device='cuda',dtype=torch.float64),
                      torch.arange(576,device='cuda',dtype=torch.float64),indexing='ij')
 vox=[];ok=[]
 for frame in FRAMES:
  key=torch.full((320*576,),-1,dtype=torch.int64,device='cuda')
  points,_,flat=unproject(route,frame,yy,xx)
  # Legacy world-space voxel slots cannot represent a moving material identity.
  if route.get('motion') is not None:
   static=route['surface_ids'][frame].flatten()[flat]<0
   points,flat=points[static],flat[static]
  q=torch.floor((points-origin)/VOXEL).long()+BIAS
  key[flat]=(q[:,0]<<42)|(q[:,1]<<21)|q[:,2]
  blocks=key.view(20,16,36,16).permute(0,2,1,3).reshape(720,256)
  mode,_=torch.mode(blocks,dim=1)
  frac=(blocks==mode[:,None]).float().mean(1)
  good=(mode!=-1)&(frac>=.25)
  v=torch.stack([(mode>>42)&((1<<21)-1),(mode>>21)&((1<<21)-1),
                 mode&((1<<21)-1)],1)-BIAS
  vox.append(v.view(20,36,3));ok.append(good.view(20,36))
 return torch.stack(vox).int().cpu().numpy(),torch.stack(ok).cpu().numpy()


def frame_paths(folder):
    paths = [folder / f"{i:04d}.png" for i in range(1, COUNT + 1)]
    missing = next((path for path in paths if not path.is_file()), None)
    if missing is not None:
        raise FileNotFoundError(missing)
    return paths


def read_images(folder):
    from PIL import Image
    images = []
    for path in frame_paths(folder):
        with Image.open(path) as source:
            if source.size != (WIDTH, HEIGHT):
                raise ValueError(f"{path}: expected {WIDTH}x{HEIGHT}, got {source.size}")
            images.append(source.convert("RGB").copy())
    return images


def model_paths():
    models = REPO / "models"
    high = sorted((models / "PAI/Wan2.2-Fun-A14B-Control/high_noise_model")
                  .glob("diffusion_pytorch_model*.safetensors"))
    shared = models / "DiffSynth-Studio/Wan-Series-Converted-Safetensors"
    text = shared / "models_t5_umt5-xxl-enc-bf16.safetensors"
    vae = shared / "Wan2.1_VAE.safetensors"
    tokenizer = models / "Wan-AI/Wan2.1-T2V-1.3B/google/umt5-xxl"
    if not high or not text.is_file() or not vae.is_file() or not tokenizer.is_dir():
        raise FileNotFoundError("Wan high-noise model, text encoder, VAE, or tokenizer is missing")
    files = [[str(path) for path in high] if len(high) > 1 else str(high[0]),
             str(text), str(vae)]
    return files, str(tokenizer)


def cpu(value):
    import torch
    if isinstance(value, torch.Tensor):
        return value.detach().cpu()
    if isinstance(value, dict):
        return {key: cpu(item) for key, item in value.items()}
    return value


def make_module():
    import torch
    training_example = REPO / "examples/wanvideo/model_training"
    sys.path.insert(0, str(REPO))
    sys.path.insert(0, str(training_example))
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "wan_upstream_encoding", training_example / "train.py"
    )
    upstream = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(upstream)
    WanTrainingModule = upstream.WanTrainingModule
    files, tokenizer = model_paths()
    module = WanTrainingModule(
        model_paths=json.dumps(files), tokenizer_path=tokenizer,
        lora_base_model="dit", extra_inputs="control_video,reference_image",
        task="sft:data_process", device="cpu", use_gradient_checkpointing=True,
    )
    pipe = module.pipe
    pipe.device = "cuda"
    pipe.vae.to("cuda").eval().requires_grad_(False)
    pipe.text_encoder.to("cuda").eval().requires_grad_(False)
    if pipe.image_encoder is not None:
        pipe.image_encoder.to("cuda").eval().requires_grad_(False)
    return module


def check_existing(path, world):
    import torch
    cached = torch.load(path, map_location="cpu", weights_only=True, mmap=True)
    required = {"shared", "pos", "cross", "k41", "meta"}
    if not required.issubset(cached):
        raise ValueError(f"{path}: missing training-cache fields")
    if cached["meta"].get("schema") != SCHEMA or cached["meta"].get("world") != world:
        raise ValueError(f"{path}: cache metadata does not match {world}")
    if not SHARED_KEYS.issubset(cached["shared"]) or "context" not in cached["pos"]:
        raise ValueError(f"{path}: missing model input tensors")
    shape = (16, 21, 40, 72)
    if tuple(cached["cross"].shape) != shape or tuple(cached["k41"].shape) != shape:
        raise ValueError(f"{path}: memory latent shape mismatch")
    if tuple(cached["shared"]["input_latents"].shape) != (1, *shape):
        raise ValueError(f"{path}: target latent shape mismatch")


def image_path(world, route, kind, frame):
    return SOURCE / world / route / f"render_{route}_{kind}" / f"{frame:04d}.png"


def read_rgb(path):
    if not path.is_file():
        raise FileNotFoundError(path)
    with Image.open(path) as image:
        rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)
    if rgb.shape != (HEIGHT, WIDTH, 3):
        raise ValueError(f"{path}: expected {WIDTH}x{HEIGHT} RGB, got {rgb.shape}")
    return rgb


def load_colors(world, route, count):
    return np.stack(
        [read_rgb(image_path(world, route, "color", frame))
         for frame in range(1, count + 1)]
    )


def render_frame(white, colors, source, coordinates, limit):
    """Bilinear sample GT colors; leave unmatched B-white pixels untouched."""
    valid = (source >= 0) & (source < limit)
    count = int(valid.sum())
    if not count:
        return white, 0
    source_index = source[valid].astype(np.intp)
    position = coordinates[valid].astype(np.float32)
    if not np.isfinite(position).all():
        raise ValueError("nonfinite source coordinates on valid pixels")
    u = np.clip(position[:, 0], 0, WIDTH - 1)
    v = np.clip(position[:, 1], 0, HEIGHT - 1)
    x0 = np.floor(u).astype(np.intp)
    y0 = np.floor(v).astype(np.intp)
    x1 = np.minimum(x0 + 1, WIDTH - 1)
    y1 = np.minimum(y0 + 1, HEIGHT - 1)
    fx = (u - x0)[:, None]
    fy = (v - y0)[:, None]
    sampled = (
        colors[source_index, y0, x0].astype(np.float32) * (1 - fx) * (1 - fy)
        + colors[source_index, y0, x1].astype(np.float32) * fx * (1 - fy)
        + colors[source_index, y1, x0].astype(np.float32) * (1 - fx) * fy
        + colors[source_index, y1, x1].astype(np.float32) * fx * fy
    )
    output = white.copy()
    output[valid] = np.clip(sampled, 0, 255).astype(np.uint8)
    return output, count


def memory_video(white, colors, source, coordinates, limit, *, past_only=False):
    """Keep the old uint8 quantization; PNG would be a lossless round trip."""
    frames = []
    pixels = 0
    for i, image in enumerate(white):
        array = np.asarray(image, dtype=np.uint8)
        source_limit = min(limit, i) if past_only else limit
        rendered, count = render_frame(array, colors, source[i], coordinates[i], source_limit)
        frames.append(Image.fromarray(rendered))
        pixels += count
    return frames, pixels / (COUNT * HEIGHT * WIDTH)


def encode_world(module, world, maps, output=OUTPUT, geometry_inputs=None):
    import torch
    output = Path(output)
    destination = output / f"{world}.pt"
    if destination.exists():
        check_existing(destination, world)
        return "reused"
    start = time.monotonic()
    root = SOURCE / world
    grain = read_images(root / "B/render_B_color")
    white = read_images(root / "B/render_B_white")
    a_colors = load_colors(world, "A", COUNT)
    b_colors = np.stack([np.asarray(image, dtype=np.uint8) for image in grain[:B_HISTORY_FRAMES]])
    pipe = module.pipe
    coverage = {}
    with torch.inference_mode():
        shared, pos, _ = module(dict(
            video=grain, control_video=white,
            reference_image=[grain[0].copy()], prompt=PROMPT
        ))
        shared = {key: cpu(value) for key, value in shared.items()
                  if key in SHARED_KEYS}
        positive = {"context": cpu(pos["context"])}
        memories = {}
        for kind, colors, route, limit in (
            ("cross", a_colors, "A", COUNT),
            ("k41", b_colors, "B", B_HISTORY_FRAMES),
        ):
            frames, coverage[kind] = memory_video(
                white, colors, maps[route + "_src"], maps[route + "_xy"], limit,
                past_only=route == "B",
            )
            encoded = pipe.vae.encode(
                pipe.preprocess_video(frames), device="cuda", tiled=True
            )
            memories[kind] = encoded[0].to(torch.bfloat16).cpu()
            del frames, encoded
    shape = (1, 16, 21, 40, 72)
    if tuple(shared["input_latents"].shape) != shape:
        raise ValueError(f"{world}: target latent shape")
    if not SHARED_KEYS.issubset(shared):
        raise ValueError(f"{world}: missing shared fields")
    if shared.get("y") is None or shared.get("reference_latents") is None:
        raise ValueError(f"{world}: control or reference missing")
    if any(tuple(value.shape) != shape[1:] for value in memories.values()):
        raise ValueError(f"{world}: memory latent shape")
    result = dict(
        shared=shared, pos=positive, cross=memories["cross"], k41=memories["k41"],
        memory_keep=world_memory_keep(maps),
        meta=dict(
            schema=SCHEMA, world=world, prompt=PROMPT, source=str(root),
            correspondence="in_memory", correspondence_sha256=maps_sha256(maps),
            memory_render="in_memory", memory_png_saved=False,
            intermediates_saved=False, geometry_inputs=geometry_inputs,
            cross_valid=coverage["cross"], k41_valid=coverage["k41"],
            memory_validity_schema=MEMORY_VALIDITY_SCHEMA, b_history_policy=B_HISTORY_POLICY,
            five_visual_inputs=["B_color", "B_white", "B_first_frame", "cross", "k41"],
        )
    )
    output.mkdir(parents=True, exist_ok=True)
    pending = output / f".{world}.{os.getpid()}.pending.pt"
    try:
        torch.save(result, pending)
        if destination.exists():
            raise FileExistsError(f"Output appeared during encoding: {destination}")
        pending.replace(destination)
    finally:
        pending.unlink(missing_ok=True)
    print(f"SAVED {destination} seconds={time.monotonic()-start:.1f} "
          f"cross={coverage['cross']:.4f} k41={coverage['k41']:.4f} memory_pngs=0",
          flush=True)
    del grain, white, maps, a_colors, b_colors, shared, positive, memories, result
    gc.collect()
    torch.cuda.empty_cache()
    return "encoded"



def maps_sha256(maps):
    digest = hashlib.sha256()
    for name in sorted(maps):
        value = np.ascontiguousarray(maps[name])
        digest.update(name.encode())
        digest.update(str(value.dtype).encode())
        digest.update(memoryview(value).cast("B"))
    return digest.hexdigest()


def raster_routes(cache, source, dynamic_memory=True):
    """Keep frame geometry in CUDA tensors; preserve old float32 depth rounding."""
    scene = GPUScene(cache, edge_pixels=0, dynamic_memory=dynamic_memory)
    motion = scene.load_motion()
    routes = {}
    for route in "AB":
        section = "cameras_A" if route == "A" else "cameras"
        with open_geometry_arrays(cache, section) as data:
            transform = np.eye(4)
            transform[:3, 3] = scene.origin
            scene.clips = torch.as_tensor(data["clip"] @ transform,
                                          dtype=torch.float64, device="cuda")
            scene.centers = torch.as_tensor(data["centers"] - scene.origin,
                                            dtype=torch.float32, device="cuda")
        if len(scene.clips) != COUNT:
            raise ValueError(f"{route}: expected {COUNT} camera frames")
        depths, objects, valid, surfaces = [], [], [], []
        for index in range(COUNT):
            frame = scene.raster(index)
            depths.append(frame["depth"].to(torch.float32))
            objects.append(frame["objects"].to(torch.int32))
            valid.append(frame["valid"] & frame["safe"])
            if motion is not None:
                surfaces.append(frame['surface_ids'].to(torch.int32))
            if index % 20 == 0 or index == COUNT - 1:
                print("RASTER_IN_MEMORY", route, index + 1, "/", COUNT, flush=True)
            del frame
        cameras = json.loads((source / route / f"camera_{route}.json").read_text())["frames"]
        K = torch.tensor([f["K"] for f in cameras], dtype=torch.float64, device="cuda")
        c2w = torch.tensor([f["camera_to_world_cv"] for f in cameras],
                           dtype=torch.float64, device="cuda")
        D = torch.stack(depths).double()
        O = torch.stack(objects)
        V = torch.stack(valid) & torch.isfinite(D) & (D > 0)
        routes[route] = dict(K=K, c2w=c2w, w2c=torch.linalg.inv(c2w), D=D, O=O, V=V)
        if motion is not None:
            routes[route].update(motion=motion, surface_ids=torch.stack(surfaces))
        del depths, objects, valid, surfaces
    del scene
    torch.cuda.empty_cache()
    return routes


def check_slots(path):
    with np.load(path, allow_pickle=False) as slots:
        for route in "AB":
            if slots[route + "_vox"].shape != (21, 20, 36, 3):
                raise ValueError(f"{path}: invalid voxel shape")
            if slots[route + "_ok"].shape != (21, 20, 36):
                raise ValueError(f"{path}: invalid validity shape")


def save_slots(routes, world, slot_dir):
    target = slot_dir / (world + ".npz")
    if target.exists():
        check_slots(target)
        return
    origin = routes["B"]["c2w"][:, :3, 3].median(0).values
    result = {}
    for route in "BA":
        result[route + "_vox"], result[route + "_ok"] = slot_route(routes[route], origin)
    result["voxel"] = VOXEL
    slot_dir.mkdir(parents=True, exist_ok=True)
    pending = target.with_name(f".{world}.{os.getpid()}.pending.npz")
    try:
        np.savez(pending, **result)
        pending.replace(target)
    finally:
        pending.unlink(missing_ok=True)
    print("SLOTS_READY", world, flush=True)


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_name("." + path.name + ".pending")
    pending.write_text(json.dumps(value, indent=2) + "\n")
    pending.replace(path)


sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
from memory_schema import B_HISTORY_FRAMES, B_HISTORY_POLICY, MEMORY_VALIDITY_SCHEMA, b_history_valid, memory_keep

def has_memory_validity(path):
    if not path.is_file():return False
    cached=torch.load(path,map_location="cpu",weights_only=True,mmap=True)
    meta = cached.get("meta", {})
    return (meta.get("memory_validity_schema") == MEMORY_VALIDITY_SCHEMA
            and meta.get("b_history_policy") == B_HISTORY_POLICY
            and all(
        isinstance(cached.get("memory_keep",{}).get(k),torch.Tensor) and
        tuple(cached["memory_keep"][k].shape)==(21,20,36) and cached["memory_keep"][k].dtype==torch.bool
        for k in ("cross", "k41")))


def world_memory_keep(maps):
    source = maps["B_src"]
    targets = np.arange(source.shape[0])[:, None, None]
    return {
        "cross": memory_keep(maps["A_src"] >= 0),
        "k41": memory_keep(b_history_valid(source, targets)),
    }


def refresh_b_history(module, path, world, maps):
    """Re-encode only B history and atomically replace the old cache."""
    cached = torch.load(path, map_location="cpu", weights_only=True, mmap=True)
    white = read_images(SOURCE / world / "B/render_B_white")
    colors = load_colors(world, "B", B_HISTORY_FRAMES)
    frames, coverage = memory_video(
        white, colors, maps["B_src"], maps["B_xy"], B_HISTORY_FRAMES, past_only=True,
    )
    pipe = module.pipe
    with torch.inference_mode():
        encoded = pipe.vae.encode(pipe.preprocess_video(frames), device="cuda", tiled=True)
    cached["k41"] = encoded[0].to(torch.bfloat16).cpu()
    if tuple(cached["k41"].shape) != (16, 21, 40, 72):
        raise ValueError(f"{world}: B-history latent shape mismatch")
    keep = world_memory_keep(maps)
    if cached["meta"].get("memory_validity_schema") == MEMORY_VALIDITY_SCHEMA:
        old_cross = cached.get("memory_keep", {}).get("cross")
        if isinstance(old_cross, torch.Tensor) and old_cross.dtype == torch.bool and old_cross.shape == (21, 20, 36):
            keep["cross"] = old_cross
    cached["memory_keep"] = keep
    cached["meta"].update(k41_valid=coverage, memory_validity_schema=MEMORY_VALIDITY_SCHEMA,
                          b_history_policy=B_HISTORY_POLICY)
    pending = path.with_name(f".{path.stem}.{os.getpid()}.history.pending.pt")
    try:
        torch.save(cached, pending)
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)
    print("STRICT_B_HISTORY_READY", world, flush=True)

def save_pixel_maps(path, maps):
    """Publish the four arrays consumed by CROSS and K41 sampling."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    arrays = {}
    for route in 'AB':
        src = np.asarray(maps[route + '_src'])
        xy = np.asarray(maps[route + '_xy'], dtype=np.float16)
        if src.ndim != 3 or src.dtype.kind != 'i' or xy.shape != (*src.shape, 2):
            raise ValueError(f'Invalid pixel map shape or dtype for route {route}')
        arrays[route + '_src'] = src
        arrays[route + '_xy'] = xy
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix='.npz') as stream:
        np.savez_compressed(stream, **arrays)
        stream.flush()
        os.link(stream.name, path)


def process_world(world, module, output, slot_dir, map_dir=None):
    stage = "validation"
    routes = maps = raw_maps = None
    try:
        target = output / (world + ".pt")
        slot = slot_dir / (world + ".npz")
        if target.exists():
            check_existing(target, world)
        if slot.exists():
            check_slots(slot)
        if target.exists() and slot.exists() and has_memory_validity(target):
            return module, dict(world=world, status="reused")
        stage = "geometry"
        TEMP_ROOT.mkdir(parents=True, exist_ok=True)
        # The only file interchange is Blender's mesh archive, on tmpfs.
        # Depths, correspondences and memory RGB are never written to disk.
        with tempfile.TemporaryDirectory(prefix="pair_" + world + "-", dir=TEMP_ROOT) as temporary:
            workspace = Path(temporary)
            try:
                source = SOURCE / world
                blend, cameras = prepare_source(world, source, workspace)
                cache = export_scene(workspace, blend, cameras)
                metadata = load_geometry_meta(cache)
                geometry_inputs = dict(blend_sha256=metadata["blend_sha256"],
                                       camera_archive_sha256=metadata["camera_archive_sha256"])
                # Keep the original geometry policy when refreshing an existing cache.
                # This preserves the geometry assumptions of its unchanged CROSS latent.
                dynamic_memory = not target.exists()
                if target.exists():
                    existing = torch.load(target, map_location='cpu', weights_only=True, mmap=True)
                    dynamic_memory = (existing.get('meta', {}).get('geometry_inputs') or {}).get('correspondence_schema') == 'stable_surface_motion_v1'
                    del existing
                geometry_inputs['correspondence_schema'] = 'stable_surface_motion_v1' if dynamic_memory else 'static_only_v1'
                routes = raster_routes(cache, source, dynamic_memory=dynamic_memory)
                if not slot.exists():
                    stage = "slots"
                    save_slots(routes, world, slot_dir)
                if not target.exists() or not has_memory_validity(target):
                    stage = "correspondence"
                    args = SimpleNamespace(frames=COUNT, width=WIDTH, height=HEIGHT,
                                           depth_abs_tol=.02, depth_rel_tol=.003)
                    raw_maps = compute_maps(args, routes["A"], routes["B"], torch.device("cuda"))
                    maps = {}
                    for route in "AB":
                        maps[route + "_src"] = raw_maps[route][0].cpu().numpy()
                        # Match the previous npz float16 coordinate quantization.
                        maps[route + "_xy"] = raw_maps[route][1].half().cpu().numpy()
                    raw_maps = routes = None
                    gc.collect()
                    torch.cuda.empty_cache()
                    stage = "encode"
                    if module is None:
                        module = make_module()
                    if target.exists():
                        refresh_b_history(module, target, world, maps)
                    else:
                        encode_world(module, world, maps, output, geometry_inputs)
                check_existing(target, world)
                check_slots(slot)
                if maps is not None:
                    destination = Path(map_dir) if map_dir is not None else ROOT / "pixel_maps"
                    map_path = destination / (world + ".npz")
                    if not map_path.exists():
                        save_pixel_maps(map_path, maps)
                    maps = None
            finally:
                # Preserve useful Blender diagnostics, not its intermediate assets.
                export_log = workspace / "geometry/export.log"
                if export_log.exists():
                    print("BLENDER_EXPORT_LOG\n" + export_log.read_text(errors="replace"), flush=True)
        return module, dict(world=world, status="ready")
    except Exception as error:
        if isinstance(error, torch.cuda.OutOfMemoryError):
            stage = "runtime"
        return module, dict(world=world, status="failed", stage=stage,
                            error=str(error), traceback=traceback.format_exc())
    finally:
        routes = maps = raw_maps = None
        gc.collect()
        try:
            torch.cuda.empty_cache()
        except RuntimeError:
            traceback.print_exc()


def worker(gpu, jobs, results, output, slot_dir):
    os.environ["CUDA_VISIBLE_DEVICES"] = gpu
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    os.environ["DIFFSYNTH_SKIP_DOWNLOAD"] = "True"
    def terminate(*_):
        raise KeyboardInterrupt("worker terminated")
    signal.signal(signal.SIGTERM, terminate)
    torch.set_num_threads(2)
    module = None
    while True:
        world = jobs.get()
        if world is None:
            break
        log_path = ROOT / "logs" / (world + ".log")
        with log_path.open("a", buffering=1) as log, redirect_stdout(log), redirect_stderr(log):
            print("\nWORLD_FUSED_START", world, "gpu", gpu, flush=True)
            module, record = process_world(world, module, output, slot_dir)
            print("WORLD_FUSED_RESULT", json.dumps(record), flush=True)
        record["gpu"] = gpu
        record["log"] = str(log_path)
        results.put(record)
    del module
    gc.collect()
    torch.cuda.empty_cache()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("worlds", nargs="*", help="default: every non-excluded source world")
    parser.add_argument("--gpus", default="0,1,2,3,4,5,6,7")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT)
    parser.add_argument("--slot-dir", type=Path, default=SLOTS)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    gpus = [s.strip() for s in args.gpus.split(",")]
    if not gpus or len(set(gpus)) != len(gpus) or any(not s.isdecimal() for s in gpus):
        parser.error("--gpus must be distinct GPU indices")
    failed_path = WORLD_FAILURES
    excluded = json.loads(failed_path.read_text()) if failed_path.exists() else {}
    if args.worlds:
        worlds = list(dict.fromkeys(args.worlds))
        for world in worlds:
            if not valid_world_name(world):
                parser.error("invalid or reserved source world: " + world)
            problem = world_problem(SOURCE / world)
            if problem:
                parser.error(world + ": " + problem)
    else:
        worlds, incomplete = discover_worlds(SOURCE, excluded)
        print("INCOMPLETE_WORLDS_SKIPPED", len(incomplete), json.dumps(dict(list(incomplete.items())[:5])), flush=True)
    if not worlds:
        parser.error("no eligible source worlds")
    for world in worlds:
        if not valid_world_name(world) or not (SOURCE / world).is_dir():
            parser.error("invalid or missing source world: " + world)
        if world in excluded:
            parser.error("excluded world: " + world)
    pending = []
    for world in worlds:
        target = args.output_dir / (world + ".pt")
        slot = args.slot_dir / (world + ".npz")
        if target.exists():
            check_existing(target, world)
        if slot.exists():
            check_slots(slot)
        if not target.exists() or not slot.exists() or not has_memory_validity(target):
            pending.append(world)
    print(f"WORLDS total={len(worlds)} existing={len(worlds)-len(pending)} pending={len(pending)} "
          f"excluded={len(excluded)} GPUs={','.join(gpus)} intermediates_saved=0", flush=True)
    if pending:
        print("PENDING_WORLDS", ",".join(pending), flush=True)
    if args.dry_run or not pending:
        return
    if not BLENDER.is_file():
        parser.error("missing Blender binary: " + str(BLENDER))
    # Check model files before starting a queue; missing software is not a bad world.
    if any(not has_memory_validity(args.output_dir / (w + ".pt")) for w in pending):
        model_paths()
    (ROOT / "logs").mkdir(parents=True, exist_ok=True)
    (ROOT / "reports").mkdir(parents=True, exist_ok=True)
    production = args.output_dir == OUTPUT and args.slot_dir == SLOTS
    report_path = ROOT / "reports/world_prepare_report.json" if production else args.output_dir.parent / "world_prepare_report.json"
    with (ROOT / "reports/.world_prepare.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ctx = mp.get_context("spawn")
        jobs, results = ctx.Queue(), ctx.Queue()
        active_gpus = gpus[:len(pending)]
        for world in pending:
            jobs.put(world)
        for _ in active_gpus:
            jobs.put(None)
        procs = [ctx.Process(target=worker, args=(gpu, jobs, results, args.output_dir, args.slot_dir))
                 for gpu in active_gpus]
        records = []
        try:
            for process in procs:
                process.start()
            while len(records) < len(pending):
                try:
                    record = results.get(timeout=1)
                except queue.Empty:
                    if not any(process.is_alive() for process in procs):
                        break
                    continue
                records.append(record)
                print("WORLD_PROGRESS", len(records), "/", len(pending), json.dumps(record), flush=True)
                if production and record["status"] == "failed" and record["stage"] in ("geometry", "correspondence") and not (args.output_dir/(record["world"]+".pt")).exists():
                    excluded[record["world"]] = f'{record["stage"]}: {record["error"]}; see {record["log"]}'
                    save_json(failed_path, excluded)
            for process in procs:
                process.join()
            while True:
                try:
                    records.append(results.get_nowait())
                except queue.Empty:
                    break
        except BaseException:
            for process in procs:
                if process.is_alive():
                    process.terminate()
            for process in procs:
                if process.pid is not None:
                    process.join()
            raise
        eligible = [w for w in worlds if not (production and w in excluded)]
        missing = [w for w in eligible if not (args.output_dir / (w + ".pt")).is_file()
                   or not (args.slot_dir / (w + ".npz")).is_file()]
        fatal = [r for r in records if r["status"] == "failed"
                 and not (production and r["stage"] in ("geometry", "correspondence"))]
        report = dict(requested=len(worlds), ready=len(eligible)-len(missing), missing=missing,
                      excluded=excluded, records=records, worker_exit_codes=[p.exitcode for p in procs],
                      intermediates_saved=False)
        save_json(report_path, report)
        if missing or fatal or len(records) != len(pending) or any(p.exitcode != 0 for p in procs):
            raise SystemExit("World preparation incomplete; see " + str(report_path))
    print("WORLD_PREPARATION_COMPLETE", len(eligible), "worlds; no persistent geometry, maps or memory PNGs", flush=True)


if __name__ == "__main__":
    main()
