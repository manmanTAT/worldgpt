"""A small, old machine works with northlight roof and a separate service bay."""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *

s=reset(); rng=random.Random(416)
s.view_settings.exposure=.5
s.cycles.device='CPU'; s.render.threads_mode='FIXED'; s.render.threads=16
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.filepaths.file_preview_type='NONE'
floor=pbr('Concrete046',2.6,tint=(.64,.61,.55),bump=.27)
brick=pbr('Bricks109A',1.05,tint=(.57,.48,.39),bump=.25)
paint=pbr('Plaster004',2.1,tint=(.29,.36,.33),bump=.16)
roof=pbr('CorrugatedSteel009',1.8,tint=(.43,.46,.44),bump=.22)
steel=pbr('Metal041A',1.4,tint=(.29,.32,.31),rough=.7,bump=.22)
rust=pbr('Metal063',1.1,tint=(.48,.33,.21),rough=.78,bump=.25)
blue=pbr('Metal032',1.5,tint=(.16,.25,.29),rough=.65,bump=.24)
wood=pbr('Wood051',1.65,tint=(.32,.24,.16),rough=.86,bump=.3)
yellow=flat('old ochre paint',(.47,.29,.055),.77)
dark=flat('blackened iron',(.045,.052,.049),.75,.55)
metal=flat('machined dull steel',(.28,.3,.28),.48,.75)
rubber=flat('rubber',(.024,.027,.024),.91)
bulb=flat('warm fluorescent diffuser',(.78,.73,.56),.5,emit=(1,.83,.52),strength=3)

def mottled(mat,scale,low):
    nt=mat.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    old=b.inputs['Base Color'].links[0].from_socket
    tex=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=scale
    noise.inputs['Detail'].default_value=4;nt.links.new(tex.outputs['Object'],noise.inputs['Vector'])
    ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.22;ramp.color_ramp.elements[0].color=(low,low,low,1)
    ramp.color_ramp.elements[1].position=.7
    nt.links.new(noise.outputs['Fac'],ramp.inputs[0]);mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
    nt.links.new(old,mix.inputs[1]);nt.links.new(ramp.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],b.inputs['Base Color'])
mottled(floor,1.1,.23)
mottled(wood,4,.46)
mottled(blue,5,.48)

def beam(name,a,b,width,depth,mat):
    a,b=Vector(a),Vector(b); mid=(a+b)*.5
    ob=box(name,(-width/2,-depth/2,-(b-a).length/2),(width/2,depth/2,(b-a).length/2),mat,.006)
    M=Matrix.Translation(mid)@(b-a).to_track_quat('Z','Y').to_matrix().to_4x4()
    ob.data.transform(M);return ob

def cyl(name,a,b,r,mat,n=20):
    a,b=Vector(a),Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=r,depth=(b-a).length,location=(a+b)*.5)
    ob=bpy.context.object;ob.name=name;ob.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
    bpy.context.view_layer.update();ob.data.transform(ob.matrix_world);ob.matrix_world=Matrix.Identity(4)
    ob.data.materials.append(mat)
    for p in ob.data.polygons:p.use_smooth=len(p.vertices)==4
    return ob

def tube(name,pts,r,mat):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=3
    sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
    for p,co in zip(sp.points,pts):p.co=(*co,1)
    ob=bpy.data.objects.new(name,cu);s.collection.objects.link(ob);cu.materials.append(mat)
    bpy.context.view_layer.objects.active=ob;ob.select_set(True)
    bpy.ops.object.convert(target='MESH');ob.select_set(False);return ob

def panel(name,verts,mat):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],[tuple(range(len(verts)))]);me.materials.append(mat)
    ob=bpy.data.objects.new(name,me);s.collection.objects.link(ob);return ob

def bench(name,x,y,length=2.6,depth=.85):
    box(name+'_top',(x-length/2,y-depth/2,.86),(x+length/2,y+depth/2,.94),wood,.015)
    for dx in (-length/2+.11,length/2-.11):
        for dy in (-depth/2+.1,depth/2-.1):
            box(name+'_leg',(x+dx-.035,y+dy-.035,0),(x+dx+.035,y+dy+.035,.86),steel,.005)
    box(name+'_lower',(x-length/2+.06,y-depth/2+.04,.22),(x+length/2-.06,y+depth/2-.04,.27),wood,.008)
    box(name+'_apron',(x-length/2,y-depth/2,.69),(x+length/2,y-depth/2+.05,.86),blue,.005)
    for dx in (-length/2+.12,length/2-.12):
        cyl(name+'_bolt',(x+dx,y-depth/2-.008,.79),(x+dx,y-depth/2,.79),.014,metal,6)
    return .94

