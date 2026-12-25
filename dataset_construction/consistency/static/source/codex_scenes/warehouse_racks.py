"""A working small distribution warehouse: pallet aisles, receiving, and packing annex."""
import sys, math, random, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset(); rng=random.Random(1629)
s.view_settings.exposure=.65
s.render.threads_mode='FIXED'; s.render.threads=16; s.cycles.device='CPU'
bpy.context.preferences.filepaths.save_version=0
if hasattr(bpy.context.preferences.filepaths, 'use_save_preview_images'):
 bpy.context.preferences.filepaths.use_save_preview_images=False
floor=pbr('Concrete036',3.2,tint=(.67,.67,.63),bump=.22)
wallmat=pbr('Concrete036',2.1,tint=(.64,.67,.64),bump=.18)
brick=pbr('Bricks108B',.95,tint=(.60,.60,.53),bump=.20)
roof=pbr('CorrugatedSteel009',2.0,tint=(.40,.44,.45),bump=.22)
wood=pbr('Planks021',1.8,tint=(.52,.41,.28),bump=.32)
steel=pbr('Metal061B',1.3,tint=(.30,.34,.35),bump=.18)
blue=pbr('Metal061B',1.5,tint=(.045,.13,.23),rough=.68,bump=.2)
orange=pbr('Metal061B',1.3,tint=(.66,.20,.035),rough=.64,bump=.19)
card=flat('fibrous kraft cardboard',(.30,.19,.09),.83)
nt=card.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
tc=nt.nodes.new('ShaderNodeTexCoord');grain=nt.nodes.new('ShaderNodeTexNoise');grain.inputs['Scale'].default_value=185
nt.links.new(tc.outputs['Object'],grain.inputs['Vector'])
ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.23,.137,.061,1);ramp.color_ramp.elements[1].color=(.36,.245,.13,1)
nt.links.new(grain.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.12;bp.inputs['Distance'].default_value=.001
nt.links.new(grain.outputs['Fac'],bp.inputs['Height']);nt.links.new(bp.outputs[0],bs.inputs['Normal'])
yellow=flat('faded ochre safety paint',(.52,.34,.045),.77)
dark=flat('rubber and dark hardware',(.035,.041,.039),.78)
tape=flat('brown packing tape',(.29,.18,.072),.45)
boltmat=flat('galvanized bolt heads',(.27,.30,.31),.34,.8)
lightface=flat('opal high bay lenses',(.82,.83,.77),.4,emit=(1,.88,.63),strength=2.5)
# Geometry helpers keep vertices in world coordinates.
def beam(name,a,b,width,depth,mat):
 a,b=Vector(a),Vector(b); mid=(a+b)/2
 ob=box(name,(-width/2,-depth/2,-(b-a).length/2),(width/2,depth/2,(b-a).length/2),mat)
 R=(b-a).to_track_quat('Z','Y').to_matrix()
 for v in ob.data.vertices:v.co=R@v.co+mid
 return ob

def rbox(name,x,y,z,w,d,h,mat,yaw=0,bev=.005):
 ob=box(name,(-w/2,-d/2,0),(w/2,d/2,h),mat,bev)
 R=Matrix.Rotation(math.radians(yaw),3,'Z')
 for v in ob.data.vertices:v.co=R@v.co+Vector((x,y,z))
 return ob

def pallet(x,y,z=0,yaw=0,name='pallet'):
 R=Matrix.Rotation(math.radians(yaw),3,'Z')
 def part(dx,dy,dz,w,d,h):
  p=R@Vector((dx,dy,dz))+Vector((x,y,z));rbox(name,*p,w,d,h,wood,yaw,.003)
 for a in (-.45,0,.45):
  part(a,0,0,.14,1.2,.025)
  for b in (-.46,0,.46):part(a,b,.025,.14,.16,.09)
 for b in (-.46,0,.46):part(0,b,.115,1.06,.14,.025)
 for a in (-.45,-.225,0,.225,.45):part(a,0,.14,.16,1.2,.025)
 return z+.165

def carton(x,y,z,w,d,h,yaw=0,name='cartons'):
 rbox(name,x,y,z,w,d,h,card,yaw,.008)
 rbox(name+'_tape',x,y,z+h+.0005,w*.15,d,.0015,tape,yaw,.0)
 # Taped seam runs over both vertical ends, without readable labels.
 R=Matrix.Rotation(math.radians(yaw),3,'Z')
 for a in (-1,1):
  p=R@Vector((0,a*(d/2+.001),0))+Vector((x,y,z+h-.12))
  rbox(name+'_tape',p.x,p.y,p.z,w*.15,.002,.12,tape,yaw,0)

# Main hall 14 x 14 m, high exposed roof, packing annex with lower canopy.
box('warehouse slab',(-7.2,-6.2,-.18),(7.2,8.2,0),floor)
box('high metal roof',(-7.15,-6.15,5.85),(7.15,8.15,6.00),roof)
wall('south masonry',(-7,-6),(7,-6),5.85,.28,brick,[(.7,3.9,0,2.6),(5.1,8.3,0,2.6),(10.3,12.6,3.45,5.25)],frame=steel)
wall('west masonry',(-7,-6),(-7,8),5.85,.28,wallmat,[(1.0,3.6,3.5,5.3),(5.0,7.6,3.5,5.3),(9.,11.6,3.5,5.3)],frame=steel)
wall('east masonry',(7,-6),(7,8),5.85,.28,wallmat,[(.8,3.8,3.5,5.3),(5.3,8.3,3.5,5.3),(10.2,12.8,3.5,5.3)],frame=steel)
wall('north masonry',(-7,8),(7,8),5.85,.28,brick,[(1.0,4.3,4.4,5.35),(6.,9.3,4.4,5.35)],frame=steel)
# Concrete plinths and separate roller-door assemblies face inward.
for y in (-5.83,7.83):
 if y>0:box('north impact plinth',(-6.85,y-.04,0),(6.85,y+.04,.55),wallmat)
for x in (-6.83,6.83):box('wall impact plinth',(x-.035,-5.8,0),(x+.035,7.8,.55),wallmat)
for x in (-4.7,-.3):
 door=place('rollershutter_door',x,-5.98,z=0,yaw=180,skip=['graffiti'],name='receiving_shutter_'+str(x))
 # The asset contains two side-by-side variants: measure only the selected door.
 pts=[o.matrix_world@Vector(c) for o in door for c in o.bound_box]
 lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)))
 hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
 print('SELECTED SHUTTER SIZE',tuple(hi-lo),flush=True)
 stretch=Matrix.Translation((x,-5.98,0))@Matrix.Diagonal((3.20/(hi.x-lo.x),1.,2.60/(hi.z-lo.z),1.))@Matrix.Translation((-x,5.98,0))
 for o in door:o.matrix_world=stretch@o.matrix_world
 box('shutter motor hood',(x-1.7,-5.87,2.62),(x+1.7,-5.49,2.93),steel,bevel=.035)
 for dx in (-1.68,1.68):
  box('shutter rail',(x+dx-.055,-5.81,0),(x+dx+.055,-5.65,2.69),steel)
  rbox('loading bollard',x+dx,-5.27,0,.16,.16,.9,yellow,bev=.025)
