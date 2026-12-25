"""A working restaurant back kitchen and its cramped, stocked dry store."""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *

s=reset(); rng=random.Random(428); s.view_settings.exposure=.35
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
bpy.context.preferences.filepaths.save_version=0
steel=pbr('Metal049A',1.3,rough=.37,bump=.13)
wallmat=pbr('Tiles043',1.35,tint=(.75,.82,.73),rough=.4,bump=.17)
floor=pbr('Tiles074',1.65,tint=(.48,.30,.20),rough=.77,bump=.23)
plaster=pbr('Plaster007',2.2,tint=(.67,.71,.64),bump=.16)
concrete=pbr('Concrete036',2.,tint=(.52,.49,.40),bump=.22)
wood=pbr('Wood051',1.8,tint=(.66,.48,.29),bump=.2)
paper=pbr('Paper005',.6,tint=(.64,.46,.25),bump=.18)
dark=flat('blackened iron',(.035,.042,.039),.7,.5)
rubber=flat('rubber',(.045,.052,.045),.9)
cream=flat('ivory crockery',(.78,.77,.66),.22)
blue=flat('blue crockery rim',(.035,.12,.17),.27)
red=flat('valve red',(.34,.035,.018),.48)
green=flat('painted sage steel',(.19,.28,.23),.5,.3)
lightmat=flat('fluorescent diffuser',(.78,.85,.83),.4,emit=(.85,.94,1.),strength=3)

def cyl(name,loc,r,depth,mat,rot=(0,0,0),verts=24):
 bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=depth,location=loc,rotation=rot)
 o=bpy.context.object; o.name=name; o.data.materials.append(mat)
 bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 b=o.modifiers.new('soft edge','BEVEL');b.width=.003;b.segments=2
 return o

def tube(name,pts,r,mat):
 cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=3
 sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
 for p,co in zip(sp.points,pts):p.co=(*co,1)
 o=bpy.data.objects.new(name,cu);s.collection.objects.link(o);cu.materials.append(mat)
 return o

def lathe(name,x,y,z,profile,mat):
 vs=[];fs=[];n=40
 for r,h in profile:
  for i in range(n):
   a=i*2*math.pi/n;vs.append((x+r*math.cos(a),y+r*math.sin(a),z+h))
 for j in range(len(profile)-1):
  for i in range(n):
   a=j*n+i;b=j*n+(i+1)%n;fs.append((a,b,b+n,a+n))
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(mat)
 o=bpy.data.objects.new(name,me);s.collection.objects.link(o)
 for p in me.polygons:p.use_smooth=True
 return o

def plate(x,y,z,r=.135):
 return lathe('stacked service plates',x,y,z,[(0,0),(.065,0),(.07,.006),(r,.018),(r,.027),(r-.012,.03),(.075,.013),(0,.013)],cream)

def bowl(x,y,z,r=.12):
 return lathe('mixing bowl',x,y,z,[(0,0),(.05,0),(.055,.015),(r,.095),(r,.108),(r-.009,.108),(.047,.018),(0,.018)],cream)

def pot(x,y,z,sc=1.,name='cooking pot'):
 return place('pot_enamel_01',x,y,z=z,scale=sc,yaw=rng.uniform(-20,20),name=name)

def steelpot(x,y,z,sc=1.):
 obs=place('brass_pot_01',x,y,z=z,scale=sc,yaw=rng.uniform(-30,30),name='stock pot')
 for o in obs:o.data=o.data.copy();o.data.materials.clear();o.data.materials.append(steel)

def table(name,x0,y0,x1,y1,h=.91):
 box(name+'_top',(x0,y0,h-.055),(x1,y1,h),steel,.025)
 for x in (x0+.07,x1-.07):
  for y in (y0+.07,y1-.07):
   cyl(name+'_leg',(x,y,(h-.055)/2+.035),.026,h-.125,steel)
   cyl(name+'_foot',(x,y,.035),.033,.07,rubber)
 box(name+'_lower',(x0+.04,y0+.04,.23),(x1-.04,y1-.04,.26),steel,.012)