def lying(aid,x,y,z,yaw=0):
    obs=place(aid,0,0,0,name='loose_'+aid)
    R=Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Rotation(math.pi/2,4,'X')
    for o in obs:o.matrix_world=R@o.matrix_world
    bpy.context.view_layer.update();ps=[o.matrix_world@Vector(p) for o in obs for p in o.bound_box]
    lo=Vector(tuple(min(p[i] for p in ps) for i in range(3)));hi=Vector(tuple(max(p[i] for p in ps) for i in range(3)))
    T=Matrix.Translation((x-(lo.x+hi.x)/2,y-(lo.y+hi.y)/2,z-lo.z))
    for o in obs:o.matrix_world=T@o.matrix_world

def tray(name,x,y,z,w=.35,d=.27):
    box(name+'_base',(x-w/2,y-d/2,z),(x+w/2,y+d/2,z+.018),blue,.008)
    for a in (-1,1):
        box(name+'_rim',(x-w/2,y+a*d/2-.012,z),(x+w/2,y+a*d/2+.012,z+.08),blue,.006)
        box(name+'_rim',(x+a*w/2-.012,y-d/2,z),(x+a*w/2+.012,y+d/2,z+.08),blue,.006)
    for k in range(rng.randint(5,9)):
        xx=x+rng.uniform(-w*.35,w*.35);yy=y+rng.uniform(-d*.3,d*.3)
        cyl(name+'_billet',(xx,yy,z+.02),(xx,yy,z+.02+rng.uniform(.025,.065)),rng.uniform(.015,.035),metal,12)

def cabinet(name,x,y,w=1.05):
    box(name+'_body',(x-w/2,y-.29,.08),(x+w/2,y+.29,1.52),blue,.018)
    for k in range(6):
        z=.16+k*.215
        box(name+'_drawer',(x-w/2+.035,y-.31,z),(x+w/2-.035,y-.295,z+.194),steel,.008)
        box(name+'_handle',(x-.17,y-.355,z+.07),(x+.17,y-.315,z+.095),dark,.007)
        for dx in (-.18,.18):box(name+'_mount',(x+dx-.015,y-.344,z+.055),(x+dx+.015,y-.3,z+.11),metal)
    for dx in (-w/2+.09,w/2-.09):
        for dy in (-.21,.21):box(name+'_foot',(x+dx-.04,y+dy-.04,0),(x+dx+.04,y+dy+.04,.08),dark)
    tray(name+'_stock',x-.19,y,1.52,.42,.3)
    place('metal_jug',x+.32,y+.02,z=1.52,scale=.75,name=name+'_oil')

# 140 m2 hall. The service room has a low solid partition and a broad doorway.
box('concrete slab',(-7.2,-5.2,-.2),(7.2,5.2,0),floor)
wall('west',(-7,-5),(-7,5),5.1,.3,brick)
wall('east',(7,-5),(7,5),5.1,.3,brick,[(1.0,3.5,2.2,3.9)],frame=steel)
wall('north',(-7,5),(7,5),5.1,.3,brick)
wall('south',(-7,-5),(7,-5),5.1,.3,brick,[(1,4.2,2.5,4.15),(8.7,11.7,2.5,4.15)],frame=steel)
for name,lo,hi in [('w',(-6.843,-4.85,.12),(-6.82,4.85,1.65)),('e',(6.82,-4.85,.12),(6.843,4.85,1.65)),('n',(-6.85,4.82,.12),(6.85,4.843,1.65)),('s',(-6.85,-4.843,.12),(6.85,-4.82,1.65))]:
    box('painted dado '+name,lo,hi,paint)
