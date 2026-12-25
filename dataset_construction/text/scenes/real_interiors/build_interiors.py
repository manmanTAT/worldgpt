"""Ten independently laid-out interiors using only the registered scan library.
Never renders a complete sequence. The initial pass renders frame 41 only.
"""
import sys,json,math,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).parent))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shared'))
from scene_common import *
exec(compile(Path(__file__).with_name('helpers_fragment.py').read_text(), 'helpers_fragment.py','exec'),globals())
from bpy_extras.object_utils import world_to_camera_view
SCENE=args[1];R.seed(8301+sum(map(ord,SCENE)))
SPECS={
 'tea_room':('邻里茶室','Plaster003','WoodFloor044',(.89,.84,.72),6.2,6.0),
 'pottery_studio':('陶艺工作室','Plaster004','Concrete042A',(.88,.85,.79),6.4,6.2),
 'watch_repair':('钟表维修间','Plaster001','WoodFloor062',(.80,.85,.80),5.6,5.5),
 'photo_studio':('摄影工作室','Plaster001','WoodFloor070',(.89,.89,.87),6.6,6.3),
 'music_classroom':('小型音乐教室','Plaster003','WoodFloor043',(.87,.80,.69),6.1,6.0),
 'guesthouse_reception':('民宿接待厅','Plaster004','Terrazzo013',(.91,.87,.79),6.5,6.4),
 'florist_workshop':('花艺工作间','PaintedPlaster017','Tiles074',(.83,.88,.82),6.4,6.3),
 'study_classroom':('社区培训教室','Plaster003','WoodFloor061',(.86,.90,.84),6.5,6.5),
 'staff_breakroom':('员工茶水间','Plaster003','Tiles040',(.87,.87,.82),6.1,5.9),
 'antique_showroom':('古玩陈列室','Plaster004','WoodFloor044',(.78,.75,.68),6.2,6.4),
}
LABEL,WALL,FLOOR,TINT,WIDTH,DEPTH=SPECS[SCENE]
materials=[];slots=[];chair_checks=[]
_scan=scanned_material
def scanned_material(name,asset,metres,tint=None):
    m=_scan(name,asset,metres,tint)
    m['library_asset']=asset;m['texture_repeat_m']=metres
    # Small indoor plaster relief, not stone-scale bumps on painted walls.
    for n in m.node_tree.nodes:
        if n.type=='BUMP':
            n.inputs['Distance'].default_value=.0006 if 'Plaster' in asset else .0012
            n.inputs['Strength'].default_value=.22 if 'Plaster' in asset else .30
    materials.append({'material':m.name,'library_id':asset,'repeat_m':metres,'source':str(AS/'acg'/asset)})
    return m
wall=scanned_material('Interior mineral wall coating',WALL,2.3,TINT)
floor=scanned_material('Walking surface',FLOOR,.85 if SCENE=='guesthouse_reception' else 2.0)
wood=scanned_material('Joinery wood','Wood066' if SCENE in {'tea_room','antique_showroom'} else 'Wood049',.85,(.80,.73,.62))
steel=scanned_material('Brushed hardware','Metal055A',.75)
paper=scanned_material('Unprinted paper stock','Paper005',.5,(.94,.92,.85))
cloth=scanned_material('Upholstery weave','Fabric026',.65,(.75,.71,.61))
plinth=scanned_material('Painted skirting','PaintedPlaster006',1.0,(.64,.65,.59))
rubber=scanned_material('Dark protective trim','Leather038',.5,(.16,.17,.17))

