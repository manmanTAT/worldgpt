"""Scene-independent physical signage, shop architecture and street context helpers."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shared'))
from scene_common import *
from bpy_extras.object_utils import world_to_camera_view
SCENE=args[1];R.seed(sum(ord(c)*(i+1) for i,c in enumerate(SCENE))+261102)
slots=[];design_notes=[]
brick=scanned_material('Street masonry','Bricks109A',1.0,(.69,.59,.47))
concrete=scanned_material('Pavement concrete','Concrete042A',1.6,(.62,.61,.55))
asphalt=scanned_material('Road asphalt','Asphalt031',3,(.45,.45,.42))
oak=scanned_material('Shop oak joinery','Wood094',1.3,(.64,.48,.32))
cream=simple('Warm enamel',(.66,.66,.57),.42)
glass=simple('Clean architectural glass',(.97,.99,1),.025)
glass.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=1
glass.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value=1.45
floor_z=.14

component_library={}
def component_group(aid,names,x,y,z,scale=1,max_size=None):
    key=(aid,tuple(names))
    if key not in component_library:
        path=next((AS/'ph/models'/aid).glob('*.blend'))
        with bpy.data.libraries.load(str(path),link=False) as (src,dst):dst.objects=list(names)
        component_library[key]=[o for o in dst.objects if o and o.type=='MESH']
        assert len(component_library[key])==len(names),(aid,names)
    obs=component_library[key];points=[source_matrix(o)@Vector(c) for o in obs for c in o.bound_box]
    lo=Vector([min(p[i] for p in points) for i in range(3)]);hi=Vector([max(p[i] for p in points) for i in range(3)])
    if max_size:scale=max_size/max(hi-lo)
    # Keep each modular wall/window pair aligned in its native coordinate system.
    origin=Vector(((lo.x+hi.x)/2,0,lo.z))
    if not aid.startswith('modular_'):origin.y=(lo.y+hi.y)/2
    transform=Matrix.Translation((x,y,z))@Matrix.Scale(scale,4)@Matrix.Translation(-origin)
    for source in obs:
        ob=source.copy();ob.parent=None;ob.matrix_world=transform@source_matrix(source);s.collection.objects.link(ob)
    assets.append({'id':aid,'components':list(key[1]),'location':[x,y,z],'scale':scale,'source':str(AS/'ph/models'/aid)})

def facade_bay(x,y,z,variant='large_03'):
    component_group('modular_urban_apartments_facade',['wall_window_centered_'+variant,'window_centered_'+variant],x,y,z)
    # Real recessed room behind the imported glazing, with a curtain and sill.
    cube('Window room back',(x-1.48,y+1.55,z+.01),(x+1.48,y+1.66,z+2.99),plaster)
    cube('Window room floor',(x-1.49,y+.1,z),(x+1.49,y+1.65,z+.02),wood)
    curtain=simple('Apartment curtain',(.37,.34,.27),.93)
    for i in range(9):
        xx=x-.78+i*.075
        cube('Curtain fold',(xx,y+.5+(.025 if i%2 else 0),z+.32),(xx+.065,y+.54+(.025 if i%2 else 0),z+2.17),curtain,.01)

def weathered_paint(mat):
    bs=mat.node_tree.nodes.get('Principled BSDF');nt=mat.node_tree
    if bs is None or bs.inputs['Base Color'].is_linked:return
    col=tuple(bs.inputs['Base Color'].default_value)
    tc=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=2.8;noise.inputs['Detail'].default_value=4
    nt.links.new(tc.outputs['Object'],noise.inputs[0]);mix=nt.nodes.new('ShaderNodeMixRGB');mix.inputs[1].default_value=tuple(v*.86 for v in col[:3])+(1,);mix.inputs[2].default_value=col
    nt.links.new(noise.outputs[0],mix.inputs[0]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
    grain=nt.nodes.new('ShaderNodeTexNoise');grain.inputs['Scale'].default_value=140;nt.links.new(tc.outputs['Object'],grain.inputs[0]);bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.0007;bump.inputs['Strength'].default_value=.20;nt.links.new(grain.outputs[0],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal'])

def area(name,loc,target,power,color=(1,.91,.78),size=(2,2)):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.color=color;d.shape='RECTANGLE';d.size,d.size_y=size
    o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    o.visible_camera=False;o.visible_transmission=False;o.visible_glossy=False;return o
def emission(name,col,strength=2):
    m=simple(name,col,.35);b=m.node_tree.nodes['Principled BSDF'];b.inputs['Emission Color'].default_value=(*col,1);b.inputs['Emission Strength'].default_value=strength;return m
def street(width=16,depth=7):
    cube('Street road',(-width,-15,-.20),(width,depth,-.04),asphalt)
    cube('Raised pavement',(-width,-2.2,-.04),(width,depth,.12),concrete)
    for i in range(-16,17):
        x=i*.60
        for j in range(4):cube('Paving slab',(x+.004,-2.18+j*.55,.12),(x+.596,-1.64+j*.55,.14),concrete,.004)
    for i in range(-12,13):cube('Kerbstone',(i*.8+.004,-2.32,-.03),(i*.8+.796,-2.18,.17),concrete,.012)
    cube('Storm drain',(3.5,-2.15,.141),(4.1,-1.92,.148),black,.002)
    for i in range(13):cube('Drain grate bar',(3.51+i*.043,-2.14,.148),(3.526+i*.043,-1.93,.157),steel,.002)
def daylight(strength=.50):
    world=bpy.data.worlds.new('Street overcast daylight');world.use_nodes=True;s.world=world;n=world.node_tree.nodes
    # Scene-matched surveyed surroundings: the foreground remains actual 3D geometry.
    environment={'park_trailhead':'bloem_hill_01','coffee_cart_plaza':'potsdamer_platz','construction_gate':'overcast_soil_puresky'}.get(SCENE,'urban_street_01')
    e=n.new('ShaderNodeTexEnvironment');e.image=bpy.data.images.load(str(AS/'ph/hdri'/(environment+'.hdr')));world.node_tree.links.new(e.outputs[0],n['Background'].inputs[0]);n['Background'].inputs[1].default_value=strength
    s['outdoor_environment_source']=environment
    area('Broad street sky',(-2,-5,7),(0,1,1.8),260,(.88,.93,1),(7,5))
def shop_shell(width=6,depth=4.2,height=3.8,front_mat=None,side_mat=None,opening=(-2.5,2.5),header=2.7):
    front_mat=front_mat or plaster;side_mat=side_mat or brick;a,b=opening
    weathered_paint(front_mat)
    cube('Shop floor',(-width/2,0,.12),(width/2,depth,.16),concrete)
    cube('Shop back wall',(-width/2-.14,depth,.13),(width/2+.14,depth+.18,height),side_mat)
    cube('Shop left wall',(-width/2-.14,0,.13),(-width/2,depth,height),side_mat)
    cube('Shop right wall',(width/2,0,.13),(width/2+.14,depth,height),side_mat)
    cube('Front left pier',(-width/2-.14,-.12,.13),(a,.13,height),front_mat,.008)
    cube('Front right pier',(b,-.12,.13),(width/2+.14,.13,height),front_mat,.008)
    cube('Front header',(a,-.12,header),(b,.13,height),front_mat,.008)
    cube('Shop ceiling',(-width/2,.1,height-.27),(width/2,depth,height-.15),plaster)
    cube('Door threshold',(a,-.24,.14),(b,.20,.19),concrete,.008)
    # Native facade-kit parts provide actual window openings, glazing and mouldings.
    variant={'tea_shop':'small_02','barbershop':'small_01','bakery':'large_02','print_shop':'small_03'}.get(SCENE,'large_03')
    for x in [-7.5,-4.5,-1.5,1.5,4.5,7.5]:facade_bay(x,.0,height,variant)
    cube('Floor cornice across frontage',(-9,-.23,height-.05),(9,.22,height+.08),concrete,.009)
    for x in [-width/2-4.66,-width/2-1.66,width/2+1.66,width/2+4.66]:
        facade_bay(x,.03,.14,'small_03')
        cube('Neighbour upper spandrel',(x-1.5,.03,3.14),(x+1.5,.22,height),plaster)
        cube('Neighbour base plinth',(x-1.5,-.025,.14),(x+1.5,.12,.40),concrete,.006)
    for x0,x1 in [(-width/2-.15,a),(b,width/2+.15)]:
        cube('Shop stone plinth',(x0,-.14,.14),(x1,.15,.34),concrete,.008)
    component_group('exterior_aircon_unit',['exterior_aircon_unit'],width/2+1.0,-.24,2.70,max_size=.84)
    for xx in [width/2+.72,width/2+1.27]:tube('Aircon mounting bracket',[(xx,.04,2.63),(xx,-.51,2.63),(xx,-.51,2.72)],.018,steel)
    tube('Aircon refrigerant conduit',[(width/2+1.42,-.25,2.80),(width/2+1.62,-.25,2.80),(width/2+1.62,-.16,3.70),(width/2+.38,-.16,3.70)],.022,cream)
    tube('Service cable',[(-9,-.16,height-.12),(-3,-.16,height-.21),(3,-.16,height-.14),(9,-.16,height-.18)],.009,black)
    tube('Rainwater downpipe',[(width/2+.32,-.20,.17),(width/2+.32,-.20,5.3)],.035,steel)
    for z in [.5,1.9,3.1,4.5]:cube('Pipe bracket',(width/2+.26,-.25,z),(width/2+.38,-.13,z+.03),steel,.002)
    area('Shop practical overhead',(0,depth*.56,height-.4),(0,depth*.56,.3),160,(1,.88,.70),(width*.65,1.1))
def shopfront_glass(x0,x1,y=0,z0=.22,z1=2.60,frame=None,door=False):
    frame=frame or steel
    cube('Shopfront pane',(x0,y+.018,z0),(x1,y+.027,z1),glass,.001)
    for x in [x0,x1]:cube('Shopfront upright',(x-.025,y-.02,z0-.03),(x+.025,y+.07,z1+.03),frame,.003)
    for z in [z0,z1]:cube('Shopfront transom',(x0-.025,y-.02,z-.025),(x1+.025,y+.07,z+.025),frame,.003)
    if door:tube('Door pull',[(x1-.13,y-.035,1.0),(x1-.13,y-.10,1.0),(x1-.13,y-.10,1.5),(x1-.13,y-.035,1.5)],.012,steel)
def slot(sid,center,w,h,role,medium='printed panel',base=(.70,.67,.55),yaw=0,primary=True,frame=True):
    """UV-mapped replaceable front plane attached to a physical substrate; coordinates in metres."""
    T=Matrix.Translation(center)@Matrix.Rotation(math.radians(yaw),4,'Z')
    mat=simple('Surface '+sid,base,.79 if 'paper' in medium else .48)
    nt=mat.node_tree;bs=nt.nodes['Principled BSDF'];uv=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=52;noise.inputs['Detail'].default_value=2;nt.links.new(uv.outputs['UV'],noise.inputs[0]);bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.00015;bump.inputs['Strength'].default_value=.15;nt.links.new(noise.outputs[0],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal'])
    thin_paper='paper' in medium and 'backlit' not in medium and 'bulletin' not in medium
    margin=.003 if thin_paper else .018;thickness=.0008 if thin_paper else .045
    back=cube('Sign substrate '+sid,(-w/2-margin,0,-h/2-margin),(w/2+margin,thickness,h/2+margin),paper if thin_paper else wood if 'chalk' in medium else steel,.0002 if thin_paper else .004);back.matrix_world=T@back.matrix_world
    ob=mesh('TEXT_SLOT_'+sid,[(-w/2,-.002,-h/2),(w/2,-.002,-h/2),(w/2,-.002,h/2),(-w/2,-.002,h/2)],[(0,1,2,3)],mat)
    ob.matrix_world=T;ob.data.uv_layers.new()
    for loop,coord in zip(ob.data.uv_layers.active.data,[(0,0),(1,0),(1,1),(0,1)]):loop.uv=coord
    ob['text_slot_id']=sid;ob['text_role']=role;ob['is_replaceable_text_surface']=True
    if thin_paper and w>.6 and h>.5:
        tape=simple('Paper fixing tape '+sid,(.64,.60,.44),.87)
        for xx in [-w/2+.025,w/2-.025]:
            for zz in [-h/2+.015,h/2-.015]:
                piece=cube('Poster fixing tape '+sid,(xx-.035,-.0035,zz-.018),(xx+.035,-.003,zz+.018),tape,.0005);piece.matrix_world=T@piece.matrix_world
    if frame and not thin_paper:
        for lo,hi in [((-w/2-.03,-.018,-h/2-.03),(-w/2,-.001,h/2+.03)),((w/2,-.018,-h/2-.03),(w/2+.03,-.001,h/2+.03)),((-w/2,-.018,-h/2-.03),(w/2,-.001,-h/2)),((-w/2,-.018,h/2),(w/2,-.001,h/2+.03))]:
            f=cube('Sign frame '+sid,lo,hi,wood if 'chalk' in medium else steel,.003);f.matrix_world=T@f.matrix_world
    slot_frame=T@Matrix(((1,0,0,0),(0,0,-1,-.002),(0,1,0,0),(0,0,0,1)))
    slots.append({'id':sid,'object_name':ob.name,'role':role,'medium':medium,'width_m':w,'height_m':h,'primary':primary,'frame':[list(row) for row in slot_frame],'uv':'U baseline right, V up','content_status':'blank physical carrier; artwork and lettering are not yet generated'})
    return ob
def a_board(sid,x,y,w=.75,h=1.0,role='menu',base=(.025,.045,.035),yaw=-8):
    center=(x,y,.30+h/2);ob=slot(sid,center,w,h,role,'chalkboard',base,yaw)
    T=Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(yaw),4,'Z')
    for xx in [-w/2-.03,w/2+.03]:
        for yy in [0,.48]:
            pts=[T@Vector((xx,yy,.14)),T@Vector((xx,0,h+.34))];tube('A-board legs',[tuple(p) for p in pts],.022,wood)
        pts=[T@Vector((xx,.02,.55)),T@Vector((xx,.34,.55))];tube('A-board chain',[tuple(p) for p in pts],.004,steel)
    return ob
def counter(name,x,y,w,d,h=.95,mat=None):
    mat=mat or oak
    cube(name+' body',(x-w/2,y-d/2,.18),(x+w/2,y+d/2,h-.04),mat,.009)
    cube(name+' kick',(x-w/2+.05,y-d/2+.05,.14),(x+w/2-.05,y+d/2-.05,.20),black,.004)
    cube(name+' countertop',(x-w/2-.025,y-d/2-.025,h-.04),(x+w/2+.025,y+d/2+.025,h),wood if mat==steel else mat,.012)
    return h
def rack(name,x,y,w,depth=.38,h=2.0,mat=None):
    mat=mat or steel;levels=[.30,.72,1.14,1.56]
    for xx in [x-w/2,x+w/2]:
        for yy in [y-depth/2,y+depth/2]:cube(name+' post',(xx-.014,yy-.014,.14),(xx+.014,yy+.014,h),mat,.003)
    for z in levels:cube(name+' shelf',(x-w/2,y-depth/2,z-.022),(x+w/2,y+depth/2,z),mat,.003)
    return levels
def bench(x,y,w=1.6,mat=None):
    mat=mat or wood
    for j in range(4):cube('Bench seat slat',(x-w/2,y-.23+j*.13,.53),(x+w/2,y-.12+j*.13,.57),mat,.006)
    for xx in [x-w*.35,x+w*.35]:
        tube('Bench steel leg',[(xx,y-.17,.15),(xx,y-.17,.54),(xx,y+.18,.54),(xx,y+.18,.15)],.025,steel)
    for z in [.72,.91]:cube('Bench back slat',(x-w/2,y+.25,z),(x+w/2,y+.29,z+.12),mat,.006)
def awning(x,y,z,w,d,base,alternating=None):
    colors=[simple('Awning canvas '+str(i),c,.9) for i,c in enumerate([base,alternating or base])]
    for i in range(18):
        x0=x-w/2+i*w/18;x1=x-w/2+(i+1)*w/18
        mesh('Canvas awning strip',[(x0,y,z),(x1,y,z),(x1,y-d,z-.26),(x0,y-d,z-.26)],[(0,1,2,3)],colors[i%2],.003)
        cube('Canvas valance',(x0,y-d-.012,z-.44),(x1,y-d+.008,z-.26),colors[i%2],.002)
    for xx in [x-w/2+.1,x+w/2-.1]:tube('Awning bracket',[(xx,y,z-.50),(xx,y-d+.03,z-.28),(xx,y,z)],.018,steel)
def planter(x,y,scale=.7):
    top=prop('planter_pot_clay',x,y,.14,max_size=scale*.48)
    prop('potted_plant_04',x,y,top-.03,max_size=scale)
def stool(x,y):
    prop('folding_wooden_stool',x,y,.15,max_size=.47,yaw=R.uniform(-10,10))
def canopy_lights(y,z,xs):
    glow=emission('Warm practical lamp',(.85,.72,.48),3)
    for x in xs:
        cube('Fixture housing',(x-.21,y-.13,z),(x+.21,y+.13,z+.06),steel,.008)
        cube('Light diffuser',(x-.18,y-.10,z-.006),(x+.18,y+.10,z),glow,.005)
        area('Signage downlight',(x,y,z-.012),(x,y,1),18,(1,.87,.62),(.35,.18))
def outdoor_backdrop():
    # Two inhabited floors behind the street furniture; no flat blue window cards.
    for i,x in enumerate([-10.5,-7.5,-4.5,-1.5,1.5,4.5,7.5,10.5]):
        yy=5.0 if i<3 else 5.7 if i<5 else 5.2
        for z in [.14,3.14]:facade_bay(x,yy,z,'small_03' if i%3 else 'large_03')
        cube('Background base plinth',(x-1.5,yy-.08,.14),(x+1.5,yy+.17,.36),concrete,.006)
        cube('Background cornice',(x-1.5,yy-.17,3.04),(x+1.5,yy+.18,3.18),concrete,.006)
    prop('tree_small_02',-4.3,3.6,.14,max_size=4.5,yaw=10)