for yy in (-4.8,4.8):box('concrete wall plinth',(-6.82,yy-.045,0),(6.82,yy+.045,.16),steel)
for xx in (-6.8,6.8):box('concrete wall plinth',(xx-.045,-4.8,0),(xx+.045,4.8,.16),steel)
wall('service partition',(2,1.1),(2,5),3.1,.17,paint,[(.9,2.6,0,2.5)],frame=steel,base=steel)
wall('service return',(2,1.1),(3.55,1.1),3.1,.17,paint,base=steel)
box('service crown',(1.88,1.0,3.1),(2.12,4.86,3.22),steel)
box('service crown',(2,1.0,3.1),(3.6,1.22,3.22),steel)
# Open sawtooth northlights, with opaque slopes and closed triangular end walls.
for row in range(3):
    ya=-5+row*10/3;yb=ya+10/3
    panel('roof slope', [(-7.15,ya,6.4),(7.15,ya,6.4),(7.15,yb,5.1),(-7.15,yb,5.1)],roof)
    for x in (-7,7):panel('sawtooth end',[(x,ya,5.1),(x,ya,6.4),(x,yb,5.1)],brick)
    for z in (5.13,6.36):box('northlight sill',(-7.1,ya-.045,z-.045),(7.1,ya+.045,z+.045),steel)
    mullions('roof glazing bars',(-7,ya),(7,ya),5.18,6.34,steel,18,2,.045,.045)
    light('AREA',(0,ya+.06,5.75),1,size=(13.6,1.16),rot=(90,0,0),portal=True,name='northlight portal')
    for x in (-6.4,-2.3,2.3,6.4):
        beam('roof rafter',(x,ya,6.3),(x,yb,5.0),.11,.12,steel)
        beam('truss tie',(x,ya,4.98),(x,yb,4.98),.08,.1,steel)
        for k in range(4):
            u=k/4;v=(k+1)/4
            beam('truss diagonal',(x,ya+u*(yb-ya),4.98),(x,ya+v*(yb-ya),6.3-1.3*v),.037,.045,steel)
    for u in (.3,.6,.85):
        box('roof purlin',(-7,ya+u*(yb-ya)-.035,6.4-1.3*u-.12),(7,ya+u*(yb-ya)+.035,6.4-1.3*u),steel)
for a,b in ((-6,-2.8),(1.7,4.7)):
    mullions('south factory window',(a,-5),(b,-5),2.5,4.15,steel,5,3)
    light('AREA',((a+b)/2,-4.96,3.3),1,size=(b-a,1.65),rot=(90,0,0),portal=True)
mullions('east factory window',(7,-4),(7,-1.5),2.2,3.9,steel,4,3)
light('AREA',(6.96,-2.75,3.05),1,size=(2.5,1.7),rot=(90,0,-90),portal=True)
world_hdri('abandoned_tank_farm_04',1.2,35)

# Riveted columns and the stationary overhead bridge crane.
for x in (-6.4,6.4):
    for y in (-4.5,-.1,4.5):
        box('column web',(x-.045,y-.14,0),(x+.045,y+.14,4.92),steel)
        for dx in (-.14,.14):box('column flange',(x+dx-.025,y-.17,0),(x+dx+.025,y+.17,4.92),steel)
        box('column base',(x-.24,y-.25,0),(x+.24,y+.25,.07),rust,.01)
        for dx in (-.18,.18):
            for dy in (-.19,.19):cyl('holding down bolt',(x+dx,y+dy,.07),(x+dx,y+dy,.115),.025,dark,6)
    for z in (4.25,4.54):box('crane runway flange',(x-.19,-4.85,z),(x+.19,4.85,z+.045),rust)
    box('crane runway web',(x-.04,-4.85,4.25),(x+.04,4.85,4.58),steel)
    box('crane rail',(x-.035,-4.85,4.59),(x+.035,4.85,4.66),metal)
for y in (-.6,.05):
    box('ochre crane girder',(-6.65,y-.065,4.57),(6.65,y+.065,4.98),yellow,.015)
    for z in (4.57,4.94):box('crane beam flange',(-6.65,y-.16,z),(6.65,y+.16,z+.06),yellow,.008)
    for x in range(-6,7):box('crane stiffener',(x-.025,y-.085,4.62),(x+.025,y+.085,4.94),rust)