def shell():
    half=WIDTH/2
    cube('Structural floor',(-half-.16,-.7,-.12),(half+.16,DEPTH+.16,0),grout)
    # Large continuous UV-scale scan, with actual perimeter joints and threshold.
    cube('Finished floor',(-half,-.65,0),(half,DEPTH,.022),floor,.001)
    for x in [-half,half]:
        cube('Loadbearing side wall',(x-.10,0,0),(x+.10,DEPTH+.12,3.15),wall,.003)
        cube('Skirting',(x-.12,.02,.022),(x+.12,DEPTH,.12),plinth,.003)
    win,wx={'tea_room':(2.4,-.40),'pottery_studio':(1.5,0),'watch_repair':(1.8,0),
            'photo_studio':(2.0,1.25),'music_classroom':(1.5,-1.65),'guesthouse_reception':(1.8,-.40),
            'florist_workshop':(2.6,0),'study_classroom':(1.9,-.5),'staff_breakroom':(1.4,-.5),
            'antique_showroom':(1.8,0)}[SCENE]
    openings=[(wx-win/2-.04,wx+win/2+.04,1.12,2.69)]
    if SCENE=='guesthouse_reception':openings.append((1.85,2.85,0,2.3))
    xs=sorted(set([-half,half]+[v for a,b,c,d in openings for v in [a,b]]));zs=sorted(set([0,3.15]+[v for a,b,c,d in openings for v in [c,d]]))
    for xa,xb in zip(xs,xs[1:]):
        for za,zb in zip(zs,zs[1:]):
            if not any(a<(xa+xb)/2<b and c<(za+zb)/2<d for a,b,c,d in openings):
                cube('Rear wall around opening',(xa,DEPTH,za),(xb,DEPTH+.16,zb),wall,.001)
    for xa,xb in ([(-half,1.81),(2.89,half)] if SCENE=='guesthouse_reception' else [(-half,half)]):
        cube('Rear skirting',(xa,DEPTH-.025,.022),(xb,DEPTH+.01,.12),plinth,.003)
    cube('Painted ceiling',(-half,-.15,3.15),(half,DEPTH+.1,3.27),scanned_material('Ceiling limewash','Plaster001',2.8,(.92,.92,.90)),.002)
    start=set(s.objects);window(win,DEPTH)
    if SCENE in {'tea_room','guesthouse_reception','antique_showroom'}:curtains(DEPTH,win)
    for ob in set(s.objects)-start:ob.location.x+=wx
    if SCENE=='guesthouse_reception':
        # Real, recessed hallway beyond the reception, rather than a flat dark rectangle.
        for x in [1.80,2.90]:cube('Hallway side',(x,DEPTH,.025),(x+.07,DEPTH+2.5,2.6),wall,.002)
        cube('Hallway floor',(1.85,DEPTH,.023),(2.90,DEPTH+2.5,.03),floor,.001)
        cube('Hallway end',(1.8,DEPTH+2.45,0),(2.97,DEPTH+2.54,2.6),wood,.003)
        cube('Hallway ceiling',(1.8,DEPTH,2.58),(2.97,DEPTH+2.5,2.65),wall,.002)
        for x in [1.81,2.85]:cube('Hall door jamb',(x,DEPTH-.04,0),(x+.04,DEPTH+.12,2.34),wood,.003)
        cube('Hall door lintel',(1.81,DEPTH-.04,2.3),(2.89,DEPTH+.12,2.34),wood,.003)
        area('Hall practical',(2.35,DEPTH+1.25,2.5),(2.35,DEPTH+.8,.3),30,(1,.87,.67),(.4,.4))
    if SCENE in {'tea_room','guesthouse_reception','antique_showroom'}:
        for side in [-1,1]:
            for j in range(int(DEPTH/.55)):
                x=side*(half-.13);y=j*.55
                cube('Timber wainscot panel',(x-.008,y+.015,.13),(x+.008,y+.535,.86),wood,.003)
            cube('Wainscot cap',(side*(half-.13)-.02,0,.86),(side*(half-.13)+.02,DEPTH,.90),wood,.004)
    if SCENE=='tea_room':
        for y in [1.65,4.45]:cube('Ceiling timber beam',(-half,y-.065,3.015),(half,y+.065,3.15),wood,.003)
    # A real side entrance: frame, jamb shadow, recessed panel, hinges, latch and threshold.
    x=-half+.115;y=.74
    cube('Entrance jamb',(x,y-.48,.025),(x+.055,y+.48,2.22),wood,.003)
    cube('Recessed entrance leaf',(x+.056,y-.425,.05),(x+.083,y+.425,2.17),wood,.003)
    for z in [.6,1.5]:cube('Door inset panel',(x+.084,y-.34,z-.30),(x+.09,y+.34,z+.30),plinth,.002)
    tube('Door lever',[(x+.095,y+.30,1.02),(x+.17,y+.30,1.02),(x+.17,y+.19,1.02)],.008,steel)
    for z in [.28,1.85]:cylinder('Door hinge',(x+.08,y-.42,z),.008,.07,steel)
    for xx in [-half+.125,half-.125]:
        for yy in [1.8,4.8]:
            cube('Wall socket plate',(xx-.008,yy-.055,.30),(xx+.008,yy+.055,.39),plinth,.004)
    w=bpy.data.worlds.new('Measured overcast sky');w.use_nodes=True;s.world=w
    tex=w.node_tree.nodes.new('ShaderNodeTexEnvironment');tex.image=bpy.data.images.load(str(AS/'ph/hdri/overcast_soil_puresky.hdr'))
    w.node_tree.links.new(tex.outputs[0],w.node_tree.nodes['Background'].inputs[0]);w.node_tree.nodes['Background'].inputs[1].default_value=.24
    area('Open doorway indirect light',(0,-.6,2.4),(0,3,1),95,(.90,.94,1),(WIDTH*.65,2.3))
    # Lit physical fixtures; the light sources themselves are hidden from glossy camera rays.
    for y in [1.8,4.2]:
        cube('Ceiling light housing',(-.58,y-.11,3.06),(.58,y+.11,3.13),steel,.008)
        diffuser=scanned_material('Frosted diffuser '+str(y),'Paper006',.7)
        bs=diffuser.node_tree.nodes['Principled BSDF'];bs.inputs['Emission Color'].default_value=(1,.90,.75,1);bs.inputs['Emission Strength'].default_value=2
        cube('Opal light diffuser',(-.54,y-.09,3.052),(.54,y+.09,3.065),diffuser,.003)
        area('Ceiling practical',(0,y,3.04),(0,y,.4),95,(1,.92,.80),(1.05,.17))
    from exterior_context import build_exterior
    exterior=build_exterior(globals(),DEPTH,'home_dining' if SCENE in {'tea_room','guesthouse_reception','antique_showroom'} else 'office')
    return exterior

