import bpy,sys,json,pathlib,hashlib,re,math
from mathutils import Vector,Matrix
HERE=pathlib.Path(__file__).parent;sys.path.insert(0,str(HERE))
from slots import plane
from scene_content import INSETS
from paths import NORMALIZED, ASSETS
from appearance50 import apply as apply_appearance
from artwork import make_art
from clean_text import clear_previous
from bpy_extras.object_utils import world_to_camera_view
jobpath=pathlib.Path(sys.argv[sys.argv.index('--')+1]);job=json.loads(jobpath.read_text());OUT=jobpath.parent
if job['scene'].startswith('diverse50_'):
    from scene_content import content,font_family,MAIN
else:
    from content50 import content,font_family,MAIN
norm=json.loads(NORMALIZED.read_text())[job['scene']];entry=norm['entry'];records=list(norm['slots'])
removed_blank_carriers=[]
assert hashlib.sha256(pathlib.Path(entry['blend']).read_bytes()).hexdigest()==entry['blend_sha256'],'Source library changed; normalize again'
bpy.ops.wm.open_mainfile(filepath=entry['blend'],load_ui=False);s=bpy.context.scene;s.frame_set(41);bpy.context.view_layer.update()
sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parents[2]/'common/tools'))
from blender_paths import remap_loaded_assets
remap_loaded_assets()

for name in removed_blank_carriers:
    ob=bpy.data.objects.get(name)
    if ob:bpy.data.objects.remove(ob,do_unlink=True)
cleanup=clear_previous(records)
cleanup['removed_blank_carriers_for_larger_schedule']=removed_blank_carriers
(OUT/'cleanup.json').write_text(json.dumps(cleanup,ensure_ascii=False,indent=2))
bpy.context.preferences.filepaths.save_version=0

AS=ASSETS;changed=[]
if job['appearance']:
    appearance_details=apply_appearance(job['scene'],job['text'],records)
    changed=appearance_details['surfaces']
else:appearance_details={'surfaces':[],'lights':[],'props':[]}

def material_digest():
    data=[]
    for m in s.blend_data.materials if hasattr(s,'blend_data') else bpy.data.materials:
        if not m.users or not m.use_nodes:continue
        data.append((m.name,[(n.type,n.image.filepath if n.type in {'TEX_IMAGE','TEX_ENVIRONMENT'} and n.image else '') for n in m.node_tree.nodes]))
    return hashlib.sha256(json.dumps(sorted(data),sort_keys=True).encode()).hexdigest()
appearance_hash=material_digest();(OUT/'artwork').mkdir(exist_ok=True)

def color_estimate(sock,depth=0):
    if depth>9:return (.5,.5,.5)
    if not sock.is_linked:
        v=sock.default_value;return tuple(v[:3]) if hasattr(v,'__len__') else (float(v),)*3
    n=sock.links[0].from_node
    if n.type=='TEX_IMAGE' and n.image:
        pix=n.image.pixels;N=len(pix)//4
        if N:
            v=[tuple(pix[min(N-1,round(i*N/31))*4:min(N-1,round(i*N/31))*4+3]) for i in range(31)]
            return tuple(sum(x[j] for x in v)/len(v) for j in range(3))
    if n.type=='MIX_RGB':
        a=color_estimate(n.inputs[1],depth+1);b=color_estimate(n.inputs[2],depth+1);f=color_estimate(n.inputs[0],depth+1)[0]
        if n.blend_type=='MULTIPLY':return tuple(a[i]*((1-f)+f*b[i]) for i in range(3))
        return tuple(a[i]*(1-f)+b[i]*f for i in range(3))
    return (.5,.5,.5)

