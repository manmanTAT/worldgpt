"""Tiny family noodle shop: worn jade joinery, amber lamps and an open kitchen.
All asset dimensions checked against catalog/models.json. CPU only; seed 319.
"""
import sys, math, random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(319)
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
s.view_settings.exposure=.35
bpy.context.preferences.filepaths.save_version=0
# Warm terrazzo and faded celadon are distinct from the example palettes.
floor=pbr('Terrazzo018',1.7,tint=(.66,.62,.52),bump=.2)
plaster=pbr('Plaster004',2.4,tint=(.64,.58,.43),bump=.16)
paint=pbr('PaintedPlaster006',2.,tint=(.19,.34,.29),bump=.18)
wood=pbr('Wood058',1.8,tint=(.50,.34,.19),rough=.47,bump=.22)
steel=pbr('Metal048A',1.4,tint=(.55,.60,.59),rough=.48,bump=.16)
kfloor=pbr('Tiles043',1.45,tint=(.62,.65,.59),bump=.18)
dark=flat('warm black iron',(.035,.041,.038),.63,.55)
trim=flat('dark red brown trim',(.13,.055,.029),.5)
grout=flat('aged grout',(.27,.29,.25),.9)
cream=flat('warm porcelain',(.72,.72,.59),.28)
blue=flat('indigo glaze',(.022,.075,.13),.29)
jade=flat('celadon glaze',(.23,.38,.31),.3)
bamboo=flat('chopstick bamboo',(.43,.25,.11),.55)
red=flat('red lacquer tray',(.23,.033,.022),.4)
black=flat('rubber and burner',(.018,.021,.018),.85)
white=flat('old refrigerator enamel',(.66,.68,.58),.48)

def cyl(name,x,y,z,r,h,mat,vertices=32):
 bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=h,location=(x,y,z+h/2))
 o=bpy.context.object; o.name=name; o.data.materials.append(mat)
 bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 be=o.modifiers.new('soft edges','BEVEL');be.width=.003;be.segments=2
 for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
 return o

def rod(name,a,b,r,mat):
 a,b=Vector(a),Vector(b);d=b-a
 bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=r,depth=d.length,location=(a+b)/2)
 o=bpy.context.object;o.name=name;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat)
 bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 return o

def lathe(name,x,y,z,profile,mat,band=None,n=48):
 verts=[(x+r*math.cos(2*math.pi*j/n),y+r*math.sin(2*math.pi*j/n),z+h) for r,h in profile for j in range(n)]
 faces=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(profile)-1) for j in range(n)]
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(mat)
 if band:me.materials.append(band)
 o=bpy.data.objects.new(name,me);s.collection.objects.link(o)
 for p in me.polygons:
  p.use_smooth=True
  if band and p.index//n in (5,6):p.material_index=1
 return o

def bowl(name,x,y,z,sc=1.,mat=cream):
 return lathe(name,x,y,z,[(a*sc,b*sc) for a,b in [(0,0),(.046,0),(.05,.012),(.049,.022),(.078,.045),(.108,.082),(.119,.104),(.117,.109),(.110,.105),(.100,.080),(.069,.049),(.040,.030),(0,.030)]],mat,blue)

def cup(name,x,y,z,sc=1.):
 return lathe(name,x,y,z,[(r*sc,h*sc) for r,h in [(0,0),(.035,0),(.039,.008),(.043,.105),(.039,.108),(.035,.102),(.030,.014),(0,.014)]],jade)

def stack(name,x,y,z,count,sc=.9):
 for i in range(count):bowl(name,x+(rng.uniform(-.003,.003) if i else 0),y,z+i*.037*sc,sc,cream if rng.random()<.8 else jade)

def chopcup(x,y,z,name='utensils'):
 cup(name,x,y,z,1.15)
 for i in range(12):
  a=rng.random()*math.tau;r=rng.uniform(.004,.024);xx=x+r*math.cos(a);yy=y+r*math.sin(a)
  rod(name,(xx,yy,z+.018),(xx+rng.uniform(-.018,.018),yy+rng.uniform(-.018,.018),z+rng.uniform(.23,.28)),.0025,bamboo)