# Clerestories: genuine empty openings, steel frames, no glazing.
for x in (-7,7):
 starts=(1.,5.,9.) if x<0 else (.8,5.3,10.2)
 widths=(2.6,2.6,2.6) if x<0 else (3.,3.,2.6)
 for st,wd in zip(starts,widths):
  a=-6+st;b=a+wd
  mullions('clerestory',(x,a),(x,b),3.5,5.3,steel,4,2)
  light('AREA',(x+(.04 if x<0 else -.04),(a+b)/2,4.4),1,size=(wd,1.8),rot=(90,0,90 if x<0 else -90),portal=True,name='daylight portal')
for a,b in ((-6,-2.7),(-1,2.3)):
 mullions('north high opening',(a,8),(b,8),4.4,5.35,steel,4,1)
 light('AREA',((a+b)/2,7.97,4.87),1,size=(b-a,.95),rot=(-90,0,0),portal=True,name='north portal')
mullions('south high opening',(3.3,-6),(5.6,-6),3.45,5.25,steel,3,2)
light('AREA',(4.45,-5.97,4.35),1,size=(2.3,1.8),rot=(90,0,0),portal=True,name='south portal')
# I-section columns, lattice rafters, conduit and practical lights.
for y in (-5.6,-1.5,2.8,7.5):
 for x in (-6.70,6.70):
  box('column web',(x-.045,y-.12,0),(x+.045,y+.12,5.7),steel)
  for dx in (-.14,.14):box('column flange',(x+dx-.035,y-.15,0),(x+dx+.035,y+.15,5.7),steel)
  box('column foot',(x-.22,y-.23,0),(x+.22,y+.23,.055),steel)
 beam('truss lower chord',(-6.7,y,5.15),(6.7,y,5.15),.10,.1,steel)
 beam('truss upper chord',(-6.7,y,5.72),(6.7,y,5.72),.10,.1,steel)
 for i in range(12):
  a=-6.7+i*13.4/12;b=a+13.4/12
  beam('truss zigzag',(a,y,5.18 if i%2==0 else 5.7),(b,y,5.7 if i%2==0 else 5.18),.045,.045,steel)