output=[];background=[]
for i,r0 in enumerate(records):
    r=dict(r0);sid=r['id'];old=bpy.data.objects.get(r.get('object_name',''));direct=job.get('background',{}).get(sid)=='direct_surface'
    overlay=r['adapter']!='existing_uv' and r['adapter']!='replace_painted'
    if direct:
        carrier=bpy.data.objects.get('Mounted carrier '+sid)
        assert carrier is not None,'Direct lettering requires an identified placeholder carrier'
        bpy.data.objects.remove(carrier,do_unlink=True)
        if old:bpy.data.objects.remove(old,do_unlink=True)
        bpy.context.view_layer.update();F=Matrix(r['frame']);N=F.to_3x3().col[2].normalized();origin=F.translation+N*.002
        hit,loc,n,face,support,_=s.ray_cast(bpy.context.evaluated_depsgraph_get(),origin,-N,distance=.18)
        assert hit and 'wall' in support.name.lower(),('No wall directly behind placeholder',sid)
        F.translation=loc+N*.0007;r['frame']=[list(row) for row in F];old=None;overlay=True
        background.append({'slot':sid,'policy':'direct_surface','removed':'Mounted carrier '+sid,'support':support.name})
    else:background.append({'slot':sid,'policy':'retain_physical_substrate','reason':'ink-only alpha compositing; no added opaque image background'})
    if overlay:
        ob=plane(r);m=bpy.data.materials.new('Ink '+sid);m.use_nodes=True;ob.data.materials.append(m)
    else:
        ob=old;assert ob and ob.type=='MESH';ob.data=ob.data.copy();m=ob.active_material.copy();ob.data.materials.clear();ob.data.materials.append(m)
    nt=m.node_tree;b=nt.nodes.get('Principled BSDF');b=b or nt.nodes.new('ShaderNodeBsdfPrincipled')
    tint=color_estimate(b.inputs['Base Color']);light_ink=(sum(tint)/3<.24) and not direct
    if overlay:light_ink=r.get('ink_hint')=='light' if 'ink_hint' in r else 'chalk' in r.get('medium','')
    if job['scene']=='text_cinema_foyer' and sid.startswith('movie_poster_'):light_ink=False
    palette=([(244,232,197),(194,230,214)],[(255,226,166),(216,229,244)]) if light_ink else ([(28,40,49),(94,34,36)],[(23,59,45),(42,38,75)],[(63,37,23),(24,49,72)])
    r['ink_palette']=palette[(job['text']+i)%len(palette)]
    ink=(.80,.75,.61) if light_ink else (.018,.025,.021)
    if sid=='main' and job['scene'] in INSETS:r['artwork_inset']=INSETS[job['scene']]
    if sid=='main' and job['scene'] in {'diverse50_restroom','diverse50_hamradio'}:r['camera_aim_drop']=.30
    text=content(job['scene'],r,job['text']);family=font_family(job['scene'],r,job['text'])
    # Tiny carriers get short words from their own semantic text, not microscopic paragraphs.
    if r['height_m']<.20 and len(text)>12:text=text.split('\n')[0]
    file=OUT/'artwork'/f'{i:03d}.png';art=make_art(text,r,family,file,job['seed']+i,r.get('medium',''))
    tex=nt.nodes.new('ShaderNodeTexImage');tex.name='BATCH_GLYPH_RGBA';tex.image=bpy.data.images.load(str(file),check_existing=False);tex.extension='CLIP'
    uv=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(uv.outputs['UV'],tex.inputs[0])
    cov=nt.nodes.new('ShaderNodeMath');cov.name='BATCH_COVERAGE';cov.operation='MULTIPLY';cov.inputs[1].default_value=1;nt.links.new(tex.outputs['Alpha'],cov.inputs[0])
    b.inputs['Metallic'].default_value=0
    if overlay:
        b.inputs['Base Color'].default_value=(*ink,1);b.inputs['Roughness'].default_value=.86
        tr=nt.nodes.new('ShaderNodeBsdfTransparent');mix=nt.nodes.new('ShaderNodeMixShader');nt.links.new(cov.outputs[0],mix.inputs[0]);nt.links.new(tr.outputs[0],mix.inputs[1]);nt.links.new(b.outputs[0],mix.inputs[2])
        out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');nt.links.new(mix.outputs[0],out.inputs['Surface'])
    else:
        col=b.inputs['Base Color'];mix=nt.nodes.new('ShaderNodeMixRGB');mix.name='BATCH_INK_COMPOSITE'
        if col.is_linked:nt.links.new(col.links[0].from_socket,mix.inputs[1])
        else:mix.inputs[1].default_value=col.default_value
        nt.links.new(tex.outputs['Color'],mix.inputs[2]);nt.links.new(cov.outputs[0],mix.inputs[0]);nt.links.new(mix.outputs[0],col)
    # Thin pigment relief only, with existing wall/wood normal retained.
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.000035;bump.inputs['Strength'].default_value=.18
    if b.inputs['Normal'].is_linked:nt.links.new(b.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
    nt.links.new(cov.outputs[0],bump.inputs['Height']);nt.links.new(bump.outputs[0],b.inputs['Normal'])
    ob['batch_text']=True;ob['batch_overlay']=overlay;ob['transcription']=text;ob['slot_id']=sid
    output.append(dict(r,object_name=ob.name,text=text,artwork=art,ink_linear=ink,overlay=overlay,construction_primary=sid==MAIN[job['scene']][0]))

from readability import reframe, audit
reframe(s,output)
readability=audit(s,output)
camera=[];qa=[]
for f in [1,41,81]:
    s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();camera.append([f,[list(x) for x in s.camera.matrix_world]])
    for r in output:
        F=Matrix(r['frame']);pts=[F@Vector((u*r['width_m']/2,v*r['height_m']/2,0)) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        uv=[world_to_camera_view(s,s.camera,p) for p in pts];vis=0
        for x in [-.6,0,.6]:
            for y in [-.6,0,.6]:
                pt=F@Vector((x*r['width_m']/2,y*r['height_m']/2,0));direction=pt-s.camera.matrix_world.translation
                hit,loc,n,face,obj,_=s.ray_cast(dg,s.camera.matrix_world.translation,direction.normalized(),distance=direction.length+.003)
                u=world_to_camera_view(s,s.camera,pt)
                vis+=bool(0<u.x<1 and 0<u.y<1 and u.z>0 and (not hit or (loc-pt).length<.012))
        qa.append({'frame':f,'slot':r['id'],'visible_fraction':vis/9,'corners_px':[[p.x*576,(1-p.y)*320] for p in uv],'width_px':(max(p.x for p in uv)-min(p.x for p in uv))*576,'height_px':(max(p.y for p in uv)-min(p.y for p in uv))*320})
s.frame_set(1);s.render.resolution_x=576;s.render.resolution_y=320;s.render.resolution_percentage=100;s.render.fps=16;s.render.fps_base=1;s.frame_start=1;s.frame_end=81
s.render.filepath=str(OUT/'frames/grain/');bpy.context.preferences.filepaths.save_version=0
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'scene.blend'),compress=True,relative_remap=False)
geometry=[(o.name,tuple(round(v,6) for row in o.matrix_world for v in row),len(o.data.vertices) if o.type=='MESH' else o.type) for o in s.objects if not o.get('batch_text')]
receipt={'job':job,'readability':readability,'source_blend_sha256':entry['blend_sha256'],'slots':output,'appearance_changes':changed,'appearance_details':appearance_details,'appearance_hash':appearance_hash,'background_policy':background,'camera_hash':hashlib.sha256(json.dumps(camera).encode()).hexdigest(),'geometry_hash':hashlib.sha256(json.dumps(sorted(geometry)).encode()).hexdigest(),'camera':camera,'visibility':qa,'blend_sha256':hashlib.sha256((OUT/'scene.blend').read_bytes()).hexdigest()}
(OUT/'build.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2));print('BUILT',job['id'],len(output),'surfaces',len(changed),flush=True)
