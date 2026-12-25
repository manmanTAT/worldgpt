"""An old collegiate library: pointed timber vault, book bays and a side study."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(471); s.view_settings.exposure=.7
s.render.threads_mode='FIXED';s.render.threads=16;s.cycles.device='CPU'
s.render.image_settings.file_format='PNG'
if hasattr(bpy.context.preferences.filepaths,'file_preview_type'):bpy.context.preferences.filepaths.file_preview_type='NONE'
wood=pbr('Wood092',1.8,tint=(.38,.25,.16),bump=.2)
floor=pbr('WoodFloor040',2.,tint=(.7,.58,.43),bump=.22)
stone=pbr('Travertine009',1.6,tint=(.63,.58,.46),bump=.2)
plaster=pbr('Plaster004',2.6,tint=(.54,.58,.52),bump=.16)
roof=pbr('Wood058',2.,tint=(.28,.21,.15),bump=.16)
carpet=pbr('Fabric028',1.8,tint=(.32,.13,.09),bump=.13)
paper=pbr('Paper006',.4,tint=(.8,.72,.53),bump=.1)
brass=flat('aged brass',(.24,.16,.055),.33,.72)
dark=flat('ebonised edges',(.032,.023,.017),.36)
green=flat('opaque green enamel',(.035,.105,.065),.27, .15)
bulb=flat('warm lamp diffuser',(.85,.67,.36),.4,emit=(1,.65,.28),strength=2)
bookm=[flat('leather binding '+str(i),c,.65) for i,c in enumerate([(.16,.045,.025),(.07,.105,.085),(.18,.14,.07),(.065,.055,.04),(.13,.075,.028),(.14,.12,.11)])]
anchors=[]
def mesh(name,vs,fs,mat):
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(mat);o=bpy.data.objects.new(name,me);s.collection.objects.link(o);return o

def cyl(name,a,b,r,mat,verts=16):
 d=Vector(b)-Vector(a);bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=d.length,location=(Vector(a)+Vector(b))/2)
 o=bpy.context.object;o.name=name;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat)
 bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);return o

def sphere(name,loc,sc,mat):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=10,location=loc);o=bpy.context.object;o.name=name;o.scale=sc;o.data.materials.append(mat);bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 for p in o.data.polygons:p.use_smooth=True
 return o

def arch(name,x,y,w,z0,h,mat,axis='x',r=.065):
 # Two curved sides meet in the characteristic pointed apex.
 pts=[]
 for i in range(25):
  t=-1+2*i/24;xx=t*w/2;zz=z0+h*(1-abs(t)**1.6)
  pts.append((x+xx,y,zz) if axis=='x' else (x,y+xx,zz))
 for i in range(len(pts)-1):cyl(name,pts[i],pts[i+1],r,mat)

box('hall floor',(-5,0,-.16),(5,14,0),floor)
box('study floor',(5,3,-.16),(10,9,0),floor)
box('raised reading dais',(-4.85,11.3,0),(4.85,13.85,.18),floor,.025)
box('dais step',(-4.85,10.98,0),(4.85,11.3,.09),wood,.018)
wall('west',(-5,0),(-5,14),5.0,.3,plaster,[(1.1,3.1,3.55,4.7),(5.2,7.3,3.55,4.7),(9.4,11.5,3.55,4.7)],base=wood,frame=stone)
wall('east',(5,0),(5,14),5.,.3,plaster,[(4.9,7.1,0,3.1),(1.1,3.1,3.55,4.7),(9.4,11.5,3.55,4.7)],base=wood,frame=stone)
wall('south',(-5,0),(5,0),6.4,.3,plaster,[(.8,2.4,1.1,4.5),(4.05,5.95,0,2.9),(7.6,9.2,1.1,4.5)],base=wood,frame=stone)
wall('north',(-5,14),(5,14),6.4,.3,plaster,[(3.9,6.1,2.85,5.5)],base=wood,frame=stone)
# A solid oak entrance, recessed panels and iron strap hinges.
box('entrance leaf',(-.94,-.04,0),(.94,.04,2.88),wood,.018)
for x in (-.48,.48):
 for z in (.55,1.5,2.4):box('entrance recessed panel',(x-.37,.045,z-.33),(x+.37,.07,z+.33),dark,.015)
for x in (-.78,.78):
 for z in (.48,2.15):box('door ironwork',(x-.14,.075,z-.025),(x+.14,.10,z+.025),brass,.01)
cyl('entrance handle',(.65,.13,1.08),(.65,.13,1.27),.022,brass)
anchors.append('entrance')
# Vault shell and closely fitted curved timber ribs.
profile=[(-5+10*i/32,4.95+1.48*(1-abs(-1+2*i/32)**1.6)) for i in range(33)]
for i,((x,z),(xx,zz)) in enumerate(zip(profile,profile[1:])):
 mesh('vault boarding '+str(i),[(x,-.1,z),(xx,-.1,zz),(xx,14.1,zz),(x,14.1,z)],[(0,1,2,3)],roof)
for y in (.18,3.5,7.,10.5,13.8):
 arch('pointed oak vault rib',0,y,9.75,4.95,1.48,wood,r=.105)
 for x in (-4.76,4.76):
  box('vault pilaster',(x-.13,y-.13,0),(x+.13,y+.13,4.98),wood,.015)
  box('carved capital',(x-.22,y-.21,3.42),(x+.22,y+.21,3.65),wood,.02)
for x in (-3,-1.5,0,1.5,3):
 z=4.95+1.48*(1-abs(x/5)**1.6);cyl('vault longitudinal purlin',(x,0,z-.04),(x,14,z-.04),.06,wood)
# Side study, lower beamed ceiling and a broad framed opening.
wall('study south',(5,3),(10,3),3.7,.22,plaster,base=wood)
wall('study north',(5,9),(10,9),3.7,.22,plaster,base=wood)
wall('study east',(10,3),(10,9),3.7,.26,plaster,[(1.8,4.2,.95,3.15)],base=wood,frame=wood)
box('study ceiling',(5,3,3.7),(10,9,3.85),plaster)
for y in (3.2,5.1,7.1,8.8):box('study beam',(5,y-.09,3.49),(10,y+.09,3.7),wood,.01)
arch('study arch moulding',4.82,6,2.2,2.3,.8,wood,axis='y',r=.09)
# Opaque framed open windows, without glass.
for x,ys in ((-5,[(1.1,3.1),(5.2,7.3),(9.4,11.5)]),(5,[(1.1,3.1),(9.4,11.5)])):
 for a,b in ys:
  mullions('clerestory',(x,a),(x,b),3.55,4.7,wood,3,2,w=.045)
  light('AREA',(x+(.16 if x<0 else -.16),(a+b)/2,4.12),1,size=(b-a,1.15),rot=(90,0,90 if x<0 else -90),portal=True)
for a,b in ((-4.2,-2.6),(2.6,4.2)):
 mullions('south lancet',(a,0),(b,0),1.1,4.5,wood,3,4,w=.045)
 arch('lancet tracery',(a+b)/2,.03,b-a,3.25,1.25,wood,r=.045)
 light('AREA',((a+b)/2,.04,2.8),1,size=(b-a,3.4),rot=(90,0,0),portal=True)
mullions('north window',(-1.1,14),(1.1,14),2.85,5.5,wood,3,3,w=.055)
arch('north tracery',0,13.96,2.2,4.15,1.35,wood,r=.055)
light('AREA',(0,13.96,4.2),1,size=(2.2,2.65),rot=(-90,0,0),portal=True)
mullions('study window',(10,4.8),(10,7.2),.95,3.15,wood,4,3,w=.045)
light('AREA',(9.96,6,2.05),1,size=(2.4,2.2),rot=(90,0,-90),portal=True)
world_hdri('autumn_hilly_field',1.4,65)
# Joinery is built in local bay coordinates then transformed into world mesh coordinates.
def bay(name,x,y,yaw,w=1.62,h=3.28,z=0):
 a=math.radians(yaw)
 def pt(u,v,zz):return (x+u*math.cos(a)-v*math.sin(a),y+u*math.sin(a)+v*math.cos(a),zz+z)
 def b(n,lo,hi,m=wood):
  u,v,t=lo;U,V,T=hi;vs=[pt(i,j,k) for i,j,k in [(u,v,t),(U,v,t),(U,V,t),(u,V,t),(u,v,T),(U,v,T),(U,V,T),(u,V,T)]]
  o=mesh(n,vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m);be=o.modifiers.new('joinery edges','BEVEL');be.width=.008;be.segments=2
 b(name+' back',(-w/2,.18,.09),(w/2,.23,h))
 for u in (-w/2,w/2):b(name+' stile',(u-.055,-.25,.07),(u+.055,.23,h+.08))
 for zt in (.13,.56,.99,1.42,1.85,2.28,2.71,3.14):
  if zt>h:continue
  b(name+' shelf',(-w/2,-.27,zt-.055),(w/2,.21,zt))
  if zt<3.:
   for side in (-1,1):
    p=pt(side*rng.uniform(.35,.40),rng.uniform(-.055,-.015),zt+.002)
    if rng.random()<.38:
     start=rng.randint(1,5);count=rng.randint(12,20-start)
     chosen=['book_encyclopedia_set_01_book%02d'%k for k in range(start,start+count)]
     place('book_encyclopedia_set_01',*p,yaw=yaw+rng.uniform(-2,2),scale=rng.uniform(.94,1.14),exact=chosen,name=name+' encyclopedias')
    else:
     book_row(*p,yaw+rng.uniform(-1.5,1.5),rng.uniform(.57,.69),rng,name=name+' volumes')
 b(name+' cornice',(-w/2-.09,-.32,h),(w/2+.09,.27,h+.12))
 b(name+' plinth',(-w/2-.07,-.31,0),(w/2+.07,.25,.13))
 for u in (-w*.3,0,w*.3):
  p=pt(u,-.29,h+.13);sphere('finial',p,(.04,.04,.08),wood)
 anchors.append(name)
# Bays face across the long central nave; intervals break up the rhythm.
for i,y in enumerate((1.35,3.14,5.0,6.86,8.72,10.55,12.6)):
 bay('west_bay_'+str(i),-4.53,y,90,z=.18 if y>11.3 else 0)
for i,y in enumerate((1.35,3.2,8.8,10.6,12.6)):
 bay('east_bay_'+str(i),4.53,y,-90,z=.18 if y>11.3 else 0)
for i,x in enumerate((6.1,7.92,9.15)):
 if i<2:bay('study_bay_'+str(i),x,8.55,0,h=3.14)
# Dado and framed panels furnish the study walls and low window wall.
for x in [5.6,6.4,7.2,8.,8.8,9.6]:
 box('study dado',(x-.36,3.12,.15),(x+.36,3.17,1.1),wood,.01)
box('study dado cap',(5.15,3.10,1.1),(9.85,3.21,1.16),wood,.015)
# Reading tables with trestles and modestly uneven work left out.
def stack(x,y,z,n=3):
 for i in range(n):
  w=rng.uniform(.19,.27);d=rng.uniform(.26,.34);h=rng.uniform(.028,.055);dx=rng.uniform(-.018,.018);dy=rng.uniform(-.018,.018);m=rng.choice(bookm)
  box('closed folio cover',(x-w/2+dx,y-d/2+dy,z),(x+w/2+dx,y+d/2+dy,z+.004),m,.004)
  box('folio page block',(x-w/2+.008+dx,y-d/2+.009+dy,z+.004),(x+w/2-.006+dx,y+d/2-.009+dy,z+h-.004),paper,.002)
  box('closed folio top',(x-w/2+dx,y-d/2+dy,z+h-.004),(x+w/2+dx,y+d/2+dy,z+h),m,.004)
  box('folio spine',(x-w/2+dx,y-d/2+dy,z),(x-w/2+.012+dx,y+d/2+dy,z+h),m,.003)
  z+=h

def lamp(x,y,z):
 sphere('banker lamp foot',(x,y,z+.025),(.14,.1,.025),brass)
 cyl('banker lamp stem',(x,y,z+.03),(x,y,z+.37),.014,brass)
 cyl('shade crossbar',(x-.18,y,z+.37),(x+.18,y,z+.37),.012,brass)
 sphere('green enamel shade',(x,y-.015,z+.39),(.22,.11,.09),green)
 box('opal lamp underside',(x-.17,y-.085,z+.325),(x+.17,y+.055,z+.333),bulb,.018)
 light('AREA',(x,y-.015,z+.318),19,(1,.71,.39),size=(.29,.13),name='reading light')

def table(name,x,y,z=0,w=1.55,d=2.5):
 box(name+' top',(x-w/2,y-d/2,z+.76),(x+w/2,y+d/2,z+.83),wood,.028)
 for yy in (y-d/2+.25,y+d/2-.25):
  for xx in (x-w/2+.15,x+w/2-.15):
   cyl(name+' turned leg',(xx,yy,z+.08),(xx,yy,z+.76),.065,wood)
   sphere('table leg collar',(xx,yy,z+.21),(.085,.085,.07),wood)
  box('trestle foot',(x-w/2+.04,yy-.09,z+.04),(x+w/2-.04,yy+.09,z+.12),wood,.02)
 box('table stretcher',(x-.045,y-d/2+.25,z+.24),(x+.045,y+d/2-.25,z+.34),wood,.01)
 for yy in (y-.67,y+.64):
  lamp(x,yy,z+.83)
  stack(x+rng.choice([-.43,.43]),yy+.17,z+.83,rng.randint(2,4))
  place('binder_notebook',x-.4,yy-.15,z=z+.831,yaw=rng.uniform(-12,12),exact=['binder_notebook'],scale=.9,name='open notebook')
 for yy in (y-.67,y+.69):
  for side in (-1,1):place('GreenChair_01',x+side*(w/2+.36),yy+rng.uniform(-.1,.1),z=z,yaw=(-90 if side<0 else 90)+rng.uniform(-7,7),name='reading chair')
for x in (-2.55,2.55):
 for y in (3.05,8.45):table('reading table',x,y)
# Narrow wool runner, worn wood stays exposed around it.
box('central runner',(-.8,1.1,.001),(.8,10.75,.009),carpet)
# Raised alcove has actual ornate Gothic furniture.
place('GothicCabinet_01',-2.65,13.24,z=.18,name='rare_books_cabinet')
place('GothicCommode_01',2.9,13.46,z=.18,name='folio_cabinet')
anchors+=['rare_books_cabinet','folio_cabinet']
place('gothic_coffee_table',.25,12.35,z=.18,scale=.8,name='alcove table')
stack(.2,12.3,.18+top('gothic_coffee_table',.8),4)
place('ArmChair_01',1.8,12.25,z=.18,yaw=80,name='alcove armchair')
place('ArmChair_01',-1.35,12.1,z=.18,yaw=-72,name='alcove armchair')
place('mantel_clock_01',2.9,13.45,z=.18+top('GothicCommode_01'),skip=['glass'],name='mantel clock')
place('brass_candleholders',2.52,13.45,z=.18+top('GothicCommode_01'),exact=['brass_candleholder_01'],scale=.5,name='brass candlestick')
# Study desk and sideboard create a separate, visibly occupied room.
table('study desk',7.5,6.,w=1.35,d=2.)
place('GothicCommode_01',8.9,3.48,yaw=180,name='study_cabinet')
anchors.append('study_cabinet')
stack(8.65,3.48,top('GothicCommode_01'),5)
place('brass_vase_01',9.2,3.5,z=top('GothicCommode_01'),scale=.55,name='study brass vase')
place('fancy_picture_frame_02',6.4,3.2,z=1.65,yaw=180,scale=1.6,name='study portrait')
place('fancy_picture_frame_01',8.85,3.2,z=1.85,yaw=180,scale=1.5,name='study landscape')
place('vintage_grandfather_clock_01',9.42,8.5,yaw=-10,name='study_clock')
anchors.append('study_clock')
# Raised-panel end-wall joinery and a worn dais rug.
for x in [-4.2,-3.4,-2.6,-1.8,-1.,-.2,.6,1.4,2.2,3.,3.8,4.6]:
 box('north dado panel',(x-.35,13.79,.2),(x+.35,13.83,1.3),wood,.012)
 box('north panel inset',(x-.28,13.765,.32),(x+.28,13.79,1.18),roof,.009)
box('north dado cap',(-4.8,13.73,1.3),(4.8,13.85,1.37),wood,.012)
box('dais wool rug',(-1.1,11.7,.18),(1.25,13.3,.188),carpet)
# End wall paintings, step stool, low book piles and carts suggest daily use.
place('fancy_picture_frame_02',-2.72,13.62,z=3.1,scale=1.65,name='founder portrait')
place('fancy_picture_frame_01',2.95,13.65,z=2.08,scale=1.9,name='landscape')
place('wooden_ladder_02',-3.6,10.6,yaw=15,scale=.8,name='library steps')
for x,y in ((-3.85,.65),(3.9,10.65),(6.0,8.15)):
 stack(x,y,0,6)
# A custom book-return trolley parked beside the entry.
for z in (.19,.64):box('return_cart shelf',(-2.2,.38,z),(-1.15,.92,z+.055),wood,.01)
for x in (-2.15,-1.2):
 for y in (.43,.87):cyl('return_cart upright',(x,y,.09),(x,y,1.14),.027,brass)
for x in (-2.15,-1.2):
 for y in (.43,.87):sphere('cart caster',(x,y,.085),(.07,.04,.07),dark)
book_row(-1.68,.66,.695,180,.7,rng,name='return_cart volumes')
stack(-1.7,.65,.245,4)
anchors.append('return_cart')
for y in (2.6,7.2,11.9):
 scale=1.4;bot=4.4
 place('Chandelier_03',0,y,z=bot,scale=scale,name='hanging chandelier')
 cyl('chandelier suspension',(0,y,bot+top('Chandelier_03',scale)),(0,y,6.4),.018,brass)
 light('POINT',(0,y,4.45),240,(1,.75,.46),size=.32,name='chandelier glow')
place('Chandelier_01',7.5,6,z=3.7-top('Chandelier_01'),name='study chandelier')
light('POINT',(7.5,6,2.93),110,(1,.78,.52),size=.22,name='study chandelier glow')
# Warm shaded pools supplement daylight without flattening the hall.
for x in (-4.7,4.7):
 for y in (4.0,10.0):
  cyl('wall sconce bracket',(x,y,2.8),(x+(.25 if x<0 else -.25),y,2.8),.025,brass)
  sphere('wall sconce shade',(x+(.25 if x<0 else -.25),y,2.93),(.13,.13,.18),bulb)
  light('POINT',(x+(.32 if x<0 else -.32),y,2.9),35,(1,.69,.38),size=.12)
# Keep save files and renders CPU-only, including when loaded later.
s.render.threads=16;s.cycles.device='CPU';s.render.film_transparent=False
bpy.context.preferences.filepaths.save_version=0
finish(ROOT/'out'/'gothic_library.blend',anchors,[-4.55,.35,9.6,13.65],dict(kind='interior',floor_max=.2))
preview(ROOT/'previews'/'gothic_library',[
 ((0,1.55,1.5),(0,11.5,2.6)),
 ((.1,10.55,1.5),(-.2,2.8,2.35)),
 ((5.65,6.05,1.5),(8.7,6.7,1.6)),
 ((8.55,7.6,1.5),(5.1,5.6,1.6)),
 ((-2.6,5.8,1.5),(-4.3,5.1,1.55)),
 ((1.15,6.7,1.5),(2.45,7.9,.97)),
 ((-2.4,11.65,1.68),(-2.65,13.2,1.6)),
 ],samples=48,threads=16)
