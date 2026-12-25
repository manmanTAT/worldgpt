"""Library-only PBR swaps, bounded light changes, same-kind physical prop substitutions."""
import bpy,pathlib,re,random,hashlib,json,math
from mathutils import Vector,Matrix
from paths import ASSETS as AS
MAP=re.compile(r'_(Color|Roughness|Metalness|Displacement|NormalGL|Opacity)\.jpg$')
WALLPAPER={'home_dining','bookshop','office','interior_tea_room','interior_photo_studio','interior_guesthouse_reception','interior_antique_showroom'}
WALLPAPER.update({'diverse50_'+x for x in ['livingroom','bookbinding','retroarcade','hamradio','attic']})
GROUPS=[['ceramic_vase_01','ceramic_vase_02','ceramic_vase_03','ceramic_vase_04','antique_ceramic_vase_01'],['brass_vase_01','brass_vase_02','brass_vase_03','brass_vase_04'],['wooden_bowl_01','wooden_bowl_02'],['wooden_stool_01','painted_wooden_stool','folding_wooden_stool','metal_stool_02']]
def maps(asset):return {MAP.search(p.name)[1]:p for p in (AS/'acg'/asset).glob('*.jpg') if MAP.search(p.name)}
def aid(o):
 for slot in o.material_slots:
  m=slot.material
  if m and m.use_nodes:
   for n in m.node_tree.nodes:
    if n.type=='TEX_IMAGE' and n.image:
     g=re.search(r'/models/([^/]+)/',n.image.filepath)
     if g:return g[1]
