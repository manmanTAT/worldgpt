"""An older community rehearsal studio and its equipment store. Static, CPU only."""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *

s=reset(); rng=random.Random(208); s.view_settings.exposure=.3
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
bpy.context.preferences.filepaths.save_version=0
floor=pbr('WoodFloor043',2.0,rough=.47,bump=.15)
paint=pbr('Plaster004',2.4,tint=(.57,.65,.60),bump=.17)
ceiling=pbr('Plaster003',2.2,tint=(.77,.75,.69),bump=.12)
storepaint=pbr('PaintedPlaster006',2.0,tint=(.68,.57,.43),bump=.18)
oak=pbr('Wood051',1.8,tint=(.62,.44,.26),rough=.45,bump=.13)
ply=pbr('Wood092',1.6,tint=(.49,.37,.25),rough=.62,bump=.16)
felt=pbr('Fabric030',.75,tint=(.20,.23,.20),rough=.9,bump=.23)
casewood=pbr('Metal049A',1.2,tint=(.10,.13,.14),rough=.58,bump=.2)
concrete=pbr('Concrete046',2.0,tint=(.56,.54,.49),bump=.23)
trim=flat('warm painted joinery',(.48,.47,.40),.6)
iron=flat('black painted steel',(.035,.043,.041),.53,.45)
rubber=flat('black rubber',(.012,.016,.017),.9)
alum=flat('scuffed aluminum',(.39,.42,.42),.42,.7)
cream=flat('warm diffuser',(.73,.72,.62),.45,emit=(1,.87,.63),strength=3)
paper=flat('off white paper',(.66,.62,.52),.85)
blue=flat('muted blue plastic',(.08,.17,.23),.67)
red=flat('maroon foam',(.24,.065,.044),.86)

def rod(name,a,b,r,mat,verts=16):
    a,b=Vector(a),Vector(b);d=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=d.length,location=(a+b)*.5)
    o=bpy.context.object;o.name=name;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat)
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o

def rotate_group(obs,x,y,yaw):
    T=Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation((-x,-y,0))
    for o in obs:
        o.data.transform(T);o.data.update()

# Eight metres of uninterrupted sprung timber floor; storage has a hard wearing floor.
box('sprung timber floor',(-5,0,-.15),(3,7,0),floor)
box('store floor',(3,0,-.15),(6.6,7,0),concrete)
box('studio ceiling',(-5.15,-.15,4.12),(3.12,7.15,4.28),ceiling)
box('lower store ceiling',(3.08,-.15,3.1),(6.75,7.15,3.24),ceiling)
wall('north',(-5,7),(6.6,7),4.12,.24,paint,base=trim)
wall('west',(-5,0),(-5,7),4.12,.24,paint,base=trim)
wall('east',(6.6,0),(6.6,7),3.1,.24,storepaint,base=trim)
wall('south studio',(-5,0),(3,0),4.12,.24,paint,
     [(0.5,2.3,.82,3.66),(3.0,4.8,.82,3.66),(5.5,7.3,.82,3.66)],frame=trim,base=trim)
wall('south store',(3,0),(6.6,0),3.1,.24,storepaint,[(.45,1.85,1.18,2.65)],frame=trim,base=trim)
wall('partition',(3,0),(3,7),4.12,.22,paint,[(2.25,4.35,0,2.65)],frame=trim,base=trim)
box('store north finish',(3.12,6.866,.14),(6.48,6.875,3.1),storepaint)
for a,b in [(-4.5,-2.7),(-2,-.2),(.5,2.3)]:
    mullions('tall sash',(a,0),(b,0),.82,3.66,trim,nx=3,nz=3,w=.042,d=.065)
    box('deep timber sill',(a-.07,-.04,.77),(b+.07,.29,.82),oak,.015)
    light('AREA',((a+b)/2,.03,2.24),1,size=(b-a,2.84),rot=(90,0,0),portal=True,name='studio daylight portal')
mullions('store sash',(3.45,0),(4.85,0),1.18,2.65,trim,2,2)
light('AREA',(4.15,.03,1.9),1,size=(1.4,1.47),rot=(90,0,0),portal=True,name='store daylight portal')
world_hdri('abandoned_pathway',1.25,65)

