"""A small, occupied design office and its enclosed meeting room. CC0 assets."""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *

s = reset()
rng = random.Random(41)
bpy.context.preferences.filepaths.save_version = 0
if hasattr(bpy.context.preferences.filepaths, 'file_preview_type'):
    bpy.context.preferences.filepaths.file_preview_type = 'NONE'
s.cycles.device = 'CPU'
s.render.threads_mode = 'FIXED'
s.render.threads = 16
s.view_settings.exposure = .60
HEIGHT = 3.15
carpet = pbr('Carpet012', 2.0, tint=(.32,.37,.42))
meeting_carpet = pbr('Carpet001', 2.0, tint=(.44,.45,.43))
paint = pbr('PaintedPlaster017', 2.5, tint=(.80,.82,.79))
blue = pbr('PaintedPlaster017', 2.5, tint=(.24,.39,.46))
ceiling = pbr('Plaster001', 3., tint=(.9,.9,.86))
oak = pbr('Wood049', 2.0, rough=.47)
fabric = pbr('Fabric026', .65, tint=(.22,.29,.30))
felt = pbr('Fabric030', .7, tint=(.55,.37,.25))
white = flat('warm_white',(.76,.77,.73),.5)
black = flat('graphite',(.025,.032,.035),.53)
metal = flat('satin_aluminium',(.40,.43,.45),.37,.65)
seatmat = pbr('Fabric086', .8, tint=(.13,.18,.20))
screen = flat('opaque_screen',(.024,.042,.052),.55)
paper = flat('paper',(.79,.80,.75),.85)
lampmat = flat('opal_diffuser',(.83,.83,.76),.5,emit=(1.,.88,.67),strength=3.)
for mat in (paint,blue,ceiling,oak):
    for node in mat.node_tree.nodes:
        if node.type == 'BUMP':
            node.inputs['Strength'].default_value = .13 if mat == oak else .10
            node.inputs['Distance'].default_value = .002

def localbox(name, lo, hi, mat, x=0., y=0., yaw=0., bevel=0.):
    ob=box(name,lo,hi,mat,bevel)
    # Bake rotation and translation into vertices to retain metre-based textures.
    tr=Matrix.Translation((x,y,0)) @ Matrix.Rotation(math.radians(yaw),4,'Z')
    ob.data.transform(tr)
    return ob

def rod(name,a,b,r,mat):
    delta=Vector(b)-Vector(a)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=r,depth=delta.length,location=(Vector(a)+Vector(b))/2)
    ob=bpy.context.object;ob.name=name
    ob.rotation_euler=delta.to_track_quat('Z','Y').to_euler()
    ob.data.materials.append(mat)
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    for p in ob.data.polygons:p.use_smooth=True
    return ob

def office_chair(x,y,yaw):
    def p(a,b,z):
        t=math.radians(yaw)
        return (x+a*math.cos(t)-b*math.sin(t),y+a*math.sin(t)+b*math.cos(t),z)
    rod('chair_gas_lift',p(0,0,.12),p(0,0,.45),.035,metal)
    for j in range(5):
        a=j*2*math.pi/5
        xx,yy=.28*math.cos(a),.28*math.sin(a)
        rod('chair_star_base',p(0,0,.15),p(xx,yy,.09),.022,black)
        rod('chair_caster',p(xx-.025,yy,.045),p(xx+.025,yy,.045),.045,black)
    localbox('chair_seat',(-.235,-.23,.43),(.235,.23,.49),seatmat,x,y,yaw,.045)
    for xx in (-.19,.19):rod('chair_back_support',p(xx,.18,.43),p(xx,.24,.89),.018,black)
    localbox('chair_back',(-.22,.19,.66),(.22,.26,1.05),seatmat,x,y,yaw,.055)
    for xx in (-.28,.28):
        rod('chair_arm_post',p(xx,.08,.43),p(xx,.08,.65),.016,black)
        localbox('chair_arm', (xx-.025,-.15,.64),(xx+.025,.17,.68),black,x,y,yaw,.02)