for x in (-5,-2,1,4):beam('roof purlin',(x,-6,5.76),(x,8,5.76),.08,.14,steel)
beam('electrical conduit',(-6.76,-5.7,3.15),(-6.76,7.6,3.15),.025,.025,steel)
world_hdri('urban_street_01',2.0,115)
for x in (-3.85,.3,4.3):
 for y in (-3.7,1.0,5.65):
  place('hanging_industrial_lamp',x,y,z=5.76-top('hanging_industrial_lamp'),name='high_bay_fixture')
  light('AREA',(x,y,4.38),190 if y<5 else 150,col=(1,.84,.61) if x<0 else (.81,.9,1),size=.48,name='high bay pool')
# Long rack runs. Each bay is 2.6 m; depth 1.1 m; shelf tops .24,1.50,2.76,4.02.
# Rack uprights deliberately use perforations, footplates, bracing and bolted beams.
anchors=[]
for row,x in enumerate((-5.85,-1.75,2.35)):
 for j,y in enumerate((-1.6,1.,3.6)):
  for xx in (x-.57,x+.57):
   for yy in (y-1.28,y+1.28):
    box('blue rack upright',(xx-.045,yy-.045,.04),(xx+.045,yy+.045,4.62),blue,bevel=.008)
    box('rack base plate',(xx-.11,yy-.11,0),(xx+.11,yy+.11,.04),blue,bevel=.009)
    for z in (.07,.32,.58,.85,1.1,1.36,1.63,1.89,2.16,2.42,2.69,2.95,3.22,3.48,3.75,4.01,4.28):
     box('upright socket',(xx-.014,yy-.046,z),(xx+.014,yy-.047+.003,z+.04),dark)
  for yy in (y-1.28,y+1.28):
   for k in range(4):beam('rack end diagonal',(x-.54,yy,.15+k*1.08),(x+.54,yy,1.23+k*1.08),.035,.035,blue)
  for level,z in enumerate((.24,1.50,2.76,4.02)):
   for xx in (x-.55,x+.55):box('orange rack load beam',(xx-.055,y-1.25,z-.14),(xx+.055,y+1.25,z),orange,bevel=.008)
   # Deck boards across the bay; object texture coords stay in metres.
   for yy in (y-1.12,y-.75,y-.38,y-.01,y+.36,y+.73,y+1.10):
    box('rack timber decking',(x-.50,yy-.17,z-.065),(x+.50,yy+.17,z),wood,bevel=.002)
   # Group each eye-height bay as its own revisit anchor.
   stockname=f'pickface_{row}_{j}' if level==1 else 'upper_stock' if level>1 else 'lower_stock'
   if level==1:anchors.append(stockname)
   mode=(row*4+j+level)%4
   if mode==0:
    for k in range(4):
     yy=y-.9+k*.59+rng.uniform(-.035,.035)
     for t in range(rng.choice((1,2,2))):
      place('cardboard_box_01',x+rng.uniform(-.07,.07),yy,z=z+t*top('cardboard_box_01',1.06),yaw=90+rng.uniform(-4,4),scale=1.06,name=stockname)
   elif mode==1:
    for k in range(3):
     yy=y-.82+k*.82
     w,d,h=.80,rng.uniform(.55,.66),rng.uniform(.36,.46)
     ya=rng.uniform(-3,3)
     carton(x,yy,z,w,d,h,ya,stockname)
     if k!=1 or level==1:carton(x+.015,yy-.01,z+h,w*.91,d*.92,h*.83,ya,stockname)
   elif mode==2:
    for k in range(4):
     for t in range(2 if k%3 else 3):
      place('plastic_crate_02' if row%2==0 else 'plastic_crate_01',x+rng.uniform(-.025,.025),y-.91+k*.60,z=z+t*top('plastic_crate_02' if row%2==0 else 'plastic_crate_01'),yaw=90+rng.uniform(-2,2),name=stockname)
   else:
    for k in range(3):
     for t in range(2 if k!=1 else 1):
      place('wooden_crate_02',x,y-.8+k*.80,z=z+t*top('wooden_crate_02',.76),scale=.76,yaw=rng.uniform(-3,3),name=stockname)
 # Tall yellow rack end guards.
 for xx in (x-.68,x+.68):rbox('rack impact guard',xx,-3.0,0,.16,.25,.51,yellow,bev=.025)
