"""Four independently arranged scene templates; renders only three preview frames."""
import sys,json,math,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shared'))
from scene_common import *
SCENE=args[1]

def torus(name,loc,major,minor,mat,rot=(math.pi/2,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major,minor_radius=minor,major_segments=64,minor_segments=12,location=loc,rotation=rot)
    o=bpy.context.object;o.name=name;o.data.materials.append(mat)
    for p in o.data.polygons:p.use_smooth=True
    return o
def area(name,loc,target,power,col=(1,.94,.86),size=(2,2)):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.color=col;d.shape='RECTANGLE';d.size,d.size_y=size
    o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    # Synthetic fill panels illuminate the room but must not appear through window glass.
    o.visible_camera=False;o.visible_transmission=False;o.visible_glossy=False
    return o
def window(w,depth,z0=1.15,z1=2.65,frame=None):
    frame=frame or wood
    glass=simple('Clear architectural window glass',(.96,.985,1),.025);glass.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=1.0
    cube('Window glass',(-w/2,depth+.06,z0),(w/2,depth+.07,z1),glass,.001)
    for x in [-w/2,0,w/2]:cube('Window mullion',(x-.025,depth-.055,z0-.03),(x+.025,depth+.12,z1+.03),frame)
    for z in [z0,z1]:cube('Window horizontal rail',(-w/2-.035,depth-.055,z-.025),(w/2+.035,depth+.12,z+.025),frame)
    cube('Window sill',(-w/2-.11,depth-.22,z0-.065),(w/2+.11,depth+.14,z0-.025),frame,.007)
    area('Daylight through window',(0,depth+.4,(z0+z1)/2),(0,depth/2,.7),65,(.79,.88,1),(w,z1-z0))
def room(width,depth,wall,floormat,win=1.8,floor_type='plank'):
    half=width/2
    cube('Concrete base',(-half-.15,-.3,-.13),(half+.15,depth+.15,0),grout)
    if floor_type=='plank':
        for i in range(int(width/.19)+1):
            x=-half+i*.19
            for j in range(5):
                y=-.3+j*1.45-(i%3)*.38;lo=max(y,-.3);hi=min(y+1.447,depth)
                if hi>lo:cube('Individual floorboard',(x+.001,lo,0),(min(x+.188,half),hi,.018),floormat,.001)
    else:
        for i in range(int(width/.4)):
            for j in range(int(depth/.4)+1):
                x=-half+i*.4;y=-.25+j*.4
                cube('Floor tile',(x+.003,y+.003,0),(x+.397,min(y+.397,depth),.018),floormat,.001)
    cube('Left wall',(-half-.15,0,0),(-half,depth+.15,3.1),wall)
    cube('Right wall',(half,0,0),(half+.15,depth+.15,3.1),wall)
    cube('Rear under window',(-half,depth,0),(half,depth+.15,1.12),wall)
    cube('Rear above window',(-half,depth,2.69),(half,depth+.15,3.1),wall)
    cube('Rear left pier',(-half,depth,1.12),(-win/2-.04,depth+.15,2.69),wall)
    cube('Rear right pier',(win/2+.04,depth,1.12),(half,depth+.15,2.69),wall)
    cube('Ceiling',(-half-.15,0,3.1),(half+.15,depth+.15,3.22),wall)
    for x in [-half+.012,half-.012]:cube('Timber skirting',(x-.013,0,.018),(x+.013,depth,.13),wood,.002)
    window(win,depth)
    w=bpy.data.worlds.new('Overcast outdoor light');w.use_nodes=True;s.world=w
    n=w.node_tree.nodes.new('ShaderNodeTexEnvironment');n.image=bpy.data.images.load(str(AS/'ph/hdri/overcast_soil_puresky.hdr'));w.node_tree.links.new(n.outputs[0],w.node_tree.nodes['Background'].inputs[0]);w.node_tree.nodes['Background'].inputs[1].default_value=.20
    area('Doorway ambient',(0,-1,2.3),(0,depth/2,1),65,(.91,.95,1),(width*.7,2.3))
def tabletop(name,x,y,w,d,z,mat=wood):
    cube(name+' top',(x-w/2,y-d/2,z-.035),(x+w/2,y+d/2,z),mat,.008)
    for xx in [x-w/2+.06,x+w/2-.06]:
        for yy in [y-d/2+.06,y+d/2-.06]:cube(name+' leg',(xx-.025,yy-.025,.02),(xx+.025,yy+.025,z-.035),mat,.004)
def text_zone(name,lo,hi,medium='paper'):
    ob=cube(name,lo,hi,paper if medium=='paper' else darksteel,.002)
    text_zones.append({'object':ob.name,'medium':medium,'status':'blank; reserved for later text data'})
    return ob
def pendant(x,y,z,power=55):
    tube('Lamp cable',[(x,y,3.08),(x,y,z+.22)],.004,black)
    # Open spun metal shade; visible real bulb below it.
    n=48;vv=[]
    for r,zz in [(.06,z+.22),(.23,z),(.23,z-.018)]:
        vv.extend((x+r*math.cos(i*math.tau/n),y+r*math.sin(i*math.tau/n),zz) for i in range(n))
    ff=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in [0,1] for i in range(n)]
    mesh('Pendant shade',vv,ff,darksteel,.002)
    area('Pendant practical',(x,y,z-.03),(x,y,.6),power,(1,.77,.48),(.25,.25))