def condiment(x,y,z):
 # Opaque ceramic soy bottle; no large glass or transparent contents.
 lathe('soy cruet',x,y,z,[(0,0),(.035,0),(.041,.015),(.039,.10),(.022,.13),(.019,.17),(0,.17)],trim)
 cyl('soy lid',x,y,z+.168,.023,.016,black)
 cyl('chili pot',x+.12,y+.01,z,.041,.068,red)
 cyl('chili lid',x+.12,y+.01,z+.068,.045,.009,trim)
 rod('chili spoon',(x+.12,y+.01,z+.075),(x+.17,y+.03,z+.11),.004,wood)

def shelf(name,x,y,w=1.45,levels=(1.15,1.57,1.99)):
 # North-facing wall shelves, open to -Y. Back and brackets physically support boards.
 box(name+' back',(x-w/2,y+.15,levels[0]-.1),(x+w/2,y+.18,levels[-1]+.31),paint,.006)
 for xx in (x-w/2+.04,x+w/2-.04):box(name+' stile',(xx-.026,y-.19,levels[0]-.12),(xx+.026,y+.17,levels[-1]+.34),wood,.006)
 for j,z in enumerate(levels):
  box(name+' board',(x-w/2,y-.21,z-.035),(x+w/2,y+.18,z),wood,.009)
  for xx in (x-w/2+.09,x+w/2-.09):rod(name+' bracket',(xx,y+.14,z-.20),(xx,y-.17,z-.04),.009,dark)
  for k in range(5):
   xx=x-w/2+.16+k*(w-.30)/4+rng.uniform(-.02,.02)
   if (j+k)%3==0:
    for q in range(rng.randint(1,2)):
     part=rng.choice(['long_life_food_tomatoes','long_life_food_beans'])
     objs=place('long_life_food',xx,y-.015,z=z+q*.123,yaw=rng.uniform(-12,20),exact=[part],name=name+' tins')
     # Stack next tin using measured subset height, not catalogue-group height.
     if q==0:baseheight=max((ob.matrix_world@Vector(c)).z for ob in objs for c in ob.bound_box)-z
     if q==1:
      for ob in objs:ob.location.z+=baseheight-.123
   else:stack(name+' bowls',xx,y-.025,z,rng.randint(3,6),sc=.83)

# Envelope: 60 m2 gross, low dining ceiling and higher kitchen clerestory.
box('dining terrazzo',(0,0,-.12),(7.2,5.2,0),floor)
box('kitchen floor',(0,5.2,-.12),(7.2,8.4,0),kfloor)
box('dining ceiling',(-.12,-.12,2.88),(7.32,5.3,3.03),plaster)
box('kitchen ceiling',(-.12,5.18,3.15),(7.32,8.52,3.29),plaster)
wall('front',(0,0),(7.2,0),2.88,.20,plaster,[(.48,2.65,.86,2.47),(3.12,4.24,0,2.4),(4.65,6.72,.86,2.47)],base=trim,frame=trim)
wall('west',(0,0),(0,8.4),3.15,.20,plaster,[(5.65,7.5,1.45,2.73)],base=trim,frame=trim)
wall('east',(7.2,0),(7.2,8.4),3.15,.20,plaster,base=trim)
wall('rear',(0,8.4),(7.2,8.4),3.15,.20,plaster,base=trim)
for x0,x1 in ((.48,2.65),(4.65,6.72)):
 mullions('front window',(x0,0),(x1,0),.86,2.47,trim,3,2,w=.045)
 light('AREA',((x0+x1)/2,.01,1.66),1,size=(x1-x0,1.61),rot=(90,0,0),portal=True,name='front daylight portal')
