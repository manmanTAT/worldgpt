"""An enclosed residents' brick courtyard with an everyday gardening corner."""
import sys, math, random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
from pilot_lib import *
s=reset();rng=random.Random(421);s.view_settings.exposure=.65
s.render.threads_mode='FIXED';s.render.threads=16;s.cycles.device='CPU'
bpy.context.preferences.filepaths.save_version=0
brick=pbr('Bricks105',2.1,tint=(.73,.52,.40));brick2=pbr('Bricks105',2.2,tint=(.77,.70,.56))
for mat in (brick,brick2):
 mp=next(n for n in mat.node_tree.nodes if n.type=='MAPPING');mp.inputs['Scale'].default_value[2]*=2
stone=pbr('Concrete034',1.8,tint=(.68,.66,.59));soil=pbr('Ground110',1.5,tint=(.43,.38,.29))
wood=pbr('Planks023A',2.,tint=(.41,.48,.34));oldwood=pbr('Wood049',1.8,tint=(.46,.38,.26))
cream=flat('old cream paint',(.55,.55,.43),.82);iron=flat('oxidised iron',(.065,.079,.067),.78,.35)
dark=pbr('Plaster003',2.,tint=(.11,.12,.10));roof=pbr('CorrugatedSteel009',2.,tint=(.27,.30,.26))
pavers=[pbr('Concrete047A',2.1,tint=(.58+i*.018,.57+i*.017,.51+i*.016),name='paving '+str(i)) for i in range(6)]
box('ground foundation',(-6.3,-.3,-.18),(6.3,11.3,-.035),stone)
for j in range(19):
 for i in range(21):
  x=-6.3+i*.6;y=-.3+j*.6
  box('paving slab', (x+.007,y+.007,-.035),(x+.593,y+.593,0),rng.choice(pavers),.007)
# Real brick fronts. Open framed windows have deep, opaque interior recesses, no glass.
def north_window(x,z,wide=1.3):
 a=x-wide/2;b=x+wide/2
 box('window recess',(a-.08,11.48,z-.05),(b+.08,11.53,z+1.57),dark)
 for xx in (a-.065,b):box('window jamb',(xx,10.78,z-.06),(xx+.065,11.52,z+1.57),cream)
 box('stone window sill',(a-.14,10.67,z-.095),(b+.14,11.54,z),stone,.018)
 box('window lintel',(a-.14,10.76,z+1.52),(b+.14,11.5,z+1.65),stone,.012)
 mullions('north window bars',(a,11.02),(b,11.02),z,z+1.52,cream,2,3,w=.045)
 light('AREA',(x,11.08,z+.75),1,size=(wide,1.5),rot=(90,0,0),portal=True,name='window portal')
for z,h,op in [(0,3.,[(1.,2.4,1.,2.52),(5.7,6.9,0,2.3),(9.,10.4,1.,2.52)]),(3.,3.1,[(1.,2.4,3.65,5.17),(4.3,5.7,3.65,5.17),(7.,8.4,3.65,5.17),(9.7,11.1,3.65,5.17)])]:
 wall('north brick',(-6,11),(6,11),h,.36,brick,op,z0=z)
for x,z in [(-4.3,1),(3.7,1),(-4.3,3.65),(-1,3.65),(1.7,3.65),(4.4,3.65)]:north_window(x,z,1.4)
# West wing window openings and interior pockets.
for z,h in [(0,3),(3,3.1)]:
 ops=[(a,a+1.35,z+1.0,z+2.52) for a in (1.0,4.7,8.2)]
 wall('west brick',(-6,0),(-6,11),h,.36,brick2,ops,z0=z,frame=cream)
 for a,b,zl,zh in ops:
  box('west recess',(-6.6,a-.08,zl-.04),(-6.55,b+.08,zh+.06),dark)
  box('west sill',(-6.62,a-.12,zl-.08),(-5.69,b+.12,zl),stone,.01)
  for yy in (a-.06,b):box('west reveal',(-6.6,yy,zl),(-5.8,yy+.06,zh),cream)
  box('west reveal top',(-6.6,a,zh),(-5.8,b,zh+.08),cream)
  mullions('west bars',(-6,a),(-6,b),zl,zh,cream,2,3,w=.045)
  light('AREA',(-6.05,(a+b)/2,(zl+zh)/2),1,size=(b-a,zh-zl),rot=(90,0,-90),portal=True,name='west window portal')
wall('east enclosure',(6,0),(6,11),2.55,.3,brick)
wall('south enclosure',(-6,0),(6,0),2.55,.3,brick2,[(5.0,6.6,0,2.2)],frame=stone)
for z in (.22,3.03,5.95):
 box('north stringcourse',(-6.15,10.74,z),(6.17,11.25,z+.12),stone,.015)
 box('west stringcourse',(-6.24,-.12,z),(-5.73,11.2,z+.12),stone,.015)
