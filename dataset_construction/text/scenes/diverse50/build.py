"""Fifty independent architectural layouts; shared code is primitives only.
All image/mesh sources are the existing raw library. Render previews, never video.
"""
import sys,math,json,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shared'))
from scene_common import *
from specs import SPECS,KEYS
from bpy_extras.object_utils import world_to_camera_view
NAME=args[1];NUM=KEYS.index(NAME);spec=SPECS[NUM]
_,LABEL,ARCH,CONTEXT,WALL,FLOOR,W,D,H,ROLE=spec
R.seed(24000+NUM);s.render.threads=4;s.cycles.samples=96
materials=[];slots=[];exterior=[];structural=[];chair_checks=[]

def mat(aid,metres=1.5,tint=None):
    m=scanned_material(aid+'_'+str(len(materials)),aid,metres,tint)
    for n in m.node_tree.nodes:
        if n.type=='BUMP':n.inputs['Distance'].default_value=.0008 if any(x in aid for x in ['Plaster','Paper','Fabric','Wallpaper','Metal']) else .002
    if aid.startswith('Ground'):
        bs=m.node_tree.nodes.get('Principled BSDF');sock=bs.inputs['Roughness']
        if sock.links:
            source=sock.links[0].from_socket;clamp=m.node_tree.nodes.new('ShaderNodeMath');clamp.operation='MAXIMUM';clamp.inputs[1].default_value=.82;m.node_tree.links.new(source,clamp.inputs[0]);m.node_tree.links.new(clamp.outputs[0],sock)
    materials.append({'library_id':aid,'repeat_metres':metres,'name':m.name})
    return m
wall=mat(WALL,2.3 if 'Brick' in WALL else 1.5)
floor=mat(FLOOR,2 if 'WoodFloor' in FLOOR else 1.8,(.65,.65,.62) if FLOOR=='Concrete046' else None)
wood=mat('Wood066',1.3,(.56,.46,.34));timber=mat('Planks021',2.4,(.60,.51,.40));metal=mat('Metal041A',1.4,(.46,.51,.52))
steel=mat('Metal032',1.2);concrete=mat('Concrete032',2.2);paper=mat('Paper006',.75)
cloth=mat('Fabric026',.65);dark=mat('Metal046B',1.3,(.16,.19,.2))
glass=simple('Optical clear glazing',(.93,.97,.98),.035)
glass.node_tree.nodes.get('Principled BSDF').inputs['Transmission Weight'].default_value=1
glass.node_tree.nodes.get('Principled BSDF').inputs['IOR'].default_value=1.46

def area(name,loc,target,power=160,color=(1,.88,.74),size=(1,1)):
    ld=bpy.data.lights.new(name,'AREA');ld.energy=power;ld.shape='RECTANGLE';ld.size=size[0];ld.size_y=size[1];ld.color=color
    ob=bpy.data.objects.new(name,ld);s.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    ob.visible_camera=False;ob.visible_glossy=False;ob.visible_transmission=False
    return ob

def beam(name,a,b,width,depth,material):
    mid=(Vector(a)+Vector(b))/2;o=cube(name,(-width/2,-depth/2,-(Vector(b)-Vector(a)).length/2),(width/2,depth/2,(Vector(b)-Vector(a)).length/2),material,.003)
    o.location=mid;o.rotation_euler=(Vector(b)-Vector(a)).to_track_quat('Z','Y').to_euler();return o

def table(x,y,w=2,d=.8,z=.88,material=None):
    mm=material or wood;cube('Workbench solid top',(x-w/2,y-d/2,z-.055),(x+w/2,y+d/2,z),mm,.009)
    for dx in [-w/2+.09,w/2-.09]:
        for dy in [-d/2+.07,d/2-.07]:cube('Bench leg',(x+dx-.035,y+dy-.035,.015),(x+dx+.035,y+dy+.035,z-.055),metal,.003)
    beam('Bench lower stretcher',(x-w/2+.09,y,.22),(x+w/2-.09,y,.22),.045,.065,metal)
    return z

def shelf(x,y,w=1.5,depth=.5,h=2.0,items=None):
    zs=[.18,.69,1.20,1.71]
    for dx in [-w/2,w/2]:
        for dy in [-depth/2,depth/2]:cube('Rack upright',(x+dx-.023,y+dy-.023,0),(x+dx+.023,y+dy+.023,h),metal,.003)
    for j,z in enumerate(zs):
        cube('Shelf deck',(x-w/2,y-depth/2,z-.026),(x+w/2,y+depth/2,z),wood,.003)
        if items:
            for i in range(3):prop(items[(j*3+i)%len(items)],x+(i-1)*w*.29,y,z+.002,max_size=min(.37,w*.25),yaw=R.uniform(-7,7))

def chair(x,y,tx,ty,aid='painted_wooden_chair_01',size=.9):
    yaw=math.degrees(math.atan2(tx-x,-(ty-y)));prop(aid,x,y,.012,max_size=size,yaw=yaw)
    chair_checks.append({'asset':aid,'position':[x,y],'faces':[tx,ty],'yaw':yaw})

def board(id,x,y,z,w=2.2,h=1.0,role=None,stand=False,primary=True,medium='handwritten painted board',yaw=0):
    # Thin, physically supported replaceable face with UV coordinates.
    T=Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(yaw),4,'Z')
    panel=cube(id+' backing',(-w/2-.045,0,-h/2-.045),(w/2+.045,.055,h/2+.045),wood,.004);panel.matrix_world=T@panel.matrix_world
    facing=paper if NUM%3 else mat('PaintedPlaster006',1.2,(.25,.35,.28))
    o=mesh('TEXT_'+id,[(-w/2,-.003,-h/2),(w/2,-.003,-h/2),(w/2,-.003,h/2),(-w/2,-.003,h/2)],[(0,1,2,3)],facing)
    o.matrix_world=T;o['is_replaceable_text_surface']=True;o['text_slot_id']=id
    uv=o.data.uv_layers.new(name='TextUV')
    for loop,co in zip(uv.data,[(0,0),(1,0),(1,1),(0,1)]):loop.uv=co
    for dx in [-w/2+.035,w/2-.035]:
        for dz in [-h/2+.035,h/2-.035]:
            pt=T@Vector((dx,-.007,dz));cylinder('Board fixing screw',pt,.008,.005,metal,(math.pi/2,0,0))
    if stand:
        for dx in [-w*.36,w*.36]:
            p=T@Vector((dx,.04,-z));q=T@Vector((dx,.04,-h/2));beam('Notice board post',p,q,.075,.075,timber)
            cube('Post concrete footing',(p.x-.15,p.y-.15,-.06),(p.x+.15,p.y+.15,.06),concrete,.008)
    fm=T@Matrix(((1,0,0,0),(0,0,-1,-.003),(0,1,0,0),(0,0,0,1)))
    slots.append({'id':id,'object_name':o.name,'width_m':w,'height_m':h,'frame':[list(row) for row in fm],'frame_matrix':[list(row) for row in fm],'matrix_world':[list(row) for row in T],'primary':primary,'role':role or ROLE,'medium':medium,'existing_text':False,'uv_layer':'TextUV'})
    return o

def rail(a,b,z=1.05):
    length=(Vector(b)-Vector(a)).length;n=max(2,math.ceil(length/1.3))
    for i in range(n+1):
        p=Vector(a).lerp(Vector(b),i/n);tube('Guardrail stanchion',[(p.x,p.y,.04),(p.x,p.y,z)],.025,metal)
    for h in [.48,z]:tube('Guardrail',[(a[0],a[1],h),(b[0],b[1],h)],.026,metal)

def window_back(x,w,z0=1.0,z1=2.8):
    # Opening in masonry constructed explicitly, glass with thickness.
    y=D
    cube('Window clear glass',(x-w/2,y-.055,z0),(x+w/2,y-.045,z1),glass,0)
    for xx in [x-w/2,x,x+w/2]:cube('Window vertical frame',(xx-.032,y-.10,z0-.05),(xx+.032,y+.035,z1+.05),timber,.003)
    for zz in [z0,z1]:cube('Window horizontal frame',(x-w/2-.04,y-.10,zz-.035),(x+w/2+.04,y+.035,zz+.035),timber,.003)
    cube('Deep window sill',(x-w/2-.09,y-.24,z0-.07),(x+w/2+.09,y+.10,z0-.025),concrete,.005)

