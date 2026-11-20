"""An old village classroom and the adjoining book/supply room. CC0 assets."""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *

s=reset(); rng=random.Random(54); H_=3.45
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
s.view_settings.exposure=.65
s.render.image_settings.file_format='PNG'
# Avoid creating backup files outside the scene's deliverable paths on rebuild.
bpy.context.preferences.filepaths.save_version=0
woodfloor=pbr('WoodFloor043',2.1,tint=(.68,.56,.43),rough=.72)
storefloor=pbr('Terrazzo018',.42,tint=(.65,.64,.57))
plaster=pbr('PaintedPlaster017',2.7,tint=(.82,.79,.65))
lower=pbr('PaintedPlaster016',2.3,tint=(.30,.41,.33))
ceiling=pbr('Plaster001',3.0,tint=(.83,.81,.73))
wood=pbr('Wood049',1.8,tint=(.38,.27,.16),rough=.7)
trim=flat('old olive enamel',(.16,.21,.17),.65)
cream=flat('warm enamel',(.62,.59,.46),.61)
iron=flat('dark hardware',(.065,.072,.069),.5,.55)
paper=pbr('Paper005',.5,tint=(.71,.67,.51))
box('classroom_floor',(0,0,-.12),(8.8,10,0),woodfloor)
box('storeroom_floor',(8.8,5,-.12),(12,10,0),storefloor)
box('classroom_ceiling',(-.12,-.12,H_),(8.92,10.12,H_+.14),ceiling)
box('storeroom_ceiling',(8.8,4.88,H_),(12.12,10.12,H_+.14),ceiling)
wins=[(1.1,3.1,1.10,2.96),(4.05,6.05,1.10,2.96),(7,9,1.10,2.96)]
wall('window_wall',(0,0),(0,10),H_,.24,plaster,wins,base=trim,frame=cream)
wall('front',(0,0),(8.8,0),H_,.24,plaster,base=trim)
wall('back',(0,10),(12,10),H_,.24,plaster,base=trim)
wall('partition',(8.8,0),(8.8,10),H_,.20,plaster,[(6.3,8.1,0,2.65)],base=trim,frame=wood)
wall('store_south',(8.8,5),(12,5),H_,.24,plaster,base=trim)
wall('store_east',(12,5),(12,10),H_,.24,plaster,[(.6,2.3,1.2,2.85)],base=trim,frame=cream)
# Painted lower walls and thin dado rails, kept out of the window/door openings.
box('front_dado',(.13,.121,.14),(8.69,.145,1.04),lower)
box('back_dado',(.13,9.855,.14),(11.87,9.879,1.04),lower)
box('west_dado',(.121,.13,.14),(.145,9.86,1.04),lower)
for a,b in ((.13,6.22),(8.18,9.85)):
 box('partition_dado',(8.675,a,.14),(8.698,b,1.04),lower)
 box('partition_rail',(8.65,a,1.04),(8.70,b,1.075),trim)
box('front_rail',(.13,.14,1.04),(8.67,.17,1.075),trim)
box('back_rail',(.13,9.83,1.04),(11.87,9.87,1.075),trim)
box('west_rail',(.14,.13,1.04),(.17,9.87,1.075),trim)
for x0,x1,y in ((.14,8.66,.15),(.14,11.86,9.84)):
 box('cornice',(x0,y,3.25),(x1,y+.065,3.34),cream)
for x in (.15,8.63):box('ceiling_border',(x,.17,3.25),(x+.06,9.83,3.34),cream)
for k,(a,b,z0,z1) in enumerate(wins):
 mullions('window_'+str(k),(0,a),(0,b),z0,z1,cream,nx=2,nz=3,w=.045)
 light('AREA',(.03,(a+b)/2,2.03),1,size=(b-a,z1-z0),rot=(90,0,90),portal=True,name='daylight_portal')
 # Old low radiators with feet, ribs and connecting pipe, underneath the sills.
 for j in range(16):
  yy=a+.16+j*.108
  box('radiator_rib',(.18,yy,.25),(.39,yy+.075,.84),cream,.018)
 box('radiator_header',(.23,a+.13,.70),(.32,b-.12,.77),cream,.02)
 box('radiator_base',(.23,a+.13,.29),(.32,b-.12,.36),cream,.02)
 for yy in (a+.30,b-.30):box('radiator_foot',(.20,yy,0),(.40,yy+.07,.30),cream,.009)
