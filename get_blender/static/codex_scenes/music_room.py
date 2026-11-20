"""A working instrument/electronics repair shop with a connected listening room."""
import sys, math, random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(731); s.view_settings.exposure=.5
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
bpy.context.preferences.filepaths.save_version=0
wood=pbr('WoodFloor044',1.8,tint=(.5,.36,.23),rough=.62,bump=.16)
floor=pbr('WoodFloor062',2.1,tint=(.72,.65,.55),bump=.18)
fabric=pbr('Fabric084',.65,tint=(.26,.39,.38),bump=.18)
rug=pbr('Fabric085',1.1,tint=(.57,.31,.21),bump=.22)
metal=pbr('Metal041A',.7,bump=.15)
paper=flat('aged paper',(.62,.55,.4),.9)
blue=flat('smoky blue paint',(.105,.19,.215),.86)
cream=flat('warm limewash',(.49,.45,.37),.9)
trim=flat('dark walnut trim',(.065,.043,.029),.48)
black=flat('rubber charcoal',(.017,.02,.019),.73)
brass=flat('aged brass',(.29,.18,.065),.36,.75)
# Subtle plaster grain, without the heavy stucco effect.
for mat in (blue,cream):
 nt=mat.node_tree; bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=95
 bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.16;bp.inputs['Distance'].default_value=.008;nt.links.new(noise.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs[0],bs.inputs['Normal'])
box('floor',(-5,-3.5,-.12),(5,3.5,0),floor)
wall('north',(-5,3.5),(5,3.5),3.65,.22,blue,base=trim)
wall('south',(-5,-3.5),(5,-3.5),3.65,.22,blue,[(.7,3.2,1.12,2.98),(6.9,9.3,.85,2.65)],base=trim,frame=wood)
wall('west',(-5,-3.5),(-5,3.5),3.65,.22,cream,[(1.15,3.15,1.25,3.05)],base=trim,frame=wood)
wall('east',(5,-3.5),(5,3.5),3.65,.22,blue,base=trim)
wall('partition',(1,-3.5),(1,3.5),3.65,.18,cream,[(2.25,4.45,0,2.62)],base=trim,frame=wood)
box('workshop ceiling',(-5.1,-3.6,3.65),(1.1,3.6,3.8),cream)
box('listening ceiling',(1.1,-3.6,2.98),(5.1,3.6,3.14),cream)
for y in (-2.95,-.65,1.75,3.2):box('old ceiling joist',(-4.92,y-.07,3.41),(.91,y+.07,3.65),wood,.015)
for x in (-4.85,.84,4.85):box('picture rail',(x-.025,-3.38,2.72),(x+.025,3.38,2.77),wood,.008)
box('north picture rail',(-4.9,3.34,2.72),(4.9,3.4,2.78),wood,.008)
for a,b,y,z0,z1 in ((-4.3,-1.8,-3.5,1.12,2.98),(1.9,4.3,-3.5,.85,2.65)):
 mullions('sash',(a,y),(b,y),z0,z1,wood,3,2,w=.045)
 light('AREA',((a+b)/2,y+.02,(z0+z1)/2),1,size=(b-a,z1-z0),rot=(90,0,0),portal=True,name='daylight portal')
mullions('west sash',(-5,-2.35),(-5,-.35),1.25,3.05,wood,2,2,w=.045)
light('AREA',(-4.98,-1.35,2.15),1,size=(2,1.8),rot=(90,0,90),portal=True,name='west portal')
world_hdri('acoustical_shell',.85,110)
# Radiator below the listening room window.
for i in range(21):box('radiator fin',(2.1+i*.085,-3.27,.14),(2.15+i*.085,-3.09,.64),cream,.025)
for z in (.22,.56):box('radiator manifold',(2.06,-3.24,z),(3.9,-3.12,z+.05),metal,.018)
# Rugs, with stitched borders and fringe; all lie flat on the boards.
def carpet(name,x0,y0,x1,y1):
 box(name,(x0,y0,.001),(x1,y1,.014),rug,.005)
 for a,b,c,d in ((x0+.07,y0+.07,x1-.07,y0+.1),(x0+.07,y1-.1,x1-.07,y1-.07),(x0+.07,y0+.1,x0+.1,y1-.1),(x1-.1,y0+.1,x1-.07,y1-.1)):
  box(name+' border',(a,b,.014),(c,d,.016),fabric)
 for i in range(int((x1-x0)/.035)):
  x=x0+.015+i*.035
  for y in (y0-.045,y1):box(name+' fringe',(x,y,.002),(x+.008,y+.045,.008),paper)