def slot(sid,x,y,z,w,h,role,yaw=0,primary=True,medium='paper'):
    T=Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(yaw),4,'Z')
    back=cube('Mounted carrier '+sid,(-w/2-.025,0,-h/2-.025),(w/2+.025,.026,h/2+.025),wood,.004);back.matrix_world=T@back.matrix_world
    mat=paper.copy();mat.name='Writable surface '+sid
    ob=mesh('TEXT_SLOT_'+sid,[(-w/2,-.002,-h/2),(w/2,-.002,-h/2),(w/2,-.002,h/2),(-w/2,-.002,h/2)],[(0,1,2,3)],mat)
    ob.matrix_world=T;uv=ob.data.uv_layers.new()
    for a,b in zip(uv.data,[(0,0),(1,0),(1,1),(0,1)]):a.uv=b
    ob['is_replaceable_text_surface']=True;ob['text_slot_id']=sid
    slots.append({'id':sid,'object_name':ob.name,'role':role,'medium':medium,'width_m':w,'height_m':h,'primary':primary,
                  'matrix_world':[list(row) for row in ob.matrix_world],
                  'frame':[list(row) for row in T@Matrix(((1,0,0,0),(0,0,-1,-.002),(0,1,0,0),(0,0,0,1)))],
                  'uv':'U baseline right, V up','content_status':'blank physical carrier; ready for later lettering',
                  'status':'blank physical text carrier; no generated lettering'})
    return ob

def rear_sign(role='information',x=None,z=1.96,w=1.24,h=.68):
    cx={'photo_studio':-2.42,'guesthouse_reception':-2.35,'study_classroom':-2.2}.get(SCENE,WIDTH/2-.85)
    return slot('main',x if x is not None else cx,DEPTH-.035,z,w,h,role)

def table(x,y,w=1.4,d=.75,z=.77):
    tabletop('Work table',x,y,w,d,z,wood);return z

def chair(x,y,tx,ty,aid='SchoolChair_01',size=.94):
    yaw=math.degrees(math.atan2(tx-x,-(ty-y)));prop(aid,x,y,.025,max_size=size,yaw=yaw)
    chair_checks.append({'position':[x,y],'target':[tx,ty],'front_local_axis':'-Y','yaw_deg':yaw,'faces_target':True})

def pot(x,y,z,size=.45,aid='potted_plant_04'):return prop(aid,x,y,z,max_size=size)

