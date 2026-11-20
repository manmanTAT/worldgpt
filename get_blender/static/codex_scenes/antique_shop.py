"""A slightly disorderly two-room antique dealer, static and deterministic."""
import sys, math, random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(143); CEIL=3.35
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
s.render.resolution_x=768; s.render.resolution_y=432
s.view_settings.exposure=.5
bpy.context.preferences.filepaths.save_version=0
os.environ['XDG_CACHE_HOME']=str(ROOT/'plancheck'/'antique_shop_cache')
floor=pbr('WoodFloor043',2.1,tint=(.68,.54,.4),rough=.57)
wallgreen=pbr('PaintedPlaster017',2.7,tint=(.25,.36,.29))
wallred=pbr('PaintedPlaster017',2.7,tint=(.44,.24,.2))
ceiling=pbr('Plaster001',3.2,tint=(.58,.53,.44))
dark=pbr('Wood049',1.8,tint=(.19,.115,.065))
trim=flat('aged cream paint',(.43,.36,.25),.7)
brass=flat('aged warm brass',(.25,.16,.055),.35,.72)
rug=pbr('Carpet016',2.7,tint=(.35,.13,.09))
for mat in (wallgreen,wallred):
 for node in mat.node_tree.nodes:
  if node.type=='BUMP':node.inputs['Strength'].default_value=.32;node.inputs['Distance'].default_value=.006
box('old_board_floor',(-6.1,-.1,-.13),(6.1,7.1,0),floor)
box('plaster_ceiling',(-6.1,-.1,CEIL),(6.1,7.1,CEIL+.15),ceiling)
wall('front',(-6,0),(6,0),CEIL,.2,wallgreen,[(.65,2.55,.7,2.65),(4.35,5.45,0,2.55),(7.8,10.1,.85,2.65)],base=dark,frame=trim)
wall('back',(-6,7),(6,7),CEIL,.2,wallgreen,base=dark)
wall('west',(-6,0),(-6,7),CEIL,.2,wallgreen,base=dark)
wall('east',(6,0),(6,7),CEIL,.2,wallred,base=dark)
wall('partition',(0,0),(0,7),CEIL,.22,wallgreen,[(2.35,4.35,0,2.62)],base=dark,frame=trim)
box('red_back',(.12,6.88,.15),(5.89,6.895,CEIL),wallred)
for a,b in ((.12,2.28),(4.42,6.88)):
 box('red_partition',(.112,a,.14),(.13,b,CEIL),wallred)
box('red_over_door',(.112,2.28,2.7),(.13,4.42,CEIL),wallred)
# Actual closed timber entrance, with inset panels and a brass handle.
box('entrance_door',(-1.65,-.025,.015),(-.55,.045,2.55),dark,.015)
for z0,z1 in ((.22,.94),(1.1,2.32)):
 box('entrance_panel',(-1.52,.045,z0),(-.68,.075,z1),trim,.014)
box('entrance_handle',(-.72,.076,1.02),(-.68,.15,1.18),brass,.012)
for a,b in ((-5.35,-3.45),(1.8,4.1)):
 mullions('shop_window',(a,0),(b,0),.85 if a>0 else .7,2.65,trim,3,2,w=.045)
 light('AREA',((a+b)/2,-.025,1.7),1,size=(b-a,1.9),rot=(90,0,0),portal=True,name='daylight_portal')
# Cornice, dado rail, narrow panelling, and ceiling beams ground the architecture.
for x0,x1 in ((-5.88,-.12),(.12,5.88)):
 box('back_dado',(x0,6.855,.16),(x1,6.88,.87),dark)
 box('back_rail',(x0,6.825,.87),(x1,6.89,.925),trim,.012)
 for z,w in ((3.15,.075),(3.23,.11)):
  box('back_cornice',(x0,6.9-w,z),(x1,6.9,z+.055),trim,.012)
for x in (-5.89,5.89):
 box('side_dado',(x-.014,.1,.14),(x+.014,6.9,.87),dark)
 box('side_rail',(x-.035,.1,.87),(x+.035,6.9,.925),trim,.01)
 box('side_cornice',(x-.045,.1,3.2),(x+.045,6.9,3.28),trim,.01)
for x in (-3.,3.):
 box('ceiling_beam',(x-.065,.1,3.18),(x+.065,6.9,3.35),dark,.015)