# Structural downstands, wall pilasters, and ceiling battens give a converted hall scale.
for y in (1.2,3.7,6.2):
    box('timber crossbeam',(-4.88,y-.095,3.77),(2.89,y+.095,4.12),ply,.014)
    for x in (-4.86,2.86):
        box('wall pilaster',(x-.055,y-.11,.14),(x+.055,y+.11,3.79),trim,.008)
        box('beam iron shoe',(x-.075,y-.135,3.65),(x+.075,y+.135,3.83),iron,.007)
for x in (-4,-2.5,-1,.5,2):
    box('ceiling batten',(x-.027,.12,4.065),(x+.027,6.88,4.12),trim)
for x,y in [(-2.8,2.3),(.7,2.3),(-2.8,5.4),(.7,5.4)]:
    for dx in (-.55,.55):rod('luminaire suspension',(x+dx,y,3.63),(x+dx,y,4.1),.007,iron)
    box('linear light housing',(x-.78,y-.105,3.56),(x+.78,y+.105,3.65),trim,.02)
    box('linear light diffuser',(x-.73,y-.079,3.548),(x+.73,y+.079,3.56),cream,.008)
    light('AREA',(x,y,3.52),105,col=(1,.86,.65),size=(1.45,.20),name='warm rehearsal lights')
for y in (1.7,5.3):
    box('store light housing',(4.55,y-.11,3.02),(5.65,y+.11,3.1),trim,.02)
    box('store light diffuser',(4.59,y-.08,3.0),(5.61,y+.08,3.02),cream)
    light('AREA',(5.1,y,2.96),75,col=(.85,.92,1),size=(1.,.16),name='cool store light')
place('ceiling_fan',-1,3.7,z=4.12-top('ceiling_fan'),name='stationary ceiling fan')

# Real acoustic slats, separated by dark fabric. Each assembly is a distinct revisit anchor.
def panel(name,x,y,w=1.3,z=.6,h=1.95,side=False):
    objs=[]
    objs.append(box(name+' felt',(x-w/2,y-.058,z),(x+w/2,y,z+h),felt))
    for k in range(23):
        xx=x-w/2+.025+k*(w-.05)/23
        objs.append(box(name+' oak slat',(xx,y-.087,z+.025),(xx+.029,y-.057,z+h-.025),oak,.003))
    for zz in (z,z+h-.025):objs.append(box(name+' edging',(x-w/2,y-.09,zz),(x+w/2,y,zz+.025),oak,.003))
    if side:rotate_group(objs,x,y,-90)

for name,x,w in [('barre_panel_a',-3.95,1.40),('barre_panel_b',-2.22,1.38),('barre_panel_c',-.46,1.40)]:
    panel(name,x,6.87,w)
panel('entry_panel',2.87,1.25,1.25,side=True)
panel('side_panel',2.87,5.65,1.7,side=True)
# Low wainscot and the continuous double barre along the north and west walls.
box('north lower oak protection',(-4.85,6.83,.15),(.4,6.88,.58),ply)
box('west lower oak protection',(-4.88,1.45,.15),(-4.83,6.8,.58),ply)
for z in (.84,1.13):
    rod('north continuous barre',(-4.7,6.57,z),(.35,6.57,z),.023,oak,24)
    rod('west continuous barre',(-4.57,1.55,z),(-4.57,6.6,z),.023,oak,24)
for x in (-4.42,-3.22,-1.98,-.75,.16):
    for z in (.84,1.13):
        box('barre wall plate',(x-.045,6.793,z-.09),(x+.045,6.823,z+.015),iron,.006)
        rod('barre bracket',(x,6.805,z-.05),(x,6.57,z-.05),.011,iron)
        rod('barre bracket neck',(x,6.57,z-.05),(x,6.57,z-.019),.014,iron)
        for dz in (-.067,-.005):rod('barre screw',(x,6.79,z+dz),(x,6.782,z+dz),.007,alum,8)