def curtains(depth,width):
    linen=simple('Natural linen',(.66,.60,.49),.94)
    for side in [-1,1]:
        vv=[];ff=[];n=32
        for i in range(n+1):
            x=side*(width/2+.05)+i*.45/n-.225
            for z in [1.03,2.82]:vv.append((x,depth-.18+.035*math.sin(i*math.pi/4),z))
        for i in range(n):ff.append((i*2,i*2+1,i*2+3,i*2+2))
        mesh('Gathered window curtain',vv,ff,linen,.001)
    tube('Curtain pole',[(-width/2-.35,depth-.18,2.86),(width/2+.35,depth-.18,2.86)],.013,steel)
def folded_towels(x,y,z):
    mats=[simple('Towel '+str(i),col,.95) for i,col in enumerate([(.62,.59,.48),(.25,.36,.35),(.63,.66,.65)])]
    for i in range(3):
        o=cube('Folded cotton towel',(x-.23,y-.14,z+i*.041),(x+.23,y+.14,z+(i+1)*.041),mats[i],.018)
        for j in range(3):tube('Folded towel edge',[(x-.21,y-.144,z+i*.041+.009+j*.007),(x+.21,y-.144,z+i*.041+.009+j*.007)],.0015,mats[i])

def laundry():
    wall=scanned_material('Laundry pale lime wall','Plaster003',2,(.75,.82,.76));f=scanned_material('Laundry slate floor','Concrete042A',1.1,(.47,.51,.49))
    room(5.6,5.6,wall,f,2.15,'tile')
    enamel=simple('Used cream enamel',(.66,.71,.69),.32,.12);blue=simple('Dusty teal painted equipment',(.10,.24,.24),.40,.25)
    # Washable wainscot around the room; grout lines have physical depth.
    for side in [-1,1]:
        for iy in range(14):
            for iz in range(4):
                x=side*2.79;y=iy*.4;z=.13+iz*.3
                cube('Laundry wall tile',(x-.008,y+.002,z),(x+.008,y+.398,z+.296),ceramic[(iy+iz)%5],.002)
    def washer(x,z,dryer=False):
        y=3.82;w=1.10;h=1.05;dep=.91;mat=blue if dryer else enamel
        cube('Machine left shell',(x-w/2,y,z),(x-w/2+.026,y+dep,z+h),mat,.008)
        cube('Machine right shell',(x+w/2-.026,y,z),(x+w/2,y+dep,z+h),mat,.008)
        cube('Machine top',(x-w/2,y,z+h-.035),(x+w/2,y+dep,z+h),mat,.007)
        cube('Machine base',(x-w/2,y,z),(x+w/2,y+dep,z+.07),mat,.007)
        cube('Machine back',(x-w/2,y+dep-.03,z),(x+w/2,y+dep,z+h),mat,.005)
        # Square fascia around a real round aperture. No solid cube behind its glass.
        vv=[];ff=[];cz=z+.48;n=64;radius=.325
        for i in range(n):
            a=i*math.tau/n;dx,dz=math.cos(a),math.sin(a);q=.53/max(abs(dx),abs(dz))
            vv.extend([(x+dx*radius,y-.008,cz+dz*radius),(x+dx*q,y-.008,cz+dz*q)])
        for i in range(n):j=(i+1)%n;ff.append((2*i,2*i+1,2*j+1,2*j))
        mesh('Machine face with aperture',vv,ff,mat,.018)
        cube('Machine control panel',(x-.53,y-.025,z+.85),(x+.53,y+.025,z+1.04),mat,.006)
        cylinder('Drum back',(x,y+.46,cz),.30,.014,darksteel,(math.pi/2,0,0))
        for a in [i*math.tau/32 for i in range(32)]:tube('Drum punched rib',[(x+.285*math.cos(a),y+.05,cz+.285*math.sin(a)),(x+.285*math.cos(a),y+.45,cz+.285*math.sin(a))],.007,steel)
        torus('Rubber door gasket',(x,y-.024,cz),.322,.028,black)
        torus('Chromed door rim',(x,y-.052,cz),.350,.025,steel)
        gl=simple('Smoked door glass',(.08,.12,.13),.12);gl.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=.91
        cylinder('Door lens',(x,y-.048,cz),.309,.009,gl,(math.pi/2,0,0))
        cube('Door latch',(x+.29,y-.11,cz-.08),(x+.39,y-.04,cz+.08),black,.018)
        cylinder('Program dial',(x+.30,y-.050,z+.94),.052,.024,steel,(math.pi/2,0,0))
        cube('Status screen',(x-.05,y-.051,z+.91),(x+.12,y-.032,z+.99),black,.004)
        text_zone('Machine instruction sticker',(x-.45,y-.052,z+.89),(x-.17,y-.034,z+1.0))
    for x in [-1.86,-.64,.58]:washer(x,.055)
    for x in [-1.86,-.64]:washer(x,1.13,True)
    # Exposed connections, practical sorting counter and folded laundry.
    for x in [-1.86,-.64,.58]:tube('Machine water hose',[(x,4.71,.30),(x,4.99,.28),(x,5.25,1.15)],.013,black)
    tabletop('Folding counter',2.25,2.55,.92,2.1,.88,wood)
    folded_towels(2.25,2.0,.885);folded_towels(2.25,2.60,.885)
    prop('wicker_basket_02',2.22,3.22,.885,max_size=.40)
    prop('bleach_bottle',2.55,3.15,.885);prop('multi_cleaner_bottle',2.51,2.95,.885)
    prop('plastic_crate_02',2.22,2.1,.02,max_size=.52);prop('plastic_crate_01',2.20,2.85,.02,max_size=.43)
    prop('painted_wooden_bench',-2.22,1.43,.02,max_size=1.35,yaw=90)
    prop('wicker_basket_01',-2.22,1.52,.64,max_size=.35)
    prop('potted_plant_04',.74,5.39,1.13,max_size=.40)
    text_zone('Laundry price board',(2.775,1.5,1.50),(2.79,2.2,2.10),'board')
    text_zone('Wall notice',(-2.79,1.55,1.45),(-2.775,1.95,1.98))
    for y in [1.3,3.5]:
        cube('Linear ceiling fixture',(-.7,y-.08,2.99),(.7,y+.08,3.06),enamel,.009)
        area('Ceiling cool practical',(0,y,2.98),(0,y,0),85,(.91,1,1),(1.3,.13))
    return ((1.80,-.80,1.65),(1.18,-.10,1.59),(-.20,3.50,1.28),25)