def bounds(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box]
 return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def apply(scene_id,variant,records):
 rng=random.Random(int(hashlib.sha256(f'{scene_id}:{variant}:appearance-v1'.encode()).hexdigest()[:16],16));report={'surfaces':[],'lights':[],'props':[]}
 assets=sorted(p.name for p in (AS/'acg').iterdir() if p.is_dir())
 for m in list(bpy.data.materials):
  if not m.use_nodes or not m.users:continue
  nodes=[n for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and re.fullmatch('[A-Za-z]+[0-9]+[A-Z]?',pathlib.Path(n.image.filepath).parent.name)]
  nodes=[n for n in nodes if (AS/'acg'/pathlib.Path(n.image.filepath).parent.name).is_dir()]
  if not nodes:continue
  old=pathlib.Path(nodes[0].image.filepath).parent.name;family=re.match('[A-Za-z]+',old)[0]
  # Physical brick/tile sizes cannot be changed safely without remodelling their joints.
  if family in ['Bricks','Tiles','RoofingTiles','Facade']:pool=[old]
  else:pool=[x for x in assets if re.match('[A-Za-z]+',x)[0]==family]
  if family in ['Plaster','PaintedPlaster']:pool=[x for x in assets if x.startswith('Plaster') or x=='PaintedPlaster017']
  if family=='Metal':pool=[x for x in ['Metal032','Metal041A','Metal046B','Metal055A','Metal061B','Metal063'] if x in assets]
  if scene_id in {'diverse50_chemistry','diverse50_electronics','diverse50_metrology','diverse50_waterrefill'} and family in ['Plaster','PaintedPlaster']:pool=[x for x in ['Plaster001','Plaster002','Plaster003','PaintedPlaster017'] if x in assets]
  wall=any(x in m.name.lower() for x in ['wall','plaster','interior paint']) and 'exterior' not in m.name.lower()
  if wall and scene_id in WALLPAPER and family in ['Plaster','PaintedPlaster'] and variant%3==0:pool=[x for x in assets if x.startswith('Wallpaper')]
  need={MAP.search(n.image.filepath)[1] for n in nodes if MAP.search(n.image.filepath)}
  pool=[x for x in pool if need<=set(maps(x))];pool=pool or [old]
  target=rng.choice(pool);mp=maps(target)
  for n in nodes:
   c=MAP.search(n.image.filepath)
   if c and c[1] in mp:
    n.image=bpy.data.images.load(str(mp[c[1]]),check_existing=True)
    if c[1]!='Color':n.image.colorspace_settings.name='Non-Color'
  # A small tint changes finish while keeping scan grain, stains, roughness and normal maps.
  bs=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
  tint=[rng.uniform(.78,1.03) for _ in range(3)] if family in ['Plaster','PaintedPlaster','Wallpaper','Fabric','Leather','Wood'] else [rng.uniform(.9,1.04)]*3
  if bs:
   col=bs.inputs['Base Color'];mx=m.node_tree.nodes.new('ShaderNodeMixRGB');mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1;mx.inputs[2].default_value=(*tint,1)
   if col.is_linked:m.node_tree.links.new(col.links[0].from_socket,mx.inputs[1])
   else:mx.inputs[1].default_value=col.default_value
   m.node_tree.links.new(mx.outputs[0],col)
  report['surfaces'].append({'material':m.name,'from':old,'to':target,'tint':tint})
 for o in bpy.context.scene.objects:
  if o.type=='LIGHT':
   o.data=o.data.copy();factor=rng.uniform(.65,1.45);o.data.energy*=factor
   palette=[(1,.76,.53),(1,.88,.72),(1,.95,.88)] if o.data.type!='SUN' else [(1,.96,.89),(1,.99,.97),(1,.88,.72)]
   color=rng.choice(palette);o.data.color=color;report['lights'].append({'object':o.name,'energy_factor':factor,'color':color})
 world=bpy.context.scene.world
 if world and world.use_nodes:
  world=world.copy();bpy.context.scene.world=world
  for n in world.node_tree.nodes:
   if n.type=='BACKGROUND' and not n.inputs['Strength'].is_linked:
    factor=rng.uniform(.65,1.35);n.inputs['Strength'].default_value*=factor;report['lights'].append({'world':world.name,'strength_factor':factor})
 # Only complete, single-mesh objects in narrow semantic families are substituted.
 # Seats with directional backs, food, labelled equipment, architecture and cameras remain fixed.
 protected={r.get('object_name') for r in records}|{r.get('hide_original') for r in records}
 swaps=0
 for o in list(bpy.context.scene.objects):
  if swaps>=8 or o.type!='MESH' or o.name in protected or o.hide_render or rng.random()>.65:continue
  source=aid(o);group=next((g for g in GROUPS if source in g),None)
  if not group or o.children or o.animation_data:continue
  lo,hi=bounds(o);size=hi-lo
  if min(size)<.025 or max(size)>1.25:continue
  choices=[g for g in group if g!=source];target=rng.choice(choices);files=sorted((AS/'ph/models'/target).glob('*.blend'))
  if not files:continue
  with bpy.data.libraries.load(str(files[0]),link=False) as (src,dst):dst.objects=list(src.objects)
  loaded=[x for x in dst.objects if x];meshes=[x for x in loaded if x.type=='MESH']
  if len(meshes)!=1:
   for x in loaded:bpy.data.objects.remove(x,do_unlink=True)
   continue
  new=meshes[0];bpy.context.scene.collection.objects.link(new);new.parent=None
  # Bake the imported model's own transforms, then fit uniformly inside the old object's box.
  new.data=new.data.copy();new.data.transform(new.matrix_world);new.matrix_world=Matrix.Identity(4)
  nlo,nhi=bounds(new);ns=nhi-nlo;scale=min(size[i]/max(ns[i],1e-6) for i in range(3))*rng.uniform(.88,.99)
  if scale*ns.z<.55*size.z:
   for x in loaded:bpy.data.objects.remove(x,do_unlink=True)
   continue
  center=(lo+hi)/2;translation=Vector((center.x,center.y,lo.z))-Vector(((nlo.x+nhi.x)/2,(nlo.y+nhi.y)/2,nlo.z))*scale
  new.matrix_world=Matrix.Translation(translation)@Matrix.Diagonal((scale,scale,scale,1));new.name='VARIANT_PROP_'+o.name
  name=o.name;bpy.data.objects.remove(o,do_unlink=True)
  for x in loaded:
   if x!=new:bpy.data.objects.remove(x,do_unlink=True)
  report['props'].append({'object':name,'from':source,'to':target,'uniform_scale':scale,'bounded_by_original_footprint':True});swaps+=1
 assert report['surfaces'] or report['lights'],'Appearance pass made no changes'
 return report