def laptop(x,y,z,yaw):
    # Thin contemporary laptop; all surfaces opaque, display has no text.
    localbox('laptop_base',(-.18,-.13,z),(.18,.13,z+.016),metal,x,y,yaw,.008)
    localbox('laptop_keyboard',(-.155,-.015,z+.016),(.155,.105,z+.018),black,x,y,yaw,.003)
    for row in range(4):
        for col in range(12):
            xx=-.148+col*.025
            yy=.0+row*.025
            localbox('key',(xx,yy,z+.018),(xx+.02,yy+.018,z+.021),metal,x,y,yaw,.002)
    localbox('touchpad',(-.055,-.112,z+.016),(.055,-.045,z+.017),black,x,y,yaw,.005)
    localbox('laptop_lid',(-.18,.115,z+.016),(.18,.132,z+.25),metal,x,y,yaw,.006)
    localbox('laptop_screen',(-.166,.112,z+.034),(.166,.115,z+.237),screen,x,y,yaw,.002)

def desk(x,y):
    localbox('workstation_top',(-.89,-.39,.724),(.89,.39,.76),oak,x,y,bevel=.009)
    for dx in (-.79,.79):
        for dy in (-.29,.29):
            localbox('desk_leg',(dx-.025,dy-.025,0),(dx+.025,dy+.025,.724),white,x,y,bevel=.008)
        localbox('desk_rail',(dx-.025,-.31,.65),(dx+.025,.31,.71),white,x,y,bevel=.005)

def archive(name,x,y,w=1.6,h=1.65):
    box(name+'_body',(x-w/2,y-.27,.09),(x+w/2,y+.27,h),white,.009)
    box(name+'_plinth',(x-w/2+.07,y-.21,0),(x+w/2-.07,y+.21,.09),black)
    for i in range(4):
        a=x-w/2+i*w/4
        box(name+'_door',(a+.012,y-.295,.11),(a+w/4-.012,y-.272,h-.018),oak,.004)
        box(name+'_pull',(a+w/4-.07,y-.322,.88),(a+w/4-.048,y-.294,1.04),black,.005)

# Two full-height spaces, joined by a 1.9 m unobstructed doorway.
box('office_floor',(-7.2,0,-.12),(.6,7.2,0),carpet)
box('meeting_floor',(.6,0,-.12),(5.6,7.2,0),meeting_carpet)
box('ceiling',(-7.3,-.1,HEIGHT),(5.7,7.3,HEIGHT+.12),ceiling)
wall('north',(-7.2,7.2),(5.6,7.2),HEIGHT,.20,paint,base=white)
wall('west',(-7.2,0),(-7.2,7.2),HEIGHT,.20,paint,[(.7,2.8,.85,2.78)],base=white,frame=black)
wall('east',(5.6,0),(5.6,7.2),HEIGHT,.20,blue,base=white)
windows=[(.55,3.3,.82,2.78),(3.65,6.45,.82,2.78),(8.55,12.2,.82,2.78)]
wall('south',(-7.2,0),(5.6,0),HEIGHT,.20,paint,windows,base=white,frame=black)
wall('partition',(.6,0),(.6,7.2),HEIGHT,.17,blue,[(2.45,4.35,0,2.65)],base=white,frame=white)
for i,(a,b,z0,z1) in enumerate(windows):
    a-=7.2;b-=7.2
    mullions('window'+str(i),(a,0),(b,0),z0,z1,black,nx=3,nz=1,w=.045)
    light('AREA',((a+b)/2,.02,1.8),1,size=(b-a,1.96),rot=(90,0,0),portal=True,name='daylight_portal')
    box('blind_header',(a-.03,.04,2.81),(b+.03,.16,2.94),white,.015)
    # A rolled blind and a short opaque fabric valance, no glazing.
    box('blind_valance',(a,.085,2.61),(b,.11,2.81),fabric,.003)
