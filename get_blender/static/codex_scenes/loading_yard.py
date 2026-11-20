"""A working, dry factory dispatch yard. CC0 assets; static CPU scene."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *

s=reset(); rng=random.Random(147)
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
s.view_settings.exposure=.40
bpy.context.preferences.filepaths.save_version=0
concrete=pbr('Concrete047A',3.1,tint=(.70,.70,.66),rough=.92,bump=.24)
brick=pbr('Bricks108B',.83,tint=(.69,.62,.53),bump=.20)
footing=pbr('Concrete034',1.9,tint=(.46,.46,.42),bump=.22)
sheet=pbr('Metal046B',2.,tint=(.34,.41,.37),rough=.79,bump=.18)
shutter=pbr('Metal061B',1.5,tint=(.46,.51,.46),rough=.8,bump=.17)
wood=flat('yard_weathered_plywood',(.32,.24,.13),.88)
wn=wood.node_tree; wb=next(n for n in wn.nodes if n.type=='BSDF_PRINCIPLED')
wt=wn.nodes.new('ShaderNodeTexCoord');wm=wn.nodes.new('ShaderNodeVectorMath');wm.operation='MULTIPLY';wm.inputs[1].default_value=(3.5,3.5,.22)
wn.links.new(wt.outputs['Object'],wm.inputs[0]);wg=wn.nodes.new('ShaderNodeTexNoise');wg.inputs['Scale'].default_value=8;wg.inputs['Detail'].default_value=4;wg.inputs['Roughness'].default_value=.7
wn.links.new(wm.outputs[0],wg.inputs['Vector']);wr=wn.nodes.new('ShaderNodeValToRGB');wr.color_ramp.elements[0].color=(.12,.075,.034,1);wr.color_ramp.elements[1].color=(.48,.36,.21,1)
wn.links.new(wg.outputs['Fac'],wr.inputs[0]);wn.links.new(wr.outputs[0],wb.inputs['Base Color']);wbum=wn.nodes.new('ShaderNodeBump');wbum.inputs['Strength'].default_value=.16;wbum.inputs['Distance'].default_value=.006
wn.links.new(wg.outputs['Fac'],wbum.inputs['Height']);wn.links.new(wbum.outputs[0],wb.inputs['Normal'])
steel=flat('yard_oxidized_steel',(.12,.145,.13),.77,.45)
zinc=flat('yard_galvanized_wire',(.32,.36,.34),.65,.65)
rubber=flat('yard_bumper_rubber',(.024,.029,.027),.94)
yellow=flat('yard_old_ochre_paint',(.51,.34,.065),.86)
seam=flat('yard_expansion_seal',(.115,.12,.108),.97)
lampmat=flat('yard_warm_diffuser',(.7,.62,.4),.6,emit=(1,.72,.38),strength=2.)
# Large-scale dry tonal variation prevents uniform or wet-looking paving.
nt=concrete.node_tree; bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
src=bs.inputs['Base Color'].links[0].from_socket
noise=nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=.34
tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],noise.inputs['Vector'])
ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color=(.57,.57,.54,1); ramp.color_ramp.elements[1].color=(1,1,1,1)
nt.links.new(noise.outputs['Fac'],ramp.inputs[0]); mix=nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type='MULTIPLY'; mix.inputs[0].default_value=.72
nt.links.new(src,mix.inputs[1]);nt.links.new(ramp.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])

def rods(name, lines, radius, mat, sides=8):
    verts=[];faces=[]
    for a,b in lines:
        a,b=Vector(a),Vector(b); d=(b-a).normalized(); ref=Vector((0,0,1)) if abs(d.z)<.95 else Vector((1,0,0))
        u=d.cross(ref).normalized()*radius;v=d.cross(u).normalized()*radius; off=len(verts)
        for p in (a,b):
            for i in range(sides):verts.append(tuple(p+u*math.cos(i*math.tau/sides)+v*math.sin(i*math.tau/sides)))
        faces.extend(tuple(off+k for k in f) for f in [tuple(range(sides-1,-1,-1)),tuple(range(sides,sides*2))])
        for i in range(sides):j=(i+1)%sides;faces.append((off+i,off+j,off+sides+j,off+sides+i))
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(mat)
    ob=bpy.data.objects.new(name,me);s.collection.objects.link(ob);return ob

def rod(name,a,b,r,mat):return rods(name,[(a,b)],r,mat)
def pallet(name,x,y,z=0,yaw=0):
    objs=[]
    for xx in (-.46,0,.46):
        for yy in (-.42,0,.42):objs.append(box(name+'_block',(x+xx-.065,y+yy-.07,z+.04),(x+xx+.065,y+yy+.07,z+.12),wood,.006))
    for yy in (-.42,0,.42):objs.append(box(name+'_base',(x-.6,y+yy-.065,z),(x+.6,y+yy+.065,z+.04),wood,.004))
    for i in range(7):
        xx=x-.6+i*.176;objs.append(box(name+'_deck',(xx,y-.5,z+.12),(xx+.145,y+.5,z+.16),wood,.004))
    if yaw:
        M=Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation((-x,-y,0))
        for o in objs:o.data.transform(M)
    return z+.16

def shipping_case(name,x,y,z,w=1.22,d=1.0,h=1.12,yaw=0):
    objs=[box(name+'_body',(x-w/2,y-d/2,z),(x+w/2,y+d/2,z+h),wood,.012)]
    for yy in (-d/2-.024,d/2+.024):
        for xx in (-w/2+.065,w/2-.065):objs.append(box(name+'_batten',(x+xx-.055,y+yy-.025,z),(x+xx+.055,y+yy+.025,z+h),wood,.004))
        for zz in (.11,h-.11):objs.append(box(name+'_cross',(x-w/2,y+yy-.026,z+zz-.045),(x+w/2,y+yy+.026,z+zz+.045),wood,.004))
        for i in range(1,8):objs.append(box(name+'_joint',(x-w/2+i*w/8-.002,y+yy-.027,z+.02),(x-w/2+i*w/8+.002,y+yy+.027,z+h-.02),seam))
        for xx in (-w/2+.065,w/2-.065):
            for zz in (.12,h-.12):objs.append(rod(name+'_nail',(x+xx,y+yy-.03,z+zz),(x+xx,y+yy+.03,z+zz),.009,steel))
    for xx in (-w*.27,w*.27):objs.append(box(name+'_strap',(x+xx-.016,y-d/2-.008,z+h),(x+xx+.016,y+d/2+.008,z+h+.008),steel))
    if yaw:
        M=Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation((-x,-y,0))
        for o in objs:o.data.transform(M)

box('yard_concrete',(-17,-14,-.22),(17,15,0),concrete)
for x in (-10,-5,0,5,10):box('slab_joint',(x-.009,-9,.001),(x+.009,8,.003),seam)
for y in (-8,-3,2,7):box('slab_joint',(-11,y-.009,.001),(11,y+.009,.003),seam)
# Hairline cracks stay matte and narrow; no water or polished surfaces.
for i in range(22):
    x,y=rng.uniform(-10,10),rng.uniform(-8,7);pts=[(x,y,.004)]
    for j in range(rng.randint(3,6)):
        x+=rng.uniform(-.27,.27);y+=rng.uniform(.13,.38);pts.append((x,y,.004))
    rods('dry_hairline_crack',list(zip(pts,pts[1:])),.003,seam,5)

# Tall north factory; open clerestories have deep, opaque interior behind them.
wall('factory_front',(-11,8),(11,8),4.5,.35,brick,
     [(7.1,10.9,0,3.9),(12.0,15.6,0,3.9),(17.0,20.6,0,3.9)],frame=steel)
wall('factory_upper',(-11,8),(11,8),1.7,.35,brick,
     [(1,4,4.7,5.6),(6,9,4.7,5.6),(11,14,4.7,5.6),(16,19,4.7,5.6)],z0=4.5,frame=steel)
box('factory_rear',(-11,11,0),(11,11.3,6.2),brick)
box('factory_roof',(-11.3,7.8,6.2),(11.3,11.4,6.36),sheet)
wall('factory_west',(-11,8),(-11,11),6.2,.3,brick)
wall('factory_east',(11,8),(11,11),6.2,.3,brick)
for a,b in ((-10,-7),(-5,-2),(0,3),(5,8)):
    mullions('clerestory',(a,8),(b,8),4.7,5.6,steel,5,2)
    light('AREA',((a+b)/2,8.02,5.15),1,size=(b-a,.9),rot=(90,0,0),portal=True,name='clerestory_portal')
for x in (-10.7,-5.3,-.5,4.4,10.6):
    box('brick_pier',(x-.15,7.68,0),(x+.15,8.05,6.19),brick,.015)
    box('pier_base',(x-.22,7.60,0),(x+.22,8.12,.38),footing,.03)
for n,a,b in [('bay_A',-3.9,-.1),('bay_B',1,4.6),('bay_C',6,9.6)]:
    for i in range(39):
        z=i*.1
        pre=n if .6<=z<=2.1 else 'roller_upper_lower'
        box(pre+'_slat',(a,7.97,z+.004),(b,8.035,z+.096),shutter,.007)
    for x in (a-.07,b+.07):box('door_track',(x-.055,7.85,0),(x+.055,8.1,3.96),steel,.01)
    box('roller_hood',(a-.14,7.63,3.92),(b+.14,8.2,4.24),sheet,.045)
    for x in (a+.38,b-.38):box('rubber_dock_bumper',(x-.13,7.67,.23),(x+.13,7.9,.89),rubber,.035)
    rod('shutter_lift_handle',((a+b)/2-.18,7.90,.85),((a+b)/2+.18,7.90,.85),.018,steel)
    for x in (a-.37,b+.37):
        rod('bollard',(x,7.2,0),(x,7.2,1.12),.075,yellow)
        for z in (.3,.69):rod('bollard_dark_band',(x,7.2,z),(x,7.2,z+.13),.077,rubber)

# A low return shed and canopy break the yard into genuinely distinct spaces.
box('return_shed',(-11,1,0),(-6.1,7.7,3.48),brick,.02)
box('return_footing',(-6.13,1,0),(-6.03,7.7,.38),footing)
box('shed_roof',(-11.2,.8,3.48),(-5.82,7.9,3.65),sheet,.02)
box('service_door',(-6.04,2.0,.03),(-5.97,3.12,2.30),shutter,.01)
for y in (1.96,3.16):box('door_jamb',(-6.09,y-.035,0),(-5.91,y+.035,2.37),steel)
box('door_jamb_top',(-6.09,1.93,2.3),(-5.91,3.2,2.38),steel)
rod('service_handle',(-5.92,2.17,.95),(-5.92,2.17,1.12),.02,steel)
box('dispatch_canopy',(-6.05,4.0,3.32),(-2.8,7.8,3.43),sheet,.02)
for y in (4.1,7.5):
    box('canopy_post',(-3.04,y-.065,0),(-2.91,y+.065,3.35),steel,.008)
    box('post_foot',(-3.16,y-.18,0),(-2.79,y+.18,.11),footing,.015)
    rod('canopy_brace',(-2.98,y,2.65),(-3.7,y,3.31),.035,steel)
for y in (4.12,5.8,7.5):box('canopy_rafter',(-6,y-.045,3.18),(-2.87,y+.045,3.32),steel)
for x in (-10.6,10.65):
    rod('downpipe',(x,7.58,.1),(x,7.58,6.15),.065,steel)
    for z in (.6,2.1,3.6,5.1):box('pipe_bracket',(x-.10,7.55,z),(x+.10,7.83,z+.035),steel)
box('gutter',(-11.2,7.55,6.10),(11.2,7.79,6.26),steel,.025)

# Covered dispatch bench: cartons, boxes and a small returns rack.
box('dispatch_bench_top',(-5.85,4.0,.88),(-5.13,6.5,.96),wood,.015)
for x in (-5.78,-5.21):
    for y in (4.1,6.4):box('bench_leg',(x-.035,y-.035,0),(x+.035,y+.035,.88),steel)
for y in (4.28,4.87,5.5,6.12):place('cardboard_box_01',-5.47,y,z=.96,yaw=rng.uniform(78,100),name='dispatch_carton')
place('metal_toolbox',-5.47,5.48,z=1.3,yaw=90,name='dispatch_tools')
place('steel_frame_shelves_01',-5.69,6.96,yaw=90,name='returns_rack')
for lv in shelf_levels(-5.69,6.96,2.3):
    for yy in (6.67,7.19):place('plastic_crate_02',-5.69,yy,z=lv,yaw=90,scale=.86,name='rack_bins')
place('wooden_broom',-5.87,3.60,yaw=90,name='broom')
place('hand_truck',-4.30,4.55,yaw=-25,name='truck_dispatch')

# Named textured cargo stacks are revisit anchors at walking eye height.
for name,x,y,h,yaw in [('cargo_A',-1.9,1.0,1.26,-3),('cargo_B',-.48,1.15,1.08,2),('cargo_C',-1.9,2.23,1.42,-1),('cargo_D',7.9,-2.1,1.23,5),('cargo_E',9.35,-2.0,1.46,0)]:
    z=pallet(name+'_pallet',x,y,yaw=yaw)
    shipping_case(name,x,y,z,h=h,yaw=yaw)
    if name in ('cargo_A','cargo_C','cargo_D'):
        place('wooden_crate_02',x,y,z=z+h+.008,yaw=yaw+rng.uniform(-3,3),name=name+'_top')
for j,(x,y) in enumerate(((.95,6.15),(2.3,6.35),(9.5,5.9),(-8.7,-.05))):
    z=pallet('stock_pallet',x,y,yaw=0)
    for layer in range(3 if j<2 else 2):
        for dy in (-.27,.27):place('wooden_crate_02',x,y+dy,z=z+layer*top('wooden_crate_02'),yaw=rng.uniform(-1.5,1.5),name='stock_'+str(j))
for k in range(5):pallet('empty_pallet',-9.45,.05,z=k*.16,yaw=2 if k%2 else 0)
for k in range(3):pallet('empty_pallet_short',-7.9,-.05,z=k*.16,yaw=-3)
for group,x,y in [('drums_north',6.3,5.6),('drums_east',9.55,2.4)]:
    z=pallet(group+'_pallet',x,y)
    for i,(dx,dy) in enumerate(((-.29,-.27),(.29,-.27),(-.29,.27),(.29,.27))):
        place('Barrel_01' if i%2==0 else 'Barrel_02',x+dx,y+dy,z=z,yaw=rng.uniform(0,360),name=group)
    place('Barrel_02',x-.29,y-.27,z=z+top('Barrel_01'),yaw=61,name=group+'_upper')
place('barrel_03',8.5,3.0,yaw=77,name='loose_drum')
place('hand_truck',4.9,5.5,yaw=25,name='truck_bays')
place('industrial_storage_cart',3.8,-.2,yaw=-12,name='parts_cart')
place('portable_generator',10,6.85,yaw=180,name='generator')
place('utility_box_02',10.5,7.47,name='electrical_cabinet')
place('utility_box_01',.35,7.52,name='switchgear')
place('power_box_01',-5.93,3.65,z=1.2,yaw=90,name='shed_power')

# Static protected vehicles in a separate fenced parking pocket.
place('covered_car',-8.55,-5.15,yaw=-3,name='covered_car_west')
place('covered_car',-5.7,-5.65,yaw=4,name='covered_car_east')
for i,(x,y,yaw) in enumerate(((-9,-2.2,2),(-7.05,-2.15,-2),(-4.85,-2.3,4),(3.7,-7.0,-7),(5.5,-6.85,3))):
    place('concrete_road_barrier_02',x,y,yaw=yaw,exact=['concrete_road_barrier_02_LOD0'],name='barrier_'+str(i))
place('old_tyre',-10.25,-1.25,yaw=20,name='discarded_tyre')
for x in (-10.1,-7.15,-4.15):
    for j in range(9):box('worn_parking_line',(x,-7.8+j*.52,.005),(x+.075,-7.8+j*.52+rng.uniform(.24,.46),.007),yellow)
for x in (-3.7,5.2):
    for j in range(10):box('loading_lane_paint',(x,-5.9+j*.8,.004),(x+.055,-5.9+j*.8+.45,.007),yellow)

# Chain-link made of real opaque wire geometry (no transparency planes).
def fence(name,a,b):
    a,b=Vector(a),Vector(b);L=(b-a).length;u=(b-a)/L;Z=Vector((0,0,1)); count=math.ceil(L/2.4)
    for k in range(count+1):
        p=a+(b-a)*k/count;rod(name+'_post',p,p+Z*2.35,.038,zinc)
        box(name+'_foot',(p.x-.09,p.y-.09,0),(p.x+.09,p.y+.09,.14),footing,.012)
    for z in (.12,2.24):rod(name+'_rail',a+Z*z,b+Z*z,.022,zinc)
    lines=[];h=2.1
    for slope in (-1,1):
        for k in range(-int(h/.13)-2,int(L/.13)+int(h/.13)+2):
            q=k*.13
            # x=q+slope*z, clipped to [0,L]
            if slope<0:lo=max(0,q-L);hi=min(h,q)
            else:lo=max(0,-q);hi=min(h,L-q)
            if hi>lo:lines.append((a+u*(q+slope*lo)+Z*(lo+.15),a+u*(q+slope*hi)+Z*(hi+.15)))
    rods(name+'_mesh',lines,.0038,zinc,5)
fence('east_fence',(11,-9,0),(11,8,0))
fence('west_fence',(-11,-9,0),(-11,1,0))
fence('south_fence_left',(-11,-9,0),(-1.5,-9,0))
fence('south_fence_right',(4.2,-9,0),(11,-9,0))
fence('sliding_gate',(-1.5,-9.05,0),(4.2,-9.05,0))
for x in (-10.8,10.8):
    place('modular_electricity_poles',x,-8.4,only=['preset_03_'],name='electricity_pole')
for dy in (-.18,.18):
    pts=[(-10.8+21.6*i/30,-8.4+dy,6.45-.85*math.sin(math.pi*i/30)) for i in range(31)]
    rods('overhead_cable',list(zip(pts,pts[1:])),.012,rubber)
# Beyond the fence: subdued neighbouring industrial massing, no horizon cutout.
box('neighbour_east',(14,-12,0),(18,13,4.9),brick)
neighbour=flat('yard_neighbour_cladding',(.29,.32,.28),.88,.2)
box('neighbour_south',(-17,-15,0),(17,-13,3.2),neighbour)
for i in range(170):
    x=-17+i*.2;box('neighbour_rib',(x,-12.98,0),(x+.045,-12.92,3.2),neighbour,.008)
box('neighbour_roof_edge',(-17,-13.1,3.15),(17,-12.85,3.27),steel,.012)

# Small dry scraps and splinters gather at edges, never through the walking routes.
for i in range(44):
    x,y=(rng.uniform(8.8,10.8),rng.uniform(-7,6)) if i%2 else (rng.uniform(-10.7,-7.3),rng.uniform(-1.3,.6))
    box('wood_offcut',(x,y,.002),(x+rng.uniform(.07,.30),y+rng.uniform(.025,.07),rng.uniform(.012,.035)),wood,.003)
for x,y in ((-.0,7.7),(5.25,7.7),(10.15,7.7)):
    box('bulkhead_fixture',(x-.22,y-.12,3.24),(x+.22,y+.1,3.47),steel,.025)
    box('bulkhead_diffuser',(x-.17,y-.135,3.28),(x+.17,y-.12,3.42),lampmat,.012)
    light('POINT',(x,y-.22,3.30),35,col=(1,.72,.42),size=.14,name='bay_practical')
box('canopy_light_housing',(-4.92,5.35,3.15),(-3.87,5.52,3.23),steel,.02)
box('canopy_light_diffuser',(-4.85,5.37,3.13),(-3.94,5.50,3.15),lampmat)
light('AREA',(-4.4,5.43,3.10),85,col=(1,.8,.57),size=(1,.18),name='canopy_practical')
world_hdri('abandoned_tank_farm_01',.8,55)
anchors=['bay_A','bay_B','bay_C','cargo_A','cargo_B','cargo_C','cargo_D','cargo_E','stock_0','stock_1','drums_north','drums_east','returns_rack','covered_car_west','covered_car_east','electrical_cabinet']
print('MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'loading_yard.blend',anchors,[-10.5,-8.3,10.5,7.45],dict(kind='outdoor',floor_max=.12))
preview(ROOT/'previews'/'loading_yard',[
    ((1.8,-5.8,1.5),(-1.0,6.7,2.1)),
    ((7.3,3.7,1.5),(-6.0,-3.7,1.5)),
    ((.5,-7.0,1.5),(-7.8,-3.8,1.7)),
    ((2.4,-4.8,1.5),(10.2,-.4,1.9)),
    ((-3.85,3.3,1.5),(-5.5,5.3,1.35)),
    ((1.6,3.0,1.5),(-.8,1.4,1.3)),
],samples=48,threads=16)