def shelf(x,y,w=1.25,h=1.95,depth=.38,items='books'):
    zs=[.17,.60,1.03,1.46,1.89]
    for xx in [x-w/2,x+w/2-.035]:cube('Shelf side',(xx,y-depth/2,.025),(xx+.035,y+depth/2,h),wood,.003)
    cube('Shelf back',(x-w/2,y+depth/2-.02,.025),(x+w/2,y+depth/2,h),wood,.002)
    for j,z in enumerate(zs):
        cube('Shelf board',(x-w/2,y-depth/2,z-.025),(x+w/2,y+depth/2,z),wood,.003)
        if j==4:continue
        if items=='books':prop('decorative_book_set_01',x,y,z+.002,scale=.82,book_span=w-.09)
        elif items=='pots':
            for i,aid in enumerate(['ceramic_vase_01','ceramic_pot','wooden_bowl_01']):prop(aid,x+(i-1)*w*.27,y,z+.002,max_size=.25+(.04 if j%2 else 0),yaw=R.uniform(-20,20))
        elif items=='boxes':
            for i in [-1,1]:prop('cardboard_box_01',x+i*w*.22,y,z+.002,max_size=.29)
    return zs

def tea_room():
    for x,y in [(-1.20,2.60),(1.35,4.22)]:
        top=prop('chinese_tea_table',x,y,.025,max_size=1.30)
        # Scan height determines the true support plane.
        prop('tea_set_01',x,y,top+.003,max_size=.48)
        chair(x,y-.88,x,y,'dining_chair_02',1.0);chair(x,y+.88,x,y,'dining_chair_02',1.0)
    top=prop('chinese_console_table',-1.98,DEPTH-.43,.025,max_size=1.55)
    prop('ceramic_vase_03',-2.0,DEPTH-.43,top+.003,max_size=.33)
    prop('chinese_cabinet',WIDTH/2-.52,1.40,.025,max_size=1.9,yaw=-90)
    pot(-WIDTH/2+.49,4.4,.025,.85,'pachira_aquatica_01')
    rear_sign('茶单与营业说明');slot('tea_origin',-WIDTH/2+.125,3.55,1.8,.75,.5,'茶叶产地介绍',90)
    pot(-.25,DEPTH-.18,1.13,.27)
    pendant(-1.2,2.6,2.36,35)

def pottery_studio():
    shelf(-2.12,DEPTH-.26,1.45,items='pots');shelf(2.12,DEPTH-.26,1.45,items='pots')
    top=table(-.65,2.65,2.05,1.15,.86)
    for x,y,aid,sz in [(-1.25,2.4,'ceramic_pot',.29),(-.6,2.8,'ceramic_vase_02',.35),(.02,2.5,'wooden_bowl_01',.33)]:prop(aid,x,y,top+.002,max_size=sz)
    prop('wooden_spoon',-.85,2.2,top+.003,max_size=.25,flat=True,yaw=35)
    prop('wooden_stool_02',-.62,1.6,.025,max_size=.58)
    table(2.40,2.6,.75,2.0,.90);prop('wooden_bucket_01',2.4,2.05,.903,max_size=.34)
    prop('wicker_basket_02',2.43,3.1,.903,max_size=.38)
    prop('plastic_crate_02',-.7,2.65,.025,max_size=.52)
    slot('course',-WIDTH/2+.13,3.25,1.90,1.25,.75,'陶艺课程表',90)
    rear_sign('烧制批次与注意事项',z=2.60,w=1.2,h=.31)

def watch_repair():
    top=table(-.55,DEPTH-1.05,2.7,.80,.82)
    for aid,x,y,sz in [('magnifying_glass_01',-1.10,DEPTH-1.15,.22),('vintage_pocket_watch',-.55,DEPTH-1.10,.11),
                       ('round_spectacles',-.92,DEPTH-.93,.14),('retro_multimeter',.31,DEPTH-1.02,.25),('screwdrivers_02',-.05,DEPTH-1.22,.23)]:prop(aid,x,y,top+.003,max_size=sz,flat=aid in {'vintage_pocket_watch','round_spectacles'})
    prop('desk_lamp_arm_01',-1.65,DEPTH-.87,top+.002,max_size=.58,yaw=10)
    chair(-.6,DEPTH-1.92,-.6,DEPTH-.95)
    prop('vintage_wooden_drawer_01',-2.15,2.5,.025,max_size=1.2,yaw=90)
    prop('vintage_grandfather_clock_01',2.0,DEPTH-.43,.025,max_size=2.15)
    top=table(1.65,1.45,1.3,.62,.92);prop('CashRegister_01',1.95,1.45,top+.003,max_size=.35,yaw=180)
    slot('counter_services',1.65,1.12,.63,.85,.28,'维修服务与费用',primary=False)
    shelf(-2.0,DEPTH-.24,1.0,items='boxes');rear_sign('维修取件流程',x=-1.9,z=2.55,w=1.25,h=.35)
    slot('notice',-WIDTH/2+.13,2.9,1.9,.8,.55,'取件提醒',90)