box('east coping',(5.76,-.15,2.55),(6.25,11.2,2.68),stone,.02)
box('south coping',(-6.2,-.25,2.55),(6.2,.25,2.68),stone,.02)
for x in (-5.7,2.65,5.65):
 box('north drain pipe',(x,10.68,.08),(x+.075,10.77,6.13),iron,.025)
 for z in (.5,2.4,4.5):box('pipe bracket',(x-.04,10.65,z),(x+.115,10.84,z+.035),iron)
# Boarded doors are distinct eye-level revisit surfaces.
def door(name,x,y,w,h,mat):
 for i in range(10):
  a=x-w/2+i*w/10
  box(name+' board',(a+.003,y-.04,.025),(a+w/10-.003,y+.04,h),mat,.007)
 for z in (.32,h-.32):box(name+' strap',(x-w/2+.06,y-.065,z),(x+w/2-.06,y-.04,z+.05),iron,.004)
 box(name+' latch',(x+w*.3,y-.10,1.05),(x+w*.3+.06,y-.045,1.19),iron,.008)
door('north service door',.3,10.98,1.2,2.28,wood)
door('south garden gate',-.2,.02,1.6,2.18,oldwood)
# Shed projects into the courtyard, enclosing the working nook.
box('shed plinth',(2.85,8.,0),(5.8,10.75,.09),stone)
box('shed side',(2.85,8.,.09),(2.97,10.75,2.48),wood)
box('shed back',(2.85,10.62,.09),(5.8,10.75,2.48),wood)
box('shed right',(5.67,8.,.09),(5.8,10.75,2.48),wood)
wall('shed front',(2.85,8.04),(5.8,8.04),2.39,.14,wood,[(.23,1.28,.09,2.18)],z0=.09,frame=oldwood)
door('shed door',3.605,7.98,1.04,2.16,wood)
box('shed roof',(2.66,7.78,2.48),(5.99,10.91,2.60),roof,.014)
for x in (2.88,5.7):box('shed corner trim',(x-.035,7.94,.09),(x+.055,8.13,2.49),oldwood)
# A raised garden bed and timber trellis divide the two sides of the loop.
def bed(name,x,y,w,d,h):
 for a,b in [((x-w/2,y-d/2,0),(x+w/2,y-d/2+.14,h)),((x-w/2,y+d/2-.14,0),(x+w/2,y+d/2,h)),((x-w/2,y-d/2+.14,0),(x-w/2+.14,y+d/2-.14,h)),((x+w/2-.14,y-d/2+.14,0),(x+w/2,y+d/2-.14,h))]:box(name,a,b,brick2,.012)
 box(name+' soil',(x-w/2+.14,y-d/2+.14,.02),(x+w/2-.14,y+d/2-.14,h-.07),soil)
 for yy in (y-d/2-.025,y+d/2-.16):box(name+' coping',(x-w/2-.025,yy,h),(x+w/2+.025,yy+.185,h+.045),stone,.009)
 for xx in (x-w/2-.025,x+w/2-.16):box(name+' coping',(xx,y-d/2+.16,h),(xx+.185,y+d/2-.16,h+.045),stone,.009)
for x,y,w,d in [(-4.55,1.75,2.15,2.35),(-4.55,9.25,2.15,2.45),(4.55,1.8,2.15,2.35)]:
 bed('corner planting',x,y,w,d,.32)
 place('tree_small_02',x,y,z=.25,scale=.72,yaw=rng.uniform(-14,14),name='corner tree')
 for dx,dy in [(-.55,.42),(.53,-.5)]:place('didelta_spinosa',x+dx,y+dy,z=.25,only=['small'],scale=.95,yaw=rng.uniform(0,360),name='shade shrub')
bed('central raised bed',-.1,6.2,2.7,1.1,.58)
for x in (-1.28,1.08):box('trellis post',(x-.05,6.45,0),(x+.05,6.55,1.95),oldwood,.012)
for i in range(12):
 x=-1.28+i*2.36/11
 box('trellis vertical',(x-.025,6.48,.61),(x+.025,6.53,1.89),wood,.006)
for z in (.75,1.02,1.29,1.56,1.83):box('trellis crossbar',(-1.32,6.44,z),(1.12,6.49,z+.045),oldwood,.005)
for i,x in enumerate((-.94,-.1,.72)):
 place('didelta_spinosa',x,6.12,z=.51,only=['small'],scale=1.0,yaw=rng.uniform(-30,30),name='bed shrubs')