# Main kitchen is taller than the store. The doorway is a genuine opening.
box('quarry tile floor',(-.15,-.15,-.12),(7.6,6.75,0),floor)
box('store concrete',(7.6,-.15,-.12),(11.55,6.75,0),concrete)
box('kitchen ceiling',(-.15,-.15,3.6),(7.7,6.75,3.76),plaster)
box('store ceiling',(7.7,-.15,2.9),(11.55,6.75,3.06),plaster)
wall('north',(0,6.6),(11.4,6.6),3.6,.2,wallmat,base=dark)
wall('south',(0,0),(11.4,0),3.6,.2,wallmat,[(.8,3.1,1.45,2.8),(4.3,6.6,1.45,2.8),(8.6,10.4,1.7,2.65)],frame=green,base=dark)
wall('west',(0,0),(0,6.6),3.6,.2,wallmat,base=dark)
wall('east',(11.4,0),(11.4,6.6),3.6,.2,plaster,base=dark)
wall('store partition',(7.6,0),(7.6,6.6),3.6,.18,wallmat,[(2.0,3.9,0,2.55)],frame=green,base=dark)
for a,b in ((.8,3.1),(4.3,6.6),(8.6,10.4)):
 zl,zh=(1.45,2.8) if a<8 else (1.7,2.65)
 mullions('open window',(a,0),(b,0),zl,zh,green,3,1)
 light('AREA',((a+b)/2,.02,(zl+zh)/2),1,size=(b-a,zh-zl),rot=(90,0,0),portal=True,name='window portal')
world_hdri('abandoned_pathway',.65,145)
# Deep ceiling beams, ventilation trunking and exposed service lines.
for y in (1.7,4.8):box('concrete ceiling beam',(.1,y-.11,3.32),(7.5,y+.11,3.6),plaster)
box('extract trunk',(1.1,5.8,3.12),(6.1,6.25,3.54),steel,.02)
box('duct riser',(3.3,5.75,2.57),(4.15,6.3,3.3),steel,.015)
for x in (1.5,2.5,4.6,5.6):box('duct seam',(x,5.79,3.11),(x+.024,6.26,3.55),dark)
for y,z in ((6.35,2.93),(6.4,3.08)):
 tube('service pipe',[(.2,y,z),(7.35,y,z),(7.35,y,.8)],.024,steel)
 for x in (1.,2.7,5.2,7.1):box('pipe clip',(x-.025,y-.04,z-.055),(x+.025,6.49,z+.055),green)
for x,y in ((2.,1.9),(5.4,1.9),(2.,4.6),(5.4,4.6),(9.5,2.4),(9.5,5.1)):
 z=3.19 if x<7.6 else 2.75
 box('strip light housing',(x-.66,y-.12,z),(x+.66,y+.12,z+.075),green,.015)
 box('strip diffuser',(x-.59,y-.087,z-.018),(x+.59,y+.087,z),lightmat,.008)
 for xx in (x-.5,x+.5):tube('light suspension',[(xx,y,z+.075),(xx,y,3.6 if x<7.6 else 2.9)],.008,steel)
 light('AREA',(x,y,z-.03),150 if x<7.6 else 110,col=(.84,.93,1.) if x<7.6 else (1.,.84,.61),size=(1.15,.21),name='working fluorescent')

# Hot line: two commercial ranges, eight cast iron trivets, opaque oven doors.
for ix,x in enumerate((2.0,3.45)):
 name='range_'+str(ix)
 box(name+'_body',(x-.68,5.52,.16),(x+.68,6.4,.85),steel,.025)
 box(name+'_top',(x-.7,5.5,.85),(x+.7,6.42,.91),dark,.012)
 box(name+'_oven',(x-.61,5.495,.25),(x+.61,5.52,.65),dark,.018)
 box(name+'_oven_panel',(x-.55,5.477,.29),(x+.55,5.49,.6),steel,.012)
 tube(name+'_handle',[(x-.4,5.47,.65),(x-.4,5.4,.65),(x+.4,5.4,.65),(x+.4,5.47,.65)],.018,steel)
 for xx in (x-.51,x-.17,x+.17,x+.51):cyl(name+'_dial',(xx,5.49,.77),.043,.045,dark,(math.pi/2,0,0))
 for dx in (-.34,.34):
  for yy in (5.77,6.17):
   cyl(name+'_burner',(x+dx,yy,.925),.105,.025,dark)
   for a in (0,math.pi/2):
    vx,vy=math.cos(a)*.16,math.sin(a)*.16
    tube(name+'_trivet',[(x+dx-vx,yy-vy,.95),(x+dx+vx,yy+vy,.95)],.014,dark)
 for dx in (-.55,.55):
  for yy in (5.65,6.28):cyl(name+'_foot',(x+dx,yy,.08),.035,.16,steel)