carpet('listening rug',1.65,-1.5,4.5,1.2)
carpet('bench runner',-4.05,1.5,-.25,2.3)
# Hand-built record and radio cabinetry, sized for 12-inch sleeves.
colors=[flat('sleeve '+str(i),c,.82) for i,c in enumerate(((.17,.22,.24),(.42,.24,.12),(.49,.46,.34),(.11,.13,.12),(.36,.12,.08),(.25,.29,.19),(.55,.5,.4),(.19,.12,.14)))]
def cabinet(name,x,y,w,levels):
 box(name+' back',(x-w/2,y+.21,.12),(x+w/2,y+.25,levels[-1]+.05),wood,.008)
 for xx in (x-w/2,x+w/2-.045):box(name+' side',(xx,y-.25,.12),(xx+.045,y+.25,levels[-1]+.05),wood,.008)
 for z in levels:box(name+' shelf',(x-w/2,y-.25,z-.045),(x+w/2,y+.25,z),wood,.008)
 for xx in (x-w/2+.07,x+w/2-.13):box(name+' foot',(xx,y-.19,0),(xx+.06,y+.19,.16),trim,.008)
 return levels

def records(name,x,y,z,width):
 xx=x-width/2
 while xx<x+width/2-.025:
  w=rng.uniform(.003,.009); h=rng.uniform(.296,.324); d=rng.uniform(-.018,.018)
  box(name+' LP sleeve',(xx,y-.17+d,z),(xx+w,y+.15+d,z+h),rng.choice(colors),.001)
  if rng.random()<.38:box(name+' spine band',(xx,y-.171+d,z+.04),(xx+w,y-.169+d,z+.07),paper)
  xx+=w+.0015
# North workshop shelves: broad surfaces at eye level for revisits.
for name,x,w in [('radio_shelves',-3.5,2.15),('instrument_shelves',-.95,1.8)]:
 cabinet(name,x,3.08,w,[.19,.62,1.08,1.72,2.38])
 records(name,x,3.07,.19,w-.18);records(name,x-.3,3.07,.62,w-.8)
 if name=='radio_shelves':
  place('boombox',x-.43,3.06,z=1.08,scale=.85,name='shelf_boombox')
  place('vintage_radio_transceiver',x+.5,3.08,z=1.08,scale=.68,skip=['cable','antenna','plug','morse','microphone'],name='shelf_radio')
  place('boombox',x+.36,3.07,z=1.72,scale=.7,yaw=-3,name='restored_radio')
  book_row(x-.64,3.08,1.72,0,.48,rng,name='manuals')
 else:
  for dx,yaw in ((-.52,-6),(.04,4),(.55,-3)):
   place('Ukulele_01',x+dx,3.04,z=1.105,yaw=yaw,scale=1.08,name='ukulele')
   box('instrument cradle',(x+dx-.09,2.97,1.08),(x+dx+.09,3.12,1.105),black,.012)
  for dx in (-.5,-.12,.36):place('portable_cassette_player',x+dx,3.03,z=1.72,yaw=rng.uniform(-9,9),name='shelf_cassette')
  book_row(x,3.07,2.38,0,.65,rng,name='repair_manuals')
# Listening room record wall.
for name,x in [('record_cabinet_a',2.1),('record_cabinet_b',3.65)]:
 cabinet(name,x,3.04,1.35,[.18,.56,.95,1.34])
 for z in (.18,.56,.95):records(name,x,3.02,z,1.2)
place('boombox',3.6,3.02,z=1.34,name='listening_stereo')
place('cassette_player',2.0,3.02,z=1.34,yaw=8,name='listening_cassette')
book_row(2.45,3.04,1.34,0,.26,rng,name='album_catalogues')
# Fabric acoustic wall panels with wooden edging and uneven slat diffusers.
def panel(name,x0,y0,x1,y1,z0,z1):
 box(name+' frame',(x0,y0,z0),(x1,y1,z1),wood,.012)
 box(name+' fabric',(x0+.035,y0-.016,z0+.035),(x1-.035,y0+.008,z1-.035),fabric,.012)
for i,x in enumerate((1.58,2.73,3.88)):panel('north_acoustic_'+str(i),x,3.30,x+.86,3.39,1.92,2.63)
for y in (-2.38,-.75,.88):
 box('east acoustic backing',(4.78,y,1.05),(4.88,y+1.1,2.45),fabric,.02)
 for j in range(9):
  yy=y+.045+j*.12
  box('east diffuser slat',(4.72-rng.uniform(0,.035),yy,1.08),(4.79,yy+.035,2.42),wood,.007)
