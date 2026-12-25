"""Old university materials laboratory: wet chemistry and optical instruments."""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *

s=reset(); rng=random.Random(184); s.view_settings.exposure=.55
s.cycles.device='CPU'; s.render.threads_mode='FIXED'; s.render.threads=16
s.render.image_settings.file_format='PNG'; s.render.film_transparent=False
s.render.use_file_extension=True
bpy.context.preferences.filepaths.save_version=0
if hasattr(bpy.context.preferences.filepaths,'use_save_preview_images'):
    bpy.context.preferences.filepaths.use_save_preview_images=False
H_=3.35
floor=pbr('Terrazzo018',.48,tint=(.59,.62,.55))
plaster=pbr('PaintedPlaster017',2.7,tint=(.73,.77,.66))
cream=pbr('Plaster001',2.6,tint=(.79,.77,.66))
dado=pbr('PaintedPlaster016',2.2,tint=(.32,.43,.37))
wood=pbr('Wood049',2.0,tint=(.34,.25,.16),rough=.64)
cabinetpaint=pbr('PaintedPlaster006',2.0,tint=(.36,.43,.38),rough=.73)
black=pbr('Metal032',2.0,tint=(.10,.12,.11),rough=.62)
metal=flat('brushed steel',(.23,.26,.25),.55,.7)
trim=flat('old ivory enamel',(.59,.60,.49),.7)
rubber=flat('black rubber',(.019,.025,.023),.85)
paper=pbr('Paper005',.7,tint=(.81,.78,.65))
porcelain=flat('unglazed off white ceramic',(.72,.74,.67),.45)
blue=flat('grey blue instrument enamel',(.16,.24,.26),.55,.3)
glow=flat('fluorescent opal',(.8,.89,.87),.3,emit=(.72,.87,1),strength=3)

def rod(name,a,b,r,mat,verts=16):
    a,b=Vector(a),Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=(b-a).length,location=(a+b)/2)
    o=bpy.context.object; o.name=name; o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    o.data.materials.append(mat)
    bevel=o.modifiers.new('soft metal edges','BEVEL'); bevel.width=.003; bevel.segments=2
    return o

box('terrazzo_floor',(-6.15,-.15,-.14),(6.15,7.15,0),floor)
box('ceiling',(-6.15,-.15,H_),(6.15,7.15,H_+.15),cream)
wall('south',(-6,0),(6,0),H_,.22,plaster,[(.65,2.65,1.25,2.83),(3.2,5.25,1.25,2.83),(7.3,10.9,1.25,2.83)],base=rubber,frame=trim)
wall('north',(-6,7),(6,7),H_,.22,plaster,base=rubber)
wall('west',(-6,0),(-6,7),H_,.22,plaster,base=rubber)
wall('east',(6,0),(6,7),H_,.22,cream,base=rubber)
wall('partition',(.5,0),(.5,7),H_,.18,cream,[(2.1,4.3,0,2.55)],base=rubber,frame=wood)
box('north_lower_paint',(-5.88,6.865,.14),(5.88,6.89,1.16),dado)
box('west_lower_paint',(-5.89,.12,.14),(-5.865,6.86,1.16),dado)
box('east_lower_paint',(5.865,.12,.14),(5.89,6.86,1.16),dado)
box('north_dado_cap',(-5.88,6.84,1.16),(5.88,6.89,1.19),trim)
for a,b in [(-5.35,-3.35),(-2.8,-.75),(1.3,4.9)]:
    mullions('window',(a,0),(b,0),1.25,2.83,trim,nx=3 if b-a>3 else 2,nz=2,w=.045)
    light('AREA',((a+b)/2,.02,2.04),1,size=(b-a,1.58),rot=(90,0,0),portal=True,name='daylight_portal')
    box('deep_sill',(a-.08,-.15,1.20),(b+.08,.22,1.25),trim,.012)