def bookshop():
    wall=scanned_material('Old bookshop warm plaster','Plaster004',2,(.76,.69,.57));fl=scanned_material('Bookshop worn oak','WoodFloor062',1.4,(.65,.55,.42))
    room(5.2,6.0,wall,fl,1.7);curtains(6.0,1.7)
    shelfwood=scanned_material('Old shelf hardwood','Wood094',1.3,(.45,.31,.19))
    # Shelves custom fit the room; individual scanned books fill real supporting boards.
    def shelf(x,y,w=1.03,yaw=0):
        # Build an empty around which geometry is transformed from a local bay.
        start=set(s.objects)
        cube('Bookshelf back',(x-w/2,y+.18,.08),(x+w/2,y+.21,2.46),shelfwood)
        for xx in [x-w/2,x+w/2-.025]:cube('Shelf upright',(xx,y-.18,.02),(xx+.025,y+.21,2.49),shelfwood)
        for level,z in enumerate([.12,.49,.86,1.23,1.60,1.97,2.34]):
            cube('Book shelf board',(x-w/2,y-.18,z-.025),(x+w/2,y+.21,z),shelfwood,.003)
            if level<6:
                if R.random()<.20:
                    prop('book_encyclopedia_set_01',x-.13,y-.015,z+.002,scale=.90,yaw=R.choice([-2,0,2]))
                    prop('binder_notebook',x+.33,y+.005,z+.002,max_size=.22,flat=True,yaw=R.uniform(-8,8))
                else:
                    prop('decorative_book_set_01',x+R.uniform(-.045,.045),y-.012,z+.002,scale=R.uniform(.88,1.02),yaw=R.uniform(-2,2),book_span=.88)
        if yaw:
            T=Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation((-x,-y,0))
            for ob in set(s.objects)-start:ob.matrix_world=T@ob.matrix_world
    for y in [1.00,2.16,3.32,4.48]:shelf(-2.30,y,yaw=90)
    for y in [2.42,3.58,4.74]:shelf(2.30,y,yaw=-90)
    shelf(-1.61,5.72);shelf(1.61,5.72)
    # Two-tier central discovery table, with horizontal real books and a free aisle.
    tabletop('Browsing table',-.15,2.95,1.38,1.95,.76,shelfwood)
    cube('Browsing table lower shelf',(-.79,2.05,.28),(.49,3.85,.31),shelfwood)
    for x,y,z in [(-.48,2.35,.762),(.22,2.4,.762),(-.4,3.05,.762),(.23,3.18,.762),(-.45,3.65,.762)]:
        prop('binder_notebook',x,y,z,max_size=.32,yaw=R.uniform(-15,15),flat=True)
        prop('binder_notebook',x+.02,y+.015,z+.035,max_size=.29,yaw=R.uniform(-15,15),flat=True)
    prop('cardboard_box_01',-.38,3.11,.315,max_size=.45)
    # Checkout close to entrance, away from reading corner.
    tabletop('Cashier counter',1.64,.92,1.25,.72,.92,shelfwood)
    cube('Counter front',(1.02,.55,.10),(2.27,.58,.89),shelfwood)
    prop('CashRegister_01',1.83,.97,.923,max_size=.39,yaw=180)
    prop('potted_plant_04',1.18,1.02,.923,max_size=.28)
    prop('office_notepads',1.34,.78,.923,max_size=.28,flat=True)
    prop('modern_arm_chair_01',.02,5.03,.02,max_size=1.00,yaw=175)
    prop('side_table_01',.89,5.08,.02,max_size=.47)
    prop('potted_plant_04',-.55,5.77,1.13,max_size=.33)
    text_zone('Counter shop sign',(1.13,.532,.48),(2.15,.545,.73),'board')
    text_zone('Book table category card',(-.38,2.00,.79),(.0,2.02,.94))
    for y in [1.55,3.85]:pendant(0,y,2.40,65)
    return ((1.80,-.75,1.65),(1.42,-.12,1.59),(-.10,3.35,1.22),25)