steelpot(1.66,6.17,.965,.95);pot(2.34,5.77,.965,1.25)
steelpot(3.1,6.17,.965,1.1)
place('brass_pan_01',3.8,5.78,z=.965,yaw=85,scale=1.1,name='saute pan')
box('hood canopy',(1.17,5.29,2.22),(4.28,6.48,2.61),steel,.03)
box('hood dark underside',(1.25,5.38,2.205),(4.2,6.38,2.22),dark)
for x in [1.33+i*.13 for i in range(22)]:box('grease filter fin',(x,5.72,2.188),(x+.045,6.31,2.207),steel,.003)
for x in (1.65,3.8):
 box('hood lamp',(x-.15,5.46,2.18),(x+.15,5.58,2.205),lightmat)
 light('AREA',(x,5.52,2.17),45,col=(1,.75,.43),size=.3,name='warm hood lamp')
table('hot landing',4.35,5.58,6.15,6.42)
box('landing splash',(4.35,6.38,.91),(6.15,6.43,1.22),steel,.012)
for x,y in ((4.7,5.9),(5.45,6.12),(5.82,5.86)):steelpot(x,y,.91,rng.uniform(.55,.8))
for i in range(4):pot(4.65+i*.36,6.0,.26,.82)

# Two upright chillers form a tall textured anchor in the end of the hot line.
for x,name in ((6.65,'cold cabinet'),(.65,'freezer cabinet')):
 y=5.93 if x>6 else 4.94
 box(name+'_body',(x-.43,y-.44,.08),(x+.43,y+.44,2.22),steel,.025)
 box(name+'_gasket',(x-.39,y-.458,.26),(x+.39,y-.44,2.08),dark,.012)
 box(name+'_door',(x-.365,y-.48,.28),(x+.365,y-.46,2.065),steel,.022)
 tube(name+'_handle',[(x+.25,y-.49,1.05),(x+.25,y-.56,1.05),(x+.25,y-.56,1.68),(x+.25,y-.49,1.68)],.017,dark)
 for z in [ .11+i*.018 for i in range(6)]:box(name+'_vent',(x-.32,y-.45,z),(x+.32,y-.442,z+.007),dark)
 for xx in (x-.31,x+.31):
  for yy in (y-.32,y+.32):cyl(name+'_foot',(xx,yy,.04),.035,.08,dark)

# Central prep island, lower shelf crates, chopping boards and ingredients.
table('prep island',2.05,2.6,5.6,3.5)
for x in (2.45,3.15,4.6,5.2):place('plastic_crate_02',x,3.05,z=.26,yaw=rng.uniform(-5,5),scale=.9,name='prep lower crates')
for x,y in ((2.65,2.99),(4.45,3.05)):
 box('scarred chopping board',(x-.32,y-.22,.91),(x+.32,y+.22,.942),wood,.025)
 for i in range(5):place('yellow_onion',x+rng.uniform(-.23,.23),y+rng.uniform(-.13,.13),z=.942,yaw=rng.uniform(0,360),name='prep onions')
 # short opaque steel blade with a black handle, resting on its flat side
 box('knife blade',(x+.1,y-.19,.944),(x+.29,y-.155,.949),steel,.003)
 box('knife handle',(x-.03,y-.19,.943),(x+.1,y-.15,.958),dark,.008)
bowl(3.5,3.0,.91,.18);steelpot(5.2,3.15,.91,.7)
place('wooden_bowl_01',3.82,3.22,z=.91,scale=.75,name='lime bowl')
for i in range(5):place('food_lime_01',3.82+rng.uniform(-.055,.055),3.22+rng.uniform(-.055,.055),z=.945,scale=.8,name='limes')
for i in range(3):bowl(5.05,2.81,.91+i*.026,.105)

# Wash-up counter with two real open, dry basins and a fluted drainboard.
table('wash up',.55,.18,3.55,1.02)
# Replace continuous worktop by narrow strips around the sink openings.
bpy.data.objects.remove(bpy.data.objects['wash up_top'],do_unlink=True)
for x0,x1 in ((.55,.72),(1.48,1.65),(2.41,3.55)):
 box('sink countertop',(x0,.18,.855),(x1,1.02,.91),steel,.012)