mullions('west_window',(-7.2,.7),(-7.2,2.8),.85,2.78,black,3,1)
light('AREA',(-7.18,1.75,1.81),1,size=(2.1,1.93),rot=(90,0,90),portal=True,name='west_portal')
world_hdri('canary_wharf',1.65,120)
for x in (-6.9,.35,5.35):
    box('ceiling_edge',(x-.035,.12,3.02),(x+.035,7.08,3.15),white)

# Four occupied desks, their faces turned toward the middle of the bench.
for i,(x,y,yaw) in enumerate(((-4.9,2.4,0),(-3.05,2.4,0),(-4.9,3.22,180),(-3.05,3.22,180))):
    desk(x,y)
    laptop(x+rng.uniform(-.09,.08),y,.761,yaw+rng.uniform(-4,4))
    side=-1 if yaw==0 else 1
    office_chair(x+rng.uniform(-.12,.12),y+side*.95,180 if yaw==0 else rng.uniform(-8,8))
    place('office_notepads',x+.56,y-.05,z=.761,yaw=rng.uniform(-14,14),exact=['office_notepads_a4_stack'],name='desk_paper')
    place('stationery_supplies',x-.56,y-side*.19,z=.761,yaw=yaw+9,exact=['stationery_supplies_pencilcup'],name='pencil_cup')
    for j in range(3):
        xx=x-.56+(j-1)*.012
        rod('cup_pencil',(xx,y-side*.19,.773),(xx+.015,y-side*.19+.012,.96+j*.01),.003,oak)
    rod('pen_on_paper',(x+.49,y-.11,.785),(x+.57,y+.015,.785),.004,black)
    if i in (0,3):
        place('desk_lamp_arm_01',x-.65,y-side*.08,z=.761,yaw=yaw,scale=.58,name='task_lamp')
    if i==1:place('potted_plant_04',x-.53,y+.24,z=.761,name='desk_succulent')
    # Cable tray and one flexible cable are kept below the desktops.
    box('cable_tray',(x-.60,y-.08,.60),(x+.60,y+.08,.65),black,.005)
box('desk_divider',(-5.75,2.79,.76),(-2.16,2.83,1.04),fabric,.01)

# Storage wall and distinct eye-height anchors.
for name,x in (('reference_shelf',-6.22),('sample_shelf',-4.88)):
    place('steel_frame_shelves_01',x,6.78,name=name)
    for j,z in enumerate(shelf_levels(x,6.78,2.2)):
        if j%2==0:book_row(x-.08,6.77,z+.002,0,.66,rng,name=name+'_books')
        else:
            place('cardboard_box_01',x-.24,6.77,z=z+.002,scale=.64,yaw=rng.uniform(-4,4),name=name+'_box')
            place('potted_plant_04',x+.29,6.77,z=z+.002,name=name+'_smallplant')
archive('archive_cabinet',-2.75,6.79,1.8,1.62)
place('potted_plant_02',-2.22,6.79,z=1.62,scale=.7,name='cabinet_plant')
place('binder_notebook',-3.15,6.75,z=1.62,exact=['binder_notebook_closed'],yaw=-8,name='archive_notebook')
place('cardboard_box_01',-6.64,5.86,yaw=12,scale=.8,name='delivery_box')
place('potted_plant_01',-6.66,.55,scale=1.15,name='west_plant')
place('potted_plant_01',-.08,.63,name='partition_plant')

# Timber entry door: a solid closed leaf, framed within the northern wall.
box('entry_door_leaf',(-1.32,7.045,.015),(-.27,7.095,2.35),oak,.006)
for a,b in ((-1.39,-1.32),(-.27,-.20)):
    box('entry_door_jamb',(a,7.01,0),(b,7.1,2.42),white,.006)
box('entry_door_header',(-1.39,7.01,2.35),(-.20,7.1,2.42),white,.005)
box('entry_door_latch',(-.42,7.005,.96),(-.38,7.045,1.12),metal,.006)
box('entry_door_handle',(-.55,6.975,1.035),(-.38,7.015,1.06),metal,.008)