# Benches and a small, slightly irregular bistro grouping.
place('painted_wooden_sofa',-5.12,5.45,yaw=90,scale=.83,name='west garden bench')
place('painted_wooden_bench',-1.9,10.18,scale=1.25,name='north garden bench')
place('outdoor_table_chair_set_01',2.5,3.65,yaw=-13,name='bistro seating')
# Table height is measured from the selected table part, not the whole catalogue.
from pilot_lib import _load,_bbox
ob=[o for o in _load('outdoor_table_chair_set_01')['objs'] if o.name=='outdoor_table_chair_set_01_table'];lo,hi=_bbox(ob)
place('potted_plant_04',2.5,3.65,z=hi.z-lo.z,scale=.8,name='table succulent')
for x,y,yaw in [(-3.1,7.95,-7),(1.35,10.14,4),(5.25,5.55,90)]:
 place('planter_box_03',x,y,yaw=yaw,name='tall planter')
 # Tall trough has a planted surface just below its upper rim.
 # A shallow soil mesh follows the trough rotation, with applied world coordinates.
 o=box('trough soil',(-.36,-.23,0),(.36,.23,.035),soil)
 R=Matrix.Translation((x,y,.77))@Matrix.Rotation(math.radians(yaw),4,'Z')
 o.data.transform(R)
 place('didelta_spinosa',x,y,z=.79,only=['small'],scale=.85,yaw=rng.uniform(0,360),name='planter foliage')
place('WoodenTable_03',4.83,7.49,name='potting bench')
wt=top('WoodenTable_03')
for a,x,y,yaw in [('planter_pot_clay',4.48,7.48,12),('seeding_tray_01',4.95,7.51,2),('garden_gloves_01',5.21,7.42,-18),('trowel_01',4.78,7.27,-70)]:place(a,x,y,z=wt,yaw=yaw,name='potting tools')
place('watering_can_metal_01',5.2,6.92,scale=1.4,yaw=35,name='watering can')
place('rusted_spade_01',2.99,7.72,yaw=-8,name='spade')
place('wooden_broom',5.58,7.63,yaw=8,name='broom')
place('garden_hose_wall_mounted_01',2.74,9.25,z=.63,yaw=-90,name='hose reel')
place('wooden_bucket_01',2.47,8.57,name='garden bucket')
place('wooden_ladder_02',1.85,9.2,yaw=-15,scale=.85,name='garden stepladder')
place('planter_pot_clay',4.48,7.5,z=0,scale=1.2,name='spare pot')
place('planter_pot_clay',4.72,6.93,z=0,yaw=12,name='spare pot')
place('potted_plant_02',2.32,8.03,scale=.8,name='potting corner plant')
place('planter_pot_clay',5.43,6.72,scale=.82,yaw=27,name='spare pot')
place('seeding_tray_01',5.0,7.4,z=0,yaw=9,name='stored seed tray')
# Fixtures contain small opaque luminous faces.
for x,y,z in [(.3,10.68,2.65),(4.6,7.84,2.22)]:
 box('lamp bracket',(x-.09,y,z-.1),(x+.09,y+.17,z+.14),iron,.02)
 box('lamp shade',(x-.18,y-.15,z+.12),(x+.18,y+.16,z+.19),iron,.02)
 box('lamp face',(x-.07,y-.08,z-.04),(x+.07,y-.04,z+.12),flat('warm lamp',(.7,.48,.22),emit=(1,.58,.25),strength=3))
 light('POINT',(x,y-.2,z),12,col=(1,.65,.33),size=.12,name='courtyard practical')
# Drain and small weeds along the edges, leaving walking routes clear.
for i in range(12):box('drain slots',(-.55+i*.05,1.00,.002),(-.525+i*.05,1.4,.008),iron)
for x,y in [(-5.69,3.12),(-5.68,7.3),(5.7,4.0),(1.7,10.72),(-2.8,.26),(.9,.25)]:
 place('shrub_sorrel_01',x,y,z=.002,only=['_a'],scale=1.7,yaw=rng.uniform(0,360),name='paving edge weeds')
world_hdri('kloofendal_48d_partly_cloudy_puresky',1.15,45)
anchors=['north service door','south garden gate','shed door','trellis','west garden bench','north garden bench','tall planter','potting bench','hose reel']
finish(ROOT/'out'/'courtyard_garden.blend',anchors,[-5.65,.45,5.65,10.55],dict(kind='outdoor',floor_max=.12))
preview(ROOT/'previews'/'courtyard_garden',[
 ((-.7,1.7,1.5),(0.,7.7,1.6)),
 ((1.25,9.55,1.5),(-1.4,2.7,1.35)),
 ((-3.1,4.1,1.5),(3.7,7.9,1.45)),
 ((3.2,5.9,1.5),(-4.2,7.5,1.65)),
 ((1.0,7.5,1.5),(4.7,8.1,1.2))],samples=48,threads=16)