def background():
    # Three-dimensional context at three distances, with actual roads/shore/terrain.
    aid={'industrial':'abandoned_tank_farm_03','urban':'urban_street_01','campus':'afrikaans_church_exterior','rural':'autumn_hilly_field','forest':'abandoned_pathway','river':'binnenalster','coast':'abandoned_slipway'}[CONTEXT]
    world=bpy.data.worlds.new('Library HDRI '+aid);world.use_nodes=True;s.world=world;n=world.node_tree.nodes;l=world.node_tree.links
    env=n.new('ShaderNodeTexEnvironment');env.image=bpy.data.images.load(str(AS/'ph/hdri'/(aid+'.hdr')))
    tc=n.new('ShaderNodeTexCoord');mp=n.new('ShaderNodeMapping');mp.inputs['Rotation'].default_value[2]=NUM*.61;l.new(tc.outputs['Generated'],mp.inputs[0]);l.new(mp.outputs[0],env.inputs[0]);l.new(env.outputs['Color'],n.get('Background').inputs['Color']);n.get('Background').inputs['Strength'].default_value=.45 if ARCH=='vault' else .7
    ground=mat('Ground110' if CONTEXT in ['rural','forest'] else 'Ground109',3.5)
    cube('Continuous outside ground',(-65,-45,-.25),(65,90,-.12),ground,0)
    exterior.append({'context':CONTEXT,'hdri':str(AS/'ph/hdri'/(aid+'.hdr')),'ground_extent_m':130,'modeled_background':True})
    if CONTEXT in ['river','coast']:
        water=simple('Physical water interface',(.035,.095,.10),.16);bn=water.node_tree.nodes.get('Principled BSDF');bn.inputs['Transmission Weight'].default_value=.7;bn.inputs['IOR'].default_value=1.333
        nt=water.node_tree;no=nt.nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=2.3;bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Distance'].default_value=.04;bp.inputs['Strength'].default_value=.25;nt.links.new(no.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs[0],bn.inputs['Normal'])
        mesh('Water surface',[(-70,D+2,-.06),(70,D+2,-.06),(70,85,-.06),(-70,85,-.06)],[(0,1,2,3)],water)
        cube('Opposite stone bank',(-65,D+20,-.4),(65,D+21,.28),mat('Rock058',3),.01)
        cube('Dry opposite shore',(-65,D+21,-.3),(65,90,.12),ground,.006)
    if CONTEXT in ['urban','industrial','campus']:
        road=mat('Asphalt033',3);cube('Service road',(-55,D+2,-.11),(55,D+8,-.07),road,0)
        cube('Opposite pavement',(-55,D+8,-.10),(55,D+10,.05),concrete,.005)
        palettes=['Plaster002','Bricks109A','Concrete047A','Bricks105','PaintedPlaster017']
        for j in range(6):
            x=(j-2.5)*10+NUM%3;yy=D+12+(j%2)*3;hh=R.uniform(4,8) if CONTEXT!='industrial' else R.uniform(3,5)
            mm=mat(palettes[(NUM+j)%len(palettes)],2.5)
            cube('Neighbour building',(x-4,yy,0),(x+4,yy+7,hh),mm,.015)
            cube('Neighbour foundation',(x-4.1,yy-.1,-.14),(x+4.1,yy+7.1,.10),concrete,.005)
            cube('Roof overhang',(x-4.15,yy-.15,hh),(x+4.15,yy+7.15,hh+.17),concrete,.01)
            for xx in [x-2.5,x,x+2.5]:
                for zz in [1.8,4.2] if hh>5 else [1.8]:
                    cube('Distant recessed dark window',(xx-.65,yy-.03,zz-.65),(xx+.65,yy-.01,zz+.65),dark,.003)
                    for dx in [-.69,0,.69]:cube('Distant window mullion',(xx+dx-.025,yy-.09,zz-.68),(xx+dx+.025,yy-.04,zz+.68),metal,.002)
            cube('Neighbour entry door',(x-3.7,yy-.04,.06),(x-2.7,yy-.01,2.3),wood,.003)
            if j in [1,4]:prop('exterior_aircon_unit',x+3.1,yy-.35,2.3,max_size=.85)
        for x in [-9,10]:prop('street_lamp_01',x,D+8.8,.05,max_size=4.5)
    else:
        # Low rural buildings and irregular vegetation, not a flat backdrop.
        for j in range(3):
            if CONTEXT=='forest' and j!=2:continue
            x=(j-1)*17+4;yy=D+23+j*5;mm=mat(['Plaster004','Bricks111A','Planks039'][j],2)
            cube('Distant rural outbuilding',(x-3,yy,0),(x+3,yy+5,2.6),mm,.01)
            cube('Rural stone foundation',(x-3.1,yy-.1,-.14),(x+3.1,yy+5.1,.18),concrete,.006)
            mesh('Pitched distant roof',[(x-3.25,yy-.25,2.6),(x,yy-.25,4),(x+3.25,yy-.25,2.6),(x-3.25,yy+5.25,2.6),(x,yy+5.25,4),(x+3.25,yy+5.25,2.6)],[(0,1,4,3),(1,2,5,4)],mat('RoofingTiles012A',2),.08)
            cube('Rural doorway',(x-.5,yy-.035,0),(x+.5,yy-.015,2.05),wood,.004)
            for dx in [-1.9,1.9]:
                cube('Rural window recess',(x+dx-.45,yy-.025,1.0),(x+dx+.45,yy-.015,1.95),dark,.003)
                for dd in [-.48,0,.48]:cube('Rural window frame',(x+dx+dd-.025,yy-.06,.98),(x+dx+dd+.025,yy-.03,1.98),wood,.002)
            mesh('Gable masonry',[(x-3,yy,2.6),(x+3,yy,2.6),(x,yy,4)],[(0,1,2)],mm,.1)
        for i in range(28 if CONTEXT=='forest' else 12):
            x=R.uniform(-22,22) if CONTEXT=='forest' else (-1 if i%2 else 1)*R.uniform(7,27);yy=R.uniform(D+24,D+42) if CONTEXT in ['river','coast'] else R.uniform(D+8,D+35)
            prop('tree_small_02',x,yy,.12 if CONTEXT in ['river','coast'] else -.10,max_size=R.uniform(4.5,7.0),yaw=R.uniform(0,360))
        for i in range(16):prop('wild_rooibos_bush',R.uniform(-16,16),D+R.uniform(23,30) if CONTEXT in ['river','coast'] else D+R.uniform(3,12),.12 if CONTEXT in ['river','coast'] else -.1,max_size=R.uniform(.6,1.3),yaw=R.uniform(0,360))
        if CONTEXT in ['rural','forest']:
            earth=mat('Ground106',2.4,(.55,.64,.40))
            for xx in [-18,18]:cube('Unpaved field edge',(xx-9,D+2,-.13),(xx+9,D+28,-.095),earth,.005)
            for x in range(-16,18,2):
                beam('Rural fence post',(x,D+9,-.1),(x,D+9,1.05),.08,.08,timber)
            for zz in [.4,.8]:beam('Rural fence rail',(-16,D+9,zz),(16,D+9,zz),.07,.07,timber)