box('heating_pipe',(.16,.25,.18),(.20,9.7,.22),cream,.012)
mullions('store_window',(12,5.6),(12,7.3),1.2,2.85,cream,2,2)
light('AREA',(11.97,6.45,2.0),1,size=(1.7,1.65),rot=(90,0,-90),portal=True,name='store_portal')
world_hdri('afrikaans_church_exterior',1.6,95)

# The erased slate is textured at real metre scale; all its geometry is opaque.
slate=flat('erased green chalkboard',(.036,.075,.061),.92)
nt=slate.node_tree; bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
tc=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=3.8;noise.inputs['Detail'].default_value=3
mapping=nt.nodes.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY';mapping.inputs[1].default_value=(.4,1,2.3)
nt.links.new(tc.outputs['Object'],mapping.inputs[0]);nt.links.new(mapping.outputs[0],noise.inputs['Vector'])
ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.19;ramp.color_ramp.elements[0].color=(.022,.048,.035,1);ramp.color_ramp.elements[1].position=.81;ramp.color_ramp.elements[1].color=(.040,.073,.053,1)
nt.links.new(noise.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
box('chalkboard_surface',(1.72,.15,1.05),(6.46,.21,2.56),slate,.008)
for a,b in ((1.64,1.72),(6.46,6.54)):
 box('chalkboard_stile',(a,.14,.97),(b,.25,2.64),wood,.012)
for a,b in ((.97,1.05),(2.56,2.64)):
 box('chalkboard_rail',(1.72,.14,a),(6.46,.25,b),wood,.012)
box('chalkboard_tray',(1.63,.15,.95),(6.55,.36,.98),wood,.012)
chalk=flat('chalk',(.72,.73,.66),.9)
for i in range(5):
 x=5.55+i*.115;box('chalk_piece',(x,.275,.981),(x+.075,.29,.996),chalk,.004)
box('felt_eraser',(4.97,.22,.98),(5.16,.32,1.025),iron,.012)
# A faint, partly erased geometry exercise, without readable writing.
faint=flat('faint chalk drawing',(.25,.32,.25),.97)
def stroke(name,pts,radius=.003):
 cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=radius;cu.bevel_resolution=1
 sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
 for p,co in zip(sp.points,pts):p.co=(*co,1)
 ob=bpy.data.objects.new(name,cu);s.collection.objects.link(ob);cu.materials.append(faint)
stroke('chalk_geometry_triangle',[(2.28,.215,1.39),(2.64,.215,2.15),(3.25,.215,1.39),(2.28,.215,1.39)])
stroke('chalk_geometry_circle',[(4.58+.34*math.cos(a*2*math.pi/80),.215,1.79+.34*math.sin(a*2*math.pi/80)) for a in range(81)])
stroke('chalk_geometry_diameter',[(4.24,.215,1.79),(4.92,.215,1.79)],.002)
place('wall_clock',7.45,.165,z=2.65,yaw=180,name='wallclock')

# Catalog sizes: desk .71 x .55 x .88, chair .57 x .68 x 1.01 m.
# Scale to .774 m desk height and .889 m chair height; yaw chairs toward the board.
deskscale=.88;chairscale=.88
for row,y0 in enumerate((3.,5.55,8.10)):
 for col,x0 in enumerate((2.10,2.86,6.10,6.86)):
  x=x0+rng.uniform(-.035,.035);y=y0+rng.uniform(-.04,.04);yaw=rng.uniform(-3.2,3.2)
  place('SchoolDesk_01',x,y,yaw=180+yaw,scale=deskscale,name=f'pupil_desk_{row}_{col}')
  place('SchoolChair_01',x+rng.uniform(-.05,.05),y+.52+rng.uniform(-.03,.03),yaw=rng.uniform(-7,7),scale=chairscale,name=f'pupil_chair_{row}_{col}')
  if rng.random()<.63:
   place('binder_notebook',x+.02,y,z=top('SchoolDesk_01',deskscale)+.003,yaw=yaw+rng.uniform(-16,16),exact=['binder_notebook_closed'],scale=1.12,name='exercise_book')
place('metal_office_desk',4.35,1.45,yaw=0,scale=.85,name='teacher_desk')
place('SchoolChair_01',4.35,.58,yaw=180,scale=.94,name='teacher_chair')
tt=top('metal_office_desk',.85)
place('binder_notebook',4.25,1.47,z=tt+.002,exact=['binder_notebook'],yaw=10,name='teacher_register')
place('clipboard',4.85,1.45,z=tt+.002,yaw=-13,name='teacher_clipboard')
place('desk_lamp_arm_01',3.78,1.39,z=tt,scale=.55,yaw=25,name='teacher_lamp')
light('POINT',(3.82,1.35,tt+.39),10,col=(1,.70,.36),size=.09,name='teacher_lamp_bulb')

# Different cupboards and book shelves create memorable surfaces at eye height.
place('painted_wooden_cabinet_02',8.20,1.05,yaw=-90,scale=.85,name='front_cupboard')
for lv in shelf_levels(8.10,1.05,2.20):
 if .9<lv<1.95:book_row(8.10,1.05,lv+.002,-90,.47,rng,name='front_cupboard_books')
place('painted_wooden_cabinet',8.28,4.0,yaw=-90,name='supply_cupboard')
book_row(8.26,4.0,top('painted_wooden_cabinet')+.002,-90,.52,rng,name='cupboard_books')
place('wooden_bookshelf_worn',1.5,9.52,name='class_bookshelf')
fill_shelf(1.5,9.52,0,1.13,2.09,rng,name='class_books')
place('painted_wooden_cabinet',7.48,9.52,name='rear_cupboard')
place('potted_plant_04',7.20,9.48,z=top('painted_wooden_cabinet'),name='class_plant')
place('cardboard_box_01',7.9,9.51,z=top('painted_wooden_cabinet'),scale=.6,yaw=6,name='paper_box')
# Closed school entrance, set against the opaque rear wall beside the bookcase.
doorpaint=pbr('Wood049',1.9,tint=(.22,.29,.24),rough=.78)
box('entrance_door_leaf',(3.75,9.79,.025),(4.86,9.87,2.46),doorpaint,.012)
for x in (3.66,4.86):box('entrance_door_jamb',(x,9.74,0),(x+.09,9.89,2.56),wood,.012)
box('entrance_door_header',(3.75,9.74,2.46),(4.86,9.89,2.56),wood,.012)
for x in (3.86,4.34):
 for z0,z1 in ((.20,.87),(1.05,2.27)):
  box('entrance_door_panel',(x,9.765,z0),(x+.36,9.795,z1),doorpaint,.015)
box('entrance_door_latch',(4.66,9.732,1.03),(4.71,9.77,1.20),iron,.008)
box('entrance_door_handle',(4.53,9.70,1.115),(4.70,9.74,1.14),iron,.009)

# A pinboard of faded geometric drawings, with no letters or labels.
cork=pbr('Fabric026',.75,tint=(.49,.32,.17))
box('noticeboard_panel',(8.64,4.83,1.3),(8.68,6.02,2.36),cork,.01)
for y in (4.78,6.02):box('noticeboard_frame',(8.61,y,1.25),(8.70,y+.05,2.41),wood,.008)
for z in (1.25,2.36):box('noticeboard_frame',(8.61,4.83,z),(8.70,6.02,z+.05),wood,.008)
for y,z,shade in ((4.94,1.46,(.46,.48,.34)),(5.39,1.79,(.56,.37,.25)),(5.52,1.39,(.32,.42,.46))):
 box('drawing_paper',(8.627,y,z),(8.64,y+.31,z+.39),paper)
 m=flat('faded drawing'+str(y),shade,.95)
 box('drawing_shape',(8.624,y+.045,z+.09),(8.627,y+.20,z+.25),m)

# Storeroom: a 1.8 m doorway and a clear central route between unlike shelves.
place('wooden_bookshelf_worn',10.02,9.52,name='store_bookshelf')
fill_shelf(10.02,9.52,0,1.12,2.1,rng,name='store_books')
place('painted_wooden_cabinet_02',11.40,9.48,scale=.82,name='store_cupboard')
for lv in shelf_levels(11.40,9.35,2.14):
 if .9<lv<1.90:book_row(11.40,9.35,lv+.002,0,.44,rng,name='store_cupboard_books')
place('steel_frame_shelves_01',9.54,5.43,yaw=180,name='store_rack')
for j,z in enumerate(shelf_levels(9.54,5.43,2.2)):
 place('cardboard_box_01',9.32,5.43,z=z+.002,yaw=180+rng.uniform(-5,5),scale=.66,name='stock_boxes')
 if j%2==0:book_row(9.80,5.43,z+.002,180,.30,rng,name='stock_books')
place('SchoolChair_01',11.48,8.02,yaw=-86,scale=chairscale,name='spare_chair')
place('wooden_crate_01',11.36,5.48,yaw=4,scale=.78,name='supply_chest')
place('cardboard_box_01',11.40,5.48,z=top('wooden_crate_01',.78),scale=.65,yaw=-6,name='crate_top_box')
place('cardboard_box_01',11.55,8.84,scale=.8,yaw=-9,name='floor_paper_box')

# Visible school fluorescent housings suspended by stems, with opaque diffusers.
glow=flat('opal lamp diffuser',(.77,.75,.65),.65,emit=(1,.88,.65),strength=3.)
for idx,(x,y) in enumerate(((2.1,3.7),(6.4,3.7),(2.1,7.1),(6.4,7.1),(10.3,7.4))):
 for yy in (y-.42,y+.42):box('lamp_stem',(x-.015,yy-.015,3.12),(x+.015,yy+.015,H_),iron)
 box('lamp_housing',(x-.15,y-.67,3.06),(x+.15,y+.67,3.14),cream,.025)
 box('lamp_diffuser',(x-.11,y-.60,3.035),(x+.11,y+.60,3.06),glow,.015)
 light('AREA',(x,y,3.02),70 if idx<4 else 95,col=(1,.88,.66),size=(.24,1.20),name='fluorescent')

# Ensure static opaque surfaces, including any imported asset's incidental glass.
for mat in bpy.data.materials:
 if mat.use_nodes:
  for n in mat.node_tree.nodes:
   if n.type=='BSDF_PRINCIPLED':
    n.inputs['Transmission Weight'].default_value=0
    n.inputs['Roughness'].default_value=max(.28,n.inputs['Roughness'].default_value)
anchors=['chalkboard','front_cupboard','supply_cupboard','class_bookshelf','rear_cupboard','noticeboard','store_bookshelf','store_cupboard','store_rack','entrance_door']
print('CLASSROOM_OBJECTS',len(s.objects),'ANCHORS',anchors,flush=True)
finish(ROOT/'out'/'classroom.blend',anchors,[.46,.45,11.6,9.60],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'classroom',[
 ((4.4,9.23,1.5),(4.1,1.15,1.35)),
 ((.96,1.65,1.5),(6.1,7.6,1.25)),
 ((7.9,5.75,1.5),(2.3,3.1,1.3)),
 ((10.7,6.1,1.5),(10.45,9.45,1.35)),
 ((11.1,8.1,1.5),(7.1,6.7,1.3)),
 ],samples=48,threads=16)