mullions('kitchen window',(0,5.65),(0,7.5),1.45,2.73,trim,3,1)
light('AREA',(.01,6.575,2.09),1,size=(1.85,1.28),rot=(90,0,90),portal=True,name='kitchen daylight portal')
# Closed panelled entry; opaque, and explicitly an anchor.
box('entry_door slab',(3.15,-.03,.025),(4.21,.045,2.38),paint,.01)
for x in (3.22,3.70):
 for z,h in ((.16,.72),(1.01,1.18)):
  box('entry_door moulding',(x,.046,z),(x+.40,.072,z+h),trim,.008)
  box('entry_door panel',(x+.026,.073,z+.03),(x+.374,.078,z+h-.03),paint,.005)
rod('entry_door handle',(4.08,.10,1.01),(4.08,.10,1.17),.017,dark)
for y in (.35,2.55,4.95):
 box('aged ceiling beam',(.1,y-.075,2.69),(7.1,y+.075,2.88),wood,.01)
 for x in (.17,7.03):box('beam corbel',(x-.07,y-.08,2.48),(x+.07,y+.08,2.73),wood,.01)
# Dining dado plus individual rails; boards follow the wall, not a room-wide grid.
for x in (.115,7.07):
 box('jade dado',(x,.13,.13),(x+.025,5.08,1.03),paint)
 box('dado cap',(x-.012,.13,1.03),(x+.046,5.08,1.075),wood,.006)
 for y in (.45,1.27,2.15,3.04,3.9,4.72):box('dado batten',(x-.005,y,.13),(x+.04,y+.035,1.025),trim,.004)
# Hatch and a 1.65 m clear kitchen doorway. The east pier hides the cooking corner.
wall('partition',(0,5.2),(7.2,5.2),2.88,.16,paint,[(1.22,2.92,0,2.38),(3.28,6.48,1.08,2.15)],frame=trim,base=trim)
box('hatch sill',(3.15,4.72,1.00),(6.62,5.43,1.075),wood,.025)
for x in (3.40,4.18,4.96,5.74):
 box('service_counter panel',(x,5.09,.13),(x+.69,5.107,.93),wood,.009)
 box('service_counter panel inset',(x+.055,5.065,.21),(x+.635,5.09,.84),paint,.006)
rod('counter foot rail',(3.32,4.82,.24),(6.5,4.82,.24),.018,dark)
for x in (3.36,4.9,6.46):rod('rail support',(x,4.82,.24),(x,5.13,.24),.016,dark)
# Small tables use known catalogue dimensions; stools deliberately not aligned.
for i,(x,y,yaw) in enumerate(((1.03,1.38,2),(1.05,3.60,-3),(6.00,1.52,5))):
 place('wooden_table_02',x,y,yaw=yaw,name='family dining table')
 z=top('wooden_table_02')
 for dx,dy,a in ((-.02,-.73,5),(.07,.72,-4)):
  place('chinese_stool',x+dx,y+dy,yaw=a,scale=.75,name='low dining stool')
 # Two settings and a shared condiment cluster.
 for dy in (-.21,.20):
  bowl('table noodle bowl',x-.19,y+dy,z,sc=.94)
  cup('table tea cup',x+.29,y+dy,z,.8)
  for j in range(2):rod('resting chopstick',(x-.33,y+dy-.04+j*.012,z+.111),(x-.04,y+dy+.015+j*.012,z+.111),.0025,bamboo)
 condiment(x+.22,y,z);chopcup(x-.36,y,z)
for x,y,a in ((3.52,4.32,3),(4.49,4.29,-8),(5.51,4.34,6),(6.46,4.30,-6)):
 place('metal_stool_01',x,y,yaw=a,scale=.78,name='counter stool')
# Counter settings leave generous serving spaces.
for x in (3.60,5.70):
 condiment(x,5.05,1.075);chopcup(x+.29,5.03,1.075)