box('hoist trolley',(-3.1,-.83,4.99),(-2.35,.29,5.17),steel,.025)
cyl('hoist drum',(-2.8,-.62,4.87),(-2.8,.05,4.87),.17,dark)
for y in (-.43,-.12):cyl('hoist cable',(-2.8,y,3.03),(-2.8,y,4.84),.013,dark,12)
box('hook block',(-2.96,-.51,2.83),(-2.64,-.04,3.09),yellow,.06)
hook=[(-2.8,-.27,2.84),(-2.8,-.27,2.67),(-2.68,-.27,2.52),(-2.5,-.27,2.54),(-2.44,-.27,2.68)]
tube('crane hook',hook,.04,dark)
# Practical strip lamps suspended from structural ties, with visible rods and trays.
for x,y in ((-4,-2.9),(.1,-2.9),(-3.4,3.2),(4.7,3.2),(4.7,-2.9)):
    for dx in (-.62,.62):cyl('fixture suspension',(x+dx,y,3.7),(x+dx,y,4.98),.008,steel,12)
    box('strip light housing',(x-.78,y-.13,3.63),(x+.78,y+.13,3.73),steel,.018)
    for dy in (-.07,.07):cyl('fluorescent tube',(x-.68,y+dy,3.6),(x+.68,y+dy,3.6),.025,bulb)
    light('AREA',(x,y,3.55),155,col=(1,.86,.64),size=(1.4,.24),name='fluorescent practical')

# Scraped walkway lines. A 2.0 m main aisle and a branch into the service room.
for y in (-1.62,.62):
    xx=-6.1
    while xx<6:
        leng=rng.uniform(.3,.85)
        box('worn aisle marking',(xx,y,.001),(min(6,xx+leng),y+.07,.0025),yellow)
        xx+=leng+rng.uniform(.006,.035)
for x in (3.8,5.8):box('service walking line',(x,.65,.001),(x+.065,3.65,.003),yellow)
# Expansion joints in the concrete; slightly irregular stains, opaque matte dirt.
joint=flat('floor joint dirt',(.09,.085,.07),.96)
for x in (-4.5,-.5,3.5):box('slab joint',(x-.009,-4.8,.0003),(x+.009,4.8,.0007),joint)
for y in (-2.7,1.7):box('slab joint',(-6.8,y-.007,.0003),(6.8,y+.007,.0007),joint)
stain=flat('old absorbed oil',(.085,.075,.055),.98)
for x,y in ((-4.6,3.7),(-1.2,-3.7),(5.9,3.7),(-5.5,-3.8)):
    for j in range(10):
        cx=x+rng.uniform(-.5,.5);cy=y+rng.uniform(-.3,.3);rx=rng.uniform(.04,.23);ry=rng.uniform(.04,.13)
        panel('old oil patch',[(cx+rx*math.cos(k*math.pi/7)*rng.uniform(.8,1.1),cy+ry*math.sin(k*math.pi/7)*rng.uniform(.8,1.1),.0009) for k in range(14)],stain)

# North machining line: two kinds of bench drill with correct full-size supports.
bench('drill bench',-3.9,4.24,4.5,.94)
place('old_drill_press',-5.35,4.17,z=.94,yaw=0,name='anchor_old_drill')
place('drill_press_01',-3.35,4.18,z=.94,name='anchor_drill_press')
place('bench_vice_01',-2.18,3.98,z=.94,yaw=4,name='vice_north')
tray('drilled stock',-4.4,4.1,.94,.5,.35)
place('combination_wrench',-2.8,4.08,z=.94,yaw=60,name='bench wrench')
lying('cross_pein_hammer',-4.7,3.98,.94,25)
for x in (-5.5,-3.6,-2.6):place('industrial_pastic_container',x,4.23,z=.27,scale=.8,yaw=rng.uniform(-5,5),name='bench lower bins')
cabinet('anchor_drawer_cabinet',-.6,4.38,1.35)
# Tool boards cover wall between benches and northlight.
for x,y,name in ((-4.5,4.76,'north toolboard'),(-1.7,-4.71,'south toolboard'),(4.65,4.75,'service toolboard')):
    box(name,(x-.85,y-.045,1.28),(x+.85,y+.045,2.34),blue,.015)
    toward=-1 if y>0 else 1
    for k,aid in enumerate(('pipe_wrench','adjustable_wrench','cross_pein_hammer','pliers','flathead_screwdriver','ratchet_wrench')):
        xx=x-.67+k*.27;zz=1.55+rng.uniform(0,.23)
        place(aid,xx,y+toward*.065,z=zz,yaw=0 if toward<0 else 180,name=name+' tool')
        toolheight=top(aid)
        cyl('tool peg',(xx,y,zz+toolheight-.025),(xx,y+toward*.1,zz+toolheight-.025),.008,dark,12)
    for row in range(9):
        for col in range(16):
            xx=x-.75+col*.1;zz=1.37+row*.106
            cyl('pegboard perforation',(xx,y+toward*.045,zz),(xx,y+toward*.046,zz),.008,dark,8)
    for xx in (x-.73,x+.73):
        for zz in (1.4,2.22):cyl('board fixing',(xx,y-toward*.05,zz),(xx,y+toward*.055,zz),.015,metal,8)
