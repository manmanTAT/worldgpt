"""Pilot scene 2: a brick machine hall with storage aisles, high windows and fluorescent light."""
import sys,math,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from pilot_lib import *
OUT=sys.argv[sys.argv.index('--')+1];s=reset();H_=5.2;T_=.3;rng=random.Random(5);s.view_settings.exposure=.45
floor=pbr('Concrete048',3.5,tint=(.8,.78,.74));brick=pbr('Bricks113A',2.4);roof=pbr('CorrugatedSteel009',2.,tint=(.5,.5,.5));steel=flat('steel',(.14,.15,.16),.5,.9);paint=pbr('PaintedPlaster016',2.5,tint=(.42,.5,.44));rust=pbr('Metal063',1.5)
box('floor',(-8,-5,-.1),(8,5,0),floor);box('roof',(-8.3,-5.3,H_),(8.3,5.3,H_+.1),roof)
wz=(3.0,4.6)
wall('n',(-8,5),(8,5),H_,T_,brick,[(1.2,3.8,*wz),(5.2,7.8,*wz),(9.2,11.8,*wz),(13.2,15.0,*wz)],frame=steel);wall('s',(-8,-5),(8,-5),H_,T_,brick,[(1.2,3.8,*wz),(5.2,7.8,*wz),(9.2,11.8,*wz),(12.8,15.2,.0,3.4)],frame=steel);wall('w',(-8,-5),(-8,5),H_,T_,brick,[(3.4,6.6,*wz)],frame=steel);wall('e',(8,-5),(8,5),H_,T_,brick)
for sy,xs in ((5,((-6.8,-4.2),(-2.8,-.2),(1.2,3.8),(5.2,7.0))),(-5,((-6.8,-4.2),(-2.8,-.2),(1.2,3.8)))):
 for i,(a,b) in enumerate(xs):mullions(f'mw{sy}_{i}',(a,sy),(b,sy),wz[0],wz[1],steel,4,2);light('AREA',((a+b)/2,sy-.16*(1 if sy>0 else -1),3.8),1,size=(b-a,1.6),rot=(90 if sy<0 else -90,0,0),portal=True,name='portal')
box('dado_n',(-7.84,4.84,0),(7.84,4.86,1.4),paint);box('dado_e',(7.84,-4.84,0),(7.86,4.84,1.4),paint);box('dado_w',(-7.86,-4.84,0),(-7.84,4.84,1.4),paint);box('dado_s',(-7.84,-4.86,0),(4.76,-4.84,1.4),paint)
# roof trusses and a painted floor line
for x in range(-6,7,3):box(f'truss{x}',(x-.09,-4.9,H_-.42),(x+.09,4.9,H_-.14),steel);box(f'col_n{x}',(x-.11,4.62,0),(x+.11,4.85,H_-.14),steel);box(f'col_s{x}',(x-.11,-4.85,0),(x+.11,-4.62,H_-.14),steel)
line=flat('floorpaint',(.55,.42,.06),.6)
for x0,x1,y0,y1 in ((-7.6,4.7,-1.58,-1.5),(-7.6,4.7,1.5,1.58)):box('line',(x0,y0,0),(x1,y1,.004),line)
world_hdri('kloofendal_48d_partly_cloudy_puresky',3.0,70)
# storage racks along the north wall and an island row
for x in (-6.6,-5.5,-4.4,-3.3,-1.6,-.5):place('steel_frame_shelves_01',x,4.34,name='rack')
for x in (2.2,3.3,4.4):place('steel_frame_shelves_01',x,4.34,name='rack2')
for y in (-3.85,-2.75,3.0,4.1):place('steel_frame_shelves_01',7.45,y,yaw=-90,name='erack')
items=('cardboard_box_01','plastic_crate_01','plastic_crate_03','metal_toolbox','propane_tank','wooden_crate_01')
RK=[(x,4.34,0) for x in (-6.6,-5.5,-4.4,-3.3,-1.6,-.5,2.2,3.3,4.4)]+[(7.45,y,-90) for y in (-3.85,-2.75,3.0,4.1)]
for x,y,yw in RK:
 for lv in shelf_levels(x,y,2.3):
  k=rng.randint(1,2)
  for i in range(k):
   a=rng.choice(items);sc=min(1.,.42/max(size(a).y,.01),.34/max(size(a).z,.01));o=(i-(k-1)/2)*.48;r=math.radians(yw);place(a,x+o*math.cos(r),y+o*math.sin(r),z=lv,yaw=yw+rng.uniform(-8,8),scale=sc,name='stock')