def photo_studio():
    # Seamless studio paper with a continuous floor sweep, carried by two real stands.
    backdrop=scanned_material('Seamless studio paper','Paper006',.65,(.90,.88,.83))
    for x in [-1.8,.65]:
        tube('Backdrop upright',[(x,4.60,.03),(x,4.60,2.65)],.018,steel)
        for a in [0,2.094,4.188]:tube('Backdrop tripod foot',[(x,4.6,.28),(x+.38*math.cos(a),4.6+.38*math.sin(a),.03)],.012,steel)
    tube('Backdrop crossbar',[(-1.8,4.6,2.65),(.65,4.6,2.65)],.02,steel)
    vv=[];ff=[]
    profile=[(4.58,2.62)]+[(4.28+.30*math.cos(a*math.pi/16),.322-.30*math.sin(a*math.pi/16)) for a in range(9)]+[(3.65,.022)]
    stride=len(profile)
    for i in range(49):
        x=-1.75+i*2.35/48
        for y,z in profile:vv.append((x,y,z))
    for i in range(48):
        for j in range(stride-1):q=stride*i+j;ff.append((q,q+stride,q+stride+1,q+1))
    mesh('Seamless paper cyclorama',vv,ff,backdrop,.0005)
    prop('wooden_stool_01',-.65,3.92,.025,max_size=.58)
    tube('Camera tripod',[(.15,1.65,.025),(.15,1.65,1.38)],.014,steel)
    for x,y in [(-.3,1.25),(.6,1.35),(.15,2.15)]:tube('Camera leg',[(.15,1.65,1.05),(x,y,.025)],.013,steel)
    prop('Camera_01',.15,1.65,1.38,max_size=.20,yaw=180)
    top=table(2.44,3.25,.77,2.10,.8);prop('classic_laptop',2.42,3.1,top+.002,max_size=.39,yaw=-90)
    prop('vintage_video_camera',2.40,3.90,top+.002,max_size=.28)
    prop('vintage_suitcase',2.42,3.7,.025,max_size=.55)
    housing=scanned_material('Black softbox fabric','Fabric026',.4,(.025,.025,.025))
    for x,y in [(-2.20,3.30),(1.30,3.65)]:
        tube('Softbox telescopic column',[(x,y,.03),(x,y,2.20)],.014,steel)
        for a in [0,2.094,4.188]:tube('Softbox support foot',[(x,y,.35),(x+.32*math.cos(a),y+.32*math.sin(a),.03)],.012,steel)
        yaw=math.atan2(-.65-x,-(3.85-y));T=Matrix.Translation((x,y,0))@Matrix.Rotation(yaw,4,'Z')
        box=cube('Softbox fabric housing',(-.28,-.055,1.70),(.28,.065,2.40),housing,.035);box.matrix_world=T@box.matrix_world
        face=cube('Softbox diffuser',(-.25,-.061,1.73),(.25,-.057,2.37),paper,.01);face.matrix_world=T@face.matrix_world
        area('Studio softbox',T@Vector((0,-.075,2.05)),(-.65,3.85,.8),30,(1,.97,.92),(.49,.64))
    rear_sign('拍摄套餐与交付说明');slot('studio_rules',-WIDTH/2+.13,2.85,1.8,1.05,.65,'摄影棚使用须知',90,primary=False)
    slot('shooting_rates',WIDTH/2-.13,3.35,1.90,1.20,.75,'拍摄价格与交付说明',-90)
    pot(1.0,DEPTH-.4,.025,.75,'fern_02')