for y in (1.72,2.95,4.2,5.4,6.42):
    for z in (.84,1.13):
        box('west barre plate',(-4.824,y-.045,z-.09),(-4.794,y+.045,z+.015),iron,.006)
        rod('west bracket',(-4.81,y,z-.05),(-4.57,y,z-.05),.011,iron)
        rod('west bracket neck',(-4.57,y,z-.05),(-4.57,y,z-.019),.014,iron)
        for dz in (-.067,-.005):rod('west screw',(-4.79,y,z+dz),(-4.782,y,z+dz),.007,alum,8)

# Deep, opaque storage cabinets facing the floor, with visible hinges and louvers.
def cabinet(name,x,y,w,h):
    box(name+' carcase',(x-w/2,y-.31,.08),(x+w/2,y+.29,h),ply,.012)
    for i in range(2):
        cx=x+(i-.5)*w/2
        box(name+' door',(cx-w/4+.012,y-.34,.13),(cx+w/4-.012,y-.31,h-.035),storepaint,.007)
        rod(name+' handle',(cx+.10,y-.38,.91),(cx+.10,y-.38,1.06),.012,iron)
        for zz in (.4,h-.35):box(name+' hinge',(cx-w/4+.023,y-.353,zz),(cx-w/4+.048,y-.332,zz+.07),alum,.003)
        for k in range(7):box(name+' ventilation slot',(cx-.13,y-.345,h-.30+k*.025),(cx+.13,y-.34,h-.289+k*.025),iron)
    for dx in (-w/2+.08,w/2-.08):
        for dy in (-.22,.22):box(name+' foot',(x+dx-.025,y+dy-.025,0),(x+dx+.025,y+dy+.025,.09),iron)
cabinet('music_cabinet',1.58,6.48,1.5,1.3)
place('boombox',1.48,6.43,z=1.3,yaw=-4,name='rehearsal stereo')
place('binder_notebook',2.08,6.41,z=1.3,only=['closed'],yaw=8,scale=.8,name='attendance book')
place('potted_plant_04',.98,6.52,z=1.3,scale=.8,name='small succulent')
cabinet('store_locker',5.64,6.43,1.48,2.25)

# Touring flight cases: plywood boxes, metal extrusions, corner protectors, catches and handles.
def flightcase(name,x,y,z,w=.85,d=.5,h=.52,yaw=0):
    before=set(s.objects)
    box(name+' shell',(x-w/2,y-d/2,z+.04),(x+w/2,y+d/2,z+h),casewood,.018)
    for zz in (z+.04,z+h-.08,z+h):
        for yy in (y-d/2,y+d/2):box(name+' edge',(x-w/2-.007,yy-.009,zz-.009),(x+w/2+.007,yy+.009,zz+.009),alum,.003)
        for xx in (x-w/2,x+w/2):box(name+' edge',(xx-.009,y-d/2,zz-.009),(xx+.009,y+d/2,zz+.009),alum,.003)
    for xx in (x-w/2,x+w/2):
        for yy in (y-d/2,y+d/2):
            rod(name+' upright',(xx,yy,z+.05),(xx,yy,z+h),.012,alum,8)
            for zz in (z+.06,z+h-.03):box(name+' corner',(xx-.027,yy-.026,zz-.025),(xx+.027,yy+.026,zz+.025),alum,.009)
            box(name+' rubber foot',(xx-.035,yy-.035,z),(xx+.035,yy+.035,z+.04),rubber,.008)
    for xx in (x-w*.29,x+w*.29):
        box(name+' latch',(xx-.027,y-d/2-.024,z+h-.17),(xx+.027,y-d/2-.009,z+h-.07),alum,.006)
    box(name+' handle recess',(x-.11,y-d/2-.015,z+h*.42),(x+.11,y-d/2-.008,z+h*.65),rubber,.012)
    rod(name+' handle',(x-.075,y-d/2-.033,z+h*.51),(x+.075,y-d/2-.033,z+h*.51),.012,alum)
    rotate_group([o for o in s.objects if o not in before],x,y,yaw)