world_hdri('bethnal_green_entrance',.65,105)
# Main antique furniture, each large piece has an individual anchor prefix.
place('GothicCabinet_01',-4.65,6.25,scale=.95,name='gothic_cabinet')
place('vintage_grandfather_clock_01',-3.19,6.6,yaw=-2,name='longcase_clock')
place('ClassicConsole_01',-1.32,6.47,name='carved_console')
place('GothicCommode_01',-5.52,4.5,yaw=90,name='gothic_commode')
place('WoodenChair_01',-5.5,2.92,yaw=81,scale=.74,name='highback_chair')
place('painted_wooden_cabinet',-4.48,.52,yaw=180,name='front_painted_cabinet')
place('ClassicNightstand_01',-2.85,.48,yaw=174,name='window_nightstand')
place('wooden_bookshelf_worn',-.49,1.22,yaw=-90,name='curiosity_shelf')
# Left island: furniture arranged for sale, not a living-room seating group.
place('round_wooden_table_01',-3.25,3.5,scale=.93,name='round_display')
place('ArmChair_01',-2.28,3.92,yaw=-21,name='carved_armchair')
place('treasure_chest',-3.35,4.72,yaw=5,name='ironbound_chest')
place('GreenChair_01',-1.05,5.38,yaw=-37,name='green_chair')
# Painted-furniture room.
place('vintage_cabinet_01',2.05,6.48,name='oak_dresser')
place('painted_wooden_cabinet_02',4.73,6.4,yaw=-3,scale=.92,name='tall_painted_cupboard')
place('painted_wooden_cabinet',5.47,4.7,yaw=-90,name='side_painted_cabinet')
place('GothicCommode_01',5.5,2.67,yaw=-90,name='east_commode')
place('wooden_bookshelf_worn',.51,5.65,yaw=90,name='bookcase')
place('painted_wooden_bench',2.95,.47,yaw=180,name='painted_bench')
place('ClassicNightstand_01',4.56,.46,yaw=178,name='second_nightstand')
place('dining_table',2.84,3.33,scale=.85,yaw=92,skip=['cloth'],name='dealer_table')
place('painted_wooden_stool',2.47,4.62,yaw=12,name='stool')
place('painted_wooden_nightstand',1.12,.52,yaw=179,name='low_cupboard')
# Small stock on genuinely measured horizontal supports.
def on(a,x,y,z,scale=1,yaw=None,name='small_antique',**kw):
 return place(a,x,y,z=z,scale=scale,yaw=rng.uniform(-12,12) if yaw is None else yaw,name=name,**kw)