def office():
    wall=scanned_material('Office warm white plaster','Plaster003',2.1,(.84,.84,.79));fl=scanned_material('Office woven carpet','Carpet016',1.2,(.65,.68,.70))
    room(6.0,5.8,wall,fl,2.7,'tile')
    oak=scanned_material('Office cabinet oak','Wood094',1.4,(.7,.61,.47))
    # Workstations face each other across a cable channel, leaving a side circulation path.
    for x,y,yaw in [(-1.55,2.38,90),(1.50,3.35,-90)]:
        top=prop('metal_office_desk',x,y,.02,max_size=1.65,yaw=yaw)
        # Desk height derived from scanned dimensions; everything rests on this exact top.
        prop('classic_laptop',x,y,top+.002,max_size=.39,yaw=yaw)
        prop('stationery_supplies',x+.12,y+.52,top+.002,max_size=.20,yaw=yaw)
        prop('binder_notebook',x-.07,y-.47,top+.002,max_size=.30,yaw=10,flat=True)
        prop('desk_lamp_arm_01',x-.10,y+.66,top+.002,max_size=.48,yaw=yaw)
        # The raw chair's backrest is +Y: local -Y is its sitting/front direction.
        chair_x=x+(.82 if x<0 else -.82)
        chair_yaw=math.degrees(math.atan2(x-chair_x,0))
        prop('SchoolChair_01',chair_x,y,.02,max_size=.92,yaw=chair_yaw)
        tube('Desk power cord',[(x,y+.3,top-.06),(x,y+.3,.12),(x+( -.4 if x<0 else .4),y+.4,.025)],.005,black)
    # Low archive cabinet at back right, readable handles and distinct door gaps.
    cube('Archive cabinet body',(.55,5.11,.08),(2.76,5.71,1.04),oak,.01)
    for j in range(4):
        x=.57+j*.545;cube('Archive door',(x,5.085,.12),(x+.528,5.115,1.0),oak,.005)
        tube('Archive handle',[(x+.43,5.065,.63),(x+.43,5.025,.63),(x+.43,5.025,.79),(x+.43,5.065,.79)],.008,steel)
    prop('book_encyclopedia_set_01',1.10,5.37,1.043,scale=.92)
    prop('potted_plant_04',2.40,5.40,1.043,max_size=.40)
    prop('vintage_radio_transceiver',1.95,5.35,1.043,max_size=.30)
    # Small visitor corner at front, giving depth and a different use from desk rows.
    prop('modern_arm_chair_01',-2.18,.76,.02,max_size=.94,yaw=25)
    prop('side_table_01',-1.16,.70,.02,max_size=.43)
    prop('potted_plant_04',-1.14,.71,.45,max_size=.23)
    prop('metal_trash_can',-2.44,3.73,.02,max_size=.47)
    # Pinboard and physical papers; no placeholder gibberish text.
    cork=scanned_material('Cork noticeboard','Wood066',.65,(.53,.39,.23))
    cube('Noticeboard backing',(-2.99,3.44,1.25),(-2.95,4.93,2.24),oak,.006)
    cube('Cork surface',(-2.944,3.49,1.30),(-2.94,4.88,2.19),cork)
    for j in range(5):text_zone('Pinned schedule',(-2.935,3.59+j*.24,1.49+(j%2)*.15),(-2.929,3.78+j*.24,1.88+(j%2)*.15))
    text_zone('Cabinet file label',(.69,5.073,.70),(1.00,5.079,.81))
    # Thin slatted blinds with open gaps, not an opaque painted window.
    for z in [1.29+i*.075 for i in range(17)]:cube('Venetian blind slat',(-1.33,5.72,z),(1.33,5.79,z+.013),paper,.002)
    for x in [-.95,.95]:tube('Blind cord',[(x,5.71,1.23),(x,5.71,2.62)],.0018,black)
    for x in [-1.45,1.45]:
        cube('Office linear light',(x-.55,2.85,3.01),(x+.55,3.03,3.08),ceramic[2],.01)
        area('Office overhead',(x,2.94,2.99),(x,2.94,0),90,(1,.96,.9),(1.05,.15))
    return ((2.35,-.85,1.66),(1.85,-.18,1.60),(0,3.40,1.14),25)

