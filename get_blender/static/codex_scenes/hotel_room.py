"""A tired late-1990s hotel junior suite, with a separate sitting alcove."""
import sys, math, random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(284); s.view_settings.exposure=.85
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
s.render.image_settings.file_format='PNG'; s.render.use_file_extension=True
# Avoid backup artifacts on rebuilds.
bpy.context.preferences.filepaths.save_version=0
carpet=pbr('Carpet001',2.0,tint=(.36,.36,.28),bump=.25)
wallpaper=pbr('Wallpaper001B',1.5,tint=(.72,.68,.55),bump=.15)
wood=pbr('WoodFloor041',1.8,tint=(.34,.24,.15),bump=.08)
linen=pbr('Fabric082A',.7,tint=(.90,.87,.80),bump=.12)
curtain=pbr('Fabric083',1.2,tint=(.28,.31,.24),bump=.2)
runner=pbr('Fabric066',.85,tint=(.34,.20,.115),bump=.18)
paint=flat('warm putty paint',(.60,.56,.46),.9)
ceiling=flat('aged ceiling',(.69,.67,.60),.94)
trim=flat('ivory enamel',(.55,.51,.42),.5)
brass=flat('satin old brass',(.27,.20,.09),.35,.65)
black=flat('charcoal polymer',(.025,.024,.021),.62)
ceramic=flat('cream ceramic',(.71,.68,.58),.32)
paper=flat('unprinted paper',(.68,.65,.55),.92)
# All authored mesh coordinates are baked in world space.
def mesh(name,vs,fs,mat):
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(mat);me.update();o=bpy.data.objects.new(name,me);s.collection.objects.link(o);return o
def tube(name,pts,r,mat):
 vs=[];fs=[]
 for k,p in enumerate(pts):
  t=Vector(pts[min(k+1,len(pts)-1)])-Vector(pts[max(0,k-1)]);t.normalize();u=t.cross(Vector((0,0,1)))
  if u.length<.01:u=t.cross(Vector((0,1,0)))
  u.normalize();v=t.cross(u)
  for j in range(8):vs.append(Vector(p)+r*(math.cos(j*math.tau/8)*u+math.sin(j*math.tau/8)*v))
 for k in range(len(pts)-1):
  for j in range(8):a=k*8+j;b=k*8+(j+1)%8;fs.append((a,b,b+8,a+8))
 fs.extend([tuple(reversed(range(8))),tuple((len(pts)-1)*8+j for j in range(8))]);o=mesh(name,vs,fs,mat)
 for p in o.data.polygons:p.use_smooth=True
 return o
def soft(name,c,dim,mat,seed=0):
 rr=random.Random(seed);bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,location=(0,0,0));o=bpy.context.object;o.name=name
 # Superellipsoid gives rounded rectangular cushions, with subtle fabric buckling.
 for v in o.data.vertices:
  p=v.co.copy()
  for i in range(3):v.co[i]=c[i]+math.copysign(abs(p[i])**.44,p[i])*dim[i]/2
  v.co.z+=.006*math.sin(v.co.x*33+seed)*math.sin(v.co.y*22)
 o.data.materials.append(mat)
 for p in o.data.polygons:p.use_smooth=True
 return o
# 58 square metres, a stepped entrance soffit and a broad connecting arch.
box('carpet floor',(0,0,-.12),(9.5,6.6,0),carpet)
box('ceiling',(0,0,2.95),(9.5,6.6,3.12),ceiling)
wall('north',(0,6.6),(9.5,6.6),2.95,.18,wallpaper,base=wood)
wall('south',(0,0),(9.5,0),2.95,.18,wallpaper,[(.5,1.65,0,2.18),(5.65,8.15,.72,2.6)],base=wood,frame=trim)
wall('west',(0,0),(0,6.6),2.95,.18,wallpaper,[(2.0,3.65,.72,2.6)],base=wood,frame=trim)
wall('east',(9.5,0),(9.5,6.6),2.95,.18,paint,base=wood)
wall('partition',(5,0),(5,6.6),2.95,.18,paint,[(2.15,4.5,0,2.52)],base=wood,frame=wood)
box('entrance soffit',(.08,.08,2.5),(4.9,1.25,2.95),ceiling)
for y in (.12,6.43):
 for z,d in ((2.78,.05),(2.86,.08)):
  box('crown molding',(.1,y,z),(9.4,y+d,z+.045),trim)