OPEN={'yard','pier','canal','tower','pavilion','bridge','lean_to','tent'}
def architecture():
    background()
    cube('Foundation and floor',(-W/2,-1,-.14),(W/2,D,.005),floor,.006)
    isopen=ARCH in OPEN
    # Every built room has a real back opening or large door onto modeled surroundings.
    if not isopen and ARCH!='greenhouse':
        cube('Left exterior wall',(-W/2-.18,-.3,0),(-W/2,D+.18,H),wall,.008)
        cube('Right exterior wall',(W/2,-.3,0),(W/2+.18,D+.18,H),wall,.008)
        wx=W*.25;ww=W*.37;z0=.9;z1=min(H-.45,2.8)
        if ARCH in ['dock','garage','barn','courtyard','portal','arcade']:z0=0;z1=min(3.2,H-.25);ww=W*.36
        if ARCH=='clerestory':z0=1.85;z1=H-.25;wx=W*.16;ww=W*.54
        if ARCH=='service':z0=1.3;z1=2.35;ww=W*.29
        if ARCH=='baywindow':wx=W*.18;ww=W*.57;z0=.65;z1=2.8
        if ARCH=='panorama':wx=0;ww=W*.84;z0=.82;z1=H-.25
        cube('Rear wall left',(-W/2,D,0),(wx-ww/2,D+.18,H),wall,.005)
        cube('Rear wall right',(wx+ww/2,D,0),(W/2,D+.18,H),wall,.005)
        if z0: cube('Window breast',(wx-ww/2,D,0),(wx+ww/2,D+.18,z0),wall,.005)
        cube('Opening lintel',(wx-ww/2,D,z1),(wx+ww/2,D+.18,H),wall,.005)
        if z0:window_back(wx,ww,z0,z1)
        else:
            for xx in [wx-ww/2,wx+ww/2]:cube('Door jamb',(xx-.055,D-.06,0),(xx+.055,D+.21,z1+.06),metal,.005)
            cube('Exit pavement',(wx-ww/2,D-.02,-.05),(wx+ww/2,D+3,.002),concrete,.003)
        for x in [-W/2+.016,W/2-.016]:cube('Protective skirting',(x-.025,0,.02),(x+.025,D,.14),wood,.003)
    if ARCH=='greenhouse':
        for x in [-W/2,W/2]:
            for y in [0,D/3,2*D/3,D]:beam('Glazing column',(x,y,0),(x,y,H),.07,.07,metal)
            cube('Greenhouse knee wall',(x-.07,0,0),(x+.07,D,.40),concrete,.003)
            cube('Side glass',(x-.006,0,.40),(x+.006,D,H),glass,0)
        cube('End greenhouse glazing',(-W/2,D-.006,.4),(W/2,D+.006,H),glass,0)
        for x in [-W/2,0,W/2]:beam('Gable mullion',(x,D,.4),(x,D,H+(.9 if x==0 else 0)),.06,.06,metal)
    if ARCH=='vault':
        # Barrel vault with masonry thickness and transverse ribs.
        vv=[];ff=[]
        for yy in [-.4,D+.2]:
            for i in range(33):
                a=i*math.pi/32;vv.append((W/2*math.cos(a),yy,1.65+1.95*math.sin(a)))
        for i in range(32):ff.append((i,i+1,i+34,i+33))
        mesh('Masonry barrel vault',vv,ff,wall,.16)
        for yy in [1,4.2,7.4]:tube('Stone vault rib',[(W*.49*math.cos(i*math.pi/32),yy,1.64+1.90*math.sin(i*math.pi/32)) for i in range(33)],.065,concrete)
    elif ARCH in ['attic','loft','barn','cabin','greenhouse','pier_shed','vestibule']:
        eave=2.35 if ARCH in ['attic','loft'] else H;ridge=H if ARCH in ['attic','loft'] else H+.9
        roofmat=glass if ARCH=='greenhouse' else timber
        mesh('Pitched roof structure',[(-W/2-.2,-.6,eave),(0,-.6,ridge),(W/2+.2,-.6,eave),(-W/2-.2,D+.3,eave),(0,D+.3,ridge),(W/2+.2,D+.3,eave)],[(0,1,4,3),(1,2,5,4)],roofmat,.012 if ARCH=='greenhouse' else .11)
        if ridge>H:mesh('Closed rear gable',[(-W/2,D,H),(W/2,D,H),(0,D,ridge)],[(0,1,2)],glass if ARCH=='greenhouse' else wall,.012 if ARCH=='greenhouse' else .12)
        for yy in [.2,D*.33,D*.66,D-.15]:
            for x in [-W/2,W/2]:beam('Pitched roof rafter',(x,yy,eave-.06),(0,yy,ridge-.06),.10,.14,metal if ARCH=='greenhouse' else timber)
            if ARCH=='barn':beam('Barn tie beam',(-W/2,yy,eave-.2),(W/2,yy,eave-.2),.15,.2,timber)
    elif ARCH=='sawtooth':
        for yy in [0,3,6]:
            mesh('Sawtooth opaque roof',[(-W/2,yy,H), (W/2,yy,H),(W/2,yy+2.6,H+.65),(-W/2,yy+2.6,H+.65)],[(0,1,2,3)],metal,.08)
            cube('Northlight skylight',(-W/2,yy+2.60,H),(W/2,yy+2.62,H+.65),glass,0)
            cube('Weatherproof roof valley',(-W/2,yy+2.62,H),(W/2,yy+3,H+.06),metal,.001)
            beam('Northlight truss',(-W/2,yy,H-.12),(W/2,yy,H-.12),.12,.16,metal)
        area('Diffuse northlight',(0,D*.5,H+.5),(0,D*.5,0),700,(.81,.89,1),(W*.8,D*.7))
    elif ARCH=='tent':
        for x in [-W/2,W/2]:
            for y in [0,D]:beam('Tent pole',(x,y,0),(x,y,H-.9),.055,.055,metal)
        for y in [0,D]:beam('Tent central pole',(0,y,0),(0,y,H),.06,.06,metal)
        mesh('Canvas pitched canopy',[(-W/2-.4,-.4,H-.9),(0,-.4,H),(W/2+.4,-.4,H-.9),(-W/2-.4,D+.4,H-.9),(0,D+.4,H),(W/2+.4,D+.4,H-.9)],[(0,1,4,3),(1,2,5,4)],mat(WALL,1.1),.005)
        for x in [-W/2,W/2]:
            for y in [0,D]:tube('Guy rope',[(x,y,H-.9),(x*1.2,y+.6,.05)],.006,cloth)
    elif ARCH in ['pavilion','pier','tower','lean_to','bridge']:
        for x in [-W/2+.2,W/2-.2]:
            for yy in [0,D/2,D-.1]:beam('Shelter column',(x,yy,0),(x,yy,H),.15,.15,timber if ARCH!='bridge' else metal)
        if ARCH=='bridge':
            for x in [-W/2+.2,W/2-.2]:
                rail((x,0),(x,D))
                for yy in [0,D/2]:beam('Bridge truss diagonal',(x,yy,.1),(x,yy+D/2,H),.1,.14,metal)
        else:
            mesh('Shelter sloped roof',[(-W/2-.4,-.4,H),(W/2+.4,-.4,H+.25),(W/2+.4,D+.4,H+.25),(-W/2-.4,D+.4,H)],[(0,1,2,3)],mat('CorrugatedSteel009',2.2) if ARCH=='lean_to' else timber,.08)
        if ARCH in ['pier','tower']:rail((-W/2+.1,D-.2),(W/2-.1,D-.2))
    elif not isopen:
        cube('Ceiling',(-W/2,-.3,H),(W/2,D+.2,H+.14),mat('Plaster001',2),.004)
        if ARCH in ['steelbay','pipehall','dock','garage']:
            for yy in [1,D/2,D-1]:beam('Structural transverse beam',(-W/2,yy,H-.25),(W/2,yy,H-.25),.15,.3,metal)
    if ARCH=='yard':
        cube('Yard rear boundary',(-W/2,D,0),(W/2,D+.15,1.4),wall,.007)
        for x in [-W/2,W/2]:rail((x,0),(x,D),1.4)
    # Credible architectural services, rather than pristine featureless boxes.
    if not isopen and ARCH!='greenhouse':
        for y in [D*.28,D*.67]:
            lampz=(2.5 if ARCH in ['attic','loft'] else min(H-.18,3.4))
            cube('Ceiling light housing',(-.65,y-.12,lampz),(.65,y+.12,lampz+.07),metal,.008)
            diffuser=simple('Opal lamp diffuser '+str(y),(.8,.78,.7),.5);bs=diffuser.node_tree.nodes.get('Principled BSDF');bs.inputs['Emission Color'].default_value=(1,.90,.74,1);bs.inputs['Emission Strength'].default_value=2.5
            cube('Lamp opal face',(-.60,y-.105,lampz-.01),(.60,y+.105,lampz),diffuser,.003)
            area('Practical overhead',(0,y,lampz-.03),(0,y,0),260 if ARCH!='vault' else 100,(1,.88,.73),(1.2,.22))
        tube('Electrical surface conduit',[(-W/2+.04,.6,.3),(-W/2+.04,.6,2.8),(-W/2+.04,D-.3,2.8)],.009,metal)
    area('Front daylight',(0,-1,H*.75),(0,D*.5,1),450,(.82,.90,1),(W*.8,2.5))
    if not isopen:area('Window daylight',(W*.25,D+.35,2.1),(0,D*.4,.7),450,(.85,.93,1),(W*.35,1.8))
    # Ground transitions and drainage always join the building to the surroundings.
    cube('Front threshold apron',(-W/2-1,-2,-.11),(W/2+1,-.95,-.02),concrete,.006)
    for xx in [-W/2+.3,W/2-.3]:
        for yy in [1,D-1]:cube('Slab control joint',(xx-.004,yy-.8,.006),(xx+.004,yy+.8,.007),dark,0)
    structural.append({'architecture':ARCH,'dimensions_m':[W,D,H],'openings':'actual masonry gaps with framed glazing or door jambs','background':CONTEXT})

def pipes(x,y,n=3):
    for i in range(n):
        xx=x+i*.55;tube('Steel process pipe',[(xx,y,-.02),(xx,y,2.4),(xx+.2,y,2.65),(xx+.2,D+.1,2.65)],.07,steel)
        for zz in [.35,1.65]:cylinder('Pipe flange',(xx,y,zz),.11,.07,metal)
        # Valve stem and hand wheel mounted, not floating.
        tube('Valve stem',[(xx,y,1.1),(xx,y-.22,1.1)],.019,steel)
        pts=[(xx+.13*math.cos(a*math.tau/32),y-.22,1.1+.13*math.sin(a*math.tau/32)) for a in range(33)];tube('Valve wheel',pts,.012,metal)
        for a in [0,math.pi/2]:tube('Valve spoke',[(xx-.13*math.cos(a),y-.22,1.1-.13*math.sin(a)),(xx+.13*math.cos(a),y-.22,1.1+.13*math.sin(a))],.008,metal)

def lockers(x,y,n=5):
    for i in range(n):
        xx=x+i*.48;cube('Locker carcass',(xx-.23,y-.27,.10),(xx+.23,y+.27,1.88),metal,.009)
        cube('Locker inset door',(xx-.21,y-.284,.14),(xx+.21,y-.274,1.84),mat('Metal049A',1.3) if i==0 else metal,.004)
        tube('Locker pull',[(xx+.13,y-.30,.9),(xx+.13,y-.33,.9),(xx+.13,y-.33,1.08),(xx+.13,y-.30,1.08)],.008,steel)
        for zz in [1.55,1.60,1.65]:cube('Locker vent slot',(xx-.12,y-.286,zz),(xx+.12,y-.284,zz+.012),dark,0)