stack('service bowls',4.78,5.05,1.075,4,.9)
box('serving tray',(6.03,4.80,1.075),(6.40,5.11,1.097),red,.015)
bowl('ready bowl',6.22,4.95,1.097)
# East family cupboard and west crockery alcove.
place('chinese_cabinet',6.84,3.15,yaw=-90,scale=.72,name='family_cabinet')
place('painted_wooden_cabinet',.53,4.53,yaw=90,scale=.72,name='entry_cubby')
cz=top('painted_wooden_cabinet',.72)
place('wicker_basket_01',.51,4.48,z=cz,yaw=90,scale=.8,name='basket of service pieces')
# Shelves hung on the west wall are built in local positions then rotated as a group.
def west_shelf(name,y):
 old=set(s.objects);shelf(name,0,0,1.52,levels=(1.22,1.67,2.12))
 T=Matrix.Translation((.32,y,0))@Matrix.Rotation(math.pi/2,4,'Z')
 for ob in set(s.objects)-old:
  ob.matrix_world=T@ob.matrix_world
  if ob.type=='MESH' and ob.name.startswith(name) and ob.data.users==1:
   ob.data.transform(ob.matrix_world);ob.matrix_world=Matrix.Identity(4)
west_shelf('bowl_shelf',3.34)
# Decorative lattice above the entry-side bench, no text or posters.
box('entry bench seat',(4.59,.27,.42),(5.55,.59,.47),wood,.012)
for x in (4.65,5.43):box('entry bench leg',(x,.30,.0),(x+.07,.55,.43),wood,.004)
box('entry wall rail',(4.58,.14,1.85),(5.62,.21,1.91),wood,.006)
for x in (4.72,4.96,5.2,5.45):rod('coat peg',(x,.18,1.87),(x,.28,1.87),.018,trim)
# Kitchen tile splashback: slight glaze variation and real grout joints.
tiles=[flat('glazed tile '+str(i),(.48+i*.014,.58+i*.012,.49+i*.013),.34) for i in range(6)]
box('rear grout bed',(.12,8.255,.88),(7.08,8.28,2.24),grout)
for row in range(7):
 for col in range(35):
  x=.12+col*.199;z=.89+row*.192
  box('kitchen ceramic tile',(x+.003,8.235,z+.003),(min(x+.195,7.08),8.258,z+.188),rng.choice(tiles),.003)
# Northern preparation line, separate sink area, burners and extractor.
for x0,x1 in ((.35,2.46),(2.53,4.82),(4.87,6.98)):
 box('prep_cabinet base',(x0,7.58,.12),(x1,8.19,.84),paint,.012)
 box('prep_cabinet worktop',(x0-.035,7.54,.84),(x1+.025,8.22,.895),steel,.012)
 for x in (x0+.035,(x0+x1)/2):
  box('prep_cabinet door',(x,7.55,.19),(x+(x1-x0)/2-.075,7.58,.78),paint,.006)
  rod('prep_cabinet pull',(x+.10,7.515,.69),(x+.29,7.515,.69),.009,dark)
# Heavy stockpots on a four-burner range.
box('range cooker',(4.83,7.52,.16),(6.99,8.22,.90),steel,.018)
box('range black top',(4.85,7.54,.90),(6.97,8.20,.93),black,.008)
for i,x in enumerate((5.19,5.72,6.25,6.73)):
 cyl('burner ring',x,7.88,.93,.16,.021,dark)
 for dx in (-.11,.11):box('burner grate',(x+dx-.008,7.72,.948),(x+dx+.008,8.04,.969),dark,.004)
 pot='brass_pot_01' if i==0 else ('pot_enamel_01' if i<3 else 'brass_pot_02')
 place(pot,x,7.88,z=.97,scale=(1.25 if i==0 else 1.15),yaw=rng.uniform(-30,30),name='cooking pot')
 # Controls mounted in front of the range, not floating in front of it.
 rod('range control',(x,7.495,.73),(x,7.53,.73),.029,black)