# South fitting bench, busy with vises, parts trays, hand tools and a task lamp.
bench('fitting bench',-1.8,-4.22,3.9,.94)
place('bench_vice_01',-3.12,-3.96,z=.94,yaw=180,name='vice_south')
place('metal_toolbox',-.35,-4.23,z=.94,yaw=177,name='open toolbox')
cyl('task lamp base',(-1.75,-4.42,.94),(-1.75,-4.42,.975),.11,dark)
cyl('task lamp stem',(-1.75,-4.42,.975),(-1.75,-4.42,1.27),.018,steel)
cyl('task lamp arm',(-1.75,-4.42,1.27),(-1.75,-4.11,1.53),.018,steel)
cyl('task lamp pivot',(-1.79,-4.42,1.27),(-1.71,-4.42,1.27),.04,dark)
cyl('task lamp shade',(-1.75,-4.11,1.47),(-1.75,-4.11,1.57),.095,blue)
cyl('task lamp diffuser',(-1.75,-4.11,1.466),(-1.75,-4.11,1.47),.078,bulb)
light('POINT',(-1.75,-4.11,1.44),15,col=(1,.72,.4),size=.06)
for x,y in ((-2.35,-4.14),(-1.1,-4.1)):tray('fitting trays',x,y,.94,.42,.32)
place('screwdrivers_02',-2.8,-4.23,z=.94,yaw=24,name='loose screwdrivers')
lying('pliers',-1.7,-3.91,.94,65)
for x in (-2.9,-1.8,-.7):place('metal_jerrycan_green',x,-4.25,z=.27,yaw=180,name='bench oil can')
place('metal_stool_02',-.63,-3.28,yaw=17,name='fitter stool')

# West end stock shelves separate work zones without blocking the main walk.
for i,(x,y,yaw) in enumerate(((-6.42,3.35,90),(-6.42,2.25,90),(-6.42,-3.45,90),(-6.42,-2.34,90),(2.76,4.39,0),(3.88,4.39,0))):
    name='anchor_stock_rack_'+str(i)
    place('worn_metal_rack',x,y,yaw=yaw,name=name)
    levels=shelf_levels(x,y,2.1)
    print('SHELVES',i,levels,flush=True)
    for j,z in enumerate(levels):
        if z>1.86:continue
        angle=math.radians(yaw)
        for k in range(2):
            dx=(k-.5)*.4;xx=x+dx*math.cos(angle);yy=y+dx*math.sin(angle)
            if (j+k+i)%3==0:
                place('plastic_crate_03',xx,yy,z=z+.002,yaw=yaw+rng.uniform(-4,4),scale=.7,name='rack parts crate')
            elif (j+k+i)%3==1:
                place('metal_jerrycan',xx,yy,z=z+.002,yaw=yaw,scale=.65,name='rack cutting oil')
            else:
                tray('rack billet bin',xx,yy,z+.002,.32,.28)

# Service bay: compressor on its wheels, spare generator and a cabinet.
place('old_military_compressor',6.28,3.3,yaw=0,name='anchor_compressor')
cabinet('anchor_service_cabinet',5.3,4.4,1.15)
place('portable_generator',6.05,1.9,yaw=-90,name='service generator')
place('barrel_03',6.16,-3.8,yaw=15,name='anchor_blue_drum')
place('Barrel_01',5.47,-4.08,yaw=-35,name='red oil drum')
place('metal_jug',6.16,-3.8,z=top('barrel_03'),name='oil measure')
place('metal_jerrycan_green',6.36,-2.89,yaw=81,name='floor oil can')
place('industrial_storage_cart',3.1,-3.74,yaw=7,name='anchor_material_cart')
material_deck=shelf_levels(3.1,-3.74,1.5)[0]
print('MATERIAL_CART_DECK',material_deck,flush=True)
place('industrial_pastic_container',3.47,-3.76,z=material_deck+.002,scale=.72,yaw=9,name='cart filled tote')
for j in range(6):
    box('cart steel blanks',(2.58+rng.uniform(-.025,.025),-3.98,material_deck+.003+j*.045),(3.05,-3.55,material_deck+.048+j*.045),rust,.005)