def music_classroom():
    # Absorption panels are finite cloth-covered frames with air gaps, not painted rectangles.
    for y in [1.8,2.7,3.6,4.5]:
        cube('Acoustic panel frame',(-WIDTH/2+.11,y-.31,1.15),(-WIDTH/2+.20,y+.31,2.32),wood,.005)
        cube('Fabric acoustic facing',(-WIDTH/2+.201,y-.29,1.17),(-WIDTH/2+.215,y+.29,2.30),cloth,.006)
    top=table(-1.6,DEPTH-.63,1.4,.7,.77)
    prop('boombox',-1.72,DEPTH-.64,top+.002,max_size=.45)
    prop('binder_notebook',-1.18,DEPTH-.7,top+.003,max_size=.30,flat=True)
    for x,y in [(-1.35,2.1),(.55,2.3),(-.85,3.85),(.95,4.15)]:
        chair(x,y,0,DEPTH)
        # Dedicated horizontal instrument rests prevent instruments floating over the seats.
        top=table(x+.48,y+.12,.35,.45,.61)
        prop('Ukulele_01',x+.48,y+.12,top+.002,max_size=.56,flat=True,yaw=20)
    rear_sign('课程安排与练习要求',w=1.3,h=.80)
    slot('practice',.1,DEPTH-.04,.80,.70,.35,'当日练习提示')
    pot(2.48,1.25,.025,.85,'pachira_aquatica_01')

def guesthouse_reception():
    # Reception desk sits across the rear left, with a side staff access gap.
    cube('Reception plinth',(-2.35,3.35,.025),(.15,4.05,.16),rubber,.004)
    cube('Reception joinery',(-2.4,3.31,.16),(.20,4.08,1.02),wood,.01)
    topmat=scanned_material('Reception stone top','Travertine009',1.7)
    cube('Reception countertop',(-2.44,3.28,1.02),(.24,4.12,1.065),topmat,.009)
    prop('classic_laptop',-1.55,3.8,1.068,max_size=.38,yaw=180)
    prop('brass_vase_02',-.28,3.8,1.068,max_size=.25)
    slot('front_desk',-1.1,3.278,.62,1.40,.34,'民宿名称与接待标识')
    prop('modern_arm_chair_01',1.75,2.2,.025,max_size=1.03,yaw=-30)
    top=prop('coffee_table_round_01',1.3,1.25,.025,max_size=.65)
    prop('binder_notebook',1.3,1.25,top+.002,max_size=.28,flat=True)
    prop('vintage_suitcase',2.35,3.65,.025,max_size=.65,yaw=-10)
    prop('modern_wooden_cabinet',-1.95,DEPTH-.34,.025,max_size=1.65)
    rear_sign('入住须知与早餐时间',w=1.3,h=.72)
    pot(1.25,DEPTH-.5,.025,1.1,'pachira_aquatica_01')
    slot('room_direction',2.35,DEPTH-.04,2.65,.85,.25,'客房方向标识',primary=False)
    pendant(-1.1,3.65,2.5,30)

def florist_workshop():
    top=table(-.65,2.75,2.0,1.03,.88)
    prop('watering_can_metal_01',-1.28,2.85,top+.002,max_size=.37)
    prop('garden_gloves_01',-.38,2.49,top+.002,max_size=.24,flat=True)
    prop('ceramic_vase_01',.03,2.85,top+.002,max_size=.34)
    prop('wicker_basket_02',-.74,2.8,.025,max_size=.48)
    for x,y,aid,sz in [(-2.35,4.8,'pachira_aquatica_01',1.25),(-1.30,5.5,'fern_02',.75),(1.0,5.5,'potted_plant_02',.8),
                       (2.35,4.8,'anthurium_botany_01',.9),(2.30,1.30,'potted_plant_01',.95)]:pot(x,y,.025,sz,aid)
    for j,y in enumerate([2.45,3.35]):
        top=table(2.5,y,.75,.7,.68+j*.25);pot(2.5,y,top+.002,.52,'potted_plant_04')
    shelf(-2.2,DEPTH-.25,1.3,items='pots')
    prop('wooden_bucket_02',-2.30,1.35,.025,max_size=.44)
    top=table(.15,DEPTH-.48,2.40,.63,.66)
    for x,aid in [(-.65,'anthurium_botany_01'),(.15,'fern_02'),(.95,'potted_plant_02')]:pot(x,DEPTH-.45,top+.003,.49,aid)
    prop('seeding_tray_01',-.35,3.0,.025,max_size=.50)
    prop('compost_bag_02',-1.4,3.05,.025,max_size=.42)
    rear_sign('花材价目与养护说明');slot('class',-WIDTH/2+.13,3.2,1.9,1.0,.65,'花艺体验课程',90)