ct=top('ClassicConsole_01')
on('marble_bust_01',-1.57,6.47,ct,scale=1.25,name='console_bust')
on('brass_candleholders',-.8,6.47,ct,exact=['brass_candleholder_02'],scale=.7)
on('antique_ceramic_vase_01',-5.5,4.67,top('GothicCommode_01'),yaw=65)
on('mantel_clock_01',-5.48,4.25,top('GothicCommode_01'),scale=1.15,yaw=90,skip=['glass'])
on('ceramic_vase_04',-4.73,.53,top('painted_wooden_cabinet'),scale=1.2,yaw=180)
on('horse_statue_01',-4.15,.54,top('painted_wooden_cabinet'),scale=1.4,yaw=165)
on('brass_vase_02',-2.86,.47,top('ClassicNightstand_01'),scale=.7)
rt=top('round_wooden_table_01',.93)
on('antique_ceramic_vase_01',-3.38,3.58,rt,scale=1.05)
on('brass_vase_02',-2.91,3.51,rt,scale=.75)
on('standing_picture_frame_02',-3.55,3.2,rt,yaw=-23)
on('horse_statue_01',-3.01,3.11,rt,yaw=24)
on('brass_vase_03',-3.62,3.72,rt)
on('carved_wooden_elephant',-3.15,3.78,rt,scale=1.3)
on('ceramic_vase_02',-3.64,4.73,top('treasure_chest'),scale=.8)
# A stone gargoyle on a solid timber plinth at the rear of the gothic room.
box('statue_plinth',(-2.75,5.98,0),(-2.12,6.61,.62),dark,.02)
on('gothic_statue',-2.43,6.3,.62,scale=.37,yaw=-16,name='gargoyle')
# Tabletop arranged in little clusters, leaving some worn wood visible.
# Ray cast below the table's maximum so ornament/cloth bounds cannot float stock.
bpy.context.view_layer.update()
wt=shelf_levels(2.84,3.33,1.2)[0]+.002
on('marble_bust_01',2.85,3.72,wt,scale=1.15,yaw=-30)
on('antique_ceramic_vase_01',2.53,2.86,wt,scale=.85,yaw=86)
on('brass_vase_01',3.03,3.06,wt,scale=.65)
on('standing_picture_frame_02',2.63,3.26,wt,yaw=-52)
on('horse_head',3.12,3.94,wt,scale=.68,yaw=35)
on('brass_vase_04',3.12,2.57,wt,scale=1.4)
on('wooden_candlestick',2.49,4.02,wt,scale=1.25)
on('mantel_clock_01',5.49,4.84,top('painted_wooden_cabinet'),yaw=-90,scale=1.2,skip=['glass'])
on('ceramic_vase_04',5.48,4.33,top('painted_wooden_cabinet'),yaw=-70)
on('bronze_ray_statue',5.48,2.69,top('GothicCommode_01'),scale=.65,yaw=-90)
on('brass_vase_02',5.49,2.29,top('GothicCommode_01'),scale=.65)
on('ceramic_vase_02',4.55,.46,top('ClassicNightstand_01'),scale=1.2,yaw=170)
on('horse_statue_01',1.12,.52,top('painted_wooden_nightstand'),scale=1.4,yaw=180)
# Two shelves densely dressed with real books and varied small objects.
for x,y,yaw,pre in ((-.49,1.22,-90,'curiosity'),(.51,5.65,90,'book_stock')):
 levels=shelf_levels(x,y,2.1)
 for i,lv in enumerate(levels):
  if lv>1.95:continue
  angle=math.radians(yaw)
  if i%2:
   book_row(x,y,lv+.003,yaw,.76,rng,name=pre+'_books')
  else:
   for off,a,sc in ((-.4,'ceramic_vase_02',.8),(0,'horse_statue_01',1.1),(.4,'brass_vase_03',1.2)):
    on(a,x+off*math.cos(angle),y+off*math.sin(angle),lv+.002,scale=sc,yaw=yaw+rng.uniform(-9,9),name=pre+'_objects')
# Dress the shallow upper shelves at the rear of the blue cupboard.
for lv,items in [(1.4538,[('brass_vase_03',4.53,1.0),('horse_statue_01',4.9,.85)]),
                 (1.74265,[('ceramic_vase_02',4.72,.68)]),
                 (2.01388,[('brass_vase_04',4.52,1.0),('wooden_candlestick',4.92,.85)])]:
 for a,x,sc in items:on(a,x,6.56,lv+.002,scale=sc,yaw=-3,name='blue_cupboard_stock')
book_row(4.69,6.56,1.0757,0,.5,rng,name='blue_cupboard_books')
for a,x,sc in [('ceramic_vase_04',1.4,.85),('brass_vase_03',1.75,1.1),('mantel_clock_01',2.19,1.2),('horse_statue_01',2.72,1.05)]:
 on(a,x,6.32,.914,scale=sc,yaw=0,skip=['glass'],name='dresser_counter_stock')
book_row(1.63,6.53,1.3689,0,.55,rng,name='dresser_books')
on('brass_vase_04',2.61,6.53,1.3689,scale=1.1)
# Salon-hung paintings and frames, all opaque painted canvas.
for a,x,y,z,yaw,sc,pre in [
 ('fancy_picture_frame_02',-1.32,6.82,1.63,0,1.2,'portrait'),
 ('fancy_picture_frame_01',-3.45,6.84,2.48,0,1.1,'small_landscape'),
 ('fancy_picture_frame_01',-5.83,4.53,1.88,90,1.3,'west_landscape'),
 ('fancy_picture_frame_02',-5.82,1.3,1.22,90,1.15,'west_portrait'),
 ('hanging_picture_frame_02',-.18,5.44,1.64,-90,1.0,'doorway_picture'),
 ('fancy_picture_frame_01',5.81,4.67,1.93,-90,1.1,'east_landscape'),
 ('fancy_picture_frame_02',5.81,1.25,1.32,-90,1.1,'east_portrait'),
 ('hanging_picture_frame_02',3.59,6.82,1.72,0,1.0,'rear_landscape'),
 ('fancy_picture_frame_01',3.66,6.82,2.38,0,.85,'rear_small_picture')]:
 place(a,x,y,z=z,yaw=yaw,scale=sc,name=pre)