for x in (.1,9.32):box('crown return',(x,.1,2.82),(x+.07,6.5,2.89),trim)
# The closed room entrance has an opaque peephole and no number/signage.
box('entry_door',(.52,.015,.015),(1.63,.09,2.16),wood,.014)
for z in (.35,1.2):box('entry_door_inset',(.65,.095,z),(1.50,.12,z+.64),wood,.012)
box('entry_door_lock',(1.39,.12,.92),(1.46,.145,1.12),brass,.01)
tube('entry_door_handle',[(1.425,.16,1.02),(1.425,.23,1.02),(1.27,.23,1.02)],.012,brass)
# Window openings remain opaque-frame-only, with deeply gathered fabric panels.
mullions('west_window',(0,2),(0,3.65),.72,2.6,trim,nx=2,nz=2)
mullions('sitting_window',(5.65,0),(8.15,0),.72,2.6,trim,nx=3,nz=2)
def drape(name,a,b,plane,west=False):
 vs=[];fs=[];nu=44;nv=32
 for j in range(nv+1):
  z=.08+2.63*j/nv
  for i in range(nu+1):
   u=a+(b-a)*i/nu;fold=.07*math.cos(i/nu*math.tau*7)+.014*math.sin(i/nu*math.tau*16+z)
   zz=z+.016*math.cos(i*.75)*(1-j/nv)**5
   vs.append((plane+fold,u,zz) if west else (u,plane+fold,zz))
 for j in range(nv):
  for i in range(nu):k=j*(nu+1)+i;fs.append((k,k+1,k+nu+2,k+nu+1))
 o=mesh(name,vs,fs,curtain);mod=o.modifiers.new('cloth thickness','SOLIDIFY');mod.thickness=.006
 for p in o.data.polygons:p.use_smooth=True
 for i in range(15):
  u=a+(b-a)*(i+.5)/15
  pts=[((plane+.04*math.cos(t),u,2.745+.04*math.sin(t)) if west else (u,plane+.04*math.cos(t),2.745+.04*math.sin(t))) for t in [j*math.tau/20 for j in range(21)]]
  tube(name+'_ring',pts,.006,brass)
for a,b in ((1.65,2.22),(3.43,4.02)):drape('bedroom_curtain',a,b,.23,True)
for a,b in ((5.36,6.04),(7.85,8.48)):drape('sitting_curtain',a,b,.23)
tube('bedroom rod',[(.23,1.5,2.76),(.23,4.15,2.76)],.019,brass)
tube('sitting rod',[(5.22,.23,2.76),(8.59,.23,2.76)],.019,brass)
# Radiators: fins, backplates, plumbing and grounded supports.
for x,y,west in ((.2,2.83,True),(6.88,.2,False)):
 box('radiator back',(x-.06,y-.55,.18),(x+.06,y+.55,.63),trim) if west else box('radiator back',(x-.8,y-.05,.18),(x+.8,y+.05,.63),trim)
 for i in range(36):
  u=(i-17.5)*(.029 if west else .043)
  lo=(x+.03,y+u,.17) if west else (x+u,y+.02,.17);hi=(x+.14,y+u+.019,.65) if west else (x+u+.027,y+.14,.65)
  box('radiator fin',lo,hi,trim,.007)
# Queen bed: upholstered divan, mattress, rumpled duvet and pillow pair.
for x in (1.66,3.34):
 for y in (4.35,6.15):box('bed foot',(x-.055,y-.055,0),(x+.055,y+.055,.17),black,.015)