box('hood lip',(4.79,7.42,2.06),(7.03,8.25,2.17),steel,.018)
# Sloping hood canopy, world-space vertices.
vs=[(4.79,7.42,2.17),(7.03,7.42,2.17),(7.03,8.25,2.17),(4.79,8.25,2.17),(5.24,7.78,2.57),(6.59,7.78,2.57),(6.59,8.25,2.57),(5.24,8.25,2.57)]
me=bpy.data.meshes.new('extractor canopy');me.from_pydata(vs,[],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]);me.materials.append(steel)
ob=bpy.data.objects.new('extractor canopy',me);s.collection.objects.link(ob)
box('extractor duct',(5.60,7.96,2.57),(6.22,8.24,3.15),steel,.01)
for x in (5.03,5.23,5.43,5.63,5.83,6.03,6.23,6.43,6.63,6.83):box('hood filter slot',(x,7.43,2.08),(x+.045,7.441,2.135),dark)
# Raised chopping board on prep surface, basket and nested pots.
place('wooden_cutting_board',3.45,7.83,z=.895,yaw=3,name='prep cutting board')
place('food_ginger_01',3.45,7.83,z=.935,scale=.26,yaw=37,name='ginger root')
place('brass_pot_02',4.24,7.85,z=.895,name='prep pan')
place('wicker_basket_01',2.85,7.86,z=.895,name='lime basket')
for dx,dy in ((-.07,-.04),(.015,-.045),(.08,.015),(-.065,.045),(.012,.04)):
 place('food_lime_01',2.85+dx,7.86+dy,z=.922,yaw=rng.uniform(0,360),scale=.9,name='basket lime')
stack('prep bowl stack',4.63,7.87,.895,4,.75)
# Stainless sink recessed into left worktop, top panel is replaced with framing.
# The slab section is split so the basin is visibly open and entirely opaque.
for ob in list(s.objects):
 if ob.name.startswith('prep_cabinet worktop'):
  co=[v.co.x for v in ob.data.vertices]
  if max(co)<2.5:bpy.data.objects.remove(ob,do_unlink=True)
box('sink rear rim',(.315,8.07,.84),(2.485,8.22,.895),steel,.01)
box('sink front rim',(.315,7.54,.84),(2.485,7.64,.895),steel,.01)
box('sink left drainboard',(.315,7.64,.84),(.85,8.07,.895),steel,.01)
box('sink right drainboard',(1.81,7.64,.84),(2.485,8.07,.895),steel,.01)
# Basin bottom and inside walls cover the cabinet top beneath the cutout.
box('sink dark basin',(.86,7.65,.845),(1.80,8.06,.854),dark,.02)
for a,b in [((.85,7.64,.85),(.88,8.07,.89)),((1.78,7.64,.85),(1.81,8.07,.89))]:box('sink inner rim',a,b,steel,.009)
rod('tap riser',(1.40,8.14,.895),(1.40,8.14,1.23),.022,steel)
rod('tap spout',(1.40,8.14,1.23),(1.40,7.92,1.23),.022,steel)
rod('tap end',(1.40,7.92,1.23),(1.40,7.92,1.17),.025,steel)
stack('sink dishes',2.18,7.86,.895,6,.83)
# Wall storage in the kitchen; names are distinct revisit anchors.
shelf('pantry_shelf',3.48,8.02,w=2.43,levels=(1.46,1.94))
shelf('kitchen_hutch',.69,5.49,w=1.00,levels=(1.12,1.59,2.06))
# Small opaque refrigerator in the east-side corner, clear of main kitchen path.
box('refrigerator carcass',(6.38,5.74,.06),(7.05,6.64,1.96),white,.035)
for y0,y1,z0,z1 in ((5.74,6.64,.17,1.34),(5.74,6.64,1.37,1.92)):
 box('refrigerator gasket',(6.345,y0+.025,z0),(6.38,y1-.025,z1),black,.012)
 box('refrigerator door',(6.30,y0+.04,z0+.015),(6.35,y1-.04,z1-.015),white,.025)