for a,x,y,z,yaw,sc in [
 ('hanging_picture_frame_02',-5.83,2.15,2.05,90,.8),
 ('fancy_picture_frame_01',-5.83,5.7,1.26,90,.9),
 ('hanging_picture_frame_02',-2.55,6.82,2.1,0,.65),
 ('fancy_picture_frame_02',5.81,3.67,1.42,-90,.65),
 ('hanging_picture_frame_02',1.1,6.82,2.4,0,.7),
 ('fancy_picture_frame_01',.18,1.19,1.63,90,1.25)]:
 place(a,x,y,z=z,yaw=yaw,scale=sc,name='gallery_frame')
place('vintage_telephone_wall_clock',.24,4.72,z=1.45,yaw=90,name='telephone_clock')
# Sale frames resting on the bench seat; ray finds its seat beneath the back.
benchseat=max(shelf_levels(2.95,.47,.75))
on('standing_picture_frame_02',2.67,.47,benchseat+.003,scale=1.2,yaw=172)
on('ceramic_vase_02',3.22,.47,benchseat+.003,yaw=180)
# A little floor-level disorder stays tucked within display footprints.
place('vintage_suitcase',-5.43,5.53,only=['vintage_suitcase_01'],yaw=84,scale=.85,name='old_suitcase')
place('brass_vase_01',5.55,3.64,scale=.92,name='floor_brass')
place('wooden_crate_01',4.78,5.64,yaw=-7,scale=.65,name='stock_crate')
# Visible warm light sources, with their mounts touching the actual ceiling.
for a,x,y,pow,col in [('Chandelier_01',-3.1,3.3,115,(1,.66,.35)),('Chandelier_02',3.0,3.7,130,(1,.72,.45))]:
 place(a,x,y,z=CEIL-top(a),name='chandelier')
 light('POINT',(x,y,CEIL-.65),pow,col=col,size=.22,name='warm_chandelier')
# A small bare shaded dealer's lamp provides a local warm pool.
on('vintage_oil_lamp',-1.05,6.47,ct,scale=.65,skip=['glass','flame'],name='oil_lamp')
light('POINT',(-1.05,6.47,ct+.35),13,col=(1,.52,.22),size=.08,name='oil_lamp_glow')
# Remove glazing faces from imported antiques, leaving real open frames.
# Some source files carry animation containers; discard them in this static world.
for ob in list(s.objects):
 ob.animation_data_clear()
 if ob.type!='MESH':continue
 glass_slots={i for i,m in enumerate(ob.data.materials) if m and 'glass' in m.name.lower()}
 if glass_slots:
  ob.data=ob.data.copy()
  bm=bmesh.new();bm.from_mesh(ob.data)
  bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index in glass_slots],context='FACES')
  bm.to_mesh(ob.data);bm.free();ob.data.update()
 ob.data.animation_data_clear()
 if ob.data.shape_keys:ob.data.shape_keys.animation_data_clear()
# Prevent imported transmission/mirror shaders: shop stock is opaque.
for m in bpy.data.materials:
 m.animation_data_clear()
 if not m.use_nodes:continue
 m.node_tree.animation_data_clear()
 for n in m.node_tree.nodes:
  if n.type=='BSDF_PRINCIPLED' and 'Transmission Weight' in n.inputs:
   n.inputs['Transmission Weight'].default_value=0
anchors=['gothic_cabinet','longcase_clock','gothic_commode','front_painted_cabinet','curiosity_shelf','oak_dresser','tall_painted_cupboard','side_painted_cabinet','east_commode','bookcase','portrait','east_portrait']
finish(ROOT/'out'/'antique_shop.blend',anchors,[-5.7,.3,5.7,6.7],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'antique_shop',[
 ((-4.85,1.58,1.5),(-2.85,5.3,1.35)),
 ((-1.28,4.77,1.5),(-4.2,1.7,1.25)),
 ((1.3,1.65,1.5),(3.8,5.5,1.4)),
 ((4.38,5.52,1.5),(1.8,2.05,1.35)),
 ((1.3,3.25,1.5),(-3.8,4.85,1.4)),
 ((4.05,4.75,1.5),(.55,5.7,1.32)),
],samples=48,threads=16)