box('bed_divan',(1.48,4.13,.14),(3.52,6.39,.41),runner,.07)
box('bed_mattress',(1.49,4.14,.41),(3.51,6.39,.65),linen,.10)
box('headboard',(1.23,6.37,.28),(3.77,6.49,1.43),wood,.035)
for i in range(8):box('headboard_padded',(1.29+i*.306,6.32,.73),(1.575+i*.306,6.39,1.36),runner,.035)
def duvet(name,y0,y1,material,raised=0):
 vs=[];fs=[];nu=70;nv=58
 for j in range(nv+1):
  y=y0+(y1-y0)*j/nv
  for i in range(nu+1):
   t=i/nu;x=1.32+2.36*t;edge=max(0,(abs(x-2.5)-.94)/.24)
   z=.70-.37*min(1,edge)**.65+.009*math.sin(x*21+y*9)*math.sin(y*4)+raised
   for cx,cy,amp,angle in ((1.8,5.64,.065,.5),(2.7,5.8,.048,-.7),(3.17,4.65,.045,.8),(2.1,4.22,.035,-.4)):
    dx=x-cx;dy=y-cy;z+=amp*math.exp(-((dx*math.cos(angle)+dy*math.sin(angle))/.10)**2-((dy*math.cos(angle)-dx*math.sin(angle))/.45)**2)
   z-=.30*max(0,(4.23-y)/.15)
   vs.append((x,y+.015*math.sin(x*12)*max(0,(5.8-y)),z))
 for j in range(nv):
  for i in range(nu):k=j*(nu+1)+i;fs.append((k,k+1,k+nu+2,k+nu+1))
 o=mesh(name,vs,fs,material);mo=o.modifiers.new('soft duvet edge','SOLIDIFY');mo.thickness=.023
 for p in o.data.polygons:p.use_smooth=True
 return o
duvet('duvet',4.08,5.96,linen)
duvet('bed runner',4.30,4.79,runner,.032)
soft('left pillow',(1.99,6.035,.79),(.86,.52,.22),linen,3)
soft('right pillow',(2.98,6.02,.79),(.86,.53,.23),linen,8)
# Nightstands with a few things left by the guest.
def cabinet(name,x,y,w=.65,d=.49,h=.63):
 box(name+'_case',(x-w/2,y-d/2,.065),(x+w/2,y+d/2,h),wood,.018)
 for z in (.1,.34):
  box(name+'_drawer',(x-w/2+.026,y-d/2-.018,z),(x+w/2-.026,y-d/2,z+.21),wood,.01)
  tube(name+'_handle',[(x-.08,y-d/2-.04,z+.13),(x+.08,y-d/2-.04,z+.13)],.009,brass)
 box(name+'_top',(x-w/2-.02,y-d/2-.02,h),(x+w/2+.02,y+d/2+.02,h+.035),wood,.018)
def lamp(name,x,y,z):
 soft(name+'_base',(x,y,z+.026),(.22,.22,.05),brass)
 tube(name+'_stem',[(x,y,z+.04),(x,y,z+.42)],.016,brass)
 vs=[];fs=[]
 for h,r in ((.31,.21),(.66,.135)):
  for i in range(96):
   a=math.tau*i/96;rr=r+(.005 if i%2 else -.005);vs.append((x+rr*math.cos(a),y+rr*math.sin(a),z+h))
 for i in range(96):fs.append((i,(i+1)%96,(i+1)%96+96,i+96))
 o=mesh(name+'_shade',vs,fs,linen);md=o.modifiers.new('shade thickness','SOLIDIFY');md.thickness=.003
 for h,r in ((.31,.21),(.66,.135)):
  tube(name+'_shade piping',[(x+r*math.cos(i*math.tau/64),y+r*math.sin(i*math.tau/64),z+h) for i in range(65)],.005,trim)
 light('POINT',(x,y,z+.40),32,col=(1,.70,.42),size=.08,name=name+' bulb')
for x in (.88,4.13):
 cabinet('nightstand',x,6.11);lamp('bedside lamp',x,6.17,.665)