# Floor lanes: broken, worn edges rather than a pristine painted grid.
for x in (-4.95,3.20):
 for k in range(30):
  y=-3.16+k*.28
  box('worn aisle line',(x,y,.001),(x+.045,y+rng.uniform(.12,.26),.0025),yellow)
# Packing annex partition blocks sightlines, with a generous 2 m opening.
wall('packing partition',(4.55,.5),(4.55,8),3.15,.12,wallmat,[(1.4,3.5,0,2.55)],frame=blue)
box('packing canopy',(4.55,.5,3.15),(6.86,7.85,3.27),roof)
beam('annex edge beam',(4.53,.5,3.06),(4.53,7.85,3.06),.10,.16,blue)
# Bench against north wall of annex, drawers as another eye-level anchor.
place('metal_office_desk',5.67,6.93,yaw=0,name='packing_desk')
zt=top('metal_office_desk')
for x,y,w,d,h in ((5.11,7.12,.49,.42,.48),(5.68,7.12,.43,.38,.30),(6.27,6.84,.47,.52,.40)):
 carton(x,y,zt,w,d,h,rng.uniform(-7,7),'packing_carton')
place('measuring_tape_01',5.60,6.62,z=zt,yaw=55,name='packing_tape_measure')
place('metal_toolbox',6.2,7.37,z=zt,scale=.7,name='bench_tools')
# A wall-mounted shallow timber supply rack above the bench.
for z in (1.57,2.13):
 box('packing wall shelf',(4.8,7.48,z-.055),(6.5,7.8,z),wood)
 for x in (4.90,6.39):beam('shelf bracket',(x,7.77,z-.29),(x,7.49,z-.06),.035,.035,steel)
 for k in range(5):carton(4.98+k*.31,7.65,z,.23,.25,rng.uniform(.18,.30),rng.uniform(-2,2),'packing_supplies')
place('worn_metal_rack',6.43,4.72,yaw=-90,name='annex_spares')
for z in shelf_levels(6.43,4.72,2.0):
 for yy in (4.47,4.93):place('plastic_crate_01',6.43,yy,z=z,scale=.7,yaw=90,name='annex_bins')
place('plastic_broom',6.48,1.25,yaw=-80,name='cleaning_broom')
place('trashbag',6.45,1.95,scale=.85,name='packing_waste')
for y in (2.,5.7):
 box('packing batten fixture',(5.45,y-.10,3.05),(6.05,y+.10,3.15),steel)
 box('packing batten diffuser',(5.47,y-.08,3.025),(6.03,y+.08,3.05),lightface)
 light('AREA',(5.75,y,3.01),65,col=(1,.92,.78),size=(.6,.2),name='annex lamp')
# Pallets of bagged stock in receiving and back cross-aisle edges.
for pi,(x,y,levels) in enumerate(((5.65,-4.8,5),(5.65,-2.9,4),(-5.72,6.85,5),(-2.5,6.85,4),(1.0,6.85,3))):
 z=pallet(x,y,name='bag pallet')
 for lev in range(levels):
  for a in (-.24,.24):
   for b in (-.32,.32):
    # 0.46 x 0.70 m catalog bag, reduced to clear neighbors and pallet edges.
    sc=.84;place('cement_bag',x+a+rng.uniform(-.016,.016),y+b+rng.uniform(-.013,.013),z=z+lev*top('cement_bag',sc),scale=sc,yaw=rng.uniform(-3,3),name=f'bagged_goods_{pi}')
# Receiving stock stacks and empty pallets tucked against edges.
for pi,(x,y) in enumerate(((-5.8,-4.15),(-2.15,-4.55),(3.62,-4.85))):
 z=pallet(x,y,name='receiving pallet')
 for a in (-.25,.25):
  for b in (-.29,.29):
   hh=rng.uniform(.36,.42)
   for k in range(rng.choice((2,3))):carton(x+a,y+b,z+k*hh,.45,.51,hh,rng.uniform(-2,2),f'receiving_cases_{pi}')