def study_classroom():
    for y in [2.0,3.55]:
        for x in [-1.35,1.0]:
            z=table(x,y,1.55,.66,.75)
            for dx in [-.40,.40]:
                chair(x+dx,y-.62,x+dx,y+.2,size=.89)
                prop('binder_notebook',x+dx,y,z+.002,max_size=.25,flat=True,yaw=R.uniform(-8,8))
            prop('stationery_supplies',x+.10,y+.13,z+.003,max_size=.15)
    table(-1.75,5.45,1.5,.7,.8)
    prop('classic_laptop',-1.75,5.45,.803,max_size=.35)
    rear_sign('培训课程内容',x=-2.2,w=1.4,h=.92)
    slot('course_schedule',-WIDTH/2+.13,3.4,1.9,1.1,.72,'课程时间表',90)
    shelf(2.65,DEPTH-.26,.85,items='books')
    pot(-.65,DEPTH-.3,1.13,.31)

def staff_breakroom():
    # Counter and tiled backsplash meet with a real junction and individual cabinet doors.
    tile=scanned_material('Glazed ceramic splashback','Tiles107',1.2)
    cube('Counter carcass',(-2.75,DEPTH-.78,.12),(.20,DEPTH-.09,.88),wood,.007)
    cube('Worktop',(-2.80,DEPTH-.82,.88),(.24,DEPTH-.06,.92),scanned_material('Kitchen stone','Marble014',1.7),.007)
    cube('Splashback',(-2.8,DEPTH-.03,.95),(.25,DEPTH-.005,1.10),tile,.001)
    for i in range(5):
        x=-2.74+i*.585;cube('Cabinet door',(x,DEPTH-.804,.18),(x+.57,DEPTH-.78,.85),wood,.004)
        tube('Cabinet pull',[(x+.1,DEPTH-.82,.76),(x+.1,DEPTH-.85,.76),(x+.37,DEPTH-.85,.76),(x+.37,DEPTH-.82,.76)],.007,steel)
    prop('vintage_microwave',-2.20,DEPTH-.43,.923,max_size=.55)
    prop('vintage_electric_kettle',-.62,DEPTH-.43,.923,max_size=.30)
    prop('tea_set_01',-.03,DEPTH-.45,.923,max_size=.38)
    top=table(-.7,2.6,1.65,.87,.76)
    for x,y in [(-1.2,1.85),(-.20,1.85),(-1.2,3.35),(-.2,3.35)]:chair(x,y,x,2.6,'dining_chair_02',1.0)
    prop('wooden_bowl_01',-.65,2.6,top+.002,max_size=.27)
    prop('food_apple_01',-.67,2.60,top+.06,max_size=.075)
    prop('metal_trash_can',2.5,DEPTH-.5,.025,max_size=.54)
    rear_sign('值日表与茶水间公约',w=1.22,h=.74)
    slot('appliance',-1.65,DEPTH-.04,1.84,.82,.35,'电器使用说明',primary=False)
    pot(2.5,1.3,.025,.9,'pachira_aquatica_01')

def antique_showroom():
    for x in [-2.1,2.1]:
        shelf(x,DEPTH-.25,1.45,items='pots')
    for x,y,aid in [(-1.3,2.25,'brass_vase_04'),(.85,3.7,'bronze_whale_statue'),(-1.65,4.65,'carved_wooden_elephant')]:
        cube('Display plinth',(x-.34,y-.32,.025),(x+.34,y+.32,.86),wood,.008)
        prop(aid,x,y,.863,max_size=.42)
        slot('label_'+aid,x,y-.325,.68,.40,.16,'藏品说明与编号',primary=False)
    prop('chinese_commode',2.45,1.55,.025,max_size=1.30,yaw=-90)
    prop('vintage_grandfather_clock_01',-2.55,1.5,.025,max_size=2.02,yaw=90)
    rear_sign('展陈介绍与参观说明',x=.05,z=.75,w=1.45,h=.38)
    slot('exhibit',-WIDTH/2+.13,3.5,1.95,1.20,.70,'本期展品介绍',90)
    pendant(-1.3,2.25,2.55,35);pendant(.85,3.7,2.55,35)

