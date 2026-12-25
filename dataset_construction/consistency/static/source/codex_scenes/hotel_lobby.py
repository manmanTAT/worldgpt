"""An old, still-working hotel: marble lobby, reception and a luggage corridor."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset();rng=random.Random(831);s.view_settings.exposure=.65
s.render.resolution_x=768;s.render.resolution_y=432
s.render.threads_mode='FIXED';s.render.threads=16;s.cycles.device='CPU'
bpy.context.preferences.filepaths.save_version=0
cream=flat('old ivory paint',(.54,.48,.36),.72)
trim=flat('warm carved cornice',(.39,.32,.22),.55)
walnut=pbr('WoodFloor044',1.8,tint=(.27,.16,.085),bump=.14)
wallpaper=pbr('Wallpaper001B',1.35,tint=(.38,.49,.41),bump=.12)
marble=pbr('Marble012',2.2,rough=.38,bump=.08)
blackstone=pbr('Marble021',1.5,tint=(.14,.19,.16),rough=.42,bump=.07)
carpet=pbr('Fabric066',1.1,tint=(.29,.15,.09),rough=.9,bump=.25)
brass=flat('aged satin brass',(.36,.23,.075),.37,.75)
dark=flat('dark walnut edges',(.045,.024,.013),.5)
paper=flat('aged paper',(.67,.61,.45),.9)
leather=pbr('Leather030',.65,tint=(.3,.12,.055),bump=.22)
bulb=flat('warm lamp diffuser',(.8,.65,.4),.7,emit=(1,.63,.26),strength=1.4)
shade=flat('cream linen lampshade',(.64,.52,.34),.86)

def cyl(name,x,y,z,r,depth,mat,r2=None):
 bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=r,radius2=r if r2 is None else r2,depth=depth,location=(x,y,z+depth/2))
 o=bpy.context.object;o.name=name;o.data.materials.append(mat)
 bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
 return o

def panel(name,a,b,y,z=.2,h=.88):
 box(name+' inset',(a,y,z),(b,y+.035,z+h),walnut,.006)
 for x in (a,a+.045,b-.045,b):box(name+' stile',(x-.015,y-.026,z-.025),(x+.015,y+.045,z+h+.025),dark,.005)
 for zz in (z-.025,z+.035,z+h-.035,z+h+.025):box(name+' rail',(a-.025,y-.027,zz-.013),(b+.025,y+.048,zz+.013),dark,.004)

def wallpanel_x(name,x,a,b,z=.2,h=.88):
 # panels project from a wall facing +X or -X according to their chosen x.
 box(name+' inset',(x,a,z),(x+.035,b,z+h),walnut,.006)
 for y in (a,a+.045,b-.045,b):box(name+' stile',(x-.024,y-.015,z-.025),(x+.06,y+.015,z+h+.025),dark,.005)
 for zz in (z-.025,z+.035,z+h-.035,z+h+.025):box(name+' rail',(x-.024,a-.025,zz-.013),(x+.06,b+.025,zz+.013),dark,.004)

# Marble slabs with fine joints, a dark perimeter band and a generous central route.
box('floor foundation',(-6,0,-.12),(7,11,-.012),blackstone)
for i in range(17):
 for j in range(14):
  x=-5.9+i*.75;y=.1+j*.75
  if y>=8.9 and x<4:continue
  box('honed marble slab',(x+.004,y+.004,-.012),(min(x+.746,6.9),min(y+.746,10.9),0),marble)
for x in (-5.63,3.66,6.64):box('floor border',(x,.12,.001),(x+.065,8.9 if x<4 else 10.85,.003),blackstone)
box('south floor border',(-5.9,.38,.001),(6.9,.445,.003),blackstone)
box('north floor border',(-5.9,8.56,.001),(3.9,8.625,.003),blackstone)
# Tall lobby opens sideways into a lower, longer corridor.
wall('front',(-6,0),(7,0),4.35,.24,wallpaper,[(.8,3.15,.65,3.5),(4.4,6.1,0,2.85),(7.1,9.35,.65,3.5)],frame=walnut,base=dark)
wall('west',(-6,0),(-6,9),4.35,.24,wallpaper,[(3.55,5.25,1.35,3.45)],frame=walnut,base=dark)
wall('rear',(-6,9),(4,9),4.35,.24,wallpaper,base=dark)
wall('partition',(4,0),(4,11),4.35,.24,wallpaper,[(3.4,5.7,0,2.9)],frame=walnut,base=dark)
wall('east',(7,0),(7,11),3.15,.24,wallpaper,[(.8,2.4,.9,2.7)],frame=walnut,base=dark)
wall('corridor end',(4,11),(7,11),3.15,.24,wallpaper,base=dark)
box('lobby ceiling',(-6.12,-.12,4.35),(4.12,9.12,4.53),cream)
box('corridor lower ceiling',(4.12,-.12,3.15),(7.12,11.12,3.32),cream)
# Original opaque entrance doors and their raised panels.
for k,x in enumerate((-1.175,-.325)):
 box('entrance door'+str(k),(x-.423,.015,0),(x+.423,.105,2.85),walnut,.018)
 for zz in (.28,1.28,2.18):panel('entrance molding',x-.3,x+.3,.108,zz,.45 if zz>2 else .7)
 cyl('door pull boss',x,.15,1.08,.035,.12,brass)
# Full-height trim and low paneled dado, broken at openings.
for y in (8.85,):
 for i in range(10):panel('rear dado',-5.7+i*.94,-4.88+i*.94,y)
for a,b in ((.2,3.45),(5.35,8.8)):
 n=int((b-a)/.8)
 for i in range(n):wallpanel_x('west dado',-5.85,a+i*(b-a)/n+.05,a+(i+1)*(b-a)/n-.05)
for a,b in ((.2,3.25),(5.85,8.8)):
 n=int((b-a)/.8)
 for i in range(n):wallpanel_x('partition dado',3.82,a+i*(b-a)/n+.04,a+(i+1)*(b-a)/n-.04)
for i in range(12):wallpanel_x('corridor dado',6.82,.2+i*.88,.96+i*.88)
for a,b in ((.2,3.25),(5.85,10.8)):
 n=int((b-a)/.85)
 for i in range(n):wallpanel_x('corridor inner dado',4.13,a+i*(b-a)/n+.05,a+(i+1)*(b-a)/n-.05)
for z,w in ((1.13,.06),(3.98,.09),(4.13,.14),(4.27,.2)):
 box('rear cornice',(-5.86,8.87-w,z),(3.88,8.89,z+.07),trim,.013)
 for x in (-5.88,3.88):
  for ya,yb in ([(.15,3.3),(5.8,8.9)] if x>0 and z<2 else [(.15,8.9)]):box('side cornice',(x-w/2,ya,z),(x+w/2,yb,z+.07),trim,.013)
 box('front cornice',(-5.88,.12,z),(3.88,.12+w,z+.07),trim,.012) if z>3 else None
# Coffers, engaged pilasters and freestanding columns articulate the large room.
for y in (1.3,4.55,7.9):
 box('coffer crossbeam',(-5.85,y-.13,4.08),(3.88,y+.13,4.35),cream,.025)
 for yy in (y-.15,y+.15):box('coffer bead',(-5.85,yy-.02,4.055),(3.88,yy+.02,4.11),trim,.007)
for x in (-2.8,1.6):box('coffer longbeam',(x-.1,.13,4.12),(x+.1,8.87,4.35),cream,.02)
for x,y in ((-.85,1.45),(3.1,1.45),(-.85,5.75),(3.1,5.75)):
 box('column plinth',(x-.32,y-.32,0),(x+.32,y+.32,.15),blackstone,.02)
 cyl('column base',x,y,.15,.29,.13,cream)
 cyl('column shaft',x,y,.28,.22,3.47,cream,.19)
 for z,r,h in ((.28,.25,.08),(3.72,.235,.08),(3.8,.29,.12),(3.92,.32,.16)):cyl('column capital',x,y,z,r,h,trim)
# Windows remain open, with frames and portals; no transparent sheets.
world_hdri('abandoned_tank_farm_05',1.15,115)
for a,b in ((-5.2,-2.85),(1.1,3.35)):
 mullions('front sash',(a,0),(b,0),.65,3.5,walnut,3,3,w=.045)
 light('AREA',((a+b)/2,.02,2.1),1,size=(b-a,2.85),rot=(90,0,0),portal=True,name='daylight portal')
mullions('west sash',(-6,3.55),(-6,5.25),1.35,3.45,walnut,2,2)
light('AREA',(-5.98,4.4,2.4),1,size=(1.7,2.1),rot=(90,0,90),portal=True,name='west portal')
mullions('corridor sash',(7,.8),(7,2.4),.9,2.7,walnut,2,2)
light('AREA',(6.98,1.6,1.8),1,size=(1.6,1.8),rot=(90,0,-90),portal=True,name='corridor portal')
# Broad walnut reception, with inset framing and a scuffed marble writing ledge.
box('reception carcass',(-1.7,7.0,0),(2.75,7.88,1.04),walnut,.025)
box('reception toe',(-1.75,6.96,.04),(2.8,7.9,.15),dark,.015)
box('reception marble top',(-1.85,6.87,1.04),(2.9,8.0,1.12),blackstone,.03)
for i in range(6):panel('reception panel',-1.57+i*.715,-.97+i*.715,6.955,.25,.65)
box('reception return',(2.52,7.88,0),(2.75,8.7,1.04),walnut,.02)
box('reception return cap',(2.48,7.9,1.04),(2.88,8.75,1.12),blackstone,.015)
# Room-key pigeonholes: actual shallow shelves, brass hooks, unmarked tags and envelopes.
box('key cabinet back',(-1.3,8.69,1.13),(1.4,8.83,2.75),walnut,.015)
for i in range(10):box('key cabinet upright',(-1.33+i*.3,8.44,1.13),(-1.3+i*.3,8.83,2.75),dark,.004)
for j in range(6):box('key cabinet shelf',(-1.33,8.43,1.13+j*.32),(1.43,8.83,1.16+j*.32),walnut,.008)
for i in range(9):
 for j in range(5):
  xx=-1.15+i*.3;zz=1.18+j*.32
  if rng.random()<.67:
   box('brass key hook',(xx-.009,8.64,zz+.12),(xx+.009,8.71,zz+.15),brass,.005)
   box('unmarked leather key fob',(xx-.035,8.62,zz+.035),(xx+.035,8.645,zz+.13),leather,.012)
  if rng.random()<.35:box('mail waiting',(xx-.1,8.47,zz),(xx+.1,8.65,zz+.015),paper,.002)
place('vintage_cabinet_01',-3.85,8.48,name='archive cabinet',scale=.9)
place('vintage_telephone_wall_clock',2.15,8.73,z=1.4,scale=1.1,name='reception telephone')
place('binder_notebook',.05,7.18,z=1.12,yaw=-13,name='open guest ledger')
place('binder_notebook',1.05,7.55,z=1.12,yaw=6,only=['closed'],name='closed ledgers')
place('brass_vase_03',1.85,7.55,z=1.12,name='pen vessel')
for i in range(5):cyl('wood pen',1.85+rng.uniform(-.02,.02),7.55+rng.uniform(-.02,.02),1.24,.004,.17,dark)
cyl('bell foot',.95,7.04,1.12,.075,.018,dark)
cyl('bell dome',.95,7.04,1.138,.065,.05,brass,.022)
cyl('bell button',.95,7.04,1.188,.015,.025,brass)
place('ArmChair_01',.3,8.35,yaw=180,name='clerk chair',scale=.85)
# Two seating groups. The broad middle aisle remains clear to reception and corridor.
box('front carpet',(-5.25,.85,.001),(-1.6,3.62,.012),carpet)
box('rear carpet',(-5.35,5.08,.001),(-1.8,7.8,.012),carpet)
place('sofa_03',-5.06,2.24,z=.012,yaw=90,scale=.9,name='front sofa')
place('sofa_02',-4.03,7.24,z=.012,yaw=0,scale=1.15,name='rear sofa')
place('ArmChair_01',-2.17,1.48,z=.012,yaw=-65,name='front armchair')
place('GreenChair_01',-2.25,3.25,z=.012,yaw=-120,name='front green chair')
place('ArmChair_01',-4.96,5.63,z=.012,yaw=70,name='rear armchair')
place('ArmChair_01',-2.34,6.11,z=.012,yaw=-80,name='rear guest armchair')
place('CoffeeTable_01',-3.6,2.28,z=.012,scale=.75,yaw=90,name='front coffee table')
place('gallinera_table',-3.7,6.17,z=.012,yaw=4,name='rear coffee table')
t1=top('CoffeeTable_01',.75)+.012;t2=top('gallinera_table')+.012
place('tea_set_01',-3.62,2.48,z=t1,scale=.85,yaw=24,exact=['tea_set_01_teapot_01','tea_set_01_teapot_01_lid'],name='tea pot')
place('tea_set_01',-3.79,2.6,z=t1,scale=.85,exact=['tea_set_01_sugar_cup_01','tea_set_01_sugar_cup_01_lid'],name='sugar bowl')
for xx,yy,cup,saucer,yw in ((-3.45,1.97,'02','04',35),(-3.8,2.2,'01','03',-70)):
 place('tea_set_01',xx,yy,z=t1,scale=.85,exact=['tea_set_01_saucer_circular_'+saucer],name='used saucer')
 place('tea_set_01',xx,yy,z=t1+.009,scale=.85,yaw=yw,exact=['tea_set_01_cup_small_'+cup],name='used tea cup')
place('tea_set_01',-3.44,2.68,z=t1,scale=.85,yaw=12,exact=['tea_set_01_plate_large_square_01'],name='tea plate')
place('binder_notebook',-3.7,6.14,z=t2,yaw=-8,name='reading journal')
place('brass_vase_04',-3.96,6.24,z=t2,name='small pitcher')
place('round_wooden_table_02',-5.18,4.55,scale=.8,name='window table')
place('antique_ceramic_vase_01',-5.2,4.53,z=top('round_wooden_table_02',.8),scale=.8,name='window vase')
place('ClassicConsole_01',1.4,.56,yaw=180,name='entry console')
ct=top('ClassicConsole_01')
book_row(1.4,.53,ct,180,.25,rng,name='entry books')
place('standing_picture_frame_02',1.85,.55,z=ct,yaw=180,name='small hotel photograph')
place('side_table_tall_01',-2.6,7.35,name='rear side table')
# Linen-shaded practical lamps: all stems, feet and opaque shades have real geometry.
def tablelamp(x,y,z,name):
 cyl(name+' base',x,y,z,.12,.035,brass)
 cyl(name+' stem',x,y,z+.035,.022,.34,brass)
 cyl(name+' shade',x,y,z+.32,.24,.28,shade,.12)
 cyl(name+' glowing bottom',x,y,z+.32,.21,.008,bulb)
 light('POINT',(x,y,z+.32),36,col=(1,.65,.34),size=.12,name=name)
tablelamp(-2.6,7.35,top('side_table_tall_01'),'reading lamp')
tablelamp(-1.15,7.52,1.12,'desk lamp')
tablelamp(.87,.52,ct,'entry lamp')
for aid,x,y,sc,roof in (('Chandelier_03',-.1,4.1,1.55,4.35),('Chandelier_02',-3.6,6.2,1.3,4.35),('Chandelier_01',-3.5,2.15,1.35,4.35),('lantern_chandelier_01',5.5,4.3,1.,3.15),('lantern_chandelier_01',5.5,8.8,1.,3.15)):
 z=roof-top(aid,sc);place(aid,x,y,z=z,scale=sc,name='chandelier fixture')
 light('POINT',(x,y,z+.12),100 if roof>4 else 65,col=(1,.72,.42),size=.25,name='chandelier warm bulbs')
# Artwork and plants dress otherwise plain walls, without signage or mirrors.
for aid,x,y,z,yaw,sc in (('fancy_picture_frame_02',-5.83,7.3,1.65,90,1.1),('fancy_picture_frame_01',-5.83,2.15,1.9,90,1.5),('hanging_picture_frame_02',3.81,2.35,1.55,-90,1.4),('fancy_picture_frame_02',3.81,7.5,1.6,-90,1.25),('fancy_picture_frame_01',-3.9,8.83,2.65,0,1.45),('hanging_picture_frame_02',6.81,5.1,1.62,-90,1.3)):
 place(aid,x,y,z=z,yaw=yaw,scale=sc,name='antique painting')
place('potted_plant_01',3.27,6.55,scale=1.3,name='reception plant')
place('potted_plant_02',-5.4,.54,scale=1.15,name='front plant')
place('potted_plant_01',4.65,.58,scale=1.2,name='corridor plant')
# Corridor guest doors, their brass fittings, luggage rack and grandfather clock.
for k,y in enumerate((3.2,7.0,9.5)):
 x=6.75
 box('guest door '+str(k),(x,y-.51,0),(x+.06,y+.51,2.45),walnut,.012)
 for zz,hh in ((.24,.75),(1.17,1.01)):wallpanel_x('guest door molding',x-.035,y-.39,y+.39,zz,hh)
 for yy in (y-.57,y+.57):box('guest door frame',(x-.08,yy-.035,0),(x+.08,yy+.035,2.55),trim,.012)
 box('guest door lintel',(x-.08,y-.61,2.45),(x+.08,y+.61,2.55),trim,.012)
 box('brass escutcheon',(x-.07,y-.36,.95),(x-.045,y-.3,1.16),brass,.014)
 box('brass lever',(x-.12,y-.36,1.07),(x-.07,y-.17,1.095),brass,.01)
place('vintage_grandfather_clock_01',5.5,10.55,name='corridor grandfather clock')
# The source hands sit behind an opaque face cover; visible hands are on its front plane.
for hand,length,angle in (('minute',.152,60),('hour',.104,-55)):
 o=box('clock '+hand+' visible hand',(5.494,10.398,1.73),(5.506,10.408,1.73+length),dark,.003)
 pivot=Vector((5.5,10.403,1.73));rot=Matrix.Rotation(math.radians(angle),3,'Y')
 for v in o.data.vertices:v.co=pivot+rot@(v.co-pivot)
box('clock central pin',(5.487,10.389,1.717),(5.513,10.4,1.743),brass,.006)

place('ClassicConsole_01',4.48,7.2,yaw=90,scale=.82,name='corridor console')
ct2=top('ClassicConsole_01',.82)
place('antique_ceramic_vase_01',4.48,7.55,z=ct2,name='corridor vase')
book_row(4.48,6.84,ct2,90,.28,rng,name='corridor books')
# Low rack keeps luggage out of the 1.5 m clear passage.
for y in (8.55,9.35):
 for x in (4.27,4.91):box('luggage rack leg',(x-.025,y-.025,0),(x+.025,y+.025,.48),walnut,.008)
for j in range(6):box('luggage rack slat',(4.2,8.48+j*.18,.48),(4.98,8.54+j*.18,.52),walnut,.008)
place('vintage_suitcase',4.58,8.98,z=.52,yaw=90,only=['suitcase_01'],name='rack suitcase')
place('vintage_suitcase',6.43,6.04,yaw=-83,only=['suitcase_02'],scale=.9,name='waiting suitcase')
place('vintage_suitcase',4.52,2.26,yaw=83,only=['suitcase_01'],scale=.9,name='arriving suitcase')
place('vintage_suitcase',-1.83,7.98,yaw=15,only=['suitcase_02'],scale=.85,name='reception suitcase')
# Small scattered papers and uneven stacks on existing surfaces.
for cx,cy,z in ((2.25,7.28,1.12),(1.7,.62,ct),(-3.53,6.24,t2)):
 for j in range(rng.randint(3,7)):
  o=box('loose folded paper',(cx-.085+rng.uniform(-.015,.015),cy-.06,z+j*.002),(cx+.085,cy+.06,z+.0015+j*.002),paper,.001)
# Heavy opaque drapes gathered beside the tall front windows, clear of the openings.
drapes=pbr('Fabric081C',.8,tint=(.38,.22,.105),bump=.16)
for a,b in ((-5.2,-2.85),(1.1,3.35)):
 box('curtain pelmet',(a-.13,.22,3.49),(b+.13,.43,3.69),walnut,.016)
 for edge in (a-.1,b+.1):
  for j in range(7):
   xx=edge+(j-3)*.045
   cyl('gathered velvet curtain',xx,.18+(.025 if j%2 else 0),.19,.036,3.3,drapes)
# A travel trunk and a second case give the corridor a lived-in luggage area.
box('travel trunk',(4.2,9.63,.025),(4.94,10.15,.49),leather,.045)
for xx in (4.32,4.79):box('trunk strap',(xx-.025,9.61,.05),(xx+.025,10.17,.495),dark,.008)
for xx in (4.25,4.86):
 for yy in (9.67,10.08):box('trunk corner',(xx-.035,yy-.035,.43),(xx+.035,yy+.035,.5),brass,.012)
place('vintage_suitcase',-1.95,.63,yaw=14,only=['suitcase_01'],scale=.82,name='guest hand luggage')
# Remove transmission from imported decorative materials to keep all correspondence opaque.
for m in bpy.data.materials:
 if m.use_nodes:
  for n in m.node_tree.nodes:
   if n.type=='BSDF_PRINCIPLED':
    n.inputs['Transmission Weight'].default_value=0
# Metadata is saved with the static scene, before preview cameras are created.
anchors=['reception','key cabinet','archive cabinet','front sofa','rear sofa','front armchair','rear guest armchair','corridor grandfather clock','guest door','corridor console','antique painting']
print('SCENE_MESHES',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'hotel_lobby.blend',anchors,[-5.55,.42,6.55,10.55],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'hotel_lobby',[
 ((1.45,2.8,1.5),(-1.8,7.4,1.65)),
 ((2.6,6.1,1.5),(-3.9,2.5,1.55)),
 ((.65,4.6,1.5),(1.9,7.65,1.5)),
 ((5.5,4.15,1.5),(5.5,10.5,1.5)),
 ((5.5,8.3,1.5),(4.9,2.7,1.5)),
 ((.2,5.42,1.5),(.15,7.3,1.25)),
 ((-3.4,4.1,1.5),(-3.8,2.2,.75)),
 ((5.5,8.85,1.5),(5.15,10.5,1.4)),
],samples=48,threads=16)