flightcase('studio_case',2.3,.58,0,.81,.55,.55,-7)
flightcase('studio_case_top',2.3,.58,.559,.72,.47,.42,-4)
flightcase('store_case',3.68,5.55,0,.85,.60,.6,90)
flightcase('store_case_upper',3.68,5.55,.61,.77,.54,.48,92)
flightcase('spare_case',4.15,6.45,0,.70,.48,.49,-6)

# PA speakers on solid plinths, with inset cones and fine grille texture (opaque).
grille=flat('speaker grille cloth',(.026,.03,.028),.9)
nt=grille.node_tree; bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
tex=nt.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=175
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.25;bp.inputs['Distance'].default_value=.006
nt.links.new(tex.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs['Normal'],bs.inputs['Normal'])
def speaker(name,x,y,z):
    box(name+' cabinet',(x-.235,y-.22,z),(x+.235,y+.22,z+.76),rubber,.025)
    box(name+' inset grille',(x-.202,y-.232,z+.045),(x+.202,y-.221,z+.714),grille,.012)
    for zz,rr in ((z+.26,.155),(z+.60,.075)):
        rod(name+' driver rim',(x,y-.234,zz),(x,y-.24,zz),rr,iron,48)
        rod(name+' driver',(x,y-.241,zz),(x,y-.245,zz),rr*.88,grille,48)
        rod(name+' dustcap',(x,y-.246,zz),(x,y-.251,zz),rr*.30,rubber,24)
    for xx in (x-.19,x+.19):
        for zz in (z+.05,z+.70):rod(name+' screw',(xx,y-.24,zz),(xx,y-.247,zz),.006,alum,8)
for name,x,y in [('speaker_west',-4.35,.56),('speaker_north',.54,6.5)]:
    box(name+' base',(x-.27,y-.25,0),(x+.27,y+.25,.52),casewood,.018)
    speaker(name,x,y,.52)

# Useful edge seating, irregular chair stack and personal rehearsal supplies.
place('painted_wooden_bench',-3.25,.48,yaw=180,name='window bench')
place('folding_wooden_stool',-1.85,.66,yaw=18,name='folding stool')
place('metal_stool_02',1.95,5.65,yaw=-13,name='instructor stool')
place('painted_wooden_stool',3.62,1.75,yaw=12,name='store stool')
for i in range(5):
    place('plastic_monobloc_chair_01',5.92,1.15+.021*i,z=.105*i,yaw=-8,name='stacked chairs')
place('SchoolChair_01',5.94,2.35,yaw=-83,scale=.88,name='spare rehearsal chair')
place('wall_clock',-4.84,3.55,z=2.58,yaw=90,scale=1.3,name='wall clock')

# Shelving down the east wall, with every board used. Measured board heights avoid sunk props.
racks=[]
for i,y in enumerate((3.85,5.15)):
    x=6.17;name='storage_rack_'+str(i)
    place('steel_frame_shelves_01',x,y,yaw=-90,name=name)
    racks.append((x,y,name))
for ri,(x,y,name) in enumerate(racks):
    levels=sorted(shelf_levels(x,y,2.25))
    print('SHELF',name,levels,flush=True)
    for j,lv in enumerate(levels):
        if j==len(levels)-1:
            place('cardboard_box_01',x,y-.26,z=lv+.002,scale=.65,yaw=88+rng.uniform(-6,6),name='archive carton')
            place('plastic_crate_03',x,y+.26,z=lv+.002,scale=.70,yaw=90,name='spare straps crate')
        elif (j+ri)%3==0:
            book_row(x,y,lv+.003,-90,.72,rng,name='rehearsal scores')
        else:
            for off in (-.26,.24):
                aid='cardboard_box_01' if (j+ri)%2 else 'plastic_crate_02'
                place(aid,x+rng.uniform(-.035,.015),y+off,z=lv+.003,yaw=90+rng.uniform(-7,7),scale=.78,name='store shelf supplies')