exterior=shell();globals()[SCENE]()
# Continuous front aisle and gentle, eye-level camera path; no extreme wide-angle lens.
cam=bpy.data.objects.new('Interior review camera',bpy.data.cameras.new('Interior review camera'));s.collection.objects.link(cam);s.camera=cam
cam.data.lens=25;cam.data.sensor_width=36;cam.data.clip_start=.05;cam.data.clip_end=100;cam.rotation_mode='QUATERNION'
track=[]
cx,cy={'watch_repair':(1.55,-.8),'photo_studio':(-2.20,-.65),'guesthouse_reception':(-2.35,-.65),
       'florist_workshop':(1.35,-.8),'staff_breakroom':(-2.0,-.7)}.get(SCENE,(WIDTH*.37,-.48))
for f in range(1,82):
    t=(f-1)/80;t=t*t*(3-2*t);p=Vector((cx,cy,1.65)).lerp(Vector((cx*.82,cy+.3,1.61)),t);target=Vector((.05,DEPTH*.60,1.25))
    cam.location=p;cam.rotation_quaternion=(target-p).to_track_quat('-Z','Y');cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f)
    track.append({'frame':f,'position':list(p),'target':list(target)})
projections=[]
for f in [1,41,81]:
    s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    for rec in slots:
        ob=bpy.data.objects[rec['object_name']];coords=[ob.matrix_world@v.co for v in ob.data.vertices];uvs=[world_to_camera_view(s,cam,p) for p in coords]
        visible=0
        for u in [.15,.5,.85]:
            for v in [.15,.5,.85]:
                pt=coords[0].lerp(coords[1],u).lerp(coords[3].lerp(coords[2],u),v);direction=pt-cam.location
                hit,loc,normal,face,obj,_=s.ray_cast(dg,cam.location,direction.normalized(),distance=direction.length+.005)
                uv=world_to_camera_view(s,cam,pt)
                visible+=int(hit and obj.original==ob and 0<uv.x<1 and 0<uv.y<1 and uv.z>0)
        projections.append({'frame':f,'slot':rec['id'],'primary':rec['primary'],'visible_fraction':visible/9,
             'corners_px':[[p.x*576,(1-p.y)*320] for p in uvs],
             'width_px':(max(p.x for p in uvs)-min(p.x for p in uvs))*576,'height_px':(max(p.y for p in uvs)-min(p.y for p in uvs))*320})
qa={'passed':all(any(p['primary'] and p['visible_fraction']>=.66 and p['width_px']>=22 and p['height_px']>=9 for p in projections if p['frame']==f) for f in [1,41,81]),'criteria':'At least one primary carrier per sampled frame: >=6/9 visible samples, width >=22px, height >=9px. Small secondary tags may require closer downstream cameras.','projections':projections}
s.frame_set(41);bpy.context.view_layer.update();s.render.threads=4;s.cycles.samples=112;s.cycles.adaptive_threshold=.012
for im in bpy.data.images:
    if im.filepath:im.filepath=bpy.path.abspath(im.filepath,library=im.library)
bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
sources=[im.filepath for im in bpy.data.images if im.source=='FILE']
assert all(Path(p).is_relative_to(AS) for p in sources),sources
assert all(Path(p).exists() for p in sources)
bpy.ops.file.pack_all();s.render.filepath=str(OUT/'preview_0041.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(SCENE+'.blend')),compress=True)
manifest={'id':'interior_'+SCENE,'label':LABEL,'objects':len(s.objects),'assets':assets,'materials':materials,'image_sources':sources,'text_slots':slots,'camera':track,'exterior':exterior,'chair_checks':chair_checks,
 'library_only':True,'layout':'independent room layout; no hardware-shop recipe used','reference_quality':'first five finalized interiors','resolution':[576,320],'fps':16,'timeline_frames':81,'preview_only':True,'full_render_enabled':False,'visibility_qa_passed':qa['passed']}
for name,data in [('manifest.json',manifest),('text_slots.json',slots),('text_slot_projections.json',projections),('visibility_qa.json',qa)]:
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2))
p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='CUDA';p.get_devices()
for d in p.devices:d.use=d.type=='CUDA'
assert any(d.use for d in p.devices);s.cycles.device='GPU'
s.frame_set(41);bpy.ops.render.render(write_still=True)
(OUT/'complete.json').write_text(json.dumps({'frames':[41],'full_render_enabled':False}))
print('INTERIOR_DONE',SCENE,'VISIBILITY',qa['passed'],flush=True)