# Workbench against west wall, and a short return beneath the window.
for name,y in [('repair_bench',1.82),('electronics_bench',.35)]:
 place('WoodenTable_03',-4.48,y,yaw=90,name=name)
 z=top('WoodenTable_03')

 light('POINT',(-4.19,y+.42,1.215),22,col=(1,.69,.39),size=.13,name='bench lamp')
 place('screwdrivers_02',-4.24,y-.3,z=z,yaw=75,name='bench screwdrivers')
 place('tongue_groove_pliers',-4.48,y-.1,z=z,yaw=65,name='bench pliers')
 place('portable_cassette_player',-4.37,y-.48,z=z,yaw=90,name='bench cassette')
place('metal_stool_03',-3.55,.5,yaw=82,scale=.76,name='repair_stool')
place('hand_plane_no4',-4.46,1.9,z=.83,yaw=90,name='hand_plane')
# Repair counter under the south window.
box('repair_counter top',(-4.25,-3.14,.85),(-1.7,-2.43,.92),wood,.025)
for x in (-4.15,-1.85):
 for y in (-3.03,-2.55):box('counter leg',(x-.04,y-.04,0),(x+.04,y+.04,.85),trim,.01)
box('counter lower shelf',(-4.2,-3.1,.21),(-1.75,-2.47,.25),wood,.012)
place('vintage_radio_transceiver',-3.77,-2.75,z=.92,scale=.85,name='radio_repair')
place('boombox',-2.4,-2.77,z=.92,yaw=175,scale=.75,name='bench_boombox')
place('screwdrivers_02',-3.05,-2.63,z=.92,yaw=15,name='tools')
place('metal_tool_chest',-2.23,-2.76,z=.25,scale=.7,name='parts_chest')
place('cardboard_box_01',-3.7,-2.77,z=.25,yaw=5,name='spares_box')
# Wall-mounted parts drawers: a convincing dense working backdrop.
box('parts_drawers back',(-.67,-3.3,.7),(.65,-3.08,2.12),wood,.015)
for row in range(6):
 for col in range(5):
  x=-.64+col*.253;z=.73+row*.225
  box('parts_drawers face',(x,-3.035,z),(x+.235,-2.99,z+.204),rng.choice(colors),.009)
  box('parts_drawers pull',(x+.08,-2.975,z+.085),(x+.15,-2.95,z+.115),brass,.008)
# A pinboard with strips of cork and strings, without text.
box('repair noticeboard',(-4.87,.08,1.25),(-4.79,1.06,2.25),wood,.015)
for j in range(7):
 y=.15+j*.12
 box('wood sample',(-4.77,y,1.38+rng.uniform(-.06,.06)),(-4.735,y+.07,2.12),rng.choice(colors),.004)
# Armchairs create an intimate listening corner while the central path stays open.
place('modern_arm_chair_01',4.13,-.8,yaw=-72,name='leather_armchair')
place('ArmChair_01',2.3,-1.03,yaw=155,name='vintage_armchair')
place('modern_coffee_table_01',3.2,.4,z=.016,yaw=0,name='listening_table')
ct=top('modern_coffee_table_01')+.016
place('portable_cassette_player',3.35,.39,z=ct,yaw=-12,name='table_player')
for i in range(4):box('loose record sleeve',(2.75+i*.014,.2-i*.01,ct+i*.004),(3.065+i*.014,.515-i*.01,ct+(i+1)*.004),colors[4-i],.001)
place('side_table_tall_01',4.43,1.45,name='lamp_table')
place('industrial_pipe_lamp',4.43,1.45,z=.76,name='table_lamp')
light('POINT',(4.43,1.45,1.04),30,col=(1,.63,.31),size=.09,name='warm table lamp')
# Low shelf on the listening face of the partition, outside the doorway.
place('wooden_display_shelves_01',1.37,-2.37,yaw=-90,scale=.9,name='cassette_cabinet')
for lv in shelf_levels(1.37,-2.37,1.43):
 if lv<1.3:book_row(1.37,-2.37,lv+.002,90,.6,rng,name='tape_manuals')
place('potted_plant_02',4.47,-2.62,name='window_plant')
# Used cartons and stacked tape cases, tucked at edges rather than in aisles.
for x,y,yaw in ((-.55,2.07,13),(-.12,2.52,-8),(-4.48,-2.03,4)):
 place('cardboard_box_01',x,y,yaw=yaw,scale=.75,name='floor_spares')
