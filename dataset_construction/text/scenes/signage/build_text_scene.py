"""Build one independent scene, export usable text surfaces and render three previews only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from text_scene_layouts import *

if SCENE not in BUILDERS:raise ValueError(SCENE)
design=BUILDERS[SCENE]()
cam=bpy.data.objects.new('Text scene camera',bpy.data.cameras.new('Text scene camera'));s.collection.objects.link(cam);s.camera=cam
cam.data.lens=design['lens'];cam.data.sensor_width=36;cam.data.clip_start=.04;cam.data.clip_end=180;cam.rotation_mode='QUATERNION'
track=[]
for f in range(1,82):
    t=(f-1)/80;t=t*t*(3-2*t);p=Vector(design['start']).lerp(Vector(design['end']),t);look=Vector(design['target'])
    cam.location=p;cam.rotation_quaternion=(look-p).to_track_quat('-Z','Y')
    cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f)
    track.append({'frame':f,'position':list(p),'target':list(look)})

def transmissive(obj):
    for mat in getattr(obj.data,'materials',[]):
        if mat and mat.use_nodes:
            for n in mat.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED' and n.inputs.get('Transmission Weight') and n.inputs['Transmission Weight'].default_value>.5:return True
    return False

def ray_visible(obj,point,depsgraph):
    origin=cam.matrix_world.translation.copy();direction=(point-origin).normalized()
    for _ in range(24):
        dist=(point-origin).length
        hit,loc,normal,face,ob,matrix=s.ray_cast(depsgraph,origin,direction,distance=dist+.008)
        if not hit or ob.original==obj:return True
        if not transmissive(ob):return False
        origin=loc+direction*.002
    return False

qa={'frames':{},'minimum_primary_surfaces_per_preview':2,'thresholds':{'fully_in_frame':True,'min_height_px':12,'min_width_px':18,'visible_sample_fraction':.8}}
projection={str(f):{} for f in range(1,82)}
for f in range(1,82):
    s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    qualified=[]
    for rec in slots:
        ob=bpy.data.objects[rec['object_name']];pts=[ob.matrix_world@v.co for v in ob.data.vertices]
        coords=[world_to_camera_view(s,cam,p) for p in pts]
        pixels=[[round(p.x*576,3),round((1-p.y)*320,3)] for p in coords]
        inside=all(.005<p.x<.995 and .005<p.y<.995 and p.z>0 for p in coords)
        width=min((Vector(pixels[1])-Vector(pixels[0])).length,(Vector(pixels[2])-Vector(pixels[3])).length)
        height=min((Vector(pixels[3])-Vector(pixels[0])).length,(Vector(pixels[2])-Vector(pixels[1])).length)
        normal=ob.matrix_world.to_3x3()@Vector((0,-1,0));angle=normal.dot((cam.location-ob.location).normalized())
        item={'quad_px':pixels,'fully_in_frame':inside,'min_width_px':round(width,2),'min_height_px':round(height,2),'front_cosine':round(angle,3)}
        if f in [1,41,81]:
            points=[pts[0].lerp(pts[1],u).lerp(pts[3].lerp(pts[2],u),v) for u in [.15,.5,.85] for v in [.15,.5,.85]]
            visible=sum(ray_visible(ob,p,dg) for p in points)/len(points);item['visible_sample_fraction']=round(visible,3)
            item['qualifies']=bool(inside and width>=18 and height>=12 and angle>.35 and visible>=.8)
            if rec['primary'] and item['qualifies']:qualified.append(rec['id'])
        projection[str(f)][rec['id']]=item
    if f in [1,41,81]:qa['frames'][str(f)]={'qualified_primary_slots':qualified,'passed':len(qualified)>=2}
qa['passed']=all(v['passed'] for v in qa['frames'].values())
s.frame_set(1);bpy.context.view_layer.update()
for im in bpy.data.images:
    if im.filepath:im.filepath=bpy.path.abspath(im.filepath,library=im.library)
bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
missing=[im.filepath for im in bpy.data.images if im.source=='FILE' and not im.packed_file and not Path(im.filepath).exists()]
assert not missing,missing
bpy.ops.file.pack_all()
s['text_scene_id']=SCENE;s['text_slots_manifest']='text_slots.json';s['preview_only']=True
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/f'{SCENE}.blend'),compress=True)
source=[Path(__file__),Path(__file__).resolve().parents[1]/'shared/scene_common.py',*[Path(__file__).with_name(n) for n in ['text_scene_support.py','text_scene_layouts.py']]]
manifest={'scene':SCENE,'label':design['label'],'theme':design['theme'],'recipe':'Independent layout using raw scanned props and low-level primitives; no previous scene recipe executed','objects':len(s.objects),'assets':assets,'text_slots':slots,'camera':track,'resolution':[576,320],'fps':16,'timeline_frames':81,'rendered_frames':[1,41,81],'full_render_enabled':False,'text_content_status':'Blank physical carriers, intended for later artwork/text variants','visibility_qa':qa,'code_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in source}}
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
(OUT/'text_slots.json').write_text(json.dumps({'scene':SCENE,'units':'metres','frame_convention':'4x4 local-to-world: local X text right, Y text up, Z front normal; local origin surface center','slots':slots},ensure_ascii=False,indent=2))
(OUT/'text_slot_projections.json').write_text(json.dumps(projection,ensure_ascii=False,indent=2))
(OUT/'visibility_qa.json').write_text(json.dumps(qa,indent=2))
pref=bpy.context.preferences.addons['cycles'].preferences;pref.compute_device_type='CUDA';pref.get_devices()
for d in pref.devices:d.use=d.type=='CUDA'
assert any(d.use for d in pref.devices),'No CUDA device';s.cycles.device='GPU'
for f in [1,41,81]:
    s.frame_set(f);s.render.filepath=str(OUT/f'preview_{f:04d}.png');bpy.ops.render.render(write_still=True)
(OUT/'complete.json').write_text(json.dumps({'state':'preview_complete','frames':[1,41,81],'visibility_qa_passed':qa['passed'],'full_render_enabled':False}))
print('TEXT_SCENE_PREVIEW_DONE',SCENE,'QA',qa['passed'],flush=True)
