"""Small municipal sculpture and curio museum; opaque exhibits, CPU previews."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(804); s.view_settings.exposure=.4
s.render.threads_mode='FIXED';s.render.threads=16;s.cycles.device='CPU';s.render.image_settings.file_format='PNG';s.render.film_transparent=False
s.render.use_file_extension=True;s.render.image_settings.color_mode='RGB';s.render.resolution_percentage=100
# Save no automatic backup beside the delivery.
bpy.context.preferences.filepaths.save_version=0
stone=pbr('Marble006',1.8,tint=(.61,.60,.55),rough=.32,bump=.13)
limestone=pbr('Travertine009',1.6,tint=(.78,.75,.65),rough=.58,bump=.22)
walnut=pbr('Planks039',1.8,tint=(.33,.23,.16),rough=.4,bump=.2)
metal=pbr('Metal049A',1.1,tint=(.38,.31,.20),rough=.4,bump=.12)
petrol=flat('aged petrol paint',(.13,.225,.23),.82)
sage=flat('curio warm grey green',(.28,.32,.28),.85)
cream=flat('warm lime ceiling',(.62,.60,.53),.86)
trim=flat('warm stone mouldings',(.42,.43,.38),.7)
black=flat('track enamel',(.024,.029,.028),.42)
backing=flat('cabinet linen backing',(.21,.23,.19),.9)
cloth=flat('conservation folder buff',(.36,.30,.21),.87)
# Fine painted surface, no coarse plaster relief.
for m in (petrol,sage,cream):
 nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=145
 bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.12;bp.inputs['Distance'].default_value=.0015;nt.links.new(n.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs[0],b.inputs['Normal'])
box('foundation',(-6,-.1,-.14),(6,8.1,-.012),trim)
# Individually jointed honed marble slabs, 60 cm x 67 cm, world projected.
for ix in range(20):
 for iy in range(12):
  x=-6+ix*.6;y=iy*2/3
  box('stone_slab',(x+.002,y+.002,-.025),(x+.598,y+2/3-.002,0),stone,.0015)
wall('west',(-6,0),(-6,8),4.35,.26,petrol,[(1.0,2.7,1.05,3.55),(5.05,6.75,1.05,3.55)],base=trim,frame=trim)
wall('north',(-6,8),(1,8),4.35,.26,petrol,base=trim)
wall('south',(-6,0),(1,0),4.35,.26,petrol,[(1.2,3.3,2.55,3.8)],base=trim,frame=trim)
wall('east',(6,0),(6,8),3.65,.26,sage,base=trim)
wall('curio_n',(1,8),(6,8),3.65,.26,sage,base=trim)
wall('curio_s',(1,0),(6,0),3.65,.26,sage,[(1.0,3.8,2.6,3.35)],base=trim,frame=trim)
wall('gallery_divider',(1,0),(1,8),4.35,.28,petrol,[(2.7,5.2,0,2.95)],base=trim,frame=limestone)
box('hall_ceiling',(-6.15,-.15,4.35),(1.15,8.15,4.52),cream)
box('curio_ceiling',(1.15,-.15,3.65),(6.15,8.15,3.8),cream)
# Deep cornices, pilasters and a coffered hall ceiling.
for z,d,h in ((3.98,.11,.09),(4.13,.17,.10),(4.28,.23,.07)):
 for x in (-5.87,.85):box('hall_cornice',(x-d/2,.14,z),(x+d/2,7.86,z+h),trim,.015)
 for y in (.15,7.85):box('hall_cornice',(-5.86,y-d/2,z),(.86,y+d/2,z+h),trim,.015)
for x in (-5.67,.69):
 for y in (.55,3.8,7.5):
  box('pilaster',(x-.14,y-.19,0),(x+.14,y+.19,3.99),petrol,.012)
  for z,w,h in ((0,.2,.22),(.22,.16,.08),(3.72,.18,.12),(3.84,.21,.15)):
   box('capital',(x-w,y-.24,z),(x+w,y+.24,z+h),trim,.012)
for y in (2.8,5.3):box('ceiling_crossbeam',(-5.88,y-.09,4.12),(.86,y+.09,4.35),cream,.02)
for x in (-3.65,-1.4):box('coffer_rib',(x-.055,.13,4.21),(x+.055,7.87,4.35),cream,.01)
# Base panel rails add human-scale architecture beneath the art.
for y in (.16,7.84):
 box('picture_dado',(-5.83,y-.025,.82),(.82,y+.025,.88),trim,.008)
 for x in [-5.45+i*.72 for i in range(9)]:
  box('dado_panel_edge',(x,y-.02,.22),(x+.025,y+.02,.79),trim,.003)
for y0,y1 in ((1.,2.7),(5.05,6.75)):
 mullions('west_window',(-6,y0),(-6,y1),1.05,3.55,black,3,3,w=.025)
 light('AREA',(-5.99,(y0+y1)/2,2.3),1,size=(y1-y0,2.5),rot=(90,0,90),portal=True,name='west_daylight_portal')
mullions('hall_high_window',(-4.8,0),(-2.7,0),2.55,3.8,black,3,2,w=.025)
mullions('curio_high_window',(2,0),(4.8,0),2.6,3.35,black,4,1,w=.025)
light('AREA',(-3.75,.01,3.18),1,size=(2.1,1.25),rot=(90,0,0),portal=True)
light('AREA',(3.4,.01,2.98),1,size=(2.8,.75),rot=(90,0,0),portal=True)
world_hdri('binnenalster',.85,105)
# Sculpture plinths, layered bases and discreet blank accession plaques.
def plinth(name,x,y,w,d,h):
 box(name+'_foot',(x-w/2-.035,y-d/2-.035,0),(x+w/2+.035,y+d/2+.035,.10),limestone,.018)
 box(name+'_body',(x-w/2,y-d/2,.10),(x+w/2,y+d/2,h-.055),limestone,.012)
 box(name+'_cap',(x-w/2-.025,y-d/2-.025,h-.055),(x+w/2+.025,y+d/2+.025,h),limestone,.012)
 box(name+'_blank_plate',(x-.07,y-d/2-.004,h-.23),(x+.07,y-d/2-.002,h-.18),metal,.002)
plinth('gothic_plinth',-3.5,5.85,1.35,1.4,.47)
place('gothic_statue',-3.5,5.85,z=.47,scale=.79,yaw=-12,name='gothic_sculpture')
plinth('portrait_plinth',-4.7,3.8,.69,.68,1.08)
place('marble_bust_01',-4.7,3.8,z=1.08,scale=1.45,yaw=35,name='marble_portrait')
plinth('second_portrait_plinth',-.02,6.7,.65,.65,1.12)
place('marble_bust_01',-.02,6.7,z=1.12,scale=1.27,yaw=-28,name='small_portrait')
plinth('whale_plinth',-1.15,1.35,1.18,1.33,.73)
place('bronze_whale_statue',-1.15,1.35,z=.73,scale=.83,yaw=15,name='bronze_whale')
plinth('ray_plinth',3.75,4.0,1.0,.8,.96)
place('bronze_ray_statue',3.75,4,z=.96,scale=1.12,yaw=-18,name='bronze_ray')
plinth('shark_plinth',5.42,5.85,.67,.93,.95)
place('bronze_shark_statue',5.42,5.85,z=.95,scale=.95,yaw=-20,name='bronze_shark')
# Wall paintings kept just in front of the wall, no glazing.
for aid,x,y,z,yaw,sc,n in [
 ('fancy_picture_frame_02',-4.8,7.79,1.38,0,1.7,'north_portrait'),
 ('fancy_picture_frame_01',-1.75,7.82,1.49,0,2.25,'north_landscape'),
 ('hanging_picture_frame_02',-4.2,.18,1.22,180,1.8,'south_painting'),
 ('fancy_picture_frame_02',.78,1.3,1.28,-90,1.45,'divider_painting'),
 ('hanging_picture_frame_02',.8,6.6,2.22,-90,1.30,'divider_high_painting'),
 ('fancy_picture_frame_01',5.81,3.8,1.42,-90,1.9,'curio_landscape'),
 ('hanging_picture_frame_02',1.20,6.55,1.5,90,1.4,'curio_small_painting')]:
 place(aid,x,y,z=z,yaw=yaw,scale=sc,name=n)
# Open walnut museum display cabinets, backed in opaque linen; no glass.
curios=['antique_ceramic_vase_01','brass_pot_01','brass_vase_02','ceramic_vase_04','horse_statue_01','brass_vase_03','ceramic_vase_02','wooden_bowl_01','brass_pot_02','concrete_cat_statue']
def cabinet(name,cx,cy,yaw):
 ca,sa=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
 def pt(x,y):return cx+ca*x-sa*y,cy+sa*x+ca*y
 def b(tag,lo,hi,mat):
  ob=box(name+'_'+tag,lo,hi,mat,.006)
  # Bake the cabinet's rigid transform into vertices, preserving world PBR scale.
  for v in ob.data.vertices:
   v.co.x,v.co.y=pt(v.co.x,v.co.y)
  return ob
 b('back',(-.94,.22,.12),(.94,.28,2.36),backing)
 for x in (-.97,.90):b('side',(x,-.31,.12),(x+.07,.28,2.4),walnut)
 for z in (.12,.62,1.17,1.72,2.31):b('shelf',(-.91,-.31,z),(.91,.24,z+.045),walnut)
 b('cornice',(-1.,-.35,2.36),(1.,.29,2.44),walnut)
 b('toe',(-.91,-.26,0),(.91,.23,.12),walnut)
 for z in (.2,.4):
  for x in (-.87,-.42,.03,.48):
   b('drawer',(x,-.335,z),(x+.40,-.305,z+.16),walnut)
   b('pull',(x+.14,-.36,z+.075),(x+.25,-.335,z+.095),metal)
 for row,z in enumerate((.665,1.215,1.765)):
  for j in range(4):
   aid=curios[(row*3+j+int(cx*2))%len(curios)];sc=rng.uniform(.58,.83)
   x=-.67+j*.445+rng.uniform(-.025,.025);y=-.045+rng.uniform(-.035,.02)
   b('artifact_pad',(x-.15,y-.16,z),(x+.15,y+.16,z+.018),cloth)
   xx,yy=pt(x,y);place(aid,xx,yy,z=z+.018,scale=sc,yaw=yaw+rng.uniform(-22,22),name=name+'_artifact')
   b('blank_ticket',(x-.05,-.305,z+.001),(x+.05,-.28,z+.005),trim)
 for x in (-.5,.5):
  xx,yy=pt(x,-.05)
  # Closed archival folios above the case, with uneven stacks.
  for k in range(rng.randint(2,4)):
   b('folio',(x-.28,-.20,2.44+k*.035),(x+.28,.18,2.473+k*.035),cloth)
 return name
cabinet('north_ceramics',2.3,7.52,0);cabinet('north_metalwork',4.53,7.52,0)
cabinet('south_curios',3.35,.55,180)
# Under-window bench in sculpture room, with worn slats and cast feet.
def bench(x,y):
 for dx in (-.7,.7):box('bench_leg',(x+dx-.045,y-.22,0),(x+dx+.045,y+.22,.43),black,.012)
 for dy in (-.19,-.06,.07,.20):box('bench_walnut_slat',(x-.95,y+dy-.05,.43),(x+.95,y+dy+.05,.48),walnut,.018)
bench(-3.8,1.2)
# A quiet registrar's corner adds signs of use outside circulation.
box('registrar_counter',(1.4,5.62,0),(2.4,6.38,.87),walnut,.025)
box('registrar_top',(1.35,5.58,.87),(2.45,6.42,.92),limestone,.015)
book_row(1.83,6.13,.92,0,.48,rng,name='reference_catalogues')
place('Camera_01',2.12,5.85,z=.92,yaw=12,name='registrar_camera')
place('wooden_stool_01',1.85,6.85,yaw=8,name='registrar_stool')
place('wooden_crate_01',1.75,7.48,scale=.7,yaw=-4,name='packing_crate')
for k in range(5):box('uneven_portfolio',(2.5+.012*k,7.16,.033*k),(3.08+.012*k,7.59,.033*k+.03),cloth,.004)
# Directional spotlights with physically visible articulated fixtures.
def rod(name,a,b,r,mat):
 v=Vector(b)-Vector(a);bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=r,depth=v.length,location=(Vector(a)+Vector(b))/2)
 o=bpy.context.object;o.name=name;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat)
 bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);return o
lens=flat('opaque lit spotlight lens',(.6,.55,.42),.35,emit=(1,.83,.57),strength=3)
for x,z in ((-4.4,4.13),(-.75,4.13),(2.6,3.46),(4.8,3.46)):
 box('lighting_track',(x-.028,.55,z),(x+.028,7.5,z+.045),black,.006)
 for y in (.8,7.2):rod('track_ceiling_mount',(x,y,z),(x,y,4.35 if x<1 else 3.65),.018,black)
spots=[((-4.4,4.8,3.99),(-3.5,5.85,1.4),110),((-4.4,2.8,3.99),(-4.7,3.8,1.6),85),((-.75,2.2,3.99),(-1.15,1.35,1.3),100),((-4.4,6.6,3.99),(-4.8,7.8,1.95),85),((-.75,6.5,3.99),(-1.75,7.8,1.9),85),((-.75,5.7,3.99),(0,6.7,1.65),75),((-4.4,1.0,3.99),(-4.2,.18,1.7),65),((2.6,3.15,3.32),(3.75,4,1.3),100),((4.8,6.2,3.32),(4.53,7.5,1.45),100),((2.6,6.2,3.32),(2.3,7.5,1.45),100),((2.6,1.8,3.32),(3.35,.55,1.5),100),((4.8,4.7,3.32),(5.42,5.85,1.3),75),((4.8,3.0,3.32),(5.81,3.8,1.8),65)]
for i,(a,t,power) in enumerate(spots):
 d=(Vector(t)-Vector(a)).normalized();end=Vector(a)+d*.19
 rod('spotlight_stem',(a[0],a[1],a[2]+.14),a,.025,black)
 rod('spotlight_can',Vector(a)-d*.04,end,.065,black)
 rod('spotlight_lens',end,end+d*.006,.053,lens)
 o=light('SPOT',end+d*.012,power,col=(1,.87,.69),size=.055,name='gallery_spot');o.rotation_euler=d.to_track_quat('-Z','Y').to_euler();o.data.spot_size=math.radians(66);o.data.spot_blend=.55
# Gentle reflected ceiling light, located at visible frosted practical discs.
for x,y,z in ((-2.5,4,4.31),(3.5,4,3.61)):
 rod('ceiling_diffuser',(x,y,z),(x,y,z+.04),.21,lens)
 light('AREA',(x,y,z-.015),120,col=(.87,.92,1),size=.42,name='ceiling_practical')
anchors=['gothic_sculpture','marble_portrait','small_portrait','bronze_whale','bronze_ray','bronze_shark','north_portrait','north_landscape','south_painting','curio_landscape','north_ceramics','north_metalwork','south_curios']
# Imported props may carry source actions; freeze every mesh at its placed pose.
for ob in s.objects:
 ob.animation_data_clear()
 if ob.data:
  ob.data.animation_data_clear()
  if hasattr(ob.data,'shape_keys') and ob.data.shape_keys:ob.data.shape_keys.animation_data_clear()
print('MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'museum_gallery.blend',anchors,[-5.55,.5,5.55,7.5],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'museum_gallery',[
 ((-2.7,2.9,1.5),(-2.8,6.1,1.5)),
 ((-.4,5.3,1.5),(-4.25,2.65,1.55)),
 ((1.65,3.2,1.5),(4.4,6.6,1.5)),
 ((4.85,5.45,1.5),(2.5,1.3,1.45)),
 ((-3.8,3.0,1.5),(-4.7,3.8,1.55)),
 ((4.4,5.95,1.5),(4.5,7.5,1.5)),
],samples=48,threads=16)