for y0,y1 in ((.18,.29),(.88,1.02)):box('sink countertop',(.72,y0,.855),(2.41,y1,.91),steel,.012)
for x0,x1 in ((.72,1.48),(1.65,2.41)):
 box('sink basin bottom',(x0,.29,.61),(x1,.88,.63),steel,.035)
 for a,b in ((x0,x0+.022),(x1-.022,x1)):box('sink basin side',(a,.29,.63),(b,.88,.89),steel,.015)
 for a,b in ((.29,.312),(.858,.88)):box('sink basin side',(x0,a,.63),(x1,b,.89),steel,.015)
 cyl('drain',((x0+x1)/2,.58,.634),.036,.007,dark)
 x=(x0+x1)/2
 tube('swan neck tap',[(x,.24,.91),(x,.24,1.23),(x,.26,1.31),(x,.4,1.34),(x,.5,1.29),(x,.5,1.22)],.017,steel)
 for dx in (-.1,.1):cyl('tap valve',(x+dx,.24,.94),.032,.06,steel)
 tube('sink waste pipe',[(x,.57,.61),(x,.57,.36),(x,.4,.31),(x,.3,.4),(x,.18,.4)],.025,steel)
for i in range(16):box('drainboard ridge',(2.56+i*.052,.33,.91),(2.574+i*.052,.86,.916),steel,.006)
for i in range(8):plate(3.18,.61,.919+i*.025)
place('multi_cleaner_bottle',.63,.4,z=.91,name='dish detergent')
place('bleach_bottle',3.05,.49,z=.26,name='cleaning bottle')
place('bleach_bottle',3.25,.51,z=.26,yaw=8,name='cleaning bottle')
plate(1.02,.55,.633,.12);bowl(1.19,.67,.633,.1)
place('metal_trash_can',3.99,.53,skip=['rust'],scale=.68,name='wash bin')
table('plating bench',4.5,.18,7.1,1.02)
for x in (4.8,5.17,5.58,6.09,6.57):
 for i in range(rng.randint(5,10)):plate(x,.64,.91+i*.025,rng.choice((.12,.135)))
for x in (4.85,5.4,6.03,6.65):
 for i in range(4):bowl(x,.62,.26+i*.028)

# Wall-mounted dish and pan shelves: brackets actually meet the tiled wall.
for z in (1.35,1.96):
 box('west crockery rack',(.13,1.25,z-.04),(.56,4.34,z),steel,.014)
 for y in (1.5,2.8,4.1):
  box('west shelf bracket',(.12,y-.025,z-.29),(.17,y+.025,z),steel)
  tube('west shelf brace',[(.16,y,z-.27),(.5,y,z-.045)],.012,steel)
 for j in range(7):
  y=1.5+j*.4
  if j%3==0:pot(.345,y,z,.85)
  else:
   for k in range(rng.randint(4,8)):plate(.345,y,z+k*.024,.125)
for z in (1.46,2.05):
 box('landing wall shelf',(4.48,6.1,z-.035),(6.05,6.47,z),steel,.015)
 for x in (4.57,5.9):tube('shelf brace',[(x,6.46,z-.25),(x,6.15,z-.04)],.014,steel)
 for x in (4.7,5.13,5.62):pot(x,6.28,z,rng.uniform(.85,1.05))

# Closed back door and kickplate, with a little battered receiving area.
box('service door panel',(.105,5.55,.03),(.15,6.42,2.47),green,.015)
for y in (5.52,6.44):box('service door casing',(.1,y-.035,0),(.2,y+.035,2.53),steel)
box('service door casing',(.1,5.48,2.47),(.2,6.48,2.54),steel)
box('service door kickplate',(.155,5.59,.08),(.17,6.38,.53),steel)
tube('service door pull',[(.18,5.75,1.05),(.25,5.75,1.05),(.25,5.75,1.4),(.18,5.75,1.4)],.015,steel)
place('wooden_broom',7.28,4.75,yaw=-90,name='broom')
place('korean_fire_extinguisher_01',7.22,1.48,z=.14,yaw=-90,scale=.7,name='extinguisher')