# Warm textile acoustic panels on both sides of the partition.
for k,yy in enumerate((5.02,5.73,6.44)):
    box('office_acoustic_frame',(.456,yy-.29,.88),(.50,yy+.29,2.19),oak,.015)
    box('office_acoustic_felt',(.432,yy-.265,.91),(.456,yy+.265,2.16),felt,.013)
for k,xx in enumerate((1.65,2.61,3.57,4.53)):
    box('meeting_acoustic_frame',(xx-.39,7.02,.95),(xx+.39,7.08,2.2),oak,.012)
    box('meeting_acoustic_felt',(xx-.365,6.995,.975),(xx+.365,7.02,2.175),fabric,.012)

# The meeting room has a four-seat table, side circulation and a credenza.
box('meeting_table_top',(2.04,3.30,.725),(4.16,4.40,.765),oak,.035)
for x in (2.18,4.02):
    for y in (3.43,4.27):
        box('meeting_table_leg',(x-.035,y-.035,0),(x+.035,y+.035,.725),black,.012)
for x,y,yaw in ((2.56,2.91,180),(3.66,2.84,174),(2.55,4.86,2),(3.68,4.83,-6)):
    place('dining_chair_02',x,y,yaw=yaw,name='meeting_chair')
laptop(2.61,3.68,.766,8)
place('office_notepads',3.55,3.64,z=.766,yaw=-13,exact=['office_notepads_a4_stack'],name='meeting_notes')
place('binder_notebook',3.66,4.11,z=.766,yaw=173,exact=['binder_notebook_closed'],name='meeting_notebook')
place('potted_plant_04',3.14,4.02,z=.766,name='meeting_succulent')
place('modern_wooden_cabinet',3.12,.58,name='meeting_credenza')
ct=top('modern_wooden_cabinet')
place('potted_plant_02',3.98,.60,z=ct,scale=.7,name='credenza_plant')
book_row(2.53,.58,ct+.002,0,.48,rng,name='meeting_books')
archive('meeting_archive',3.10,6.76,2.12,.87)
place('potted_plant_01',4.96,6.65,name='meeting_floor_plant')

# Opaque modern pendants with visible diffusers and suspension cables.
for name,x,y,length in (('bench_pendant',-3.98,2.81,3.18),('meeting_pendant',3.10,3.85,1.60)):
    box(name+'_ceiling',(x-.32,y-.07,3.10),(x+.32,y+.07,3.15),black,.012)
    for dx in (-length*.32,length*.32):rod(name+'_wire',(x+dx,y,2.54),(x+dx,y,3.15),.006,black)
    box(name+'_housing',(x-length/2,y-.055,2.48),(x+length/2,y+.055,2.55),black,.014)
    box(name+'_diffuser',(x-length/2+.02,y-.045,2.474),(x+length/2-.02,y+.045,2.48),lampmat,.003)
    light('AREA',(x,y,2.46),135 if x<0 else 90,col=(1,.85,.67),size=(length,.14),name=name+'_light')
for x,y in ((-5.5,5.7),(-1.45,5.55),(3.1,6.0)):
    box('ceiling_light_fixture',(x-.16,y-.16,3.10),(x+.16,y+.16,3.15),white,.02)
    box('ceiling_light_diffuser',(x-.12,y-.12,3.095),(x+.12,y+.12,3.10),lampmat,.012)
    light('AREA',(x,y,3.08),45,col=(1.,.92,.81),size=.28,name='ceiling_downlight')

anchors=['reference_shelf','sample_shelf','archive_cabinet','entry_door','office_acoustic','meeting_acoustic','meeting_archive','meeting_credenza']
finish(ROOT/'out'/'modern_office.blend',anchors,[-6.98,.20,5.38,6.98],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'modern_office',[
    ((-6.48,4.95,1.5),(-2.30,2.95,1.25)),
    ((-.65,1.60,1.5),(-4.60,4.65,1.22)),
    ((-4.10,4.95,1.5),(-3.50,6.85,1.25)),
    ((1.35,1.75,1.5),(3.35,4.85,1.15)),
    ((4.88,5.85,1.5),(1.10,2.15,1.2)),
],samples=48,threads=16)