place('alarm_clock_01',4.13,5.98,z=.665,scale=.85,skip=['glass'],name='bedside clock')
place('binder_notebook',.84,5.98,z=.665,only=['closed'],scale=.65,yaw=8,name='guest journal')
# Wardrobe forms an entrance alcove, with many individually modeled vent slats.
box('wardrobe_body',(2.65,.12,.0),(4.72,.75,2.39),wood,.025)
for k in range(3):
 x=2.68+k*.67
 box('wardrobe_door',(x,.752,.08),(x+.635,.79,2.32),wood,.012)
 for z in (.22,1.24):
  box('wardrobe_louver recess',(x+.06,.791,z),(x+.575,.797,z+.89),black)
  for i in range(23):box('wardrobe_louver',(x+.063,.802,z+i*.038),(x+.57,.838,z+i*.038+.027),wood,.005)
 tube('wardrobe_handle',[(x+.53,.88,1.00),(x+.53,.88,1.20)],.012,brass)
# Writing desk at the rear of the sitting room, chair pulled out at an angle.
box('writing_desk_top',(5.67,5.77,.75),(8.44,6.43,.80),wood,.025)
for x in (5.72,8.34):
 for y in (5.83,6.34):box('writing_desk_leg',(x-.035,y-.035,0),(x+.035,y+.035,.75),wood,.009)
cabinet('writing_desk_drawers',8.08,6.09,.58,.55,.72)
box('writing_desk_apron',(5.72,6.3,.57),(8.38,6.36,.75),wood)
place('dining_chair_02',6.73,5.25,yaw=168,name='desk chair')
lamp('desk lamp',5.98,6.15,.80)
# Push-button hotel phone, including coiled handset lead.
box('telephone_base',(7.42,5.93,.80),(7.78,6.18,.87),black,.03)
box('telephone_receiver',(7.43,6.095,.88),(7.77,6.17,.94),black,.025)
for x in (7.46,7.72):soft('telephone_earpiece',(x,6.12,.898),(.10,.11,.085),black)
for i in range(3):
 for j in range(4):box('telephone_button',(7.53+i*.044,5.96+j*.029,.87),(7.563+i*.044,5.98+j*.029,.88),trim,.004)
tube('telephone_coiled_cord',[(7.79+.014*math.cos(i*.85),6.13-i*.0017,.86+.014*math.sin(i*.85)) for i in range(130)],.004,black)
place('binder_notebook',6.78,6.01,z=.801,only=['closed'],yaw=-9,name='desk notebook')
for i in range(5):box('loose stationery',(7.00+i*.004,5.90+i*.008,.802+i*.001),(7.21+i*.004,6.06+i*.008,.803+i*.001),paper)
tube('pen',[(7.15,5.96,.811),(7.29,6.0,.811)],.006,black)
# Sitting area furniture and hospitality tray.
place('modern_arm_chair_01',7.91,1.48,yaw=155,name='armchair')
place('modern_arm_chair_01',5.72,1.26,yaw=208,name='second armchair')
place('modern_coffee_table_01',6.79,2.29,yaw=-4,name='coffee_table')
place('vintage_suitcase',4.38,1.42,only=['_01_'],yaw=-12,name='guest suitcase')
# Luggage stand and folded towel occupy the wall beside the bed.
box('luggage bench',(.18,4.55,.40),(.69,5.55,.45),wood,.018)
for x in (.23,.64):
 for y in (4.60,5.50):box('bench leg',(x-.025,y-.025,0),(x+.025,y+.025,.4),wood,.008)
for i in range(3):soft('folded towel',(.44,5.24,.485+i*.058),(.38,.46,.07),linen,i)
# Opaque dark television on a long low side cabinet.
box('media_cabinet',(8.22,3.08,.08),(8.68,4.92,.77),wood,.02)
for i in range(3):
 box('media_cabinet_door',(8.195,3.12+i*.59,.16),(8.225,3.66+i*.59,.7),wood,.012)
 tube('media_cabinet_pull',[(8.17,3.49+i*.59,.46),(8.17,3.49+i*.59,.59)],.008,brass)