# workbenches
for x,y,yw in ((-6.7,.1,-90),(-2.5,-4.2,0),(.6,-4.2,0)):
 place('WoodenTable_03',x,y,yaw=yw,name='bench');t_=top('WoodenTable_03');dx=math.cos(math.radians(yw));dy=math.sin(math.radians(yw))
 place('metal_toolbox',x-.35*dx,y-.35*dy,z=t_,yaw=yw+12,name='tbox');place('bench_vice_01',x+.4*dx,y+.4*dy,z=t_,yaw=yw,only=['bench_vice'],name='vice')
place('drill_press_01',-6.7,1.3,z=0,name='drill',yaw=90);place('old_drill_press',-6.7,-1.3,yaw=90,name='drill2');place('metal_tool_chest',-.4,.0,yaw=25,skip=['hinge'],name='chest')
place('metal_office_desk',5.9,-1.0,yaw=90,name='desk');place('tool_cart',3.25,-1.1,yaw=-15,name='tcart');place('industrial_storage_cart',1.3,1.35,yaw=75,name='scart')
for x,y in ((-1.8,-.6),(-1.45,-1.05),(-1.05,-.5)):place('Barrel_01' if x<-1.5 else 'Barrel_02',x,y,yaw=rng.uniform(0,360),name='barrel')
place('Barrel_02',7.3,.3,name='barrel');place('Barrel_01',7.25,.95,name='barrel');place('propane_tank',7.35,-1.1,name='ptank');place('propane_tank',7.05,-1.5,name='ptank')
for x,y,z in ((6.6,1.9,0),(6.6,1.9,.34),(6.15,1.8,0)):place('cardboard_box_01',x,y,z=z,yaw=rng.uniform(-14,14),name='boxes')
for x,y in ((-3.6,-3.9),(-4.3,-3.9),(-4.0,-3.2)):place('wooden_crate_01',x,y,yaw=rng.uniform(-20,20),name='crates')
place('hand_truck',-5.1,-3.7,yaw=35,name='truck');place('wooden_ladder',-6.8,3.0,yaw=90,name='ladder') if False else None;place('ladder_sectioned_01',-.05,4.5,yaw=4,name='ladder');place('portable_generator',3.0,2.1,yaw=120,name='gen');place('old_tyre',-5.75,-1.9,yaw=70,name='tyre');place('korean_fire_extinguisher_01',.5,4.63,name='ext');place('power_box_01',7.8,1.8,z=1.1,yaw=-90,name='power');place('power_box_01',-1.0,-4.8,z=1.1,yaw=180,name='power')
for x in (-5.5,-1.5,2.5,6.0):
 for y in (-1.9,1.9):
  place('hanging_industrial_lamp',x,y,z=H_-.14-top('hanging_industrial_lamp'),name='hlamp');light('POINT',(x,y,H_-1.45),85,col=(1,.96,.88),size=.18)
finish(ROOT/'scenes'/'workshop.blend',['rack','rack2','erack','chest','scart','tcart','desk','bench','crates','boxes','drill','barrel'],[-7.7,-4.6,7.7,4.5],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'workshop',[((-3,-1,1.5),(5,3,1.3)),((5,1,1.55),(-5,-1,1.2)),((-5,-2.5,1.5),(-1,3,1.5)),((2.5,-2.5,1.5),(7.5,0,1.3))])
