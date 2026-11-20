"""A used domestic roof attic: two storage bays below an exposed pitched roof."""
import sys, math, random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(214); s.view_settings.exposure=.8
s.render.threads_mode='FIXED';s.render.threads=16;s.cycles.device='CPU'
bpy.context.preferences.filepaths.save_version=0
floor=pbr('WoodFloor051',2.0,tint=(.69,.61,.50),bump=.22)
roof=pbr('Planks039',1.8,tint=(.68,.63,.53),bump=.22)
timber=pbr('Wood058',1.7,tint=(.39,.29,.20),bump=.25)
partition=pbr('Wood095',1.8,tint=(.53,.48,.37),bump=.18)
plaster=pbr('Plaster007',2.2,tint=(.53,.49,.40),bump=.17)
brick=pbr('Bricks109A',1.7,tint=(.65,.56,.46),bump=.3)
cloth=pbr('Fabric030',.65,tint=(.60,.58,.49),bump=.15)
cloth2=pbr('Fabric026',.7,tint=(.42,.46,.43),bump=.18)
paper=flat('worn kraft cardboard',(.30,.20,.105),.95)
nt=paper.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
tc=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=6.;noise.inputs['Detail'].default_value=3.
nt.links.new(tc.outputs['Object'],noise.inputs['Vector']);ramp=nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position=.18;ramp.color_ramp.elements[0].color=(.19,.115,.055,1)
ramp.color_ramp.elements[1].position=.83;ramp.color_ramp.elements[1].color=(.38,.26,.14,1)
nt.links.new(noise.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
fiber=nt.nodes.new('ShaderNodeTexNoise');fiber.inputs['Scale'].default_value=220.;nt.links.new(tc.outputs['Object'],fiber.inputs['Vector'])
bumpnode=nt.nodes.new('ShaderNodeBump');bumpnode.inputs['Strength'].default_value=.12;bumpnode.inputs['Distance'].default_value=.001
nt.links.new(fiber.outputs['Fac'],bumpnode.inputs['Height']);nt.links.new(bumpnode.outputs[0],bs.inputs['Normal'])
metal=flat('blackened iron',(.075,.065,.052),.75,.6)
tape=flat('aged paper tape',(.30,.22,.125),.9)
cream=flat('aged enamel',(.60,.56,.43),.7)
wire=flat('old cable',(.033,.027,.021),.9)

# All generated meshes use baked world coordinates, including sloped roof pieces.
def mesh(name,vs,fs,mat):
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(mat);me.update()
 ob=bpy.data.objects.new(name,me);s.collection.objects.link(ob);return ob

def beam(name,a,b,w,d,mat):
 a,b=Vector(a),Vector(b);v=(b-a).normalized();u=v.cross(Vector((0,0,1)))
 if u.length<.01:u=Vector((1,0,0))
 u.normalize();t=v.cross(u).normalized()
 vs=[tuple(p+u*i*w/2+t*j*d/2) for p in (a,b) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
 return mesh(name,vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)

def roofz(x):return 4.05-.69*abs(x)
def roofpanel(name,x0,x1,y0,y1):
 vs=[(x,y,roofz(x)+dz) for dz in (0,.13) for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
 return mesh(name,vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],roof)

box('subfloor',(-4.2,0,-.15),(4.2,11.8,-.025),timber)
# Staggered old boards, with visible narrow seams and occasional dark nail heads.
for i in range(42):
 x=-4.2+i*.2; yy=0.;j=0
 while yy<11.8:
  end=min(11.8,yy+rng.uniform(1.4,2.8))
  box('floorboard',(x+.002,yy+.003,-.026),(x+.198,end-.003,0),floor,.003)
  if i%3==0:
   for y in (yy+.055,end-.055):box('floor_nail',(x+.042,y,-.001),(x+.049,y+.009,.001),metal)
  yy=end;j+=1
# Knee walls, and gables with real open windows.
for x in (-4.2,4.2):wall('eave', (x,0),(x,11.8),1.16,.18,partition,base=timber)
def gable_piece(name,poly,y):
 vs=[(x,y+dy,z) for dy in (-.09,.09) for x,z in poly];n=len(poly)
 return mesh(name,vs,[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],plaster)
for y in (0,11.8):
 gable_piece('gable_left',[(-4.2,0),(-.65,0),(-.65,roofz(-.65)),(-4.2,roofz(-4.2))],y)
 gable_piece('gable_right',[(.65,0),(4.2,0),(4.2,roofz(4.2)),(.65,roofz(.65))],y)
 gable_piece('gable_below',[(-.65,0),(.65,0),(.65,1.25),(-.65,1.25)],y)
 gable_piece('gable_above',[(-.65,2.65),(.65,2.65),(.65,roofz(.65)),(0,4.05),(-.65,roofz(-.65))],y)
 for x in (-.69,.69):box('gable_window_jamb',(x-.04,y-.13,1.19),(x+.04,y+.13,2.71),timber)
 for z in (1.20,2.65):box('gable_window_rail',(-.73,y-.14,z),(.73,y+.14,z+.06),timber)
 mullions('gable_bars',(-.65,y),(.65,y),1.25,2.65,timber,2,2)
 for xa,xb in ((-4.1,-.75),(.75,4.1)):box('gable_skirting',(xa,y-.12,0),(xb,y+.12,.13),timber)
 light('AREA',(0,y+(.03 if y==0 else -.03),1.95),1,size=(1.3,1.4),rot=(90 if y==0 else -90,0,0),portal=True,name='gable_portal')
windows={-1:[(1.88,3.05),(8.10,9.25)],1:[(3.45,4.60),(9.65,10.80)]}
for side in (-1,1):
 x0,x1=sorted((side*4.2,0));h0,h1=sorted((side*3.,side*1.75))
 roofpanel('roof_low',x0,h0,0,11.8);roofpanel('roof_high',h1,x1,0,11.8)
 yy=0
 for a,b in windows[side]:
  roofpanel('roof_between_windows',h0,h1,yy,a);yy=b
  for x in (h0,h1):beam('rooflight_frame',(x,a,roofz(x)-.04),(x,b,roofz(x)-.04),.10,.12,timber)
  for y in (a,b):beam('rooflight_frame',(h0,y,roofz(h0)-.04),(h1,y,roofz(h1)-.04),.10,.12,timber)
  beam('rooflight_bar',(h0,(a+b)/2,roofz(h0)-.03),(h1,(a+b)/2,roofz(h1)-.03),.036,.04,metal)
  li=light('AREA',((h0+h1)/2,(a+b)/2,roofz((h0+h1)/2)+.02),1,size=(1.5,b-a),portal=True,name='roof_portal')
  inward=Vector((-side*.69,0,-1));li.rotation_euler=inward.to_track_quat('-Z','Y').to_euler()
 roofpanel('roof_between_windows',h0,h1,yy,11.8)
for y in (.15,1.70,3.25,4.80,6.35,7.90,9.45,11.,11.65):
 for side in (-1,1):beam('exposed_rafter',(side*4.12,y,1.12),(0,y,3.96),.15,.18,timber)
beam('ridge',(0,0,3.94),(0,11.8,3.94),.22,.23,timber)
for x in (-2.85,2.85):beam('purlin',(x,0,roofz(x)-.13),(x,11.8,roofz(x)-.13),.18,.20,timber)
for y in (1.7,6.35,11.):
 beam('collar_tie',(-1.40,y,2.98),(1.40,y,2.98),.14,.22,timber)
 for side in (-1,1):
  beam('strut',(side*2.85,y,0),(side*2.85,y,1.93),.14,.16,timber)
  beam('brace',(side*2.85,y,1.45),(side*1.3,y,3.05),.1,.12,timber)
# A full partition leaves a broad central passage and creates useful occlusion.
for xa,xb in ((-4.12,-1.05),(1.05,4.12)):
 for i in range(math.ceil((xb-xa)/.18)):
  a=xa+i*.18;b=min(xb,a+.174)
  mesh('partition_board',[(a,6.45,0),(b,6.45,0),(b,6.45,roofz(b)-.10),(a,6.45,roofz(a)-.10)],[(0,1,2,3)],partition)
 for z in (.18,1.05):box('partition_rail',(xa,6.39,z),(xb,6.49,z+.09),timber)
for x in (-1.05,1.05):beam('passage_jamb',(x,6.45,0),(x,6.45,3.28),.15,.19,timber)
box('passage_lintel',(-1.12,6.35,2.63),(1.12,6.55,2.83),timber)
box('chimney',(1.24,5.94,0),(2.20,6.91,3.46),brick,.016)
for z in (.12,1.45,2.62):box('chimney_mortar_lip',(1.22,5.92,z),(2.22,6.93,z+.055),brick,.008)

# Reusable packing boxes, with taped seams and folded edges. No labels.
def carton(name,x,y,z,w=.48,d=.40,h=.34,yaw=0):
 objs=[]
 objs.append(box(name,(x-w/2,y-d/2,z),(x+w/2,y+d/2,z+h-.025),paper,.009))
 objs.append(box(name+'_lid',(x-w/2-.004,y-d/2-.004,z+h-.025),(x+w/2+.004,y+d/2+.004,z+h),paper,.003))
 objs.append(box(name+'_tape',(x-.035,y-d/2-.005,z+h-.012),(x+.035,y+d/2+.005,z+h+.002),tape))
 for sy in (-1,1):objs.append(box(name+'_tapefold',(x-.035,y+sy*d/2-.003,z+h-.13),(x+.035,y+sy*d/2+.003,z+h),tape))
 if yaw:
  T=Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation((-x,-y,0))
  for ob in objs:ob.data.transform(T)
 return z+h

# Low open timber shelving tailored to the eave, all shelves have supported contents.
def shelf(name,x,y,length=2.1):
 for xx in (x-length/2,x+length/2):
  for yy in (y-.26,y+.26):box(name+'_upright',(xx-.035,yy-.035,0),(xx+.035,yy+.035,1.48),timber,.005)
 for zz in (.12,.56,1.0,1.45):
  box(name+'_board',(x-length/2-.04,y-.30,zz-.045),(x+length/2+.04,y+.30,zz),partition,.006)
  if zz<1.4:
   for k in range(4):
    xx=x-length/2+.27+k*(length-.40)/4
    carton(name+'_stock',xx,y+rng.uniform(-.025,.025),zz,.34+rng.random()*.04,.39,.26+rng.random()*.07,rng.uniform(-4,4))
  else:
   book_row(x-.4,y,zz+.002,0,.60,rng,name=name+'_books')
   place('wicker_basket_02',x+.55,y,z=zz,name=name+'_basket')
 beam(name+'_diagonal',(x-length/2,y+.30,.2),(x+length/2,y+.30,1.36),.045,.025,timber)

# Main bay furniture clustered around the perimeter, leaving the long central aisle.
place('Sofa_01',-3.35,4.68,yaw=90,name='stored_sofa')
place('Rockingchair_01',-2.80,3.42,yaw=72,name='rocker')
place('treasure_chest',-2.60,1.10,yaw=7,scale=1.1,name='oak_trunk')
place('vintage_suitcase',-2.58,1.10,z=top('treasure_chest',1.1),yaw=4,only=['suitcase_01'],name='trunk_luggage')
place('wooden_crate_02',-3.36,2.08,yaw=-7,name='long_crate')
place('vintage_suitcase',-3.32,2.09,z=top('wooden_crate_02'),yaw=-7,only=['suitcase_02'],name='case_eave')
shelf('front_stock',2.50,1.02,1.9)
# Tall textured anchor facing across the aisle.
place('drawer_cabinet',2.56,4.93,yaw=-90,name='drawer_press')
for k,lv in enumerate(shelf_levels(2.56,4.93,2.1)):
 if lv>1.0:
  book_row(2.56,4.71,lv+.002,-90,.40,rng,name='drawer_press_books')
  place(('ceramic_vase_02','brass_vase_03','ceramic_vase_04')[k%3],2.56+rng.uniform(-.03,.03),5.21,z=lv+.002,scale=(.60,.9,.50)[k%3],yaw=rng.uniform(-15,15),name='drawer_press_pottery')
place('wooden_ladder_02',3.20,3.16,yaw=-90,scale=.9,name='folded_ladder')
# The old sorting table still has piles of objects left on it.
place('WoodenTable_03',-.02,.62,yaw=180,name='sorting_desk')
deskz=top('WoodenTable_03')
place('boombox',-.22,.61,z=deskz,scale=.7,yaw=180,name='old_radio')
for i in range(4):carton('small_sorting_box',.42,.57,deskz+i*.075,.30,.25,.075,2+i*2)
place('wooden_crate_01',1.32,.62,yaw=5,name='entry_crate')
place('vintage_suitcase',1.36,.65,z=top('wooden_crate_01'),only=['suitcase_02'],yaw=5,name='entry_case')
# Rear bay holds an old cabinet and accumulated books.
place('vintage_cabinet_01',.1,11.24,name='heirloom_cabinet')
place('drawer_cabinet',-2.07,11.22,name='rear_drawers')
place('wooden_crate_02',2.6,10.95,yaw=-4,name='rear_crate')
place('vintage_suitcase',2.62,10.96,z=top('wooden_crate_02'),only=['suitcase_01'],yaw=-4,name='rear_case')
shelf('rear_archive',-2.55,7.18,1.9)
shelf('right_archive',2.55,7.48,1.9)
place('treasure_chest',-2.90,9.16,yaw=85,name='rear_trunk')
place('GreenChair_01',-3.49,10.37,yaw=110,name='spare_chair')
place('old_bed_frame',3.56,9.03,yaw=0,scale=.75,name='bed_parts')
# Canvas-covered old tables; physical legs remain visible below the fabric hem.
def covered_table(name,x,y,w,d,h,mat):
 box(name+'_top',(x-w/2,y-d/2,h-.065),(x+w/2,y+d/2,h),timber,.018)
 for xx in (-1,1):
  for yy in (-1,1):box(name+'_leg',(x+xx*(w/2-.08)-.035,y+yy*(d/2-.08)-.035,0),(x+xx*(w/2-.08)+.035,y+yy*(d/2-.08)+.035,h-.04),timber,.008)
 vs=[];fs=[];n=28;m=16
 for j in range(m+1):
  for i in range(n+1):
   xx=x-w/2+w*i/n; yy=y-d/2+d*j/m
   vs.append((xx,yy,h+.008+.003*math.sin(i*.8+j*.5)**2))
 for j in range(m):
  for i in range(n):a=j*(n+1)+i;fs.append((a,a+1,a+n+2,a+n+1))
 perimeter=[(x-w/2+w*i/n,y-d/2,0,-1) for i in range(n)]+[(x+w/2,y-d/2+d*j/m,1,0) for j in range(m)]+[(x+w/2-w*i/n,y+d/2,0,1) for i in range(n)]+[(x-w/2,y+d/2-d*j/m,-1,0) for j in range(m)]
 base=len(vs);N=len(perimeter)
 for j in range(15):
  t=j/14
  for i,(xx,yy,nx,ny) in enumerate(perimeter):
   ripple=(.008+.022*math.sin(i*1.37))*(math.sin(t*math.pi/2))
   vs.append((xx+nx*(.012+t*.07+ripple),yy+ny*(.012+t*.07+ripple),h+.008-t*(h-.16)+.025*math.sin(i*.78)*t*t))
 for j in range(14):
  for i in range(N):a=base+j*N+i;b=base+j*N+(i+1)%N;fs.append((a,b,b+N,a+N))
 ob=mesh(name+'_dustsheet',vs,fs,mat)
 for p in ob.data.polygons:p.use_smooth=True
 sol=ob.modifiers.new('cloth thickness','SOLIDIFY');sol.thickness=.002
 return h+.018
h=covered_table('covered_sideboard',-3.15,8.10,1.35,.66,.86,cloth)
place('wicker_basket_02',-3.30,8.1,z=h,name='covered_basket')
covered_table('covered_table',2.89,2.00,1.50,.72,.86,cloth2)
# Stored pictures lean with their bottom on the floor, images opaque.
for i,(x,y,yaw) in enumerate(((-3.80,5.58,90),(-3.78,5.10,90),(3.76,5.68,-90),(-1.90,10.65,5))):
 place('fancy_picture_frame_02' if i%2 else 'fancy_picture_frame_01',x,y,yaw=yaw,z=0,name='stored_picture')
# Boxes are unevenly stacked only within storage strips, never in the main walkway.
for i,(x,y) in enumerate([(-3.52,.50),(-3.55,5.85),(3.53,5.65),(-1.85,5.91),(2.93,8.73),(-3.63,9.92),(3.50,11.28),(-1.75,7.13),(1.75,8.15)]):
 z=0;w=rng.uniform(.44,.58);d=rng.uniform(.38,.49)
 for j in range(rng.randint(2,4)):
  z=carton('stacked_carton_%02d'%i,x+rng.uniform(-.025,.025),y+rng.uniform(-.025,.025),z,w-j*.025,d-j*.02,rng.uniform(.25,.35),rng.uniform(-7,7))
# Book archives and small ceramics give the shelves and furniture distinctive detail.
for k,lv in enumerate(shelf_levels(-2.07,11.22,2.1)):
 if lv>1.0:
  book_row(-2.24+rng.uniform(-.03,.03),11.22,lv+.002,0,.46+rng.uniform(-.06,.06),rng,name='archive_books')
  place(('ceramic_vase_02','brass_vase_03','ceramic_vase_04')[k%3],-1.71,11.22,z=lv+.002,scale=(.65,.85,.52)[k%3],name='archive_pottery')
# A single small box rests on the cabinet's central arch; side wings stay clear.
bpy.context.view_layer.update()
hit,loc,*_=s.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((.1,11.24,2.6)),Vector((0,0,-1)),distance=1.0)
if hit:carton('heirloom_top_box',.1,11.24,loc.z+.002,.26,.26,.17)
for x,y in ((-2.28,9.18),(-2.27,9.65)):
 z=0
 for j in range(4):z=carton('flat_archive',x,y,z,.40,.31,.095,rng.uniform(-9,9))
place('ceramic_vase_01',-3.58,4.0,name='floor_crock')
place('ceramic_vase_02',-3.80,4.32,name='floor_crock')
# Tied bundles of short salvaged planks and rolled floor coverings occupy the eave.
for i in range(11):
 y=4.0+i*.065
 box('salvaged_board',(3.25,y,0),(3.85,y+.05,.025+rng.random()*.018),timber,.003)
for j in range(3):
 beam('rolled_rug',(-3.55+j*.20,6.91,.14),(-3.55+j*.20,7.7,.14),.18,.18,cloth2)
# Loose scraps lie flat near boxes rather than making arbitrary obstacles.
for i in range(28):
 x=rng.choice((-1,1))*rng.uniform(2.7,3.9);y=rng.uniform(.25,11.5)
 if 6.0<y<7:continue
 box('packing_scrap',(x,y,.001),(x+rng.uniform(.04,.13),y+rng.uniform(.05,.12),.0025),paper)

# Books and a framed photograph are left on the old cabinet's open shelf.
for lv in shelf_levels(.1,11.14,1.6):
 if .75<lv<1.5:
  book_row(-.43,11.13,lv+.002,0,.33,rng,name='heirloom_books')
  place('standing_picture_frame_01',.52,11.11,z=lv+.002,yaw=-9,name='heirloom_photo')
  break
# A static cloth conforms to the sofa beneath it, with a loose hanging front.
# Downward support samples are taken before adding the cloth. The envelope closes
# narrow upholstery creases without moving any of the supporting furniture.
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
nx,ny=48,30;vs=[];fs=[];height=[]
for j in range(ny+1):
 row=[]
 for i in range(nx+1):
  xx=-3.78+.94*i/nx;yy=4.69+.66*j/ny
  hit,loc,*_=s.ray_cast(dg,Vector((xx,yy,1.12)),Vector((0,0,-1)),distance=1.2)
  row.append(max(.014,loc.z+.018 if hit else .014))
 height.append(row)
for j in range(ny+1):
 for repeat in range(3):
  for i in range(1,nx+1):height[j][i]=max(height[j][i],height[j][i-1]-.065)
  for i in range(nx-1,-1,-1):height[j][i]=max(height[j][i],height[j][i+1]-.065)
 for i in range(nx+1):
  vs.append((-3.78+.94*i/nx,4.69+.66*j/ny,height[j][i]+.006*math.sin(j*1.15+i*.24)**2))
for j in range(ny):
 for i in range(nx):a=j*(nx+1)+i;fs.append((a,a+1,a+nx+2,a+nx+1))
ob=mesh('sofa_dustsheet',vs,fs,cloth)
for face in ob.data.polygons:face.use_smooth=True
sol=ob.modifiers.new('linen thickness','SOLIDIFY');sol.thickness=.002

# Old cabinet glazing was replaced with opaque backing before storage.
opaque_panel=pbr('Wood094',1.4,tint=(.23,.18,.10),bump=.12)
for ob in s.objects:
 if ob.type=='MESH':
  for slot in ob.material_slots:
   mat=slot.material
   if mat and ('glass' in mat.name.lower() or 'mirror' in mat.name.lower()):slot.material=opaque_panel

world_hdri('bloem_hill_01',1.65,110)
# Visible practical pendants attached to the high collar ties, with warm light below.
for y in (2.95,8.95):
 beam('pendant_cable',(0,y,3.94),(0,y,2.80),.016,.016,wire)
 # small enamel shade, open underneath
 vs=[];fs=[]
 for z,r in ((2.83,.065),(2.72,.18),(2.67,.23)):
  for i in range(40):a=2*math.pi*i/40;vs.append((r*math.cos(a),y+r*math.sin(a),z))
 for j in range(2):
  for i in range(40):a=j*40+i;b=j*40+(i+1)%40;fs.append((a,b,b+40,a+40))
 mesh('enamel_pendant',vs,fs,cream)
 light('POINT',(0,y,2.61),95,col=(1,.75,.46),size=.13,name='warm_pendant')
 bulb=flat('bulb ceramic',(.8,.70,.42),.5,emit=(1,.70,.35),strength=3)
 beam('opaque_bulb',(0,y,2.64),(0,y,2.73),.07,.07,bulb)
# Wires fixed along the ridge and down to an old power box.
beam('ridge_wiring',(.17,.15,3.85),(.17,11.65,3.85),.013,.013,wire)
place('power_box_01',1.08,6.31,z=1.15,scale=.6,name='fuse_box')
anchors=['trunk_luggage','front_stock','drawer_press','heirloom_cabinet','rear_drawers','rear_archive','right_archive','covered_sideboard','covered_table','chimney']
finish(ROOT/'out'/'attic_storage.blend',anchors,[-2.65,.20,2.65,11.35],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'attic_storage',[
 ((-.65,1.65,1.5),(-.1,6.1,1.6)),
 ((.55,5.65,1.5),(-1.0,1.15,1.35)),
 ((-.50,7.10,1.5),(0,10.8,1.45)),
 ((.50,10.40,1.5),(-.15,6.3,1.5)),
 ((1.05,4.70,1.5),(2.65,4.94,1.13)),
 ((-1.45,8.95,1.5),(-3.03,8.10,.94)),
 ((.40,3.35,1.5),(-2.90,3.25,1.0)),
 ((-.70,3.25,1.5),(2.8,2.05,1.05)),
],samples=48,threads=16)
print('MESH_COUNT',sum(o.type=='MESH' for o in s.objects),flush=True)
