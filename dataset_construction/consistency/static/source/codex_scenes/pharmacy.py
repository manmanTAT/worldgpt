"""Old neighbourhood pharmacy, with fitted apothecary shelves and rear dispensary."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *

s=reset(); rng=random.Random(42017)
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
s.view_settings.exposure=.65
s.render.image_settings.color_mode='RGB'
bpy.context.preferences.filepaths.save_version=0
if hasattr(bpy.context.preferences.filepaths,'file_preview_type'):
 bpy.context.preferences.filepaths.file_preview_type='NONE'
wood=pbr('Wood058',1.8,tint=(.43,.27,.16),rough=.4,bump=.23)
edge=pbr('Wood066',1.7,tint=(.32,.21,.13),rough=.35,bump=.18)
floor=pbr('WoodFloor043',1.9,tint=(.68,.58,.43),rough=.6,bump=.25)
plaster=pbr('Plaster007',2.5,tint=(.47,.53,.36),bump=.16)
cream=pbr('Plaster001',2.6,tint=(.82,.77,.63),bump=.13)
tiles=pbr('Tiles043',1.2,tint=(.7,.72,.62),bump=.18)
stone=pbr('Marble012',1.6,tint=(.65,.62,.51),rough=.4,bump=.13)
paper=pbr('Paper005',.45,tint=(.7,.62,.43),bump=.1)
brass=flat('aged brass',(.34,.23,.08),.35,.72)
black=flat('blackened iron',(.027,.032,.027),.38,.55)
ivory=flat('ivory ceramic',(.74,.7,.56),.25)
ink=flat('faded dark label border',(.13,.16,.12),.72)
amber=[]
for i,col in enumerate(((.13,.042,.012),(.22,.075,.018),(.08,.035,.013),(.045,.072,.047),(.039,.058,.073))):
 m=flat('opaque stock bottle '+str(i),col,.25)
 nt=m.node_tree; bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 noise=nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=125
 b=nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.12; b.inputs['Distance'].default_value=.0008
 nt.links.new(noise.outputs['Fac'],b.inputs['Height']); nt.links.new(b.outputs['Normal'],bs.inputs['Normal'])
 amber.append(m)
cartons=[flat('carton '+str(i),c,.78) for i,c in enumerate(((.51,.43,.29),(.7,.65,.48),(.34,.4,.31),(.47,.29,.23),(.62,.6,.5)))]

def lathe(name,x,y,z,profile,mat,segments=32):
 verts=[]; faces=[]
 for r,h in profile:
  for j in range(segments):
   a=2*math.pi*j/segments; verts.append((x+r*math.cos(a),y+r*math.sin(a),z+h))
 for k in range(len(profile)-1):
  for j in range(segments):
   n=k*segments+j; m=k*segments+(j+1)%segments
   faces.append((n,m,m+segments,n+segments))
 faces.extend((tuple(range(segments-1,-1,-1)),tuple((len(profile)-1)*segments+j for j in range(segments))))
 me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.materials.append(mat)
 o=bpy.data.objects.new(name,me); s.collection.objects.link(o)
 for p in me.polygons: p.use_smooth=len(p.vertices)==4
 return o

def rod(name,a,b,r,mat):
 a,b=Vector(a),Vector(b); axis=(b-a).normalized()
 ref=Vector((0,0,1)) if abs(axis.z)<.9 else Vector((1,0,0))
 u=axis.cross(ref).normalized();v=axis.cross(u).normalized()
 verts=[p+r*(u*math.cos(j*math.tau/16)+v*math.sin(j*math.tau/16)) for p in (a,b) for j in range(16)]
 faces=[(j,(j+1)%16,(j+1)%16+16,j+16) for j in range(16)]
 faces.extend((tuple(range(15,-1,-1)),tuple(range(16,32))))
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(mat)
 o=bpy.data.objects.new(name,me);s.collection.objects.link(o)
 for p in me.polygons:p.use_smooth=len(p.vertices)==4
 return o

def curved_label(name,x,y,z,r,h,yaw,mat):
 verts=[]; faces=[]
 for zz in (z,z+h):
  for j in range(13):
   a=math.radians(yaw-148+j*116/12); verts.append((x+r*math.cos(a),y+r*math.sin(a),zz))
 for j in range(12):faces.append((j,j+1,j+14,j+13))
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(mat)
 o=bpy.data.objects.new(name,me);s.collection.objects.link(o)
 return o

def bottle(name,x,y,z,h=.28,r=.065,yaw=0,ceramic=False):
 mat=ivory if ceramic else rng.choice(amber)
 prof=[(r*.88,0),(r,.012),(r,h*.68),(r*.93,h*.73),(r*.46,h*.84),(r*.43,h*.94)]
 if ceramic:prof=[(r*.85,0),(r,.015),(r,h*.78),(r*.92,h*.85),(r*.91,h*.88)]
 lathe(name+'_vessel',x,y,z,prof,mat)
 rz=r*.48 if not ceramic else r*.98
 lathe(name+'_lid',x,y,z+h*(.93 if not ceramic else .86),[(rz,0),(rz,.025),(rz*.88,.03)],black if not ceramic else ivory)
 curved_label(name+'_paper',x,y,z+h*.24,r+.0007,h*.3,yaw,paper)
 for frac in (.27,.49):curved_label(name+'_rule',x,y,z+h*frac,r+.0011,.0025,yaw,ink)

def localbox(name,lo,hi,mat,origin,yaw=0,bevel=.003):
 o=box(name,lo,hi,mat,bevel)
 R=Matrix.Rotation(math.radians(yaw),3,'Z'); V=Vector(origin)
 for v in o.data.vertices:v.co=R@v.co+V
 return o

def carton(name,x,y,z,w=.12,d=.13,h=.2,yaw=0):
 ori=(x,y,z); mat=rng.choice(cartons)
 localbox(name,(-w/2,-d/2,0),(w/2,d/2,h),mat,ori,yaw,.002)
 localbox(name+'_seam',(-w/2,-d/2-.0008,h*.82),(w/2,-d/2,h*.83),paper,ori,yaw,0)
 localbox(name+'_label',(-w*.35,-d/2-.001,h*.22),(w*.35,-d/2-.0008,h*.66),paper,ori,yaw,0)
 localbox(name+'_band',(-w*.35,-d/2-.0013,h*.58),(w*.35,-d/2-.001,h*.61),ink,ori,yaw,0)

# Main shop and the smaller, offset dispensary form an L-shaped interior.
box('shop floor',(0,0,-.13),(8,7.2,0),floor)
box('dispensary tiled floor',(3,7.2,-.13),(8,10.8,0),tiles)
box('shop ceiling',(-.12,-.12,3.82),(8.12,7.32,4),cream)
box('dispensary ceiling',(2.9,7.2,3.12),(8.12,10.92,3.3),cream)
wall('front',(0,0),(8,0),3.82,.22,plaster,[(.5,3.05,.62,3.12),(4.9,7.5,.62,3.12)],base=edge,frame=edge)
wall('west',(0,0),(0,7.2),3.82,.22,plaster,base=edge)
wall('east',(8,0),(8,10.8),3.82,.22,plaster,[(.8,2.7,.9,3.1),(8.1,9.8,1.15,2.7)],base=edge,frame=edge)
wall('shop back',(0,7.2),(8,7.2),3.82,.2,plaster,[(5.55,7.35,0,2.55)],base=edge,frame=edge)
wall('dispensary west',(3,7.2),(3,10.8),3.12,.2,cream,base=edge)
wall('dispensary north',(3,10.8),(8,10.8),3.12,.2,cream,base=edge)
# Stepped cornice and beams give the tall shop a fitted, older character.
for z,t in ((3.57,.08),(3.67,.13),(3.76,.18)):
 box('west cornice',(.1,.1,z),(.1+t,7.1,z+.065),edge)
 box('east cornice',(7.9-t,.1,z),(7.9,7.1,z+.065),edge)
 box('front cornice',(.1,.1,z),(7.9,.1+t,z+.065),edge)
 box('back cornice',(.1,7.1-t,z),(7.9,7.1,z+.065),edge)
for y in (2.5,5.9):
 box('ceiling cross beam',(.15,y-.09,3.64),(7.85,y+.09,3.82),edge,.025)
for a,b in ((.5,3.05),(4.9,7.5)):
 mullions('front window',(a,0),(b,0),.62,3.12,edge,3,2,.045,.07)
 light('AREA',((a+b)/2,.02,1.87),1,size=(b-a,2.5),rot=(90,0,0),portal=True)
for a,b,z0,z1 in ((.8,2.7,.9,3.1),(8.1,9.8,1.15,2.7)):
 mullions('side window',(8,a),(8,b),z0,z1,edge,2,2)
 light('AREA',(7.98,(a+b)/2,(z0+z1)/2),1,size=(b-a,z1-z0),rot=(90,0,-90),portal=True)
# Closed solid entrance, with inset panels and brass hardware.
box('entrance door',(3.45,.12,0),(4.55,.2,2.67),wood,.015)
for x in (3.44,4.52):box('entrance frame',(x,.21,0),(x+.065,.28,2.74),edge,.006)
box('entrance lintel',(3.44,.21,2.67),(4.585,.28,2.75),edge,.006)
for z0,z1 in ((.2,.85),(1.0,2.43)):
 box('entrance raised panel',(3.59,.2,z0),(4.41,.24,z1),edge,.012)
rod('door pull',(4.37,.29,1.04),(4.37,.29,1.28),.018,brass)
box('door kickplate',(3.52,.245,.04),(4.49,.252,.18),brass,.002)

anchors=[]
def shelving(name,x,y,width=1.22,yaw=0,height=3.55,levels=(.83,1.28,1.73,2.18,2.63,3.08)):
 origin=(x,y,0); R=Matrix.Rotation(math.radians(yaw),3,'Z')
 def B(suf,lo,hi,mat=wood,b=.004):return localbox(name+suf,lo,hi,mat,origin,yaw,b)
 def P(u,v,z):return R@Vector((u,v,z))+Vector(origin)
 B('_back',(-width/2,.16,.08),(width/2,.205,height),wood)
 B('_plinth',(-width/2,-.31,0),(width/2,.2,.12),edge)
 for xx in (-width/2,width/2-.055):B('_pilaster',(xx,-.3,.1),(xx+.055,.2,height),edge)
 for z in levels:B('_board',(-width/2,-.3,z-.045),(width/2,.2,z),wood)
 B('_crown',(-width/2-.025,-.34,height-.08),(width/2+.025,.22,height),edge,.01)
 for row in range(3):
  for col in range(2):
   cx=(col-.5)*(width-.13)/2;zz=.14+row*.217
   B('_drawer',(cx-(width-.16)/4,-.305,zz),(cx+(width-.16)/4,-.258,zz+.197),wood,.008)
   rod(name+'_pull',P(cx,-.302,zz+.113),P(cx,-.346,zz+.113),.017,brass)
   B('_drawer_label',(cx-.07,-.308,zz+.04),(cx+.07,-.306,zz+.074),paper,.001)
 for k,z in enumerate(levels):
  # Each bay has stocked groups, irregular gaps, and a mix of containers.
  u=-width/2+.13
  while u<width/2-.1:
   if rng.random()<.08:u+=.15;continue
   usebox=rng.random()<.27
   if usebox:
    w=rng.uniform(.095,.16);h=rng.uniform(.17,.28)
    p=P(u,-.11+rng.uniform(-.035,.04),z)
    carton(name+'_stock',p.x,p.y,p.z,w,.14,h,yaw+rng.uniform(-5,5))
    if rng.random()<.23 and h<.22:carton(name+'_stack',p.x+.008,p.y,p.z+h,w,.14,.11,yaw)
    u+=w+.042
   else:
    r=rng.uniform(.041,.066);h=rng.uniform(.22,.34)
    p=P(u,-.115+rng.uniform(-.025,.055),z)
    bottle(name+'_stock',p.x,p.y,p.z,h,r,yaw+rng.uniform(-15,15),rng.random()<.26)
    u+=2*r+rng.uniform(.026,.065)
 anchors.append(name)

for i,x in enumerate((.95,2.24,3.53,4.82)):shelving('north_stock_'+str(i),x,6.85,1.25)
for i,y in enumerate((2.0,3.36,4.72,5.97)):shelving('west_stock_'+str(i),.37,y,1.31 if i<3 else 1.08,90)
for i,y in enumerate((3.72,5.05,6.38)):shelving('east_stock_'+str(i),7.63,y,1.29,-90)
for i,x in enumerate((3.86,5.17,6.48,7.52)):
 shelving('dispensary_stock_'+str(i),x,10.46,1.25 if i<3 else .76,0,2.95,(.83,1.28,1.73,2.18,2.63))

# Five metre counter: panelled front, deep worn top, drawers on staff side.
before_counter=set(s.objects)
box('long counter carcass',(1.0,4.65,.08),(5.5,5.56,.99),wood,.025)
box('counter foot',(1.02,4.63,.02),(5.48,5.56,.14),edge,.012)
box('counter polished edge',(.93,4.57,.99),(5.57,5.63,1.08),edge,.035)
box('counter working top',(.96,4.59,1.08),(5.54,5.61,1.105),wood,.009)
for i in range(5):
 x=1.08+i*.88
 box('counter panel '+str(i),(x,4.62,.21),(x+.77,4.65,.85),edge,.014)
 box('counter inset '+str(i),(x+.06,4.607,.27),(x+.71,4.622,.79),wood,.008)
 for z in (.36,.63,.86):
  box('staff drawer',(x,5.562,z-.15),(x+.77,5.59,z),wood,.006)
  rod('staff brass pull',(x+.31,5.61,z-.06),(x+.46,5.61,z-.06),.012,brass)
anchors.append('counter panel')

# A mechanical equal-arm dispensing balance with suspended shallow pans.
def balance(x,y,z):
 box('balance base',(x-.31,y-.17,z),(x+.31,y+.17,z+.055),black,.035)
 lathe('balance stem',x,y,z+.055,[(.082,0),(.066,.035),(.032,.08),(.024,.43),(.043,.46)],brass)
 rod('balance beam',(x-.36,y,z+.52),(x+.36,y,z+.52),.017,brass)
 rod('balance pointer',(x,y,z+.52),(x,y,z+.64),.008,black)
 for dx in (-.33,.33):
  px=x+dx; zz=z+.18
  lathe('balance pan',px,y,zz,[(.04,0),(.1,.008),(.145,.035),(.15,.049),(.145,.052),(.095,.018),(.035,.012)],brass,48)
  for a in (0,120,240):
   aa=math.radians(a);rod('pan suspension',(px+.138*math.cos(aa),y+.138*math.sin(aa),zz+.04),(px,y,z+.51),.0025,brass)
balance(2.23,5.04,1.105)
place('CashRegister_01',4.91,5.12,z=1.105,yaw=180,scale=.78,name='antique_register')
anchors.append('antique_register')
for x,y,h,r in ((1.28,5.32,.32,.08),(1.58,5.27,.24,.065),(3.07,5.37,.37,.095),(3.39,5.36,.29,.073),(3.7,5.37,.23,.064)):
 bottle('counter apothecary jar',x,y,1.105,h,r,rng.uniform(-20,20),x>3)
place('binder_notebook',3.69,4.92,z=1.105,yaw=-9,only=['closed'],name='prescription ledger')
place('CheeseBox_01',1.34,4.86,z=1.105,yaw=12,scale=.85,name='small wooden weights box')
for i in range(5):
 x=2.9+i*.045
 lathe('brass calibration weight',x,4.84,1.105,[(.015,0),(.015,.025+i*.004),(.008,.03+i*.004)],brass,20)
for i in range(7):
 localbox('prescription paper',(-.12,-.075,0),(.12,.075,.001),paper,(4.19+rng.uniform(-.015,.015),4.91,1.105+i*.0015),rng.uniform(-12,12),0)
rod('ledger pencil',(3.8,4.74,1.111),(4.0,4.78,1.111),.004,ink)
# Shift the complete counter ensemble forward; fitted shelves retain 1.37 m
# behind it, with a still wider route round the eastern end.
for o in set(s.objects)-before_counter:
 if o.matrix_world == Matrix.Identity(4):
  for v in o.data.vertices:v.co.y-=.45
 else:o.location.y-=.45

# Low window cupboards, a waiting bench, and stock awaiting unpacking.
place('painted_wooden_bench',1.75,.53,yaw=180,name='waiting bench')
box('window cabinet',(5.03,.16,.08),(7.42,.68,.59),wood,.015)
for i in range(4):
 x=5.07+i*.58;box('window drawer',(x,.68,.17),(x+.54,.7,.51),edge,.006)
 rod('window drawer pull',(x+.21,.724,.36),(x+.33,.724,.36),.012,brass)
for i in range(5):
 bottle('window jars',5.3+i*.43,.43,.59,.24+rng.random()*.08,.067,180,True)
place('painted_wooden_stool',.78,1.04,yaw=17,name='shop step stool')
for x,y,yaw,sc in ((6.9,6.61,12,.8),(7.42,8.31,-8,.72),(4.75,7.64,5,.9)):
 place('cardboard_box_01',x,y,yaw=yaw,scale=sc,name='delivery carton')
place('bar_chair_round_01',1.34,5.46,yaw=9,name='dispensing stool')

# Rear compounding bench with a tiled splashback and wall shelving.
box('compounding bench',(3.13,7.72,.08),(3.88,9.88,.87),wood,.015)
box('compounding stone top',(3.1,7.68,.87),(3.94,9.92,.94),stone,.015)
box('compounding splashback',(3.115,7.7,.94),(3.14,9.95,1.48),tiles)
for y in (8.1,8.8,9.5):
 box('compounding drawer',(3.88,y-.29,.2),(3.9,y+.29,.75),edge,.006)
 rod('compounding pull',(3.925,y-.07,.63),(3.925,y+.07,.63),.012,brass)
for zz in (1.68,2.22):
 box('compounding wall shelf',(3.16,7.7,zz-.045),(3.54,9.95,zz),wood,.006)
 for i in range(9):
  bottle('dispensary shelf jars',3.36,7.84+i*.238,zz,rng.uniform(.22,.31),.062,90,i%3==0)
 for yy in (7.9,9.7):
  rod('shelf bracket',(3.16,yy,zz-.27),(3.48,yy,zz-.045),.015,brass)
anchors.append('compounding drawer')
place('medical_box',3.52,9.45,z=.94,yaw=90,scale=.8,name='medical case')
place('jug_01',3.48,7.95,z=.94,yaw=85,name='ceramic measure')
place('wooden_bowl_02',3.54,8.44,z=.94,scale=1.4,name='mixing bowl')
rod('mixing pestle',(3.55,8.44,.97),(3.63,8.5,1.13),.018,ivory)
for y in (8.82,9.02):bottle('work in progress',3.48,y,.94,.24,.065,90)
place('painted_wooden_stool',4.29,9.25,yaw=-17,name='compounding stool')
# A shallow wall-mounted records shelf dresses the dispensary return wall,
# while the carton below it remains out of the route through the doorway.
for zz in (1.35,1.85,2.35):
 box('records ledge',(4.05,7.32,zz-.045),(5.28,7.65,zz),wood,.006)
 for xx in (4.15,5.18):rod('records shelf bracket',(xx,7.32,zz-.23),(xx,7.6,zz-.045),.012,brass)
 for i in range(6):
  carton('records packets',4.17+i*.183,7.47,zz,.13,.13,rng.uniform(.2,.32),180+rng.uniform(-5,5))
# Small records cabinet occupies the otherwise blank return wall.
place('drawer_cabinet',7.48,7.57,yaw=-90,scale=.75,name='records cabinet')
anchors.append('records cabinet')
place('book_encyclopedia_set_01',7.48,7.57,z=top('drawer_cabinet',.75),yaw=-90,scale=.85,name='reference volumes')
place('mantel_clock_01',5.92,7.045,z=2.65,skip=['glass'],name='dispensary doorway clock')
box('clock bracket',(5.68,6.93,2.6),(6.17,7.1,2.65),edge,.006)
place('vintage_telephone_wall_clock',.25,.72,z=1.31,yaw=90,name='wall telephone')

world_hdri('urban_street_01',.85,185)
# Visible cream enamel pendants, each with a small opaque glowing diffuser.
glow=flat('opal lamp diffuser',(.85,.76,.56),.4,emit=(1,.78,.45),strength=2.2)
for x,y,ceiling in ((2.1,2.9,3.82),(5.9,3.6,3.82),(3.5,6.1,3.82),(5.7,8.85,3.12)):
 z=ceiling-.68
 lathe('pendant canopy',x,y,ceiling-.06,[(.09,0),(.09,.06)],brass)
 rod('pendant stem',(x,y,z+.15),(x,y,ceiling-.06),.012,brass)
 lathe('cream enamel shade',x,y,z,[(.26,0),(.27,.025),(.21,.08),(.09,.16),(.045,.18)],ivory)
 lathe('opal diffuser',x,y,z-.018,[(.21,0),(.23,.02)],glow)
 light('POINT',(x,y,z-.08),95 if ceiling>3.5 else 75,col=(1,.79,.51),size=.18,name='pendant warm light')

# Small dark dots and fine dents in the counter give its working edge wear.
for i in range(24):
 x=rng.uniform(1,5.4);y=rng.uniform(4.16,4.23)
 localbox('counter worn scratch',(-rng.uniform(.009,.035),-.0008,0),(.014,.0008,.0004),edge,(x,y,1.1053),rng.uniform(-12,12),0)

mesh_count=sum(o.type=='MESH' for o in s.objects)
print('PHARMACY_MESHES',mesh_count,flush=True)
finish(ROOT/'out'/'pharmacy.blend',anchors,[.35,.35,7.65,10.42],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'pharmacy',[
 ((4.15,1.25,1.5),(3.45,5.8,1.7)),
 ((6.64,4.05,1.5),(1.5,3.2,1.6)),
 ((6.53,6.2,1.5),(6.0,9.7,1.5)),
 ((6.5,9.38,1.5),(4.7,7.0,1.5)),
 ((2.4,3.12,1.5),(2.55,5.0,1.3)),
 ((2.13,3.44,1.5),(.4,3.52,1.65)),
 ((5.18,8.86,1.5),(3.4,8.85,1.3)),
],samples=48,threads=16)