world_hdri('abandoned_tank_farm_03',.9,135)
# Old surface mounted services and ceiling beams.
for x in (-5.65,.5,5.65):
    box('ceiling_rib',(x-.07,.12,3.12),(x+.07,6.9,3.35),cream,.012)
for z in (2.91,3.02):
    rod('heating_supply',(-5.78,.15,z),(-5.78,6.83,z),.022,trim)
for y in (.6,2.2,4.5,6.5):
    box('pipe_bracket',(-5.86,y-.035,2.85),(-5.72,y+.035,3.08),metal,.005)
rod('electric_conduit',(-5.4,6.81,2.68),(5.35,6.81,2.68),.013,metal)
place('power_box_01',-.30,6.79,z=1.43,name='electrical_service')
rod('conduit_drop',(-.30,6.78,1.9),(-.30,6.78,2.68),.014,metal)

def bench(name,x0,x1,y0,y1,front='south',sink=False):
    box(name+'_plinth',(x0+.05,y0+.06,.04),(x1-.05,y1-.06,.17),rubber,.012)
    for x in (x0+.025,x1-.065):
        box(name+'_end',(x,y0+.025,.17),(x+.04,y1-.025,.91),wood,.008)
    rear=y1-.06 if front=='south' else y0+.02
    box(name+'_back',(x0+.025,rear,.17),(x1-.025,rear+.04,.91),wood,.008)
    if sink:
        for a,b,c,d in [(x0-.025,4.71,y0-.025,y1+.025),(5.33,x1+.025,y0-.025,y1+.025),(4.71,5.33,y0-.025,.42),(4.71,5.33,.94,y1+.025)]:
            box(name+'_slab',(a,c,.91),(b,d,.97),black,.012)
    else:box(name+'_slab',(x0-.025,y0-.025,.91),(x1+.025,y1+.025,.97),black,.018)
    n=max(2,round((x1-x0)/.58)); w=(x1-x0)/n
    y=y0-.012 if front=='south' else y1+.012
    for i in range(n):
        a=x0+i*w+.025; b=x0+(i+1)*w-.025
        for z0,z1 in ((.21,.69),(.72,.88)):
            mat=wood if name=='central_bench' or (i==1 and name=='rear_bench') else cabinetpaint
            box(name+'_door',(a,y-.015,z0),(b,y+.015,z1),mat,.007)
            hy=y-.036 if front=='south' else y+.036
            rod(name+'_handle',((a+b)/2-.075,hy,z1-.065),((a+b)/2+.075,hy,z1-.065),.009,metal)
    return .97

bench('window_bench',-5.65,-.10,.28,1.06,front='north')
bench('central_bench',-4.30,-2.05,3.12,4.16)
bench('rear_bench',-5.6,-2.4,6.04,6.83)
bench('prep_bench',1.03,5.55,.28,1.06,front='north',sink=True)
# Deep, empty ceramic sink, with a raised lip and tarnished tap.
box('sink_bottom',(4.71,.42,.78),(5.33,.94,.81),porcelain,.018)
for a,b,c,d in [(4.71,4.75,.42,.94),(5.29,5.33,.42,.94),(4.75,5.29,.42,.46),(4.75,5.29,.90,.94)]:
    box('sink_rim',(a,c,.80),(b,d,.982),porcelain,.012)
rod('sink_drain',(5.03,.67,.81),(5.03,.67,.815),.036,metal,24)
rod('sink_faucet_riser',(5.03,.33,.97),(5.03,.33,1.28),.018,metal)
rod('sink_faucet_neck',(5.03,.33,1.28),(5.03,.62,1.28),.018,metal)
rod('sink_faucet_spout',(5.03,.62,1.28),(5.03,.62,1.22),.019,metal)
for x in (4.86,5.21):
    rod('tap_valve',(x,.34,.97),(x,.34,1.055),.025,metal)
    rod('tap_cross',(x-.045,.34,1.055),(x+.045,.34,1.055),.012,porcelain)
