"""Adapters for UV carriers, legacy boxes, existing ink meshes and imported slot frames."""
import bpy,json,pathlib,math
from mathutils import Vector,Matrix
def frame_for(o,box=False):
    pts=[o.matrix_world@v.co for v in o.data.vertices]
    glyph=o.get('source_derived_outline') or o.get('source_text')
    if glyph:
        import numpy as np
        sample=np.array([tuple(p) for p in pts[::max(1,len(pts)//3000)]]);origin=sample.mean(axis=0);_,vectors=np.linalg.eigh(np.cov((sample-origin).T));normal=Vector(vectors[:,0]);center=Vector(origin)
        if normal.dot(bpy.context.scene.camera.matrix_world.translation-center)<0:normal=-normal
        up=Vector((0,1,0)) if abs(normal.z)>.98 else Vector((0,0,1));up=(up-normal*up.dot(normal)).normalized();right=up.cross(normal).normalized();up=normal.cross(right).normalized()
        xs=[p.dot(right) for p in pts];ys=[p.dot(up) for p in pts];zs=[p.dot(normal) for p in pts]
        w,h=max(xs)-min(xs),max(ys)-min(ys);c=right*((max(xs)+min(xs))/2)+up*((max(ys)+min(ys))/2)+normal*(max(zs)+.0006)
        return Matrix(((right.x,up.x,normal.x,c.x),(right.y,up.y,normal.y,c.y),(right.z,up.z,normal.z,c.z),(0,0,0,1))),w,h
    if not box and o.data.uv_layers:
        layer=o.data.uv_layers.active;uvpts=[(Vector(l.uv),o.matrix_world@o.data.vertices[o.data.loops[i].vertex_index].co) for i,l in enumerate(layer.data)]
        q=[min(uvpts,key=lambda p:(p[0]-Vector(uv)).length)[1] for uv in [(0,0),(1,0),(0,1)]]
        X=q[1]-q[0];Y=q[2]-q[0]
        if X.length>.01 and Y.length>.01 and abs(X.normalized().dot(Y.normalized()))<.05:
            w,h=X.length,Y.length;X.normalize();Y.normalize();Z=X.cross(Y);c=q[0]+X*w/2+Y*h/2
            return Matrix(((X.x,Y.x,Z.x,c.x),(X.y,Y.y,Z.y,c.y),(X.z,Y.z,Z.z,c.z),(0,0,0,1))),w,h
    lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);dims=hi-lo;c=(hi+lo)/2
    thin=min(range(3),key=lambda i:dims[i]);normal=Vector((0,0,0));normal[thin]=1
    camera=bpy.context.scene.camera
    if normal.dot(camera.matrix_world.translation-c)<0:normal=-normal
    up=Vector((0,0,1)) if thin!=2 else Vector((0,1,0));right=up.cross(normal).normalized();up=normal.cross(right).normalized()
    if box:c+=normal*(dims[thin]/2+.0006)
    else:c+=normal*.0006
    w=max(p.dot(right) for p in pts)-min(p.dot(right) for p in pts);h=max(p.dot(up) for p in pts)-min(p.dot(up) for p in pts)
    return Matrix(((right.x,up.x,normal.x,c.x),(right.y,up.y,normal.y,c.y),(right.z,up.z,normal.z,c.z),(0,0,0,1))),w,h

def read_slots(entry):
    scene=bpy.context.scene;scene.frame_set(41);bpy.context.view_layer.update();root=pathlib.Path(entry['directory']);result=[]
    if entry.get('text_slots'):
        data=json.loads(pathlib.Path(entry['text_slots']).read_text());records=data.get('slots',[]) if isinstance(data,dict) else data
        for i,r in enumerate(records):
            r=dict(r);name=r.get('object_name');o=bpy.data.objects.get(name)
            r['adapter']='existing_uv' if o and o.type=='MESH' and o.get('is_replaceable_text_surface') else 'frame_overlay'
            r.setdefault('role',r.get('default_text',r['id']));r.setdefault('primary',i==0)
            r.setdefault('medium','brush lettering');r.setdefault('original_text',r.get('default_text',''))
            if o and o.type=='FONT':r['hide_original']=o.name
            if 'frame' not in r:
                F,w,h=frame_for(o);r.update(frame=[list(x) for x in F],width_m=w,height_m=h)
            result.append(r)
    else:
        manifest=None
        for name in ['manifest.json','scene_manifest.json']:
            if (root/name).exists():manifest=json.loads((root/name).read_text());break
        if manifest and manifest.get('text'):
            for i,r0 in enumerate(manifest['text']):
                o=bpy.data.objects[r0['object']];F,w,h=frame_for(o)
                result.append(dict(id=r0['id'],object_name=o.name,adapter='replace_painted',frame=[list(x) for x in F],width_m=w,height_m=h,
                    role=r0.get('text',r0['id']),original_text=r0.get('text',''),medium=r0.get('medium','paint'),primary=i==0))
        elif manifest and manifest.get('text_zones'):
            for i,r0 in enumerate(manifest['text_zones']):
                o=bpy.data.objects[r0['object']];F,w,h=frame_for(o,box=True)
                result.append(dict(id='legacy_'+str(i),object_name=o.name,adapter='box_overlay',frame=[list(x) for x in F],width_m=w*.90,height_m=h*.90,
                    role=r0.get('intended_text',o.name),medium=r0.get('medium','paper'),primary=True))
        else:
            for o in scene.objects:
                if o.name.startswith('Reference nontext'):continue
                if o.type=='MESH' and ((o.get('transcription') and (o.get('mask_eligible') or o.name.startswith('Reference ink'))) or (o.get('role')=='text' and o.get('source_text'))):
                    F,w,h=frame_for(o)
                    txt=str(o.get('transcription',o.get('source_text',''))).replace('\\n','\n')
                    result.append(dict(id=str(o.get('text_slot',o.name)),object_name=o.name,hide_original=o.name,adapter='glyph_overlay',
                        frame=[list(x) for x in F],width_m=w,height_m=h,role=txt,original_text=txt,medium='chalk' if 'chalk' in str(o.get('text_slot','')) else 'handwriting',primary=True))
                    mat=o.active_material
                    if mat and mat.use_nodes:
                        ink=next((n for n in mat.node_tree.nodes if n.type in ['BSDF_PRINCIPLED','EMISSION']),None)
                        if ink:
                            col=ink.inputs['Base Color' if ink.type=='BSDF_PRINCIPLED' else 'Color']
                            if not col.is_linked:result[-1]['ink_hint']='light' if sum(col.default_value[:3])/3>.42 else 'dark'
    assert result,entry['id']+' has no text slots'
    assert len(set(r['id'] for r in result))==len(result),'duplicate slot IDs'
    for r in result:assert r['width_m']>0 and r['height_m']>0
    return result

def plane(rec):
    w,h=rec['width_m'],rec['height_m'];me=bpy.data.meshes.new('Ink plane '+rec['id']);me.from_pydata([(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)],[],[(0,1,2,3)]);me.update()
    ob=bpy.data.objects.new('BATCH_INK_'+rec['id'],me);bpy.context.scene.collection.objects.link(ob);ob.matrix_world=Matrix(rec['frame'])
    uv=me.uv_layers.new()
    for a,b in zip(uv.data,[(0,0),(1,0),(1,1),(0,1)]):a.uv=b
    return ob