box('tv_foot',(8.28,3.77,.77),(8.59,4.23,.80),black,.02)
box('tv_stem',(8.43,3.96,.79),(8.48,4.04,.96),black,.01)
box('television',(8.44,3.39,.94),(8.53,4.61,1.70),black,.023)
screen=flat('opaque television screen',(.032,.039,.043),.72)
box('television_screen',(8.434,3.43,.98),(8.44,4.57,1.66),screen,.005)
box('remote',(6.98,2.16,.391),(7.03,2.33,.417),black,.01)
for i in range(7):box('remote button',(6.99,2.18+i*.019,.417),(7.02,2.19+i*.019,.42),trim,.002)
# Handmade ceramic mugs: opaque walls, open mouth and handles.
def mug(x,y,z):
 vs=[];fs=[]
 for h,r in ((0,.035),(.093,.043),(.093,.036),(.011,.029)):
  for i in range(32):a=i*math.tau/32;vs.append((x+r*math.cos(a),y+r*math.sin(a),z+h))
 for k in range(3):
  for i in range(32):fs.append((k*32+i,k*32+(i+1)%32,(k+1)*32+(i+1)%32,(k+1)*32+i))
 fs.append(tuple(range(96,128)));mesh('ceramic mug',vs,fs,ceramic)
 tube('mug handle',[(x+.038+.027*math.sin(t),y,z+.05+.031*math.cos(t)) for t in [i*math.pi/20 for i in range(21)]],.008,ceramic)
box('tea tray',(6.39,2.08,.39),(6.82,2.43,.41),wood,.012)
mug(6.50,2.17,.41);mug(6.70,2.31,.41)
place('jug_01',6.61,2.20,z=.41,scale=.4,name='milk jug')
place('book_encyclopedia_set_01',6.91,6.22,z=.8,exact=['book_encyclopedia_set_01_book03','book_encyclopedia_set_01_book04','book_encyclopedia_set_01_book05'],name='reading books')
place('ceramic_vase_02',8.48,4.70,z=.77,scale=.65,name='cabinet vase')
place('potted_plant_02',8.31,5.35,scale=.7,name='floor plant')
# Decorative pictures without readable text, plus wood frames on each wall.
place('hanging_picture_frame_02',2.5,6.48,z=1.73,scale=1.35,name='bedroom_picture')
place('hanging_picture_frame_02',6.93,6.475,z=1.57,name='desk_picture')
place('hanging_picture_frame_02',4.87,5.51,z=1.35,yaw=-90,name='partition_picture')
place('hanging_picture_frame_02',5.115,5.37,z=1.37,yaw=90,name='sitting_picture')
place('hanging_picture_frame_02',.115,1.12,z=1.37,yaw=90,name='entry_picture')
# Wall upholstery panels and framed maintenance grille finish the quiet walls.
for i in range(3):
 y=2.27+i*.54
 box('wall_panel_frame',(8.66,y,1.2),(8.70,y+.42,2.21),wood,.012)
 box('wall_panel_fabric',(8.64,y+.035,1.235),(8.665,y+.385,2.175),runner,.012)
box('vent frame',(5.32,.1,2.14),(5.98,.17,2.42),trim,.01)
for i in range(13):box('vent blade',(5.35,.17,2.16+i*.018),(5.95,.20,2.169+i*.018),trim,.002)
# Sockets, switches, screws, and grounded cables are real visible construction details.
for x,y,west in ((1.82,.105,False),(5.14,4.75,True),(7.96,6.48,False),(.115,4.15,True),(3.82,6.48,False)):
 if west:
  box('switchplate',(x,y,.99),(x+.018,y+.105,1.13),trim,.006)
  for z in (1.015,1.10):box('switch rocker',(x+.019,y+.025,z),(x+.025,y+.075,z+.014),black,.002)
 else:
  box('switchplate',(x,y,.99),(x+.105,y+.018,1.13),trim,.006)
  for z in (1.015,1.10):box('switch rocker',(x+.025,y-.004,z),(x+.075,y,z+.014),black,.002)