def home_dining():
    wall=scanned_material('Home cream wall','Plaster003',2,(.88,.80,.66));fl=scanned_material('Home warm oak floor','WoodFloor044',1.4,(.68,.60,.48))
    room(5.8,5.8,wall,fl,2.15);curtains(5.8,2.15)
    sage=simple('Sage painted cabinets',(.23,.33,.28),.42);worktop=scanned_material('Stone countertop','Marble014',1.4,(.60,.62,.56))
    # L-shaped domestic cabinets, with separate fronts and kick recesses.
    for y in [.85,1.46,2.07,2.68,3.29,3.90,4.51]:
        cube('Kitchen cabinet',(-2.84,y,.12),(-2.23,y+.59,.88),sage,.008)
        cube('Cabinet front',(-2.22,y+.014,.18),(-2.195,y+.576,.85),sage,.005)
        tube('Cabinet pull',[(-2.18,y+.13,.75),(-2.145,y+.13,.75),(-2.145,y+.43,.75),(-2.18,y+.43,.75)],.007,steel)
    cube('Left counter',(-2.88,.81,.88),(-2.17,5.14,.92),worktop,.012)
    for x in [-2.2,-1.6,-1.0,-.4,.2,.8,1.4,2.0]:
        if x<.30 and x+.58>-.60:
            cube('Sink cabinet bottom',(x,5.12,.12),(x+.58,5.76,.15),sage,.007)
            cube('Sink cabinet back',(x,5.73,.15),(x+.58,5.76,.88),sage,.007)
        else:cube('Rear base cabinet',(x,5.12,.12),(x+.58,5.76,.88),sage,.007)
        cube('Rear cabinet door',(x+.012,5.085,.18),(x+.568,5.115,.85),sage,.005)
        tube('Rear pull',[(x+.15,5.07,.75),(x+.15,5.035,.75),(x+.43,5.035,.75),(x+.43,5.07,.75)],.007,steel)
    # Sink opening formed from strips and a recessed basin.
    for lo,hi in [((-2.21,5.10,.88),(-.60,5.80,.92)),((.30,5.10,.88),(2.61,5.80,.92)),((-.60,5.10,.88),(.30,5.18,.92)),((-.60,5.71,.88),(.30,5.80,.92))]:cube('Rear countertop strip',lo,hi,worktop,.007)
    mesh('Home sink',[(-.60,5.18,.91),(.30,5.18,.91),(.30,5.71,.91),(-.60,5.71,.91),(-.54,5.24,.68),(.24,5.24,.68),(.24,5.65,.68),(-.54,5.65,.68)],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],steel,.002)
    tube('Domestic faucet',[(-.15,5.74,.92),(-.15,5.74,1.23),(-.15,5.66,1.29),(-.15,5.46,1.29),(-.15,5.40,1.19)],.014,steel)
    # Dark glass hob and a low-profile extractor.
    cube('Induction cooktop',(-2.82,2.17,.923),(-2.24,2.98,.934),black,.012)
    for y in [2.39,2.77]:torus('Hob ring',(-2.53,y,.936),.125,.0015,steel,(0,0,0))
    prop('pot_enamel_01',-2.52,2.40,.94,max_size=.24)
    cube('Extractor canopy',(-2.89,2.10,2.03),(-2.19,3.03,2.13),steel,.012)
    cube('Extractor chimney',(-2.88,2.38,2.13),(-2.62,2.77,3.09),steel,.006)
    for y in [1.08,3.50,4.22]:
        cube('Upper cupboard',(-2.88,y,1.63),(-2.51,y+.65,2.44),sage,.007)
        cube('Upper door',(-2.50,y+.012,1.65),(-2.48,y+.638,2.42),sage,.006)
    board=prop('wooden_cutting_board',-2.52,3.55,.923,max_size=.40,flat=True,yaw=90)
    prop('food_apple_01',-2.55,3.48,board+.002,max_size=.09)
    prop('wooden_bowl_01',-2.50,4.35,.923,max_size=.28)
    prop('vintage_electric_kettle',1.90,5.43,.923,max_size=.29)
    prop('potted_plant_04',.83,5.57,.923,max_size=.32)
    # Round dining island keeps a continuous route to the kitchen.
    # 75 cm dining table, with seated chairs facing its centre rather than away from it.
    diningwood=scanned_material('Dining tabletop oak','Wood094',1.1,(.59,.43,.28))
    cylinder('Round dining tabletop',(.40,2.80,.752),.58,.036,diningwood)
    for dx,dy in [(-.32,-.32),(-.32,.32),(.32,-.32),(.32,.32)]:
        tube('Dining table leg',[(.40+dx,2.80+dy,.734),(.40+dx*1.16,2.80+dy*1.16,.02)],.027,diningwood)
    top=.77
    chair_records=[]
    for x,y in [(.40,1.94),(1.26,2.80),(.40,3.66),(-.46,2.80)]:
        dx,dy=.40-x,2.80-y
        angle=math.degrees(math.atan2(dx,-dy)) # This scanned chair faces local -Y.
        prop('dining_chair_02',x,y,.02,yaw=angle,scale=1)
        front=Vector((math.sin(math.radians(angle)),-math.cos(math.radians(angle)),0))
        assert front.dot(Vector((dx,dy,0)).normalized())>.999
        chair_records.append({'position':[x,y,.02],'yaw_deg':angle,'faces_table':True,'centre_distance_m':math.hypot(dx,dy)})
    s['dining_chair_layout']=json.dumps({'table_top_m':top,'table_radius_m':.58,'chairs':chair_records})
    prop('tea_set_01',.40,2.82,top+.002,max_size=.57,yaw=-8)
    prop('carved_wooden_plate',.49,2.43,top+.002,max_size=.22)
    prop('croissant',.49,2.43,top+.025,max_size=.14,yaw=20)
    # Entry sideboard and household notice space distinguish it from the commercial kitchen.
    prop('modern_wooden_cabinet',2.40,1.35,.02,max_size=1.40,yaw=90)
    prop('potted_plant_04',2.36,1.47,.42,max_size=.30)
    text_zone('Kitchen recipe card',(-2.16,3.61,1.12),(-2.145,3.94,1.53))
    text_zone('Home shopping list',(2.875,2.70,1.33),(2.89,3.05,1.84))
    pendant(.40,2.8,2.32,65)
    area('Counter task light',(-2.40,3.70,1.60),(-2.45,3.70,.92),20,(1,.88,.66),(.18,1.3))
    return ((2.08,-.72,1.63),(1.55,-.05,1.58),(-.24,3.23,1.20),25)

