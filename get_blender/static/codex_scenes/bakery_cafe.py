"""A neighborhood bakery in a converted shop, with a working rear bake room."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *

s=reset(); rng=random.Random(249); s.view_settings.exposure=.35
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
bpy.context.preferences.filepaths.save_version=0
if hasattr(bpy.context.preferences.filepaths,'file_preview_type'):
 bpy.context.preferences.filepaths.file_preview_type='NONE'
plaster=pbr('Concrete036',2.2,tint=(.74,.61,.45),bump=.13)
# A translucent limewash layer softens the concrete's broad stains while keeping
# the underlying texture and roughness visible at walking distance.
nt=plaster.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
source=bs.inputs['Base Color'].links[0].from_socket
wash=nt.nodes.new('ShaderNodeMixRGB');wash.inputs[0].default_value=.7
wash.inputs[2].default_value=(.45,.35,.24,1)
nt.links.new(source,wash.inputs[1]);nt.links.new(wash.outputs[0],bs.inputs['Base Color'])
ceiling=pbr('Concrete032',2.5,tint=(.82,.79,.7),bump=.09)
floor=pbr('Terrazzo013',1.6,tint=(.64,.55,.44),bump=.18)
kfloor=pbr('Tiles074',1.5,tint=(.65,.66,.59),bump=.18)
wood=pbr('Wood095',1.8,tint=(.53,.32,.16),bump=.23)
cream=flat('cream enamel',(.58,.52,.39),.48)
green=pbr('PaintedPlaster006',1.8,tint=(.19,.29,.23),bump=.16)
steel=pbr('Metal041A',1.2,rough=.39,bump=.14)
stone=pbr('Marble014',1.7,tint=(.71,.66,.54),rough=.5,bump=.08)
cloth=pbr('Fabric061',.65,tint=(.72,.64,.46),bump=.2)
paper=pbr('Paper005',.5,tint=(.7,.52,.3),bump=.12)
dark=flat('blackened iron',(.033,.037,.034),.43,.65)
ceramic=flat('warm ivory crockery',(.72,.67,.54),.28)
teal=flat('teal crockery',(.07,.2,.19),.27)
coffee=flat('coffee',(.038,.015,.005),.3)
brass=flat('aged brass',(.38,.23,.08),.37,.75)
rubber=flat('rubber',(.024,.025,.022),.88)
grout=flat('grout',(.26,.27,.24),.84)
tilem=[flat('sage tile '+str(i),(.29+i*.008,.36+i*.008,.31+i*.007),.31) for i in range(6)]

def bake(o,mat):
 o.data.materials.append(mat)
 bpy.context.view_layer.update()
 mw=o.matrix_world.copy(); o.data.transform(mw);o.matrix_world=Matrix.Identity(4)
 for p in o.data.polygons:p.use_smooth=True
 return o
def cyl(n,x,y,z,r,h,mat,vertices=40):
 bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=h,location=(x,y,z+h/2))
 o=bpy.context.object;o.name=n;return bake(o,mat)
def ell(n,x,y,z,sc,mat):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=(x,y,z))
 o=bpy.context.object;o.name=n;o.scale=sc;return bake(o,mat)
def ring(n,x,y,z,major,minor,mat,rot=(0,0,0)):
 bpy.ops.mesh.primitive_torus_add(major_segments=32,minor_segments=10,location=(x,y,z),major_radius=major,minor_radius=minor,rotation=rot)
 o=bpy.context.object;o.name=n;return bake(o,mat)
def lathe(n,x,y,z,profile,mat):
 vs=[];fs=[];N=48
 for r,h in profile:
  vs.extend((x+r*math.cos(i*2*math.pi/N),y+r*math.sin(i*2*math.pi/N),z+h) for i in range(N))
 for j in range(len(profile)-1):
  for i in range(N):fs.append((j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i))
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.materials.append(mat);o=bpy.data.objects.new(n,me);s.collection.objects.link(o)
 for f in me.polygons:f.use_smooth=True
 return o
def plate(x,y,z,r=.14,n='plate'):
 lathe(n,x,y,z,[(0,0),(.07,0),(.08,.009),(r,.021),(r,.029),(.09,.018),(0,.018)],ceramic)
 return z+.018
def cup(x,y,z,mat=ceramic):
 plate(x,y,z,.095,'saucer')
 lathe('coffee cup',x,y,z+.019,[(0,0),(.033,0),(.041,.018),(.046,.083),(.041,.086),(.037,.022),(0,.017)],mat)
 ring('cup handle',x+.052,y,z+.064,.024,.006,mat,(math.pi/2,0,0))
 cyl('coffee surface',x,y,z+.088,.038,.001,coffee)
def jar(x,y,z,r=.075,h=.2):
 cyl('opaque ingredient crock',x,y,z,r,h,rng.choice([ceramic,teal,cream]));cyl('crock lid',x,y,z+h,r*1.06,.018,wood);ell('lid knob',x,y,z+h+.025,(.018,.018,.012),wood)
def tray(x,y,z,w=.56,d=.37,n='baking tray'):
 box(n,(x-w/2,y-d/2,z),(x+w/2,y+d/2,z+.013),steel,.008)
 for a in [-1,1]:
  box(n+' lip',(x-w/2,y+a*d/2-.008,z+.01),(x+w/2,y+a*d/2+.008,z+.032),steel,.006)
  box(n+' lip',(x+a*w/2-.008,y-d/2,z+.01),(x+a*w/2+.008,y+d/2,z+.032),steel,.006)
 return z+.014

# Crust has browned patches and fine pores; scored bands are recessed in the loaf mesh.
crust=flat('baked crust',(.47,.2,.045),.76);nt=crust.node_tree;bs=nt.nodes.get('Principled BSDF')
noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=21;noise.inputs['Detail'].default_value=4
ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.18;ramp.color_ramp.elements[0].color=(.115,.025,.004,1);ramp.color_ramp.elements[1].position=.83;ramp.color_ramp.elements[1].color=(.72,.38,.1,1)
nt.links.new(noise.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
fine=nt.nodes.new('ShaderNodeTexNoise');fine.inputs['Scale'].default_value=180;fine.inputs['Detail'].default_value=2
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.3;bp.inputs['Distance'].default_value=.006
nt.links.new(fine.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs[0],bs.inputs['Normal'])
crumb=flat('pale scored crumb',(.68,.43,.18),.88)
def bread(x,y,z,length=.38,width=.17,yaw=0,n='bread'):
 vs=[];fs=[];inds=[];N=64;K=24;a=math.radians(yaw);h=width*.7
 for j in range(K+1):
  v=math.pi*j/K
  for i in range(N):
   u=2*math.pi*i/N;xx=length/2*math.cos(v);yy=width/2*math.sin(v)*math.cos(u);zz=h/2*math.sin(v)*math.sin(u)
   score=abs(((xx+yy*.42+length/2)/(length/4))%1-.5)<.085 and zz>h*.23
   irregular=1+.025*math.sin(i*2.3+j*1.7)
   zz*=irregular*(.85 if score else 1)
   vs.append((x+xx*math.cos(a)-yy*math.sin(a),y+xx*math.sin(a)+yy*math.cos(a),z+h/2+zz))
 for j in range(K):
  for i in range(N):
   f=(j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i);fs.append(f)
   q=sum((Vector(vs[k]) for k in f),Vector())/4;dx=q.x-x;dy=q.y-y;xx=dx*math.cos(a)+dy*math.sin(a);yy=-dx*math.sin(a)+dy*math.cos(a)
   inds.append(int(abs(((xx+yy*.42+length/2)/(length/4))%1-.5)<.085 and q.z-z>h*.72))
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.materials.append(crust);me.materials.append(crumb)
 o=bpy.data.objects.new(n,me);s.collection.objects.link(o)
 for p,i in zip(me.polygons,inds):p.material_index=i;p.use_smooth=True

# Front room is high and beamed; the rear kitchen has a lower service ceiling.
box('cafe floor',(0,0,-.12),(8,5.6,0),floor)
box('kitchen floor',(0,5.6,-.12),(8,9.2,0),kfloor)
box('high ceiling',(-.15,-.15,3.65),(8.15,5.65,3.8),ceiling)
box('low kitchen ceiling',(-.15,5.6,2.95),(8.15,9.35,3.12),ceiling)
wall('front',(0,0),(8,0),3.65,.22,plaster,[(.55,2.55,.72,2.95),(3.1,5.15,.72,2.95),(6.15,7.5,0,2.7)],base=green,frame=wood)
wall('west',(0,0),(0,9.2),3.65,.22,plaster,[(6.4,8.45,1.35,2.62)],base=green,frame=wood)
wall('east',(8,0),(8,9.2),3.65,.22,plaster,[(1.4,3.15,.9,2.85),(6.55,8.4,1.4,2.6)],base=green,frame=wood)
wall('rear',(0,9.2),(8,9.2),2.95,.22,plaster,base=green)
wall('kitchen partition',(0,5.6),(8,5.6),3.65,.18,plaster,[(5.1,6.8,0,2.55)],base=green,frame=wood)
for x in (.25,2.75,5.5,7.75):box('ceiling beam',(x-.065,.1,3.39),(x+.065,5.5,3.65),wood,.012)
for y in (.18,5.42):box('beam ledger',(.12,y-.08,3.35),(7.88,y+.08,3.5),wood,.012)
for x0,x1 in ((.55,2.55),(3.1,5.15)):
 mullions('shop window',(x0,0),(x1,0),.72,2.95,wood,3,2)
 light('AREA',((x0+x1)/2,.02,1.8),1,size=(x1-x0,2.2),rot=(90,0,0),portal=True)
for x,y0,y1,z0,z1 in ((0,6.4,8.45,1.35,2.62),(8,1.4,3.15,.9,2.85),(8,6.55,8.4,1.4,2.6)):
 mullions('side window',(x,y0),(x,y1),z0,z1,wood,3,2)
 light('AREA',(x,(y0+y1)/2,(z0+z1)/2),1,size=(y1-y0,z1-z0),rot=(90,0,90 if x==0 else -90),portal=True)
# Opaque entrance door, set into the real framed opening.
box('entry door',(6.17,-.045,.015),(7.48,.045,2.69),green,.012)
for z in (.35,1.2,1.95):box('entry door inset',(6.32,.05,z),(7.32,.075,z+.49),wood,.006)
box('door handle',(6.3,.08,1.05),(6.34,.15,1.29),brass,.015)
world_hdri('alte_veste_station',1.1,135)
# Panelled dado gives human scale and wear to otherwise bare walls.
for y in [i*.29+.25 for i in range(18)]:box('west beadboard',(.115,y,.14),(.15,y+.27,1.03),green,.004)
box('west dado cap',(.11,.14,1.03),(.18,5.46,1.08),wood,.008)
for x in [i*.29+.2 for i in range(17)]:box('partition beadboard',(x,5.48,.14),(x+.27,5.505,1.08),green,.004)
box('partition chair rail',(.12,5.44,1.08),(5.02,5.51,1.13),wood,.008)
# Kitchen backsplash: modest tiles with grout and varied glaze, not oversized blocks.
box('rear grout',(.12,9.055,.88),(7.88,9.09,2.14),grout)
for ix in range(31):
 for iz in range(7):
  x=.14+ix*.249;z=.9+iz*.175
  box('kitchen glazed tile',(x,9.035,z),(x+.243,9.056,z+.169),rng.choice(tilem),.003)

# Open service counter; no transparent display case.
box('counter plinth',(.48,3.29,0),(4.63,4.18,.12),dark,.02)
box('pastry_counter carcass',(.48,3.29,.12),(4.63,4.18,.98),green,.02)
for x in [ .52+i*.155 for i in range(26)]:box('pastry_counter oak reed',(x,3.255,.14),(x+.045,3.29,.95),wood,.009)
box('pastry_counter marble',(.4,3.2,.98),(4.71,4.25,1.055),stone,.024)
for x in (.51,4.6):box('pastry_counter tier post',(x,4.06,1.055),(x+.035,4.1,1.61),brass,.006)
box('pastry_counter raised shelf',(.47,3.76,1.49),(4.65,4.18,1.54),wood,.012)
for j,x in enumerate((.91,1.65,2.42,3.18)):
 z=tray(x,3.5,1.055,.63,.43,'counter tray')
 for k in range(2 if j==2 else 3):
  bread(x+(k-1)*.18,3.5+rng.uniform(-.025,.025),z,rng.uniform(.25,.32),rng.uniform(.125,.15),82+rng.uniform(-9,9))
for i,x in enumerate((.88,1.49,2.13,2.76,3.41,4.05)):
 z=plate(x,3.96,1.54,.17,'cake stand plate')
 place('carrot_cake' if i%2 else 'strawberry_chocolate_cake',x,3.96,z=z,yaw=rng.uniform(0,360),name='display cake')
for k in range(5):plate(4.25,3.55,1.055+k*.024,.16)
box('folded serving cloth',(3.73,3.38,1.055),(3.99,3.61,1.067),cloth,.007)
for x in (3.8,3.86):box('serving tongs',(x,3.42,1.068),(x+.018,3.66,1.081),steel,.005)
# Three bread hutches are individually named for revisiting.
def hutch(x,n):
 box(n+' back',(x-.65,5.37,.2),(x+.65,5.45,2.43),wood,.012)
 for xx in (x-.65,x+.6):box(n+' upright',(xx,4.99,.1),(xx+.05,5.45,2.48),wood,.01)
 for zz in (.18,.8,1.35,1.9,2.43):
  box(n+' shelf',(x-.65,4.99,zz),(x+.65,5.45,zz+.045),wood,.012)
  if zz<2:
   for i in rng.sample(range(4),rng.choice([2,3,3,4])):
    xx=x-.46+i*.3+rng.uniform(-.02,.02)
    bread(xx,5.2+rng.uniform(-.02,.02),zz+.045,rng.uniform(.25,.37),rng.uniform(.15,.22),83+rng.uniform(-17,17),n+' loaf')
 for xx in (x-.55,x+.55):box(n+' foot',(xx-.04,5.05,0),(xx+.04,5.4,.18),dark)
for x,n in ((.9,'bread_hutch_left'),(2.36,'bread_hutch_middle'),(3.82,'bread_hutch_right')):hutch(x,n)
place('CoffeeCart_01',7.24,4.14,yaw=-90,scale=.88,name='coffee_cart')
# Wall storage beside the cart, fixed to the wall with visible brackets.
for z in (1.85,2.25):
 box('coffee wall shelf',(7.53,3.15,z),(7.87,5.12,z+.035),wood,.008)
 for y in (3.3,4.85):box('shelf bracket',(7.64,y,z-.18),(7.88,y+.035,z),dark,.005)
 for i in range(8):jar(7.7,3.3+i*.225,z+.035,r=.065,h=rng.uniform(.13,.2))

# Three intimate, slightly uneven table groups leave the central route clear.
for i,(x,y) in enumerate(((1.25,1.43),(3.92,1.35),(6.7,1.61))):
 place('round_wooden_table_02',x,y,yaw=rng.uniform(-12,12),name='cafe table')
 tz=top('round_wooden_table_02')
 for dx,dy,yaw in ((-.62,.08,90),(.37,.55,-35)):
  place('painted_wooden_chair_01',x+dx,y+dy,yaw=yaw+rng.uniform(-7,7),name='cafe chair')
 cup(x-.14,y-.04,tz,teal if i==1 else ceramic);cup(x+.15,y+.09,tz)
 pz=plate(x+.06,y-.2,tz,.095);bread(x+.06,y-.2,pz,.14,.1,24)
 box('creased napkin',(x-.27,y+.09,tz),(x-.12,y+.22,tz+.006),cloth,.005)
 place('potted_plant_04',x+.05,y+.22,z=tz,scale=.58,name='table succulent')
for x,y,sc in ((.45,.42,.72),(7.46,.55,.7)):
 place('potted_plant_02',x,y,scale=sc,name='window plant')
for x in (1.0,1.65,3.6,4.65):
 jar(x,.17,.72,r=.063,h=.14)
# West wall plate rail and a crockery sideboard.
place('painted_wooden_cabinet',.52,2.6,yaw=90,scale=.86,name='crockery_sideboard')
ct=top('painted_wooden_cabinet',.86)
for i in range(6):plate(.52,2.4,ct+i*.021,.135)
place('ceramic_vase_04',.52,2.8,z=ct,scale=.75,name='milk jug')
for z in (1.58,2.03):
 box('west crockery rail',(.13,2.46,z),(.38,4.93,z+.035),wood,.008)
 for y in (2.58,4.75):box('west rail bracket',(.13,y,z-.17),(.33,y+.03,z),brass,.003)
 for i in range(9):jar(.26,2.61+i*.26,z+.035,.065,rng.uniform(.13,.21))
# Some plain folded paper bags under the service end.
for i in range(8):box('paper bakery bag',(4.37,4.01,1.055+i*.006),(4.61,4.19,1.06+i*.006),paper,.004)

# Back kitchen: deck oven, preparation counter, flour and tray storage.
box('deck_oven body',(.35,8.22,.12),(2.15,8.98,1.98),steel,.045)
for x in (.48,1.99):
 for y in (8.3,8.87):box('oven feet',(x-.04,y-.04,0),(x+.04,y+.04,.13),dark,.01)
for z in (.42,.94,1.46):
 box('deck_oven enamel door',(.43,8.175,z),(1.78,8.22,z+.38),dark,.018)
 box('deck_oven inset',(.51,8.16,z+.06),(1.69,8.18,z+.27),steel,.01)
 box('deck_oven handle',(.59,8.08,z+.3),(1.61,8.12,z+.335),brass,.014)
 for x in (1.88,2.02):
  o=cyl('oven dial',x,8.16,z+.2,.038,.025,dark); # Rotate baked geometry about dial centre into the fascia.
  c=Vector((x,8.16,z+.2125));o.data.transform(Matrix.Translation(c)@Matrix.Rotation(math.pi/2,4,'X')@Matrix.Translation(-c))
box('extract hood',(.25,8.17,2.32),(2.25,9.01,2.55),steel,.025)
box('hood flue',(.9,8.64,2.55),(1.57,9.01,2.95),steel,.015)
for x in [ .43+i*.12 for i in range(14)]:box('hood vent',(x,8.15,2.36),(x+.045,8.17,2.46),dark)
box('prep_counter worktop',(2.53,8.29,.9),(6.03,8.99,.96),wood,.022)
for x in (2.62,4.17,5.91):
 for y in (8.38,8.89):box('prep_counter leg',(x-.035,y-.035,0),(x+.035,y+.035,.9),steel,.007)
box('prep_counter lower shelf',(2.56,8.34,.22),(5.98,8.95,.25),steel,.01)
for i in range(5):
 place('cement_bag',2.95+i*.56,8.64,z=.25,scale=.72,yaw=rng.uniform(-5,5),name='plain flour sack')
 for o in list(s.objects):
  if o.name.startswith('plain flour sack'):
   o.data=o.data.copy();o.data.materials.clear();o.data.materials.append(cloth)
for x in (2.94,3.58):
 zz=tray(x,8.64,.96,.55,.43)
 for i in range(3):bread(x+(i-1)*.16,8.64,zz,.31,.13,90+rng.uniform(-8,8),'proofing loaf')
place('wooden_bowl_01',4.33,8.65,z=.96,name='mixing bowl')
place('pot_enamel_01',4.91,8.62,z=.96,name='enamel pot')
for x in (5.38,5.68):jar(x,8.76,.96,.09,.24)
box('working dough board',(4.01,8.31,.962),(4.65,8.52,.984),wood,.01)
o=cyl('rolling pin barrel',4.33,8.42,1.018,.028,.37,wood)
c=Vector((4.33,8.42,1.203));o.data.transform(Matrix.Translation((4.33,8.42,1.013))@Matrix.Rotation(math.pi/2,4,'Y')@Matrix.Translation(-c))
for xx in (4.075,4.585):ell('rolling pin handle',xx,8.42,1.013,(.07,.015,.015),wood)
# Two stocked pantry units, separate anchor identities.
for x,n in ((6.62,'pantry_shelf'),(7.42,'pantry_shelf_right')):
 place('steel_frame_shelves_02',x,8.63,name=n)
 levels=shelf_levels(x,8.63,2.3)
 for z in levels:
  if z>1.1:
   for i in range(3):jar(x-.18+i*.18,8.6,z+.002,.07,rng.uniform(.15,.24))
  else:
   place('cement_bag',x,8.62,z=z+.002,scale=.64,yaw=90,name='pantry flour')
for o in list(s.objects):
 if o.name.startswith('pantry flour'):
  o.data=o.data.copy();o.data.materials.clear();o.data.materials.append(cloth)
# A tray trolley sits against the kitchen's west wall, away from the doorway.
for x in (.23,.85):
 for y in (6.25,7.16):
  ell('trolley wheel',x,y,.075,(.055,.025,.075),rubber)
  box('tray_rack post',(x-.02,y-.02,.15),(x+.02,y+.02,1.89),steel,.006)
for i in range(10):
 z=.22+i*.16
 tray(.54,6.7,z,.6,.86,'tray_rack tray')
 if i in (3,6,9):
  for j in range(4):bread(.54,6.4+j*.19,z+.014,.38,.15,rng.uniform(-7,7),'tray_rack rolls')
# Low loose supply stacks stay against walls, outside the walk route.
for x,y,z in ((1.48,6.04,0),(1.51,6.03,top('cement_bag',.95)),(1.45,6.04,2*top('cement_bag',.95)),(2.09,6.05,0)):
 obs=place('cement_bag',x,y,z=z,scale=.95,yaw=89+rng.uniform(-5,5),name='floor flour sacks')
 for o in obs:o.data=o.data.copy();o.data.materials.clear();o.data.materials.append(cloth)
for i in range(3):place('plastic_crate_02',7.53,6.12,z=.25*i,yaw=rng.uniform(-5,5),name='delivery crates')
place('plastic_crate_03',7.4,7.1,yaw=-7,name='ingredient crate')
for i in range(8):place('food_apple_01',7.24+rng.random()*.3,7.05+rng.random()*.12,z=.19,scale=.7,name='crate apples')
# Dry stainless wash station beneath the side window. The basin is opaque.
for x in (7.22,7.84):
 for y in (7.51,8.12):box('sink leg',(x-.024,y-.024,0),(x+.024,y+.024,.87),steel,.006)
box('sink lower shelf',(7.2,7.5,.22),(7.87,8.15,.25),steel,.008)
box('sink basin bottom',(7.28,7.59,.67),(7.78,8.06,.69),steel,.02)
for lo,hi in [((7.2,7.5,.67),(7.28,8.15,.92)),((7.78,7.5,.67),(7.87,8.15,.92)),((7.28,7.5,.67),(7.78,7.59,.92)),((7.28,8.06,.67),(7.78,8.15,.92))]:box('sink rim',lo,hi,steel,.025)
cyl('sink drain',7.53,7.82,.691,.035,.003,dark)
cyl('tap stem',7.82,7.82,.92,.018,.32,steel)
o=cyl('tap spout',7.72,7.82,1.22,.018,.22,steel)
c=Vector((7.72,7.82,1.33));o.data.transform(Matrix.Translation((7.72,7.82,1.24))@Matrix.Rotation(math.pi/2,4,'Y')@Matrix.Translation(-c))
cyl('tap nozzle',7.61,7.82,1.2,.022,.04,steel)
box('folded kitchen towel',(7.26,7.55,.25),(7.59,7.85,.31),cloth,.018)
# Peg rail and hanging opaque baking boards give the partition's rear face a use.
box('kitchen peg rail',(2.65,5.71,1.72),(4.75,5.76,1.8),wood,.01)
for i in range(6):
 x=2.82+i*.34
 box('peg',(x,5.75,1.74),(x+.025,5.85,1.77),brass,.008)
 box('hanging bread board',(x-.12,5.8,1.13),(x+.13,5.84,1.58),wood,.045)
 box('board handle',(x-.035,5.8,1.58),(x+.04,5.84,1.77),wood,.025)
# Practical pendant shades are open opaque metal, not glass globes.
for x,y,z,powr in ((1.5,2.6,3.65,95),(4.4,2.4,3.65,95),(2.6,4.5,3.65,90),(6.9,4.0,3.65,70)):
 cyl('pendant ceiling rose',x,y,z-.035,.075,.035,dark)
 cyl('pendant flex',x,y,z-.79,.009,.76,dark)
 lathe('enamel pendant',x,y,z-.99,[(.27,0),(.27,.016),(.16,.16),(.06,.22),(.06,.24),(.15,.18),(.25,.013)],green)
 light('AREA',(x,y,z-1.0),powr,(1,.76,.47),size=.43,name='warm pendant')
for x in (2.8,5.9):
 box('kitchen light fixture',(x-.56,7.25,2.85),(x+.56,7.45,2.95),cream,.03)
 diffuser=flat('opaque luminous diffuser',(.8,.82,.75),.6,emit=(.86,.94,1),strength=2)
 box('kitchen light diffuser',(x-.51,7.27,2.83),(x+.51,7.43,2.85),diffuser,.015)
 light('AREA',(x,7.35,2.81),115,(.82,.91,1),size=(1,.18),name='kitchen practical')
# Modest crumbs and flour on working surfaces, not random debris across the walking aisle.
for i in range(34):
 x=rng.uniform(.62,3.58);y=rng.uniform(3.23,3.29)
 ell('bread crumb',x,y,1.058,(rng.uniform(.002,.005),.003,.002),crumb)
for i in range(28):
 x=rng.uniform(2.6,4.5);y=rng.uniform(8.3,8.43)
 ell('flour dust',x,y,.961,(rng.uniform(.003,.014),rng.uniform(.002,.007),.0008),ceramic)

# Insert 65 cm of floor between service counter and backbar. Bake all asset
# transforms to world coordinates too. Long walls/floors bridge the inserted strip;
# compact props crossing its boundary retain their original dimensions.
bpy.context.view_layer.update()
for o in list(s.objects):
 if o.type=='MESH':
  o.data=o.data.copy();o.data.transform(o.matrix_world);o.matrix_world=Matrix.Identity(4)
  ys=[v.co.y for v in o.data.vertices]
  if min(ys)>=4.849:
   o.data.transform(Matrix.Translation((0,.65,0)))
  elif max(ys)>4.85:
   if o.name.startswith(('coffee_cart','opaque ingredient','crock lid','lid knob')):continue
   for v in o.data.vertices:
    if v.co.y>4.85:v.co.y+=.65
 elif o.type=='LIGHT' and o.location.y>=4.85:o.location.y+=.65

anchors=['pastry_counter','bread_hutch_left','bread_hutch_middle','bread_hutch_right','coffee_cart','crockery_sideboard','deck_oven','pantry_shelf','pantry_shelf_right','tray_rack','prep_counter']
print('MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'bakery_cafe.blend',anchors,[.22,.25,7.78,9.64],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'bakery_cafe',[
 ((5.58,.72,1.5),(2.8,4.25,1.35)),
 ((5.55,3.06,1.5),(3.7,1.25,1.05)),
 ((6.15,6.92,1.5),(3.15,9.3,1.3)),
 ((1.58,8.29,1.5),(6.2,7.0,1.3)),
 ((2.72,2.02,1.5),(2.6,3.82,1.34)),
 ((4.58,7.72,1.5),(4.36,9.27,1.08)),
 ((5.48,4.29,1.5),(7.39,4.14,1.26)),
],samples=48,threads=16)