def build_contents():
    # Specific layouts, functional equipment and working circulation for each environment.
    b=D-1.25;left=-W*.27;right=W*.27
    if NAME=='carpentry':
        z=table(-1.4,D*.52,3.1,1.1,.88)
        for aid,x,y,sz in [('bench_vice_01',-2.4,D*.52-.35,.42),('hand_plane_no4',-1.1,D*.52,.29),('handsaw_wood',-.3,D*.52,.48),('wooden_hammer_01',-1.6,D*.52+.25,.31)]:prop(aid,x,y,z+.002,max_size=sz,flat=aid=='handsaw_wood')
        prop('drill_press_01',right,b,.01,max_size=1.65);prop('tool_cart',right,D*.45,.01,max_size=1.0)
        for i in range(9):cube('Stored hardwood plank',(-W/2+.25,b-1.8+i*.12,.15),(left+.2,b-1.72+i*.12,.22),wood,.002)
        shelf(left,b,2,items=['metal_toolbox','small_oil_can_01','cardboard_box_01'])
    elif NAME=='welding':
        z=table(-1.7,D*.53,2.6,1.2,.9,steel);prop('bench_vice_01',-2.4,D*.53-.36,z,max_size=.4)
        prop('portable_welding_cart',right,D*.43,.01,max_size=1.45);prop('propane_tank',right,b,.01,max_size=1.2)
        prop('metal_tool_chest',left,b,.01,max_size=1.5)
        for i in range(5):tube('Steel stock',[(left-.7,b-.4+i*.14,.25),(left+1.4,b-.4+i*.14,.25)],.05,metal)
        for xx in [right-.65,right+.7]:beam('Welding screen post',(xx,b-1.4,0),(xx,b-1.4,2.0),.04,.04,metal)
        mesh('Welding protective curtain',[(right-.65,b-1.4,.25),(right+.7,b-1.4,.25),(right+.7,b-1.4,1.98),(right-.65,b-1.4,1.98)],[(0,1,2,3)],mat('Fabric061',.8,(.25,.21,.13)),.003)
    elif NAME in ['electronics','metrology','hamradio','survey']:
        z=table(left,b,2.8,.95,.82);table(left-1,D*.54,.8,2.2,.82)
        kits={'electronics':['circuit_board','retro_multimeter','screwdrivers_02','classic_laptop'], 'metrology':['industrial_microscope','magnifying_glass_01','measuring_tape_01','binder_notebook'], 'hamradio':['vintage_radio_transceiver','retro_multimeter','vintage_spacecraft_instrument','binder_notebook'], 'survey':['seadogs_compass','binoculars','measuring_tape_01','clipboard']}[NAME]
        for i,aid in enumerate(kits):prop(aid,left-.95+i*.62,b,z+.003,max_size=[.42,.26,.30,.34][i],yaw=180 if aid=='classic_laptop' else 0)
        chair(left,b-.75,left,b,'metal_stool_01',.65)
        shelf(right,b,1.5,items=['cardboard_box_01','binder_notebook','metal_toolbox'])
        prop('drawer_cabinet' if NAME in ['electronics','metrology'] else 'painted_wooden_cabinet',right,D*.45,.01,max_size=1.15 if NAME in ['electronics','metrology'] else 1.3)
        if NAME=='survey':prop('wooden_military_crate',left,D*.36,.01,max_size=.85);prop('vintage_suitcase',right,D*.25,.01,max_size=.6)
    elif NAME=='pump':
        pipes(left,D*.65,4)
        for i in range(2):
            xx=right-.8+i*1.5;cube('Compressor foundation',(xx-.65,D*.5-.6,0),(xx+.65,D*.5+.6,.18),concrete,.012)
            prop('old_military_compressor',xx,D*.5,.18,max_size=1.2)
            tube('Air discharge pipe',[(xx,D*.5+.4,.55),(xx,D*.5+.75,.55),(xx,D*.5+.75,2.5),(xx,D-.2,2.5)],.045,steel)
        prop('power_box_01',right,b,.1,max_size=1.65)
    elif NAME=='generator':
        for x,y in [(left,D*.5),(right,D*.7)]:
            cube('Equipment foundation',(x-1,y-.9,0),(x+1,y+.9,.15),concrete,.01);prop('portable_generator',x,y,.15,max_size=1.4)
        prop('metal_jerrycan',left-.7,D*.3,0,max_size=.5);prop('metal_toolbox',left+.7,D*.5,.15,max_size=.45)
        pipes(right,D-.9,2)
    elif NAME=='loading':
        cube('Raised internal dock',(-W/2+.2,D*.64,0),(W/2-.3,D-.1,.75),concrete,.008)
        for xx in [left,right]:
            for j in range(2):prop('wooden_crate_02',xx,b-j*1.25,.75,max_size=1.05,yaw=5*j)
        prop('hand_truck',left,D*.4,.01,max_size=1.35);prop('cardboard_box_01',left+.6,D*.42,.01,max_size=.65)
        for i in range(4):cube('Dock access step',(right-.5,D*.64-.85+i*.2,i*.18),(right+.5,D*.64-.65+i*.2,(i+1)*.18),concrete,.005)
        rail((-W/2+.4,D*.64),(-1,D*.64),1.7)
    elif NAME=='paint':
        z=table(left,b,2.6,.85,.9,steel);prop('spray_paint_bottles',left,b,z,max_size=.6);prop('spray_paint_bottles_02',left-.8,b,z,max_size=.45)
        shelf(right,b,1.6,items=['cleaner_tin_01','oil_tin','lubricant_spray'])
        prop('industrial_storage_cart',right,D*.45,0,max_size=1.25)
        for i in range(6):cube('Color test sample',(-2.5+i*.3,D-.05,1.35),(-2.24+i*.3,D-.025,1.65),mat('Paper005',.4,[(.7,.3,.2),(.2,.45,.5),(.65,.6,.25)][i%3]),.001)
    elif NAME=='greenhouse':
        for xx in [left,right]:
            for j in range(3):
                yy=2+j*2.4;z=table(xx,yy,1.5,1.8,.85,metal)
                for dy in [-.5,.35]:
                    # Individual seed cells, not the scanned stack of upright empty trays.
                    for dx in [-.38,0,.38]:
                        vessel('Seed pot',xx+dx,yy+dy,z,.14,.16,mat('Concrete030',.5,(.23,.19,.15)) if dx==-.38 and dy==-.5 else concrete)
                        prop('fern_02' if j%2 else 'didelta_spinosa',xx+dx,yy+dy,z+.05,max_size=.32)
        prop('watering_can_metal_01',0,b,0,max_size=.45);prop('compost_bags',left,b,0,max_size=.85)
        tube('Irrigation header',[(-W/2+.15,.3,2.6),(-W/2+.15,D-.2,2.6),(W/2-.15,D-.2,2.6)],.022,metal)
    elif NAME=='barn':
        prop('wooden_ladder_02',left,b,0,max_size=2.3);prop('barrel_03',right,b,0,max_size=.95)
        prop('compost_bags',right,D*.48,0,max_size=1.1);prop('hand_truck',left,D*.42,0,max_size=1.25)
        z=table(left,b-1.4,2.3,.8,.84);prop('garden_gloves_01',left,b-1.4,z,max_size=.3);prop('hatchet',left+.7,b-1.4,z,max_size=.38,flat=True)
        for x in [right-.5,right+.3]:prop('wooden_crate_01',x,D*.7,0,max_size=.8)
        shelf(-W/2+.7,D*.62,1.3,items=['wooden_bucket_01','trowel_01','plastic_container'])
    elif NAME=='winecellar':
        for xx in [left,right]:
            for j in range(4):prop('wine_barrel_01',xx,1.8+j*1.9,.02,max_size=1.05,yaw=j*17)
        z=table(0,b,1.5,.7,.85);prop('wine_bottles_01',0,b,z,max_size=.5)
    elif NAME=='weaving':
        # Working wooden loom: beams, heddles, warp threads and cloth take-up roller.
        x=left;y=D*.55
        for dx in [-.9,.9]:
            for dy in [-.6,.6]:beam('Loom upright',(x+dx,y+dy,0),(x+dx,y+dy,1.8),.09,.09,wood)
        for zz in [.5,1.7]:beam('Loom cross member',(x-.9,y-.6,zz),(x+.9,y-.6,zz),.09,.1,wood)
        cylinder('Cloth beam',(x,y-.6,.7),.10,1.75,wood,(0,math.pi/2,0))
        for i in range(75):tube('Warp thread',[(x-.8+i*.022,y-.6,.76),(x-.8+i*.022,y+.6,1.32)],.001,cloth)
        mesh('Woven fabric panel',[(x-.8,y-.62,.74),(x+.8,y-.62,.74),(x+.8,y-.62,.22),(x-.8,y-.62,.22)],[(0,1,2,3)],mat('Fabric081C',.8),.002)
        prop('spinning_wheel_01',right,D*.53,0,max_size=1.2);chair(x,y-1.25,x,y,'wooden_stool_01',.55)
        shelf(right,b,1.5,items=['wicker_basket_01','wooden_bucket_01'])
    elif NAME=='bookbinding':
        z=table(left,D*.55,2.6,1.1,.85)
        for i in range(4):prop('binder_notebook',left-.8+i*.5,D*.55,z+i*.002,max_size=.30,flat=True,yaw=i*7)
        # Book press with threaded spindle and pressure plate.
        cube('Book press base',(left-.4,b-.3,.85),(left+.4,b+.3,.92),wood,.005);table(left,b,1.4,.8,.85)
        for xx in [left-.35,left+.35]:beam('Press column',(xx,b,.92),(xx,b,1.5),.055,.055,metal)
        beam('Press bridge',(left-.4,b,1.5),(left+.4,b,1.5),.09,.12,metal);cylinder('Press screw',(left,b,1.25),.025,.5,steel);cube('Pressure platen',(left-.3,b-.25,1.04),(left+.3,b+.25,1.10),wood)
        shelf(right,b,1.6,items=['binder_notebook','cardboard_box_01','decorative_book_set_01'])
    elif NAME=='candles':
        z=table(left,D*.55,2.5,1.0,.86);prop('pot_enamel_01',left-.7,D*.55,z,max_size=.4);prop('brass_candleholders',left+.4,D*.55,z,max_size=.45)
        for i in range(8):cylinder('Candle mould',(left-.8+(i%4)*.37,D*.55+.3+(i//4)*.2,z+.12),.05,.24,steel)
        shelf(right,b,1.8,items=['brass_candleholders','wooden_candlestick','cardboard_box_01']);prop('wooden_bucket_02',right,D*.4,0,max_size=.5)
    elif NAME=='basket':
        for xx,yy,aid in [(left,D*.5,'wicker_basket_01'),(right,D*.7,'wicker_basket_02'),(left+.8,b,'wicker_basket_02')]:prop(aid,xx,yy,0,max_size=.8)
        z=table(left,b,2,.8,.75);prop('wicker_basket_01',left,b,z,max_size=.65);prop('fish_knife',left+.65,b,z,max_size=.26,flat=True)
        prop('folding_wooden_stool',left,D*.35,0,max_size=.55)
        for i in range(25):tube('Bundled weaving reed',[(right-.3+i*.023,b,.02),(right-.2+i*.023,b+.15,1.9)],.005,wood)
    elif NAME=='brewery':
        for xx in [left,left+1.7]:
            cylinder('Fermentation vessel',(xx,D*.6,1.2),.6,1.7,steel);vessel('Tank top dished rim',xx,D*.6,2.05,.6,.12,steel)
            for a in [0,2.1,4.2]:beam('Tank support leg',(xx+.45*math.cos(a),D*.6+.45*math.sin(a),0),(xx+.45*math.cos(a),D*.6+.45*math.sin(a),.5),.06,.06,steel)
        pipes(right,b,3)
        for dx in [-.55,.55]:prop('wine_barrel_01',right+dx,D*.38,0,max_size=.95)
    elif NAME=='waterrefill':
        z=table(left,b,2.5,.8,.9,steel)
        for i in range(3):
            xx=left-.8+i*.8;prop('plastic_bottle_gallon',xx,b,z,max_size=.5);tube('Filling nozzle',[(xx,D-.2,1.8),(xx,b,1.8),(xx,b,1.55)],.015,steel)
        for xx in [right-.5,right+.3]:
            for yy in [D*.45,D*.6,D*.75]:prop('plastic_bottle_gallon',xx,yy,.01,max_size=.55)
        pipes(-W/2+.4,D*.6,2)
    elif NAME in ['roofdepot','stone','salvage']:
        if NAME=='roofdepot':
            for xx in [left,right]:
                for yy in [D*.45,D*.72]:
                    top=prop('wooden_crate_02',xx,yy,0,max_size=1.1)
                    tile=mat('RoofingTiles013A',.9)
                    for i in range(8):cube('Roof tile pallet',(xx-.48,yy-.4,top+i*.03),(xx+.48,yy+.4,top+.025+i*.03),tile,.004)
        elif NAME=='stone':
            for j,aid in enumerate(['Marble006','Marble021','Travertine009','Onyx013']):
                xx=left if j%2==0 else right;yy=3+j//2*3
                for dx in [-.6,.6]:beam('Stone A-frame',(xx+dx,yy-.45,0),(xx+dx,yy,1.65),.08,.08,metal);beam('Stone A-frame',(xx+dx,yy+.45,0),(xx+dx,yy,1.65),.08,.08,metal)
                o=cube('Stone sample slab',(xx-.85,yy-.15,.08),(xx+.85,yy-.09,1.75),mat(aid,1.8),.003);o.rotation_euler.x=math.radians(8)
        else:
            for xx,yy,aid,sz in [(left,b,'large_castle_door',2.4),(right,b,'rollershutter_window_02',1.8),(left,D*.45,'ornate_mirror_01',1.1),(right,D*.45,'wooden_crate_01',1.0)]:prop(aid,xx,yy,.01,max_size=sz)
        prop('hand_truck',0,D*.35,0,max_size=1.2)
    elif NAME=='tyre':
        prop('covered_car',left,D*.62,.01,max_size=4.4,yaw=0)
        for xx,yy in [(right,D*.45),(right+.5,D*.65),(right-.3,b)]:prop('old_tyre',xx,yy,.01,max_size=.72)
        prop('rusted_wheel_rim_01',right-.7,D*.5,0,max_size=.48);prop('tire_pump',right,D*.3,0,max_size=.65);prop('tool_cart',right,b,0,max_size=1.1)
    elif NAME=='roaddepot':
        for j in range(3):prop('concrete_road_barrier_02',left,2.5+j*1.5,0,max_size=1.8)
        prop('portable_generator',right,b,0,max_size=1.1);prop('hand_truck',right,D*.45,0,max_size=1.3)
        z=table(right,b-1.5,2,.75,.9);prop('sledgehammer_01',right,b-1.5,z,max_size=.7,flat=True)
    elif NAME in ['coastguard','angler']:
        z=table(left,b,2.5,.8,.85)
        for i,aid in enumerate(['vintage_radio_transceiver','seadogs_compass','binoculars'] if NAME=='coastguard' else ['fishermans_hat','fish_knife','seadogs_compass']):prop(aid,left-.7+i*.7,b,z,max_size=.35)
        chair(left,b-.8,left,b,'painted_wooden_chair_02',.9)
        top=prop('wooden_crate_01',right,b,0,max_size=.9)
        prop('life_jacket',right,b,top,max_size=.7);prop('lifebuoy',right,D*.5,.01,max_size=.75)
        if NAME=='angler':
            for i in range(5):tube('Stowed fishing rod',[(left-.7+i*.2,D*.4,.01),(left-.55+i*.2,D*.4,2.3)],.008,wood)
            prop('wooden_bucket_02',left,D*.4,0,max_size=.4)
    elif NAME in ['ferry','canal','footbridge']:
        if NAME=='canal':
            rail((-W/2+.2,0),(-W/2+.2,D));pipes(left,b,2);prop('utility_box_01',right,b,0,max_size=1.3)
            cube('Lock gate pier',(right,D*.45,0),(right+.7,D*.45+.7,1.8),concrete,.008)
        else:
            prop('painted_wooden_bench',left,D*.5,0,max_size=1.8,yaw=90);prop('painted_wooden_bench',right,D*.7,0,max_size=1.8,yaw=-90)
        prop('lifebuoy',left,b,.05,max_size=.75);prop('lateral_sea_marker',W/2+1,D+2,-.1,max_size=2.2)
    elif NAME in ['campsite','picnic','chess']:
        if NAME=='chess':
            for xx,yy in [(left,D*.5),(right,D*.7)]:
                z=table(xx,yy,1.0,1.0,.74);prop('chess_set',xx,yy,z,max_size=.48);chair(xx,yy-.85,xx,yy);chair(xx,yy+.85,xx,yy)
        else:
            prop('wooden_picnic_table',left,D*.55,0,max_size=2.4)
            prop('wooden_crate_01',right,b,0,max_size=.85);prop('metal_jerrycan',right+.7,b,0,max_size=.5)
            if NAME=='campsite':prop('stone_fire_pit',W/2+2,D*.6,0,max_size=1.3)
        prop('metal_trash_can',right,D*.28,0,max_size=.7)
    elif NAME=='lookout':
        for x in [-W/2+.1,W/2-.1]:rail((x,0),(x,D))
        z=table(left,b,1.8,.7,.92);prop('binoculars',left,b,z,max_size=.27);prop('vintage_radio_transceiver',left+.6,b,z,max_size=.36)
        prop('portable_searchlight',right,D*.55,0,max_size=.85);prop('metal_stool_02',left,b-.7,0,max_size=.62)
    elif NAME=='recycling':
        for i in range(5):
            xx=-W*.35+i*W*.175;prop('metal_trash_can',xx,D*.65,0,max_size=1.1)
            board('bin_'+str(i),xx,D*.65-.38,.65,.4,.22,'分类名称',primary=False)
        prop('plastic_crate_01',left,D*.4,0,max_size=.7);prop('cardboard_box_01',right,D*.35,0,max_size=.7);prop('trashbag',right+.7,D*.4,0,max_size=.5)
    elif NAME=='restroom':
        z=table(left,b,2.5,.7,.86,mat('Marble014',1.5))
        for xx in [left-.6,left+.6]:
            vessel('Wash basin',xx,b,z,.25,.12,mat('Tiles140',1));tube('Tap',[(xx,b+.24,z),(xx,b+.24,z+.38),(xx,b,z+.38)],.018,steel)
        for xx in [right-.5,right+.5]:
            cube('Toilet cubicle partition',(xx,D*.5,0),(xx+.035,D-.05,2.25),mat('Wood051',1.3),.003)
        cube('Cubicle door',(right-.45,D*.5-.03,.15),(right+.45,D*.5,2.2),wood,.005)
        prop('WetFloorSign_01',0,D*.35,0,max_size=.65);prop('metal_trash_can',left-1,D*.6,0,max_size=.5)
    elif NAME=='fireequipment':
        shelf(left,b,2.2,items=['korean_fire_extinguisher_01','metal_toolbox','signal_flashlight'])
        for i in range(4):prop('korean_fire_extinguisher_01',right-.6+i*.42,D*.55,0,max_size=.65)
        for j in range(3):
            pts=[(right+.35*math.cos(i*.17),b-.3+j*.15,1.1+.35*math.sin(i*.17)) for i in range(75)];tube('Coiled fire hose',pts,.024,cloth)
        z=table(left,D*.45,2.2,.8,.88);prop('bolt_cutters_01',left,D*.45,z,max_size=.65,flat=True)
    elif NAME=='security':
        for xx in [-.9,.9]:cube('Inspection portal upright',(xx-.09,D*.48,.01),(xx+.09,D*.48+.35,2.3),metal,.01)
        cube('Inspection portal header',(-.99,D*.48,2.3),(.99,D*.48+.35,2.5),metal,.01)
        z=table(left,D*.52,2.2,.85,.82,steel);prop('plastic_crate_02',left,D*.52,z,max_size=.6)
        prop('vintage_suitcase',right,D*.42,0,max_size=.65);prop('metal_detector',left,b,.01,max_size=1.1)
        rail((right,1),(right,D*.38));prop('security_camera_01',-W/2+.3,D*.6,2.65,max_size=.35)
    elif NAME=='polling':
        z=table(left,D*.45,2.4,.8,.76);prop('binder_notebook',left,D*.45,z,max_size=.32,flat=True);prop('stationery_supplies',left+.7,D*.45,z,max_size=.22)
        chair(left,D*.45+.75,left,D*.45)
        for xx in [right-.5,right+.7]:
            table(xx,b,.95,.7,1.0)
            for dx in [-.47,.47]:cube('Privacy booth side',(xx+dx-.012,b-.35,1),(xx+dx+.012,b+.35,1.72),paper,.002)
            cube('Privacy booth back',(xx-.48,b+.34,1),(xx+.48,b+.36,1.72),paper,.002)
        cube('Ballot box',(right-.35,D*.4-.3,0),(right+.35,D*.4+.3,.9),wood,.006)
        cube('Ballot slot',(right-.15,D*.4-.012,.901),(right+.15,D*.4+.012,.903),dark,0)
    elif NAME=='locker':
        lockers(left-1,b,5);lockers(right-.6,b,3)
        table(0,D*.5,3,.5,.45)
        for i,aid in enumerate(['baseball_01','football','american_football']):prop(aid,-.8+i*.7,D*.5,.45,max_size=.23)
        prop('baseball_bat',right,D*.4,0,max_size=.9);prop('plastic_crate_02',left,D*.35,0,max_size=.6)
    elif NAME=='darts':
        prop('dartboard',left,D-.18,1.25,max_size=.52)
        # Oche line on real timber floor; clear throwing lane.
        cube('Throwing line',(left-1,D-2.55,.007),(left+1,D-2.50,.01),wood,.001)
        z=table(right,D*.48,1.1,.65,1.03);prop('metal_jug',right,D*.48,z,max_size=.23)
        prop('bar_chair_round_01',right-.7,D*.42,0,max_size=.95);shelf(right,b,1.4,items=['wooden_bowl_01','cardboard_box_01'])
    elif NAME=='retroarcade':
        for xx,yy in [(left,b),(right,D*.65)]:
            z=table(xx,yy,1.5,.7,.62);prop('Television_01',xx,yy,z,max_size=.6);prop('gaming_console',xx-.4,yy-.25,z,max_size=.26);prop('gamepad',xx+.4,yy-.25,z,max_size=.16)
            chair(xx,yy-1.25,xx,yy,'modern_arm_chair_01',.95)
        shelf(left,D*.45,1.2,items=['cassette_player','gamepad','cardboard_box_01'])
    elif NAME=='livingroom':
        prop('sofa_03',left,D*.55,0,max_size=2.3,yaw=90)
        z=prop('modern_coffee_table_01',0,D*.55,0,max_size=1.2);prop('tea_set_01',0,D*.55,z,max_size=.4)
        z=table(right,D*.55,1.4,.6,.5);prop('television_02',right,D*.55,z,max_size=.8,yaw=-90)
        prop('potted_plant_01',right,b,0,max_size=1.1);prop('vintage_cabinet_01',left,b,0,max_size=1.6)
    elif NAME=='playroom':
        for xx,yy in [(left,D*.5),(right,D*.68)]:
            z=table(xx,yy,1.4,.9,.52);prop('rubber_duck_toy',xx,yy,z,max_size=.13);chair(xx,yy-.65,xx,yy,'SchoolChair_01',.65)
        shelf(left,b,2,items=['rubber_duck_toy','wooden_bowl_01','binder_notebook']);prop('dirty_football',right,D*.35,0,max_size=.23)
    elif NAME=='attic':
        for xx,yy,aid,sz in [(left,b,'treasure_chest',1),(right,b,'old_bed_frame',1.9),(left,D*.5,'vintage_suitcase',.8),(right,D*.5,'wooden_military_crate',.9),(left-.7,D*.3,'wooden_ladder',1.9)]:prop(aid,xx,yy,0,max_size=sz)
        shelf(right,D*.7,1.5,items=['cardboard_box_01','vintage_suitcase','decorative_book_set_01'])
    elif NAME=='bootroom':
        for xx in [left,right]:
            table(xx,D*.6,.5,3,.46)
            for yy in [D*.45,D*.65,D*.8]:prop('rubber_boots',xx,yy,.01,max_size=.44)
            for yy in [D*.4,D*.55,D*.7,D*.85]:tube('Coat peg',[(xx*1.75,yy,1.8),(xx*1.75-.12*(1 if xx>0 else -1),yy,1.85)],.012,metal)
        prop('vintage_suitcase',left,b,0,max_size=.7)
    elif NAME=='relieftent':
        for xx in [left,right]:
            shelf(xx,b,2,items=['medical_box','plastic_bottle_gallon','long_life_food'])
            for yy in [D*.45,D*.6]:prop('wooden_crate_02',xx,yy,0,max_size=.85)
        z=table(0,D*.4,2,.8,.78);prop('clipboard',0,D*.4,z,max_size=.3,flat=True)
    elif NAME=='payphone':
        for xx in [left,right]:
            cube('Telephone alcove partition',(xx-.7,D*.65,0),(xx-.64,D-.1,2.5),wall,.005)
            prop('korean_public_payphone_01',xx,b,1.05,max_size=.8)
            cube('Payphone shelf',(xx-.45,b-.4,.98),(xx+.45,b+.1,1.03),steel,.003)
        prop('painted_wooden_bench',0,D*.35,0,max_size=1.6)
    elif NAME=='chemistry':
        for xx in [left,right]:
            z=table(xx,D*.60,1.5,2.3,.9,steel);prop('chemistry_set',xx,D*.6,z,max_size=.65);prop('bunsen_burner',xx,D*.6-.7,z,max_size=.25)
        shelf(left,b,1.7,items=['plastic_container','medical_box','long_life_food'])
        prop('industrial_microscope',right,D*.65,.9,max_size=.42)
    elif NAME=='janitor':
        shelf(left,b,1.8,items=['bleach_bottle','all_purpose_cleaner','multi_cleaner_bottle','drain_cleaner'])
        prop('plastic_broom',right,b,0,max_size=1.4);prop('wooden_bucket_01',right,D*.6,0,max_size=.45);prop('WetFloorSign_01',0,D*.4,0,max_size=.65)
        z=table(left,D*.5,1.2,.7,.6,steel);vessel('Utility slop sink',left,D*.5,z,.35,.2,steel);tube('Sink faucet',[(left,D*.5+.35,z),(left,D*.5+.35,z+.6),(left,D*.5,z+.6)],.018,steel)
    elif NAME=='substation':
        for xx in [left,right]:
            cube('Electrical equipment plinth',(xx-.8,D*.6-.6,0),(xx+.8,D*.6+.6,.18),concrete,.008)
            prop('power_box_01' if xx<0 else 'utility_box_02',xx,D*.6,.18,max_size=1.8)
        pipes(left,b,3);prop('metal_toolbox',right,D*.3,0,max_size=.5)
    else:raise RuntimeError(NAME)
    # Primary notice belongs to the architecture; exterior cases have grounded posts.
    # Sign on the opaque left rear bay, with an unobstructed approach.
    primary_x=-W*.24;primary_y=D-.055;primary_z=2.55 if H>=3.8 else 2.35
    if NAME in ['greenhouse','coastguard']:primary_x=0;primary_y=D*.79;primary_z=2.30
    if NAME=='attic':primary_z=1.9
    if NAME in ['loading','locker']:primary_z=2.75
    if NAME in ['pump','brewery','salvage','substation']:primary_z=3.25
    if NAME=='retroarcade':primary_z=2.65
    if NAME=='pump':primary_x=1.45;primary_z=3.4
    if NAME=='canal':primary_x=0;primary_z=2.55
    if NAME=='payphone':primary_z=3.0
    freestanding=ARCH in OPEN
    board('main',primary_x,primary_y,primary_z,min(2.15,W*.30),.85,stand=freestanding)
    if NAME in ['greenhouse','coastguard']:
        for dx in [-.65,.65]:tube('Notice suspension',[(primary_x+dx,primary_y,primary_z+.45),(primary_x+dx,primary_y,H+.9*(1-abs(dx)/(W/2)) if NAME=='greenhouse' else H-.03)],.004,metal)
    # Smaller task card on the left wall; no intrusive generic standing billboard.
    if ARCH not in OPEN and NAME not in ['greenhouse','winecellar','attic']:
        board('daily',-W/2+.03,D*.52,1.7,1.0,.64,'当日安排与补充说明',yaw=90,primary=False,medium='handwritten removable notice')

def enrich():
    """Purpose-specific joinery, architectural articulation and supported small items."""
    left=-W*.27;right=W*.27;b=D-1.25
    # Different circulation shapes: passage, alcoves, loft, split bay, colonnade.
    if ARCH in ['corner','service','clerestory']:
        cx=-W/2+.32
        for yy in [D*.3,D*.5,D*.7]:
            cube('Wall-side base cabinet',(cx-.24,yy-.52,.08),(cx+.24,yy+.52,.79),wood,.005)
            cube('Wall-side worktop',(cx-.28,yy-.54,.79),(cx+.31,yy+.54,.83),steel,.003)
            tube('Cabinet edge pull',[(cx+.255,yy-.25,.63),(cx+.28,yy-.25,.63),(cx+.28,yy+.25,.63)],.007,metal)
        if NAME in ['electronics','chemistry','waterrefill']:
            for yy in [D*.40,D*.65]:
                cube('Wall cabinet',(cx-.24,yy-.52,1.65),(cx+.12,yy+.52,2.35),wood,.005)
                cube('Cabinet glazed door',(cx+.12,yy-.49,1.69),(cx+.13,yy+.49,2.31),glass,0)
    if ARCH in ['alcove','hall','portal','partition']:
        for yy in [D*.34,D*.7]:
            cube('Side pier',(-W/2,yy-.16,0),(-W/2+.35,yy+.16,H),wall,.008)
            cube('Opposite side pier',(W/2-.35,yy-.16,0),(W/2,yy+.16,H),wall,.008)
        if ARCH=='hall':
            beam('Hall crossbeam',(-W/2,D*.34,H-.22),(W/2,D*.34,H-.22),.25,.3,timber)
            for xx in [-1.3,0,1.3]:prop('painted_wooden_chair_01',xx,1.6,0,max_size=.86,yaw=180)
        if ARCH=='portal':
            cube('Inspection desk carcass',(right-.6,D*.72-.4,0),(right+.6,D*.72+.4,1.05),wood,.005)
            prop('classic_laptop',right,D*.72,1.05,max_size=.36,yaw=180)
            board('entrance_procedure',right,D*.72-.405,.65,1.0,.58,ROLE,primary=True)
    if ARCH=='courtyard':
        ceiling=bpy.data.objects.get('Ceiling')
        if ceiling:bpy.data.objects.remove(ceiling,do_unlink=True)
        for ob in list(s.objects):
            if ob.name.startswith(('Ceiling light housing','Lamp opal face','Practical overhead')):bpy.data.objects.remove(ob,do_unlink=True)
        for xx in [-W/2+.18,W/2-.18]:
            for yy in [1,D*.5,D-.3]:beam('Courtyard arcade post',(xx,yy,0),(xx,yy,H),.18,.18,timber)
            cube('Courtyard side canopy',(xx-.8,-.2,H),(xx+.8,D+.2,H+.12),timber,.005)
    elif ARCH not in OPEN and ARCH!='greenhouse':
        for ob in list(s.objects):
            if not ob.name.startswith('Ceiling light housing'):continue
            for dx in [-.45,.45]:
                x=ob.location.x+dx;y=ob.location.y;z=ob.location.z+.035
                roofz=H
                if ARCH in ['attic','loft']:roofz=H-(H-2.35)*abs(x)/(W/2)
                elif ARCH in ['barn','cabin','pier_shed','vestibule']:roofz=H+.9*(1-abs(x)/(W/2))
                elif ARCH=='vault':roofz=1.65+1.95*math.sqrt(max(0,1-(x/(W/2))**2))
                if roofz>z+.015:tube('Luminaire suspension rod',[(x,y,z),(x,y,roofz)],.004,metal)
    if ARCH=='loft':
        for xx in [-W/2+.15,W/2-.15]:beam('Loft knee beam',(xx,0,1.9),(xx,D,1.9),.14,.14,timber)
        prop('wooden_ladder',W/2-.6,D*.34,0,max_size=2.1)
    if ARCH=='baywindow':
        # Curtain folds at the actual rear opening, with rod and suspended rings.
        textile=mat('Fabric083',.6)
        tube('Curtain rod',[(-W*.12,D-.17,2.88),(W*.48,D-.17,2.88)],.016,metal)
        for xx in [-W*.10,W*.45]:
            vv=[];ff=[]
            for i in range(25):
                x=xx+(i/24-.5)*.6;y=D-.18-.045*math.sin(i*math.pi/3);vv.extend([(x,y,.4),(x,y,2.82)])
            for i in range(24):ff.append((2*i,2*i+2,2*i+3,2*i+1))
            mesh('Hanging linen curtain',vv,ff,textile,.001)
        cube('Window seat',(-W*.1,D-.65,0),(W*.46,D-.1,.44),wood,.005)
        prop('throw_pillows_01',W*.1,D-.4,.44,max_size=.55)
    if NAME in ['carpentry','welding','barn','paint','fireequipment','roaddepot']:
        for i in range(5):
            yy=1.4+i*.24
            beam('Wall tool hook',(-W/2+.06,yy,1.65),(-W/2+.19,yy,1.65),.015,.015,metal)
        for aid,yy,sz in [('wooden_broom',2.0,1.2),('rusted_spade_01',2.8,1.1)]:
            if NAME in ['barn','roaddepot']:prop(aid,-W/2+.35,yy,0,max_size=sz,yaw=90)
        prop('metal_toolbox',left,D*.27,0,max_size=.48)
        if NAME=='carpentry':
            for i in range(7):beam('Vertically stacked lumber',(W/2-.45-i*.07,D*.78,0),(W/2-.22-i*.07,D*.78,2.45),.05,.10,wood)
        if NAME=='welding':
            for i in range(4):beam('Fabrication stock on bench',(-2.4,D*.53-.25+i*.18,.91),(-.9,D*.53-.25+i*.18,.91),.03,.05,metal)
    if NAME=='metrology':
        # Separate glazed instrument booth, useful depth and functional zoning.
        for yy in [D*.3,D*.7]:beam('Instrument enclosure post',(right+.6,yy,0),(right+.6,yy,2.5),.04,.04,metal)
        cube('Instrument booth glazing',(right+.59,D*.3,.9),(right+.61,D*.7,2.5),glass,0)
    if NAME in ['electronics','hamradio']:
        # Pegboard for circuit diagrams; physical perforations and restrained wiring.
        for i in range(5):tube('Workbench cable',[(left-.9+i*.2,b,.81),(left-.9+i*.2,b-.35,.74),(left-.8+i*.2,b-.4,.30)],.004,dark)
        prop('portable_cassette_player',left-1,D*.54,.83,max_size=.22)
    if NAME=='greenhouse':
        soil=mat('Ground106',.45)
        for xx in [left,right]:
            for j in range(3):
                yy=2+j*2.4
                for dy in [-.5,.35]:
                    for dx in [-.38,0,.38]:cylinder('Potting soil surface',(xx+dx,yy+dy,.98),.12,.015,soil)
        for yy in [2.2,5,7.8]:beam('Greenhouse central purlin',(0,yy,H+.9),(0,min(yy+2.8,D),H+.9),.045,.045,metal)
    if NAME=='brewery':
        for xx in [left,left+1.7]:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=(xx,D*.6,2.05));o=bpy.context.object;o.name='Tank domed lid';o.scale=(.60,.60,.22);o.data.materials.append(steel)
            tube('Tank transfer pipe',[(xx,D*.6-.6,.65),(xx,D*.6-.85,.65),(xx,D*.6-.85,.25),(xx+1,D*.6-.85,.25)],.04,steel)
            for zz in [.5,1.95]:tube('Tank rolled seam',[(xx+.603*math.cos(i*math.tau/64),D*.6+.603*math.sin(i*math.tau/64),zz) for i in range(65)],.008,steel)
        prop('garden_hose_wall_mounted_01',right,b,1.0,max_size=.6)
    if NAME=='salvage':
        for xx in [left-.6,left+.6]:
            beam('Salvaged door storage brace',(xx,b+.05,1.6),(xx,b+.85,.02),.075,.075,timber)
            beam('Door rack ground rail',(xx,b-.12,.04),(xx,b+.85,.04),.075,.075,timber)
    if NAME=='angler':
        for xx in [left-.85,left+.3]:
            beam('Rod rack upright',(xx,D*.4,.02),(xx,D*.4,1.65),.04,.04,wood)
            beam('Rod rack foot',(xx,D*.4-.25,.02),(xx,D*.4+.25,.02),.045,.045,wood)
        for zz in [.2,1.5]:beam('Rod rack cross rail',(left-.9,D*.4+.02,zz),(left+.35,D*.4+.02,zz),.04,.04,wood)
    if NAME in ['ferry','footbridge','canal','angler','coastguard']:
        for xx in [-W/2+.25,W/2-.25]:
            cylinder('Mooring bollard',(xx,D-.5,.32),.09,.64,metal)
            tube('Mooring crossbar',[(xx-.17,D-.5,.53),(xx+.17,D-.5,.53)],.035,metal)
        # Replace church-style source pews with outdoor slatted seats, keeping clear passage.
        if NAME in ['ferry','footbridge']:
            for ob in list(s.objects):
                if ob.name.startswith('painted_wooden_bench'):bpy.data.objects.remove(ob,do_unlink=True)
            for xx,yy in [(left,D*.5),(right,D*.7)]:
                for dy in [-.7,.7]:
                    cube('Bench cast leg',(xx-.22,yy+dy-.04,0),(xx+.22,yy+dy+.04,.43),metal,.006)
                for i in range(4):cube('Bench seat slat',(xx-.24+i*.12,yy-.9,.43),(xx-.135+i*.12,yy+.9,.47),timber,.005)
                backx=xx+(.26 if xx>0 else -.26)
                for dy in [-.75,.75]:beam('Bench back support',(backx,yy+dy,.2),(backx,yy+dy,.95),.035,.035,metal)
                for zz in [.64,.81]:cube('Bench back slat',(backx-.025,yy-.9,zz),(backx+.025,yy+.9,zz+.13),timber,.005)
        if NAME=='footbridge':
            cube('Bridge deck to opposite landing',(-W/2,D,-.14),(W/2,D+21,.005),floor,.005)
            for xx in [-W/2+.2,W/2-.2]:
                rail((xx,D),(xx,D+21))
                for yy in [D,D+7,D+14,D+21]:beam('Bridge extension upright',(xx,yy,-.1),(xx,yy,H),.13,.13,metal)
                for yy in [D,D+7,D+14]:
                    beam('Through-truss top chord',(xx,yy,H),(xx,yy+7,H),.13,.13,metal)
                    beam('Through-truss diagonal',(xx,yy,.12),(xx,yy+7,H),.10,.13,metal)
            cube('Bridge shore landing',(-W/2-.2,D+20.9,-.1),(W/2+.2,D+23,.12),concrete,.005)
        if NAME=='canal':
            gatewood=mat('WoodFloor041',2.2,(.55,.50,.43))
            for xx in [-W/2,W/2]:cube('Lock chamber side wall',(xx-.4,D,-.7),(xx+.4,D+21,.40),concrete,.007)
            cube('Lock gate leaf',(-W/2,D+3,-.55),(W/2,D+3.16,.95),gatewood,.006)
            for zz in [-.2,.65]:beam('Lock gate stiffener',(-W/2,D+2.95,zz),(W/2,D+2.95,zz),.12,.15,metal)
            tube('Gate control wheel',[(right+.35+.24*math.cos(i*math.tau/48),D*.45+.35,1.96+.24*math.sin(i*math.tau/48)) for i in range(49)],.02,metal)
            for a in [0,math.pi/2]:tube('Control wheel spoke',[(right+.35-.24*math.cos(a),D*.45+.35,1.96-.24*math.sin(a)),(right+.35+.24*math.cos(a),D*.45+.35,1.96+.24*math.sin(a))],.012,metal)
            beam('Gate control pedestal',(right+.35,D*.45+.35,1.8),(right+.35,D*.45+.35,1.96),.065,.065,metal)
    if NAME=='lookout':
        prop('wooden_military_crate',right,b,0,max_size=.8)
        for xx in [-W/2+.2,W/2-.2]:beam('Platform corner brace',(xx,.1,.1),(xx,1.1,1.2),.08,.08,timber)
    if NAME in ['campsite','picnic']:
        prop('wooden_picnic_table',right,D*.65,0,max_size=2.2)
        if NAME=='picnic':
            prop('metal_trash_can',-W/2+.5,D-.6,0,max_size=.65)
            cube('Roadside paving strip',(-W/2,D+1,-.04),(W/2,D+3,.01),mat('Tiles133A',1.8),.003)
    if NAME in ['tyre','loading','fireequipment','substation']:
        for i in range(5):cube('Floor bay marking',(right-1+i*.42,D*.30,.007),(right-.75+i*.42,D*.30+.045,.009),mat('PaintedPlaster017',.6,(.72,.56,.15)) if i==0 else wood,.001)
    if NAME=='locker':
        for i in range(8):board('locker_'+str(i),(-W*.27-1+i*.48) if i<5 else (W*.27-.6+(i-5)*.48),b-.287,1.65,.17,.09,'队员姓名',primary=False)
    if NAME=='attic':
        for xx,yy in [(left,D*.4),(right,D*.7),(left+.8,b)]:
            zz=prop('cardboard_box_01',xx,yy,0,max_size=.65);prop('cardboard_box_01',xx+.03,yy+.02,zz,max_size=.53,yaw=10)
        for yy in [2.0,D*.55]:beam('Attic tie beam',(-W/2,yy,2.4),(W/2,yy,2.4),.12,.16,timber)
    if NAME=='playroom':
        cube('Low toy storage',(-W/2+.2,D*.32-.7,0),(-W/2+1.0,D*.32+.7,.5),wood,.01)
        for xx,yy in [(0,2),(1,3.5),(-.5,4.5)]:cube('Foam activity mat',(xx-.7,yy-.5,.012),(xx+.7,yy+.5,.035),mat('Fabric086',.8),.012)
    if NAME=='payphone':
        for xx in [left,right]:board('phone_'+str(xx),xx,b-.05,2.25,.7,.4,'电话拨打说明',primary=False)
    if NAME=='restroom':
        for xx in [left-.6,left+.6]:
            cube('Mirror frame',(xx-.33,D-.07,1.25),(xx+.33,D-.03,2.08),metal,.003)
            mirror=simple('Silvered mirror',(.8,.82,.83),.04,1);cube('Mirror glass',(xx-.30,D-.075,1.28),(xx+.30,D-.071,2.05),mirror,.001)
    if NAME=='bookbinding':prop('wooden_bookshelf_worn',-W/2+.45,D*.32,0,max_size=1.6,yaw=90)

architecture();build_contents();enrich()
# Camera stays within the usable entrance aisle; gentle lateral translation only.
cam=bpy.data.objects.new('Review camera',bpy.data.cameras.new('Review camera'));s.collection.objects.link(cam);s.camera=cam
cam.data.lens=27 if W<=7 else 28;cam.data.sensor_width=36;cam.data.clip_start=.05;cam.data.clip_end=250;cam.rotation_mode='QUATERNION'
cx=((-1 if NUM%2==0 else 1)*W*.30);cy=-.7 if ARCH in OPEN or ARCH in ['dock','garage','steelbay'] else .25
cam.data.lens=25 if ARCH not in OPEN else 28
if ARCH=='vault':cx=0;cy=.1
track=[]
for f in range(1,82):
    t=(f-1)/80;t=t*t*(3-2*t);p=Vector((cx+.32*t,cy+.25*t,1.65-.025*t));target=Vector((.05,D*.6,1.45))
    cam.location=p;cam.rotation_quaternion=(target-p).to_track_quat('-Z','Y');cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f)
    track.append({'frame':f,'position':list(p),'target':list(target)})
projections=[]
for f in range(1,82):
    s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    for rec in slots:
        ob=bpy.data.objects[rec['object_name']];coords=[ob.matrix_world@v.co for v in ob.data.vertices];uvs=[world_to_camera_view(s,cam,p) for p in coords];visible=0
        for u in [.15,.5,.85]:
            for v in [.15,.5,.85]:
                pt=coords[0].lerp(coords[1],u).lerp(coords[3].lerp(coords[2],u),v);direction=pt-cam.location
                hit,loc,normal,face,obj,_=s.ray_cast(dg,cam.location,direction.normalized(),distance=direction.length+.005);uv=world_to_camera_view(s,cam,pt)
                visible+=int(hit and obj.original==ob and 0<uv.x<1 and 0<uv.y<1 and uv.z>0)
        projections.append({'frame':f,'slot':rec['id'],'primary':rec['primary'],'visible_fraction':visible/9,'corners_px':[[p.x*576,(1-p.y)*320] for p in uvs],'width_px':(max(p.x for p in uvs)-min(p.x for p in uvs))*576,'height_px':(max(p.y for p in uvs)-min(p.y for p in uvs))*320})
qa={'passed':all(any(p['primary'] and p['visible_fraction']>=.88 and p['width_px']>=65 and p['height_px']>=30 for p in projections if p['frame']==f) for f in range(1,82)),'criteria':'All 81 camera frames: at least one primary carrier >=8/9 ray samples visible, >=65x30 pixels.','checked_frames':81}
s.frame_set(41);bpy.context.view_layer.update()
for im in bpy.data.images:
    if im.filepath:im.filepath=bpy.path.abspath(im.filepath,library=im.library)
bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
sources=[im.filepath for im in bpy.data.images if im.source=='FILE']
assert all(Path(p).resolve().is_relative_to(AS) and Path(p).is_file() for p in sources),[p for p in sources if not Path(p).is_file()]
bpy.ops.file.pack_all();bpy.context.preferences.filepaths.use_relative_paths=False;bpy.context.preferences.filepaths.save_version=0
s.render.filepath=str(OUT/'preview_0041.png');bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(NAME+'.blend')),compress=True,relative_remap=False)
manifest={'id':'diverse50_'+NAME,'label':LABEL,'architecture':ARCH,'objects':len(s.objects),'assets':assets,'materials':materials,'image_sources':sources,'text_slots':slots,'camera':track,'exterior':exterior,'structural':structural,'chair_checks':chair_checks,'library_only':True,'resolution':[576,320],'fps':16,'timeline_frames':81,'preview_only':True,'full_render_enabled':False,'visibility_qa_passed':qa['passed'],'layout_source':'independent diverse50 recipe; no reused hardware storefront recipe'}
for file,data in [('manifest.json',manifest),('text_slots.json',slots),('text_slot_projections.json',projections),('visibility_qa.json',qa)]: (OUT/file).write_text(json.dumps(data,ensure_ascii=False,indent=2))
p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='CUDA';p.get_devices()
for dev in p.devices:dev.use=dev.type=='CUDA'
assert any(dev.use for dev in p.devices);s.cycles.device='GPU';bpy.ops.render.render(write_still=True)
(OUT/'complete.json').write_text(json.dumps({'frames':[41],'full_render_enabled':False,'qa_passed':qa['passed']}))
print('DIVERSE_DONE',NAME,qa['passed'],flush=True)