# Window-side sorting table; closed cases and boxes kept beneath and beside it.
place('wooden_table_02',4.28,.62,scale=.85,name='sorting table')
tt=top('wooden_table_02',.85)
place('binder_notebook',4.12,.62,z=tt,only=['closed'],yaw=-8,name='sorting notebook')
place('portable_cassette_player',4.47,.61,z=tt,yaw=10,name='cassette player')
place('medical_box',4.36,.71,z=0,yaw=6,name='first aid case')
place('vintage_suitcase',3.5,.65,z=0,only=['_01_'],scale=.75,yaw=90,name='costume suitcase')
for x,y,sc,yaw in [(3.60,6.45,.88,5),(4.63,5.91,.72,-9)]:
    place('cardboard_box_01',x,y,scale=sc,yaw=yaw,name='floor cartons')
    if x<4:place('cardboard_box_01',x+.015,y-.015,z=top('cardboard_box_01',sc),scale=sc*.86,yaw=yaw+7,name='stacked carton')
place('wooden_broom',6.34,6.23,yaw=-90,name='store broom')
place('plastic_crate_01',3.67,4.85,yaw=9,name='floor supply crate')

# Small opaque bottles and foam blocks; no primitive cloth.
def bottle(name,x,y,z,col):
    rod(name+' body',(x,y,z+.018),(x,y,z+.20),.034,col,24)
    rod(name+' foot',(x,y,z),(x,y,z+.023),.031,col,24)
    rod(name+' shoulder',(x,y,z+.19),(x,y,z+.22),.026,col,24)
    rod(name+' cap',(x,y,z+.218),(x,y,z+.244),.018,iron,20)
for x,y,z,col in [(-4.08,.08,.82,blue),(-1.65,.09,.82,red),(.81,.08,.82,blue),(4.51,.48,tt,blue),(2.39,6.46,1.3,red)]:
    bottle('reusable water bottle',x,y,z,col)
for i in range(9):
    x=3.60+(i%3)*.24;y=1.03+(i//3)*.18
    # Grounded stacks of modest sized foam warm-up blocks beside the store wall.
    box('foam block',(x-.10,y-.075,0),(x+.10,y+.075,.13),red if i%3 else blue,.015)
for i in range(3):
    box('stacked foam block',(3.50+i*.24,.955,.13),(3.70+i*.24,1.105,.26),blue,.015)
# Narrow service conduit, sockets and plain switches fastened to walls.
rod('audio conduit',(.35,6.81,.25),(2.65,6.81,.25),.013,trim)
for x,y in ((2.5,6.78),(-4.76,.64)):
    box('surface socket',(x-.05,y-.025,.25),(x+.05,y+.025,.36),trim,.006)
    for xx in (x-.018,x+.018):box('socket opening',(xx-.004,y-.028,.29),(xx+.004,y-.026,.31),iron)
box('light switch',(2.845,4.48,1.18),(2.886,4.56,1.29),trim,.005)

# Very small worn tape marks and scuffs, concentrated near the edges, not obstructing the floor.
tape=flat('faded rehearsal tape',(.34,.31,.22),.88)
for x,y in [(-2.9,1.45),(.85,1.45),(-2.9,5.5),(.85,5.5)]:
    box('rehearsal floor marker',(x-.045,y-.012,.0006),(x+.045,y+.012,.0012),tape)
    box('rehearsal floor marker',(x-.012,y-.045,.0006),(x+.012,y+.045,.0012),tape)

anchors=['barre_panel_a','barre_panel_b','barre_panel_c','entry_panel','side_panel','music_cabinet','store_locker','storage_rack_0','storage_rack_1','speaker_west','speaker_north','studio_case','store_case']
print('MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'dance_studio.blend',anchors,[-4.65,.35,6.3,6.65],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'dance_studio',[
    ((-3.5,1.85,1.5),(1.8,5.4,1.6)),
    ((1.6,5.4,1.5),(-3.2,1.8,1.55)),
    ((.3,3.5,1.5),(5.55,4.4,1.45)),
    ((4.65,3.5,1.5),(4.45,.9,1.05)),
    ((-.7,5.05,1.5),(1.20,6.48,1.25)),
    ((4.55,4.65,1.5),(6.12,4.55,1.32)),
],samples=48,threads=16)
