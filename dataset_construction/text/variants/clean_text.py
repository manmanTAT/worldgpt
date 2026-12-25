"""Remove previous lettering before new artwork is created; preserve physical carriers."""
import bpy,pathlib,hashlib

def upstream(socket):
    seen=set()
    def visit(n):
        if n in seen:return
        seen.add(n)
        for inp in n.inputs:
            for link in inp.links:visit(link.from_node)
    for link in socket.links:visit(link.from_node)
    return seen

def prune(nt):
    live=set()
    for n in nt.nodes:
        if n.type=='OUTPUT_MATERIAL':
            live.add(n)
            for inp in n.inputs:live.update(upstream(inp))
    for n in list(nt.nodes):
        if n not in live:nt.nodes.remove(n)

def clear_previous(records):
    report={'policy':'remove old lettering, verify clean substrate, then fill new text','removed_objects':[],'cleaned_materials':[],'blank_slots':[],'baked_artwork_reset':[]}
    # Some imported posters/boards bake lettering into their bitmap as well as outline meshes.
    # Replace that bitmap at the material source, not by placing a patch over the old surface.
    from paths import ASSETS
    AS=ASSETS/'acg'
    for ob in bpy.context.scene.objects:
        if not ob.get('physical_surface_artwork'):continue
        old_images=[n.image.filepath for sl in ob.material_slots if sl.material and sl.material.use_nodes for n in sl.material.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
        ob.data=ob.data.copy();ob.data.materials.clear()
        m=bpy.data.materials.new('Clean substrate '+ob.name);m.use_nodes=True;nt=m.node_tree;bs=nt.nodes['Principled BSDF']
        board='board' in ob.name.lower();asset='PaintedPlaster017' if board else 'Paper006';tx=nt.nodes.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(next((AS/asset).glob('*_Color.jpg'))),check_existing=True)
        mx=nt.nodes.new('ShaderNodeMixRGB');mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1;mx.inputs[2].default_value=(.035,.075,.05,1) if board else (.9,.88,.80,1)
        nt.links.new(tx.outputs[0],mx.inputs[1]);nt.links.new(mx.outputs[0],bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=.92
        ob.data.materials.append(m);del ob['physical_surface_artwork']
        report['baked_artwork_reset'].append({'object':ob.name,'removed_images':old_images,'new_library_substrate':asset})
    for r in records:
        old=bpy.data.objects.get(r.get('hide_original',''))
        if old:
            name=old.name
            bpy.data.objects.remove(old,do_unlink=True)
            report['removed_objects'].append({'object':name,'slot':r['id'],'method':'delete_geometry'})
        elif r.get('hide_original'):
            raise RuntimeError('Expected original lettering object missing: '+r['hide_original'])
        ob=bpy.data.objects.get(r.get('object_name',''))
        if r['adapter']=='replace_painted':
            assert ob and ob.active_material,'Missing original text carrier'
            ob.data=ob.data.copy();m=ob.active_material.copy();ob.active_material=m
            nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');col=b.inputs['Base Color']
            assert col.is_linked,'Unknown existing lettering structure'
            outer=col.links[0].from_node
            assert outer.type=='MIX_RGB','Unrecognized baked lettering; clean substrate required'
            ink_nodes=upstream(outer.inputs[0])|upstream(outer.inputs[2])
            old_images=[n for n in ink_nodes if n.type=='TEX_IMAGE' and n.image and (n.name=='LETTERING_RGBA' or n.image.filepath.endswith('_mask.png'))]
            assert old_images,'Cannot identify old ink; refusing to cover it'
            image_names=[n.image.name for n in old_images]
            clean=outer.inputs[1]
            if clean.is_linked:nt.links.new(clean.links[0].from_socket,col)
            else:
                value=tuple(clean.default_value)
                for l in list(col.links):nt.links.remove(l)
                col.default_value=value
            prune(nt)
            assert not any(n.type=='TEX_IMAGE' and n.image and n.image.name in image_names for n in nt.nodes),'Old text still affects material'
            for key in ['transcription','surface_only_text','mask_eligible']:
                if key in ob:del ob[key]
            report['cleaned_materials'].append({'object':ob.name,'slot':r['id'],'removed_images':image_names,'method':'remove_ink_graph_restore_original_substrate','remaining_images':[n.image.filepath for n in nt.nodes if n.type=='TEX_IMAGE' and n.image]})
        elif not r.get('hide_original'):
            report['blank_slots'].append(r['id'])
    # All known text geometry must be gone, including objects not mapped by an adapter.
    for o in list(bpy.context.scene.objects):
        if o.name.startswith('Reference nontext') and o.get('transcription'):
            report['removed_objects'].append({'object':o.name,'method':'delete_auxiliary_reference_ink'})
            bpy.data.objects.remove(o,do_unlink=True)
    residual=[o.name for o in bpy.context.scene.objects if o.type=='FONT' or (o.get('mask_eligible') and o.get('transcription')) or (o.get('role')=='text' and o.get('source_text'))]
    assert not residual,('Unmapped original text; must clean before filling',residual)
    residual_images=[]
    for ob in bpy.context.scene.objects:
        for slot in ob.material_slots:
            m=slot.material
            if not m or not m.use_nodes:continue
            for n in m.node_tree.nodes:
                if n.type=='TEX_IMAGE' and n.image and (n.name=='LETTERING_RGBA' or n.image.filepath.endswith('_mask.png')):residual_images.append((ob.name,n.image.filepath))
    assert not residual_images,('Original ink image remains',residual_images)
    report['passed']=True
    return report