builders={'laundry':laundry,'bookshop':bookshop,'office':office,'home_dining':home_dining}
if SCENE not in builders:raise ValueError(SCENE)
start,end,target,lens=builders[SCENE]()
from exterior_context import build_exterior
exterior=build_exterior(globals(),{'laundry':5.6,'bookshop':6.0,'office':5.8,'home_dining':5.8}[SCENE],SCENE)
cam=bpy.data.objects.new('Scene camera',bpy.data.cameras.new('Scene camera'));s.collection.objects.link(cam);s.camera=cam
cam.data.lens=lens;cam.data.sensor_width=36;cam.data.clip_start=.04;cam.data.clip_end=120;cam.rotation_mode='QUATERNION'
track=[]
for f in range(1,82):
    t=(f-1)/80;t=t*t*(3-2*t);p=Vector(start).lerp(Vector(end),t);look=Vector(target)
    cam.location=p;cam.rotation_quaternion=(look-p).to_track_quat('-Z','Y');cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f)
    track.append({'frame':f,'position':list(p),'target':list(look)})
s.frame_set(1);bpy.context.view_layer.update()
for im in bpy.data.images:
    if im.filepath:im.filepath=bpy.path.abspath(im.filepath,library=im.library)
bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
missing=[im.filepath for im in bpy.data.images if im.source=='FILE' and not im.packed_file and not Path(im.filepath).exists()]
assert not missing,missing
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/f'{SCENE}.blend'),compress=True)
manifest={'scene':SCENE,'recipe':'independent scene layout; shared low-level primitives and raw scanned assets only','objects':len(s.objects),'assets':assets,'text_zones':text_zones,'camera':track,'exterior':exterior,'dining_chair_layout':json.loads(s.get('dining_chair_layout','null')),'resolution':[576,320],'fps':16,'timeline_frames':81,'rendered_frames':[1,41,81],'full_render_enabled':False,'code_sha256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [Path(__file__),Path(__file__).with_name('scene_common.py'),Path(__file__).with_name('exterior_context.py')]}}
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='CUDA';p.get_devices()
for d in p.devices:d.use=d.type=='CUDA'
assert any(d.use for d in p.devices),'No CUDA device';s.cycles.device='GPU'
for f in [1,41,81]:
    s.frame_set(f);s.render.filepath=str(OUT/f'preview_{f:04d}.png');bpy.ops.render.render(write_still=True)
(OUT/'complete.json').write_text(json.dumps({'state':'preview_complete','frames':[1,41,81],'full_render_enabled':False}))
print('SCENE_PREVIEW_DONE',SCENE,flush=True)