# Splashboards and old sockets just above working surfaces.
for a,b,y in [(-5.65,-.1,.20),(1.03,5.55,.20),(-5.6,-2.4,6.84)]:
    box('backsplash',(a,y-.025,.97),(b,y+.025,1.13),black,.008)
for x in (-5.5,-3.05,-.35,1.12,5.38):
    box('outlet_plate',(x-.065,.115,1.12),(x+.065,.15,1.21),trim,.01)
    for dx in (-.025,.025):box('socket_hole',(x+dx-.008,.151,1.155),(x+dx+.008,.153,1.18),rubber)

# Microscopy workstations, with cable footprints kept entirely on the bench.
place('industrial_microscope',-4.75,.68,z=.97,yaw=175,name='optical_scope_a')
place('vintage_microscope',-2.65,.74,z=.97,yaw=170,name='optical_scope_b')
place('industrial_microscope',1.65,.69,z=.97,yaw=185,name='optical_scope_c')
place('chemistry_set',-1.15,.69,z=.97,yaw=180,name='window_chemistry')
place('chemistry_set',-3.53,3.65,z=.97,yaw=7,name='island_chemistry')
place('bunsen_burner',-2.43,3.70,z=.97,yaw=-12,name='island_burner')
place('bunsen_burner',-3.63,.75,z=.97,yaw=25,name='window_burner')
place('chemistry_set',3.55,.68,z=.97,yaw=176,name='prep_chemistry')
place('bunsen_burner',4.61,.67,z=.97,yaw=164,name='prep_burner')
place('retro_multimeter',-4.85,6.43,z=.97,yaw=-8,name='rear_meter')
place('industrial_microscope',-3.70,6.42,z=.97,yaw=3,name='inspection_scope')
place('metal_toolbox',-2.78,6.40,z=.97,yaw=-4,scale=.75,name='repair_box')
for x,y,yaw,scale in [(-4.78,1.38,7,.77),(-2.50,1.39,-12,.77),(-3.60,4.50,17,.77),(-2.50,2.81,-18,.77),(1.64,1.43,9,.77),(3.62,1.45,-11,.77),(-4.38,5.70,-7,.77)]:
    place('metal_stool_01',x,y,yaw=yaw,scale=scale,name='lab_stool')

# Non-textual notes, trays and slide boxes supply small signs of work.
for i,(x,y) in enumerate([(-4.12,.64),(-2.17,.65),(-4.08,3.48),(2.36,.65),(-4.25,6.38)]):
    for k in range(rng.randint(2,4)):
        dx=rng.uniform(-.018,.018);dy=rng.uniform(-.015,.015)
        box('loose_note',(x-.12+dx,y-.09+dy,.971+k*.0015),(x+.12+dx,y+.09+dy,.972+k*.0015),paper)
    box('slide_case',(x-.11,y+.12,.971),(x+.10,y+.23,1.035),blue,.009)
    for j in range(5):box('slide_case_groove',(x-.08+j*.035,y+.115,1.035),(x-.075+j*.035,y+.23,1.037),rubber)
book_row(-5.29,6.44,.97,0,.30,rng,name='bench_reference_books')

# A shallow reagent shelf above the rear workbench, attached to wall brackets.
for z in (1.55,2.08):
    box('reagent_shelf',(-5.57,6.45,z-.035),(-2.45,6.83,z),wood,.008)
    for x in (-5.30,-3.99,-2.65):
        box('shelf_bracket',(x-.023,6.78,z-.25),(x+.023,6.83,z),metal)
        box('shelf_bracket_arm',(x-.023,6.47,z-.055),(x+.023,6.83,z-.035),metal)
    for j,x in enumerate((-5.22,-4.63,-3.86,-3.09)):
        place('chemistry_set',x,6.64,z=z,only=['bottle_dark_a','bottle_dark_c','bottle_dark_d'],scale=.83,yaw=rng.uniform(-7,7),name='reagent_bottles')