rod('refrigerator handle',(6.27,5.86,.94),(6.27,5.86,1.22),.016,dark)
rod('refrigerator freezer handle',(6.27,5.86,1.50),(6.27,5.86,1.72),.016,dark)
for y in (5.86,5.97,6.08,6.19,6.30,6.41):box('refrigerator grille',(6.292,y,.08),(6.30,y+.05,.13),dark)
place('ceramic_pot',6.71,6.14,z=1.96,scale=.65,name='storage crock')
# Floor-side deliveries and cleaning clutter stay out of the 1.7 m doorway.
for x,y,yaw in ((.45,7.70,4),(.45,7.12,-8)):
 place('plastic_crate_02',x,y,yaw=yaw,scale=.95,name='produce crate')
for x,y,z,a in ((.47,7.71,.238,-2),(6.75,7.02,0,-7),(6.76,7.02,.34,5)):
 place('cardboard_box_01',x,y,z=z,yaw=a,name='delivery box')
place('wooden_broom',.24,5.39,yaw=78,name='broom')
place('potted_plant_04',.72,.05,z=.86,name='window herb')
place('potted_plant_04',6.26,.05,z=.86,scale=.85,name='window plant')
# Three pendants over the serving line and smaller table pendants.
world_hdri('abandoned_pathway',.75,115)
for x,y,sc,power in ((3.65,4.91,.49,44),(5.06,4.91,.49,44),(6.35,4.91,.49,40),(1.08,1.4,.48,42),(1.1,3.6,.48,38),(6.0,1.52,.48,40)):
 place('hanging_industrial_lamp',x,y,z=2.88-top('hanging_industrial_lamp',sc),scale=sc,name='pendant')
 light('POINT',(x,y,2.88-top('hanging_industrial_lamp',sc)-.035),power,col=(1.,.69,.39),size=.09,name='warm pendant bulb')
# Visible kitchen batten luminaire and under-hood work light.
box('kitchen light housing',(2.72,6.61,3.04),(4.57,6.76,3.15),white,.015)
box('kitchen light diffuser',(2.77,6.63,3.015),(4.52,6.74,3.04),flat('opal lamp',(.8,.85,.74),emit=(.86,.95,1),strength=3),.01)
light('AREA',(3.65,6.69,2.99),130,col=(.82,.91,1.),size=(1.7,.18),name='kitchen fluorescent')
box('hood worklight',(5.27,7.62,2.025),(6.59,7.72,2.06),flat('hood diffuser',(.8,.75,.6),emit=(1,.83,.55),strength=2),.009)
light('AREA',(5.91,7.70,2.02),45,col=(1,.84,.61),size=(1.25,.2),name='hood lamp')
# Small radiator and exposed pipe detail break up the remaining blank south wall.
for x in [2.72+i*.047 for i in range(7)]:box('old heater rib',(x,.14,.17),(x+.032,.28,.70),white,.012)
rod('heater supply',(3.02,.20,.08),(3.02,.20,.62),.014,steel)
# Every mesh and all fixtures are static; all materials use opaque shading.
anchors=['bowl_shelf','pantry_shelf','family_cabinet','service_counter','kitchen_hutch','prep_cabinet','entry_door','refrigerator','entry_cubby']
print('MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'noodle_shop.blend',anchors,[.16,.18,7.02,8.23],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'noodle_shop',[
 ((3.55,1.06,1.5),(3.58,5.13,1.33)),
 ((2.60,4.32,1.5),(5.12,1.00,1.28)),
 ((2.10,6.03,1.5),(4.55,7.91,1.32)),
 ((5.73,6.72,1.5),(.68,5.77,1.35)),
 ((1.91,3.28,1.5),(.32,3.34,1.52)),
 ((3.75,6.46,1.5),(3.48,8.02,1.44)),
 ],samples=48,threads=16)