# Store shelving uses real worn steel frames. Supports and shelf tops are ray measured.
racks=[(8.05,.9,-90,'store west A'),(8.05,5.3,90,'store west B'),(10.99,1.05,90,'store east A'),(10.99,2.37,90,'store east B'),(10.99,3.69,90,'store east C'),(10.99,5.01,90,'store east D'),(8.76,6.2,0,'store north A'),(10.08,6.2,0,'store north B')]
for x,y,yaw,name in racks:
 place('steel_frame_shelves_01',x,y,yaw=yaw,name=name)
 levels=sorted(shelf_levels(x,y,2.2))
 for iz,z in enumerate(levels):
  for j in range(4):
   offset=(j-1.5)*.235;rad=math.radians(yaw)
   xx=x+offset*math.cos(rad);yy=y+offset*math.sin(rad)
   if iz==0 and j in (0,2):
    place('cardboard_box_01',xx,yy,z=z,scale=.5,yaw=yaw+rng.uniform(-5,5),name='dry store cartons')
   elif iz>0:
    for depth in (-.085,.085):
     ax=xx-depth*math.sin(rad);ay=yy+depth*math.cos(rad)
     if (iz+j)%3==0:
      # Single real package variant, not the catalogue row.
      place('long_life_food',ax,ay,z=z,exact=['long_life_food_tomatoes' if j%2 else 'long_life_food_beans'],yaw=yaw+rng.uniform(-12,12),name='pantry tins')
     else:
      cyl('ingredient tin',(ax,ay,z+.095),.065,.19,cream if j%2 else green)
      cyl('tin lid',(ax,ay,z+.193),.066,.006,steel)
      for zz in (z+.025,z+.165):cyl('tin rolled seam',(ax,ay,zz),.067,.006,steel)
   elif j in (1,3):pot(xx,yy,z,.85)

# Flour sacks reuse a scanned bag shape, with all original graphics replaced by paper.
box('flour pallet',(8.2,.23,.04),(9.9,1.22,.16),wood,.01)
for x in (8.35,8.9,9.45):
 for k in range(rng.randint(2,4)):
  obs=place('cement_bag',x,.72,z=.16+k*.176,yaw=rng.uniform(-7,7),name='flour sacks')
  for o in obs:o.data=o.data.copy();o.data.materials.clear();o.data.materials.append(paper)
for x,y,z in ((8.85,4.8,0),(9.45,4.86,0),(8.88,4.82,.34)):
 place('cardboard_box_01',x,y,z=z,yaw=rng.uniform(-9,9),name='delivery boxes')

# Vegetable crates on a low receiving bench; individual scanned onions and roots.
table('produce stand',8.25,3.99,9.9,4.65,h=.58)
for x,y,z,food in ((8.6,4.31,.58,'yellow_onion'),(9.27,4.31,.58,'sweet_potato'),(8.63,4.31,.26,'food_lime_01')):
 place('plastic_crate_02',x,y,z=z,name='vegetable crate')
 for layer in range(3):
  for i in range(5):
   for j in range(4):
    place(food,x+(i-2)*.082+rng.uniform(-.008,.008),y+(j-1.5)*.081+rng.uniform(-.008,.008),z=z+.045+layer*.065,yaw=rng.uniform(0,360),scale=.85 if food!='food_lime_01' else 1.,name='stored vegetables')

# Useful small disorder at the edges, with all main routes left clear.
place('plastic_crate_03',6.65,4.72,yaw=7,name='empty return crate')
place('plastic_crate_03',6.66,4.72,z=.27,yaw=4,name='empty return crate')
place('plastic_crate_02',9.45,1.61,yaw=12,name='store floor crate')
for x,y in ((6.73,5.94),(.67,4.94)):
 for i in range(3):pot(x-.19+i*.18,y,2.22,.6)
# Floor drains, small screw heads, and scuff patches lend scale without obstructing walking.
for x,y in ((1.3,1.65),(5.8,4.65)):
 box('floor drain',(x-.18,y-.09,.001),(x+.18,y+.09,.007),dark,.01)
 for k in range(12):box('drain grate',(x-.17+k*.029,y-.085,.007),(x-.155+k*.029,y+.085,.012),steel,.002)

anchors=['range_0','range_1','cold cabinet','freezer cabinet','prep island','west crockery rack','landing wall shelf','service door','store east A','store east B','store east C','store north A','store west B','produce stand']
print('MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'restaurant_kitchen.blend',anchors,[.4,.4,11.0,6.2],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'restaurant_kitchen',[
 ((6.85,2.0,1.5),(2.25,5.0,1.4)),
 ((1.2,4.1,1.5),(5.5,1.0,1.25)),
 ((5.8,4.55,1.5),(8.8,2.6,1.3)),
 ((9.55,2.6,1.5),(9.75,6.0,1.2)),
 ((2.75,4.1,1.5),(2.7,5.97,1.15)),
 ((1.7,2.05,1.5),(1.8,.55,.87)),
 ((9.6,3.0,1.5),(8.65,.65,.9)),
 ],samples=48,threads=16)