for j in range(8):
    cyl('cart round bar',(2.65+j*.065,-3.92,material_deck+.3),(2.65+j*.065,-3.61,material_deck+.3),.025,metal)
place('tool_cart',-.6,1.92,yaw=-7,name='anchor_tool_cart')
# Raycast the cart's actual upper tray rather than assuming overall height is its tabletop.
cz=shelf_levels(-.6,1.92,1.15)[0]
tray('cart tray',-.82,1.9,cz+.002,.36,.29)
place('combination_wrench',-.27,1.94,z=cz+.003,yaw=15,name='cart wrench')
place('metal_stool_03',-1.95,3.36,yaw=24,name='operator stool')
# A second pedestal drill creates an island beyond the walkway.
box('anchor_pedestal_base',(-4.83,1.48,0),(-4.01,2.3,.1),steel,.035)
box('anchor_pedestal_body',(-4.71,1.59,.1),(-4.13,2.19,.79),blue,.025)
box('anchor_pedestal_cap',(-4.88,1.43,.79),(-3.96,2.35,.87),wood,.02)
place('old_drill_press',-4.42,1.91,z=.87,yaw=12,name='anchor_pedestal_drill')
place('combination_wrench',-4.05,1.87,z=.87,yaw=4,name='pedestal wrench')

# Closed rolling door and a low batch of unlabelled stock at the west end.
box('anchor_loading_door',(-6.81,-1.12,.04),(-6.73,.99,2.9),blue)
for z in [i*.14 for i in range(1,21)]:box('loading door slat',(-6.725,-1.09,z),(-6.70,.96,z+.028),steel)
for y in (-1.18,1.06):box('door channel',(-6.78,y-.045,.02),(-6.62,y+.045,3.03),dark)
box('loading door pull',(-6.62,-.24,1.06),(-6.56,.13,1.1),dark,.01)
for x,y in ((-5.3,-4.19),(-4.4,-4.14)):
    place('plastic_crate_02',x,y,yaw=rng.uniform(-8,8),name='floor stock')
    place('plastic_crate_02',x,y,z=top('plastic_crate_02'),yaw=rng.uniform(-5,5),name='floor stock stack')
place('metal_tool_chest',1.05,-4.26,yaw=180,name='floor chest')

# Compressed air main with flanges, wall brackets, drops and looped hoses.
for z,r in ((2.67,.055),(2.92,.032)):
    cyl('air main',(-6.65,4.65,z),(6.65,4.65,z),r,steel)
    for x in (-6,-4,-2,0,2,4,6):
        cyl('pipe flange',(x-.027,4.65,z),(x+.027,4.65,z),r*1.6,rust)
        box('pipe bracket',(x-.025,4.64,z-.08),(x+.025,4.82,z+.09),dark)
for x in (-5.7,-2.7,5.92):
    cyl('air drop',(x,4.65,1.22),(x,4.65,2.67),.024,steel)
    cyl('air valve',(x,4.55,1.4),(x,4.69,1.4),.058,rust)
    pts=[(x,4.56,1.22),(x-.15,4.48,.75),(x-.3,4.45,.35),(x-.42,4.43,.25)]
    tube('air supply hose',pts,.016,rubber)
# A coiled spare hose lies on the service floor, clear of the marked path.
pts=[]
for i in range(201):
    a=i/200*math.pi*8;r=.3+.065*i/200
    pts.append((5.8+r*math.cos(a),2.65+r*.67*math.sin(a),.019+.006*i/200))
tube('coiled compressor hose',pts,.016,rubber)
# Conduits and locally made electrical enclosure; all opaque.
for y in (-4.65,4.62):
    cyl('electrical conduit',(-6.4,y,3.25),(6.4,y,3.25),.018,dark,12)
    for x in (-5,-1,3,6):box('conduit clamp',(x-.025,y-.035,3.2),(x+.025,y+.035,3.3),steel)
box('anchor_switch_panel',(6.6,-.35,.8),(6.79,.8,2.13),blue,.025)
for yy in (-.09,.52):
    box('switch cabinet face',(6.56,yy-.23,.9),(6.60,yy+.23,2.03),steel,.01)
    for z in (1.22,1.42,1.62):cyl('switch knob',(6.52,yy,z),(6.57,yy,z),.034,dark)
    cyl('cabinet conduit',(6.68,yy,2.13),(6.68,yy,3.25),.024,dark)
