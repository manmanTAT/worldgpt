"""Pilot scene 1: two connected rooms, a lounge and a book room, lit by real daylight through windows."""
import sys,math,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from pilot_lib import *
OUT=sys.argv[sys.argv.index('--')+1];s=reset();H_=3.3;T_=.2;rng=random.Random(11);s.view_settings.exposure=.55
floorL=pbr('WoodFloor043',2.2);floorR=pbr('Tiles107',1.6);ceil=pbr('Plaster001',3.,tint=(.92,.91,.88));wallL=pbr('Wallpaper002A',1.1,tint=(.9,.86,.78));wallR=pbr('PaintedPlaster017',2.5,tint=(.78,.84,.74));wains=pbr('Planks037A',1.2,tint=(.42,.3,.2));dark=flat('dark_wood',(.08,.05,.03),.42);rug=pbr('Carpet016',1.6,tint=(.55,.28,.22));rug2=pbr('Fabric086',1.2,tint=(.3,.35,.42))
box('floorL',(-7,0,-.1),(0,6.5,0),floorL);box('floorR',(0,0,-.1),(6,6.5,0),floorR);box('ceiling',(-7.2,-.2,H_),(6.2,6.7,H_+.15),ceil)
win=(.8,2.75)
wall('south',(-7,0),(6,0),H_,T_,wallL,[(1.0,2.9,*win),(4.0,5.9,*win),(8.4,11.2,*win)],frame=dark,base=dark)
wall('north',(-7,6.5),(6,6.5),H_,T_,wallL,base=dark);wall('west',(-7,0),(-7,6.5),H_,T_,wallL,[(2.2,4.2,*win)],frame=dark,base=dark);wall('east',(6,0),(6,6.5),H_,T_,wallR,base=dark)
wall('mid',(0,0),(0,6.5),H_,T_,wallL,[(2.3,4.1,0,2.6)],frame=dark,base=dark)
# the book room is painted, the lounge keeps wallpaper over a wood dado
box('R_n',(0.1,6.375,.14),(5.9,6.4,H_),wallR);box('R_e',(5.875,.1,.14),(5.9,6.4,H_),wallR);box('R_ma',(.1,.1,.14),(.125,2.3,H_),wallR);box('R_mb',(.1,4.1,.14),(.125,6.4,H_),wallR);box('R_mc',(.1,2.3,2.67),(.125,4.1,H_),wallR)
box('R_sa',(.1,.1,.14),(1.33,.125,H_),wallR);box('R_sb',(4.27,.1,.14),(5.9,.125,H_),wallR);box('R_sc',(1.33,.1,2.82),(4.27,.125,H_),wallR);box('R_sd',(1.33,.1,.14),(4.27,.125,.75),wallR)
for a,b,c,d in (((-6.9),(.1),(-6.87),(2.13)),((-6.9),(4.27),(-6.87),(6.4))):box('dado_w',(a,b,.14),(c,d,1.),wains)
box('dado_w2',(-6.9,2.13,.14),(-6.87,4.27,.75),wains);box('dado_n',(-6.9,6.37,.14),(-.1,6.4,1.),wains);box('dado_ma',(-.13,.1,.14),(-.1,2.23,1.),wains);box('dado_mb',(-.13,4.17,.14),(-.1,6.4,1.),wains)
box('dado_sa',(-6.9,.1,.14),(-6.07,.13,1.),wains);box('dado_sb',(-4.03,.1,.14),(-3.07,.13,1.),wains);box('dado_sc',(-1.03,.1,.14),(-.1,.13,1.),wains);box('dado_sd',(-6.07,.1,.14),(-4.03,.13,.75),wains);box('dado_se',(-3.07,.1,.14),(-1.03,.13,.75),wains)
box('dado_cap',(-6.9,6.355,1.),(-.1,6.4,1.04),dark)
for n,a,b in (('w1',-6,-4.1),('w2',-3,-1.1),('w3',1.4,4.2)):mullions(n,(a,0),(b,0),.8,2.75,dark,3,3)
mullions('w4',(-7,2.2),(-7,4.2),.8,2.75,dark,3,3)
world_hdri('canary_wharf',2.6,120)
for x0,x1 in ((-6,-4.1),(-3,-1.1),(1.4,4.2)):light('AREA',((x0+x1)/2,-.03,1.78),1,size=(x1-x0,1.95),rot=(90,0,0),portal=True,name='portal')
light('AREA',(-6.97,3.2,1.78),1,size=(2.0,1.95),rot=(90,0,90),portal=True,name='portal')
# lounge
box('rug_l',(-6.1,3.5,0),(-3.4,6.0,.012),rug);box('rug_r',(1.3,1.8,0),(4.1,4.4,.012),rug2)
place('Sofa_01',-6.2,4.75,yaw=-90,name='sofa');place('throw_pillows_01',-6.2,4.75,z=.45,yaw=-90,name='sofa');place('CoffeeTable_01',-4.75,4.75,yaw=90,scale=.8,name='ctable');ctop=top('CoffeeTable_01',.8)
place('ArmChair_01',-4.85,3.15,yaw=180,name='arm');place('GreenChair_01',-3.45,5.05,yaw=110,name='green');place('side_table_01',-6.45,3.45,name='stable');place('ceramic_vase_01',-6.45,3.45,z=top('side_table_01'),name='vase')
place('painted_wooden_cabinet',-5.75,6.03,name='cabinet');place('ClassicConsole_01',-3.1,6.05,name='console');place('vintage_grandfather_clock_01',-.75,5.85,only=['Body','Hand'],name='gclock');place('ornate_mirror_01',-3.1,6.355,z=1.2,name='mirror')
ct=top('ClassicConsole_01');place('ceramic_vase_01',-3.5,6.05,z=ct,name='vase');place('standing_picture_frame_01',-2.65,6.05,z=ct,name='sframe');place('brass_vase_01',-5.75,6.03,z=top('painted_wooden_cabinet'),scale=.6,name='bvase');book_row(-4.75,4.72,ctop,0,.35,rng);place('potted_plant_04',-4.3,4.8,z=ctop,name='splant')
place('round_wooden_table_01',-2.05,1.35,scale=.8,name='rtable');rt=top('round_wooden_table_01',.8);place('dining_chair_02',-2.95,1.2,yaw=-85,name='dchair');place('dining_chair_02',-1.15,1.45,yaw=80,name='dchair');place('dining_chair_02',-2.1,2.2,yaw=5,name='dchair');place('wine_bottles_01',-2.05,1.35,z=rt,only=['a','b'],scale=.6,name='wine') if False else None;place('ceramic_vase_03',-2.05,1.35,z=rt,name='vase')
place('potted_plant_01',-6.45,.8,name='plant');place('potted_plant_02',-.6,.65,name='plant');place('pachira_aquatica_01',-3.55,.6,only=['_a'],name='plant');place('brass_vase_01',-.5,2.05,name='fvase')
place('Chandelier_01',-4.6,4.3,z=H_-top('Chandelier_01'),name='chand');light('POINT',(-4.6,4.3,H_-.75),70,size=.25)
for a,x,z in (('hanging_picture_frame_01',-1.75,1.35),('hanging_picture_frame_02',-4.5,1.5)):place(a,x,6.385,z=z,name='frame')
place('fancy_picture_frame_01',-6.88,5.3,z=1.5,yaw=90,name='frame');place('fancy_picture_frame_02',-6.88,1.2,z=1.55,yaw=90,name='frame') if False else None;place('hanging_picture_frame_02',-.12,5.2,z=1.5,yaw=-90,name='frame');place('fancy_picture_frame_01',-.12,1.2,z=1.5,yaw=-90,name='frame')
# book room
SH=[]
for y in (1.15,2.65,4.15):place('wooden_bookshelf_worn',5.56,y,yaw=-90,name='bookshelf');SH.append((5.56,y,-90))
for x in (1.0,2.5,4.0):place('wooden_bookshelf_worn',x,6.06,name='nshelf');SH.append((x,6.06,0))
for x,y,yw in SH:fill_shelf(x,y,yw,1.2,2.2,rng,extras=('ceramic_vase_01','ceramic_vase_03','potted_plant_04'))
place('dining_table',2.7,3.1,yaw=90,scale=.82,name='wtable');wt=top('dining_table',.82);book_row(2.55,2.7,wt,90,.4,rng);book_row(2.9,3.55,wt,75,.3,rng);place('ceramic_vase_03',2.7,3.1,z=wt,name='vase');place('standing_picture_frame_01',2.75,3.85,z=wt,name='sframe')
for x,y,yw in ((1.75,2.5,-90),(1.75,3.65,-90),(3.65,2.55,90),(3.65,3.7,90)):place('dining_chair_02',x,y,yaw=yw,name='wchair')
place('CoffeeCart_01',4.35,1.05,yaw=0,scale=.8,name='ccart');place('potted_plant_01',.75,.75,name='plant');place('side_table_01',.65,5.05,name='stable');place('potted_plant_04',.65,5.05,z=top('side_table_01'),name='splant')
for x,y,w in ((2.7,3.1,75),(4.7,4.8,55)):place('modern_ceiling_lamp_01',x,y,z=H_-top('modern_ceiling_lamp_01'),name='clamp');light('POINT',(x,y,H_-.72),w,size=.2)
finish(ROOT/'scenes'/'parlor.blend',['nshelf','bookshelf','cabinet','console','gclock','sofa','ccart','wtable'],[-6.9,.15,5.9,6.35],dict(kind='interior',floor_max=.12))
preview(ROOT/'previews'/'parlor',[((-1.2,3.2,1.55),(-5.5,4.6,1.2)),((1,1,1.55),(5,4.5,1.2)),((-5.5,1.5,1.5),(-1,5.5,1.2)),((4.8,3.9,1.5),(.5,5.8,1.3))])