# Small entrance mat, offset slippers, and a waste basket keep it inhabited.
box('entry mat',(.47,.29,.001),(1.69,1.08,.009),runner,.01)
for x,y in ((1.44,3.94),(1.76,3.77)):
 soft('slipper sole',(x,y,.019),(.12,.28,.035),trim)
 soft('slipper upper',(x,y+.035,.045),(.12,.15,.07),linen)
box('wastebasket bottom',(7.73,6.12,0),(7.98,6.36,.025),black,.015)
for x in (7.73,7.96):box('wastebasket side',(x,6.12,.02),(x+.02,6.36,.34),wood,.007)
for y in (6.12,6.34):box('wastebasket side',(7.73,y,.02),(7.98,y+.02,.34),wood,.007)
for i in range(4):soft('discarded paper',(7.79+rng.random()*.12,6.17+rng.random()*.12,.05+i*.033),(.09,.08,.07),paper,i)
# Visible overhead flush fixtures; lamps supply the warm pools in daylight.
for x,y,z in ((1.94,.7,2.48),(6.75,4.7,2.93)):
 box('ceiling light rim',(x-.21,y-.21,z-.045),(x+.21,y+.21,z),brass,.025)
 box('ceiling light diffuser',(x-.18,y-.18,z-.065),(x+.18,y+.18,z-.044),ceramic,.025)
 light('AREA',(x,y,z-.08),28,col=(1,.79,.58),size=.33,name='ceiling practical')
world_hdri('beach_cloudy_bridge',1.7,145)
light('AREA',(.01,2.825,1.65),1,size=(1.65,1.88),rot=(90,0,90),portal=True,name='west daylight portal')
light('AREA',(6.9,.01,1.65),1,size=(2.5,1.88),rot=(90,0,0),portal=True,name='sitting daylight portal')
# Additional clearance along the sitting room's media wall and writing desk.
for o in list(s.objects):
 if o.type=='MESH' and o.name.startswith(('luggage bench','bench leg','folded towel')):
  for v in o.data.vertices:v.co.x+=5.05
shift_names=('writing_desk','desk chair','desk lamp','telephone','desk notebook','loose stationery','pen','reading books','desk_picture','media_cabinet','tv_','television','cabinet vase','floor plant','wall_panel','wastebasket','discarded paper')
for o in list(s.objects):
 if any(o.name.startswith(n) for n in shift_names):
  if o.type=='MESH' and o.matrix_world==Matrix.Identity(4):
   for v in o.data.vertices:v.co.x+=.7
  else:o.location.x+=.7
# Pillow piping follows the compressed fabric's equator.
for cx,cy,z,w,d in ((1.99,6.035,.79,.86,.52),(2.98,6.02,.79,.86,.53)):
 pts=[]
 for i in range(97):
  a=i*math.tau/96;co=math.cos(a);si=math.sin(a)
  pts.append((cx+math.copysign(abs(co)**.44,co)*w/2,cy+math.copysign(abs(si)**.44,si)*d/2,z))
 tube('pillow sewn edge',pts,.002,linen)
anchors=['headboard','wardrobe','writing_desk','media_cabinet','television','armchair','bedroom_picture','desk_picture','partition_picture','entry_door','wall_panel']
print('MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
finish(ROOT/'out'/'hotel_room.blend',anchors,[.26,.30,9.2,6.30],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'hotel_room',[
 ((2.1,1.85,1.5),(2.55,5.8,1.15)),
 ((4.25,4.0,1.5),(1.0,1.1,1.2)),
 ((5.65,3.70,1.5),(7.15,1.2,1.05)),
 ((6.07,2.95,1.5),(7.15,6.1,1.1)),
 ((7.49,4.64,1.5),(7.66,6.1,1.0)),
 ((3.72,4.80,1.5),(2.55,6.27,1.0)),
 ((2.55,2.60,1.5),(4.70,1.35,.95)),
 ((7.5,3.9,1.5),(3.3,3.3,1.2)),
 ],samples=48,threads=16)