for i in range(26):
 x=-1.52+(i%9)*.1;y=3.03;z=1.72+(i//9)*.022
 box('cassette case',(x,y-.06,z),(x+.075,y+.05,z+.019),rng.choice(colors),.003)
# Warm visible pendants, solid opaque shades.
def pendant(x,y,ceiling):
 box('pendant ceiling rose',(x-.09,y-.09,ceiling-.025),(x+.09,y+.09,ceiling),black,.02)
 box('pendant cord',(x-.009,y-.009,ceiling-.5),(x+.009,y+.009,ceiling),black)
 bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=.29,radius2=.12,depth=.19,location=(x,y,ceiling-.57))
 o=bpy.context.object;o.name='enamel pendant shade';o.data.materials.append(cream);bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 light('AREA',(x,y,ceiling-.68),85,col=(1,.77,.5),size=.45,name='pendant light')
pendant(-1.8,.3,3.65);pendant(3.05,1.3,2.98)
# Small hardware and parts trays on the counter.
for k in range(3):
 x=-3.18+k*.22
 box('parts tray',(x,-3.04,.92),(x+.18,-2.87,.94),metal,.012)
 for j in range(8):
  xx=x+.02+rng.random()*.13;yy=-3.02+rng.random()*.12
  box('small brass component',(xx,yy,.94),(xx+.018,yy+.014,.957),brass,.004)
# Fabric panels flank the connecting opening, and instrument cases sit below.
for y0 in (-3.08,1.42):
 box('partition acoustic panel',(1.105,y0,1.05),(1.18,y0+1.22,2.18),fabric,.018)
 for yy in (y0,y0+1.19):box('partition panel edge',(1.10,yy,1.03),(1.20,yy+.03,2.2),wood,.005)
# Half-filled stock trays and several small music accessories on the shelves.
for x,z in ((-2.72,.62),(-.4,.62)):
 box('shelf parts tray',(x-.14,2.9,z),(x+.14,3.18,z+.045),metal,.007)
 for j in range(5):
  xx=x-.11+j*.046
  box('tape stock',(xx,2.96,z+.045),(xx+.037,3.06,z+.15+rng.uniform(-.01,.015)),rng.choice(colors),.002)
for j in range(5):
 x=-4.4+j*.045
 box('bench materials pad',(x,2.92,2.38+j*.018),(x+.19,3.14,2.398+j*.018),rng.choice(colors),.004)
place('portable_cassette_player',-2.7,3.04,z=1.72,yaw=-12,name='additional_player')
# Closed stock boxes on the tall cabinet tops.
for x,sc in ((-3.32,.6),(-2.75,.5),(-1.52,.6)):
 place('cardboard_box_01',x,3.06,z=2.38,scale=sc,yaw=rng.uniform(-7,7),name='top_stock')
# Two visible small bench lamps, with shades, bases and warm bulbs.
for y in (.78,2.27):
 box('bench lamp foot',(-4.65,y-.09,.83),(-4.39,y+.09,.855),black,.02)
 box('bench lamp upright',(-4.56,y-.013,.855),(-4.535,y+.013,1.37),brass,.009)
 box('bench lamp crossarm',(-4.55,y-.013,1.34),(-4.17,y+.013,1.365),brass,.009)
 bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=.12,radius2=.055,depth=.13,location=(-4.19,y,1.3))
 o=bpy.context.object;o.name='bench enamel shade';o.data.materials.append(blue);bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
# A few uneven stacks of sleeves and service notebooks on the counter's free end.
for i in range(4):
 box('service folder',(-1.99-i*.009,-2.96+i*.008,.92+i*.009),(-1.73-i*.009,-2.68+i*.008,.929+i*.009),colors[i],.002)

anchors=['radio_shelves','instrument_shelves','record_cabinet_a','record_cabinet_b','repair_bench','electronics_bench','parts_drawers','cassette_cabinet','leather_armchair','radio_repair']
finish(ROOT/'out'/'music_room.blend',anchors,[-4.65,-3.1,4.65,3.15],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'music_room',[
 ((-.45,-1.35,1.5),(-3.1,2.8,1.25)),
 ((-3.5,1.05,1.5),(.2,-2.5,1.25)),
 ((1.8,1.65,1.5),(3.6,-1.45,1.15)),
 ((3.4,-1.65,1.5),(2.6,3.05,1.4)),
 ((-3.25,1.5,1.5),(-3.45,3.06,1.5)),
 ((-2.9,-1.05,1.5),(-3.25,-2.8,1.05)),
 ((2.7,1.5,1.5),(3.55,3.04,1.38)),
 ((3.45,-2.5,1.5),(1.35,-2.37,1.05)),
 ((-.95,1.5,1.5),(-.95,3.05,1.52))],samples=48,threads=16)