# Distinct, textured storage anchors at standing eye level.
place('painted_wooden_cabinet_02',-.65,6.38,scale=.88,name='archive_cabinet')
for name,x,y in [('instrument_rack_a',1.27,6.55),('instrument_rack_b',2.54,6.55),('supply_rack',.13,5.10)]:
    yaw=-90 if name=='supply_rack' else 0
    place('steel_frame_shelves_01',x,y,yaw=yaw,name=name)
    levels=sorted(shelf_levels(x,y,2.20))
    for i,z in enumerate(levels):
        if name=='supply_rack':
            if i%2:book_row(x,y,z+.002,-90,.56,rng,name='supply_manuals')
            else:place('cardboard_box_01',x,y,z=z,scale=.66,yaw=-90+rng.uniform(-6,6),name='supply_carton')
        else:
            if i in (1,2) and not (name=='instrument_rack_b' and i==2):
                place('retro_multimeter',x-.23,y,z=z,yaw=rng.uniform(-5,5),name='rack_meter')
                place('metal_toolbox',x+.22,y,z=z,scale=.62,yaw=3,name='rack_case')
            elif i==0:
                place('plastic_crate_03' if name=='instrument_rack_a' else 'cardboard_box_01',x+.10,y,z=z,scale=.85,yaw=-6,name='parts_bin')
            elif name=='instrument_rack_b' and i==2:
                place('vintage_microscope',x-.24,y,z=z,yaw=12,name='stored_microscope')
                place('cardboard_box_01',x+.23,y,z=z,scale=.58,yaw=-9,name='accessory_carton')
            else:book_row(x-.18,y,z+.002,0,.44 if name=='instrument_rack_b' else .64,rng,name='instrument_manuals')

# Opaque, open-front fume hood: no glass sash or liquid surface.
bench('hood_base',3.45,5.60,5.99,6.83)
box('fume_hood_back',(3.45,6.73,.97),(5.60,6.83,2.49),porcelain,.015)
for x in (3.45,5.48):box('fume_hood_jamb',(x,6.0,.97),(x+.12,6.84,2.49),trim,.02)
box('fume_hood_canopy',(3.45,5.99,2.16),(5.60,6.84,2.49),dado,.02)
box('fume_hood_canopy_trim',(3.43,5.96,2.14),(5.62,6.0,2.19),metal,.008)
for i in range(11):box('fume_hood_grille',(3.66+i*.157,5.966,2.25),(3.74+i*.157,5.98,2.39),rubber,.004)
rod('hood_extract',(4.53,6.47,2.49),(4.53,6.47,3.35),.19,metal,32)
place('chemistry_set',4.29,6.38,z=.97,name='hood_chemistry')
place('bunsen_burner',5.11,6.25,z=.97,name='hood_burner')
box('hood_lamp',(3.75,6.26,2.11),(5.26,6.34,2.14),glow,.01)
light('AREA',(4.55,6.29,2.10),35,col=(1,.87,.64),size=(1.45,.18),name='hood_worklight')

# A dedicated old electronics console against the east wall.
place('metal_office_desk',5.24,3.25,yaw=-90,name='electronics_desk')
dt=top('metal_office_desk')
box('analyzer_chassis',(4.95,2.51,dt),(5.62,3.83,dt+.68),blue,.025)
box('analyzer_face',(4.915,2.53,dt+.04),(4.95,3.81,dt+.64),trim,.012)
for y in (2.76,3.17):
    box('analyzer_meter_border',(4.895,y-.145,dt+.29),(4.915,y+.145,dt+.54),rubber,.012)
    box('analyzer_meter_face',(4.891,y-.12,dt+.31),(4.895,y+.12,dt+.52),porcelain)
    rod('analyzer_needle',(4.887,y,dt+.33),(4.887,y-.06,dt+.47),.003,rubber,8)
    for z in (dt+.12,dt+.22):rod('analyzer_knob',(4.86,y,z),(4.90,y,z),.036,rubber)