for k in range(5):pallet(3.68,6.98,k*.165,name='empty return pallets')
place('hand_truck',-3.38,-4.88,yaw=-22,name='receiving_handtruck')
place('hand_truck',5.15,-.7,yaw=-80,name='picking_handtruck')
place('barrel_03',-6.3,5.62,name='blue_drum')
place('Barrel_02',-5.58,5.61,yaw=32,name='plastic_drum')
place('utility_box_02',6.54,-.43,yaw=-90,name='electrical_cabinet')
place('power_box_01',-6.78,-3.52,z=1.26,yaw=90,name='switchgear')
beam('switchgear conduit',(-6.76,-3.52,1.75),(-6.76,-3.52,3.15),.025,.025,steel)
place('korean_fire_extinguisher_01',4.75,-5.35,name='extinguisher')
# Floor disorder confined to the rack toes and packing perimeter.
for x,y in ((-6.05,5.15),(-1.6,5.29),(2.47,-3.26),(6.13,3.89)):
 place('cardboard_box_01',x,y,yaw=rng.uniform(-18,18),scale=.83,name='unpacked_carton')
for i in range(14):
 x=rng.choice((-6.48,3.12));y=rng.uniform(-2.5,4.8)
 rbox('discarded cardboard pad',x,y,.003,rng.uniform(.10,.30),rng.uniform(.06,.17),.003,card,rng.uniform(-70,70),0)
# Small blank fixing plates and services give the remaining walls a utilitarian purpose.
for x in (-6.77,6.77):
 for y in (-4.,.0,4.,7.):
  box('wall junction enclosure',(x-.055,y-.095,2.65),(x+.055,y+.095,2.89),steel,bevel=.012)

# Packing wall toolboard and its supported shelves occupy the partition face.
box('packing toolboard',(4.622,4.65,1.04),(4.672,6.36,2.26),wood,bevel=.008)
for yy in (4.78,5.12,5.46,5.80,6.14):
 for zz in (1.18,1.43,1.68,1.93,2.18):
  box('toolboard fixing',(4.672,yy-.012,zz-.012),(4.678,yy+.012,zz+.012),dark)
for zz in (1.31,1.87):
 box('toolboard shallow tray',(4.67,4.73,zz-.035),(4.95,6.23,zz),steel)
 for j in range(4):carton(4.82,4.94+j*.34,zz,.20,.27,rng.uniform(.17,.23),0,'packing_small_supplies')
# Rear masonry receives surface services at the cross-aisle's edge.
for zz in (2.65,2.79):beam('rear service pipe',(-6.5,7.79,zz),(4.3,7.79,zz),.035,.035,steel)
for xx in (-5.9,-2.7,.5,3.9):
 box('rear pipe bracket',(xx-.035,7.73,2.57),(xx+.035,7.88,2.86),steel)
place('power_box_01',-.30,7.76,z=1.3,name='rear_distribution')
beam('rear cabinet conduit',(-.3,7.76,1.80),(-.3,7.76,2.79),.025,.025,steel)
# Local dusty scuffs have broken edges, distributed along the loading traffic.
dust=flat('tracked loading dust',(.20,.185,.153),.96)
for i in range(54):
 x=rng.uniform(-6.3,6.2);y=rng.choice((rng.uniform(-5.3,-3.2),rng.uniform(5.3,7.5)))
 if rng.random()<.65:
  rbox('small floor wear',x,y,.0003,rng.uniform(.012,.04),rng.uniform(.04,.21),.0004,dust,rng.uniform(-25,25),0)

anchors += ['receiving_shutter_-4.7','receiving_shutter_-0.3','packing_supplies','annex_spares','electrical_cabinet','receiving_cases_0','receiving_cases_1','receiving_cases_2']
# Report inputs are persisted separately from the review report, which follows inspection.
summary=dict(mesh_objects=sum(o.type=='MESH' for o in s.objects),objects=len(s.objects),anchors=anchors,
 materials=['Concrete036','Bricks108B','CorrugatedSteel009','Planks021','Metal061B'],
 hdri='urban_street_01',bounds=[-6.55,-5.35,6.55,7.55])
(ROOT/'plancheck').mkdir(exist_ok=True)
(ROOT/'plancheck'/'warehouse_racks_build.json').write_text(json.dumps(summary,indent=2))
finish(ROOT/'out'/'warehouse_racks.blend',anchors,[-6.55,-5.35,6.55,7.55],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'warehouse_racks',[
 ((-3.75,-3.7,1.5),(-.2,3.0,2.3)),
 ((.25,5.6,1.5),(-2.4,-3.5,2.0)),
 ((2.45,-3.85,1.5),(-2.8,-5.85,1.4)),
 ((5.55,2.8,1.5),(5.6,7.4,1.25)),
 ((-.05,-1.6,1.5),(-1.75,-1.3,1.55)),
 ((3.7,-4.0,1.5),(5.65,-4.3,.8)),
 ((3.67,5.65,1.5),(-3.5,6.7,1.4)),
 ((3.67,3.45,1.5),(3.2,-3.8,2.0)),
 ],samples=48,threads=16)