for x,y in ((-5.9,4.69),(1,-4.69),(6.76,1.22)):
    place('industrial_wall_lamp',x,y,z=2.12,yaw=-90 if x>6 else (0 if y>0 else 180),name='wall fixture')
    light('POINT',(x,y-.16 if y>0 else y+.16,2.33),18,col=(1,.65,.32),size=.09)

# Small work-in-progress batches, stacked offcuts and bolts occupy real supports.
for x,y,z in ((-4.55,4.22,.27),(-2.35,-4.2,.27)):
    for j in range(5):
        box('stacked steel blank',(x-.24+rng.uniform(-.02,.02),y-.17,z+j*.026),(x+.24,y+.17,z+(j+1)*.026),rust,.004)
for i in range(16):
    x=-3.75+rng.uniform(-.22,.22);y=4.15+rng.uniform(-.24,.24)
    cyl('drill bench socket',(x,y,.94),(x,y,.94+rng.uniform(.025,.09)),rng.uniform(.009,.02),metal,12)
for i in range(10):
    x=-1.2+rng.uniform(-.25,.25);y=-4.2+rng.uniform(-.25,.25)
    cyl('hex stock bolt',(x,y,.94),(x,y,.966),.012,metal,6)

# Offcut rack at the south return; timber dunnage supports the uneven stock pile.
for yy in (-3.25,-2.78):
    box('stock bearer',(.4,yy-.05,0),(1.65,yy+.05,.09),wood,.008)
for j in range(7):
    xx=.52+j*.15
    beam('steel offcut',(xx,-3.51,.13),(xx+rng.uniform(-.04,.04),-2.55+rng.uniform(-.12,.14),.13),.09,.07,rust)
# Worn rubber standing mats lie flat at the machines, outside the route.
for x,y,w,d in ((-4.18,3.22,2.1,.68),(-1.9,-3.28,1.5,.63)):
    box('operator mat',(x-w/2,y-d/2,.001),(x+w/2,y+d/2,.016),rubber,.015)
    for j in range(int(w/.055)):
        box('mat rib',(x-w/2+j*.055,y-d/2+.025,.016),(x-w/2+j*.055+.014,y+d/2-.025,.021),dark,.004)
# A few short stacks and worn metal sheets make the fitting bench an active job.
for j in range(4):
    box('job plates',(-.9,-4.5,.94+j*.018),(-.58,-4.25,.958+j*.018),rust,.003)
place('Drill_01',-2.75,-4.4,z=.94,yaw=67,name='hand drill on bench')
lying('pipe_wrench',-.72,-3.96,.94,75)
place('industrial_microscope',.05,-4.27,z=.94,yaw=180,scale=.8,name='inspection instrument')
# Imported rigs must not move or evaluate constraints against their hidden source objects.
for ob in list(s.objects):
    mat_world=ob.matrix_world.copy()
    for con in list(ob.constraints):ob.constraints.remove(con)
    for mod in list(ob.modifiers):
        if mod.type=='ARMATURE':ob.modifiers.remove(mod)
    ob.animation_data_clear();ob.matrix_world=mat_world

anchors=['anchor_old_drill','anchor_drill_press','anchor_drawer_cabinet','anchor_service_cabinet',
         'anchor_compressor','anchor_stock_rack_0','anchor_stock_rack_1','anchor_stock_rack_2',
         'anchor_stock_rack_4','anchor_material_cart','anchor_tool_cart','anchor_pedestal_drill',
         'anchor_loading_door','anchor_switch_panel']
print('MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'factory_floor.blend',anchors,[-6.5,-4.6,6.5,4.6],dict(kind='interior',floor_max=.12))
s.render.resolution_x=864;s.render.resolution_y=480
preview(ROOT/'previews'/'factory_floor',[
    ((-5.65,-1.0,1.5),(1.7,2.25,2.05)),
    ((5.6,-1.0,1.5),(-3.7,1.8,2.0)),
    ((.4,3.0,1.5),(-4.55,3.9,1.42)),
    ((4.55,1.55,1.5),(5.5,4.15,1.45)),
    ((-3.9,2.62,1.5),(-4.2,4.2,1.28)),
    ((-1.8,-2.55,1.5),(-1.8,-4.2,1.18)),
    ((3.2,-1.7,1.5),(3.3,-4.1,1.3)),
],samples=48,threads=16)