for z in [dt+.12+i*.046 for i in range(10)]:
    box('analyzer_vent',(4.886,3.47,z),(4.915,3.70,z+.012),rubber,.003)
place('retro_multimeter',5.16,3.30,z=dt+.68,yaw=-90,name='console_multimeter')
place('metal_stool_03',4.48,3.40,scale=.83,yaw=-88,name='instrument_stool')
place('cardboard_box_01',5.32,4.80,yaw=-8,name='spare_parts_carton')
place('cardboard_box_01',5.31,4.79,z=top('cardboard_box_01'),scale=.80,yaw=5,name='spare_parts_top')
place('metal_trash_can',.99,4.94,only=['rust'],scale=.65,name='waste_bin')

# Solid entry door and frame in the west wall, with no lettering.
box('entry_frame',(-5.87,1.80,.01),(-5.73,3.0,2.49),wood,.01)
box('entry_door',(-5.72,1.88,.02),(-5.66,2.92,2.40),dado,.015)
for y in (1.98,2.47):
    box('entry_door_panel',(-5.65,y,.24),(-5.635,y+.35,1.05),wood,.01)
    box('entry_door_panel',(-5.65,y,1.21),(-5.635,y+.35,2.23),wood,.01)
rod('entry_handle',(-5.61,2.64,1.09),(-5.61,2.80,1.09),.015,metal)
# Cast radiator fixed to wall brackets, safely outside the widened passage.
for y in (4.42,5.35):
    box('radiator_mount',(-5.86,y-.04,.28),(-5.70,y+.04,.69),metal,.008)
for j in range(15):
    y=4.22+j*.09
    box('radiator_rib',(-5.76,y,.24),(-5.61,y+.065,.88),trim,.025)
for z in (.30,.82):rod('radiator_header',(-5.69,4.17,z),(-5.69,5.58,z),.035,trim)
rod('radiator_drop',(-5.78,5.62,.31),(-5.78,5.62,3.02),.018,trim)
rod('radiator_feed',(-5.78,5.62,.31),(-5.69,5.50,.31),.018,trim)
place('wall_clock',-1.65,6.83,z=2.44,name='lab_clock')

# Ceiling fixtures have a physical chain/body touching the ceiling.
for i,(x,y) in enumerate([(-3.8,2.05),(-2.8,5.35),(3.05,2.22),(3.23,5.25)]):
    place('caged_hanging_light',x,y,z=H_-top('caged_hanging_light'),name='fluorescent_fixture')
    light('AREA',(x,y,H_-.78),125 if i!=1 else 105,col=(.79,.90,1.0) if i%2==0 else (1,.92,.76),size=(1.10,.24),name='fluorescent_light')

# All imported transmissive optics and vessels use opaque frosted material.
# Small packaging and dial marks remain incidental, never a sign or focal text.
for m in bpy.data.materials:
    if not m.use_nodes:continue
    for n in m.node_tree.nodes:
        if n.type=='BSDF_PRINCIPLED':
            inp=n.inputs.get('Transmission Weight')
            if inp and (inp.default_value>0 or inp.is_linked):
                for link in list(inp.links):m.node_tree.links.remove(link)
                inp.default_value=0.;n.inputs['Roughness'].default_value=.38
                n.inputs['Base Color'].default_value=(.48,.59,.56,1)

anchors=['archive_cabinet','instrument_rack_a','instrument_rack_b','supply_rack','fume_hood','analyzer','entry_door']
finish(ROOT/'out'/'science_lab.blend',anchors,[-5.55,.28,5.62,6.67],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'science_lab',[
    ((-.65,2.37,1.5),(-4.0,3.9,1.28)),
    ((-4.96,5.65,1.5),(-2.5,.70,1.2)),
    ((1.25,2.65,1.5),(4.1,6.20,1.35)),
    ((4.27,5.15,1.5),(2.40,.60,1.25)),
    ((-2.05,4.90,1.5),(2.6,2.9,1.35)),
],samples=48,threads=16)
