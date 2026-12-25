"""Pilot scene 3: an urban back street between brick apartment and factory fronts, closed at both ends by more buildings."""
import sys,math,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from pilot_lib import *
OUT=sys.argv[sys.argv.index('--')+1];s=reset();rng=random.Random(3);s.view_settings.exposure=.05
APT,FAC='modular_urban_apartments_facade','modular_factory_facade';L=33.;WD=10.;walk=1.9
road=pbr('Asphalt033',5.);pave=pbr('Concrete047A',2.4,tint=(.86,.84,.8));curb=pbr('Concrete034',1.5,tint=(.7,.7,.68));bk=pbr('Bricks106A',2.4,tint=(.35,.3,.28))
box('road',(-5,-WD-5,-.2),(L+5,5,0),road);box('walk_n',(-5,-walk,0),(L+5,5,.12),pave);box('walk_s',(-5,-WD-5,0),(L+5,-WD+walk,.12),pave);box('walk_w',(-5,-WD-5,0),(1.7,5,.12),pave);box('walk_e',(L-1.7,-WD-5,0),(L+5,5,.12),pave);box('curb_n',(1.7,-walk-.14,0),(L-1.7,-walk,.13),curb);box('curb_s',(1.7,-WD+walk,0),(L-1.7,-WD+walk+.14,.13),curb)
A1=[('door_centered_large_01','window_centered_large'),('door_centered_small_01','window_centered_small'),('door_centered_small_02','window_centered_double'),('door_centered_large_01','window_centered_large'),('door_offset_small_01','window_offset_small'),('door_centered_small_01','window_centered_double')]
B1=[('door_garage_double_01','window_tall_large'),('door_centered_small_01','window_centered_medium'),('door_garage_door_01','window_tall_small'),('door_recessed_large_01','window_centered_large'),('door_centered_large_01','window_centered_double')]
# north row faces -Y, south row faces +Y; west and east rows close the street. The kit runs along +X before rotation.
n1=facade(APT,0,0,0,A1,'n1',back=bk);n2=facade(FAC,18,0,0,B1[:3],'n2',back=bk,rows=('01','02','03'));print('north widths',n1,n2,flush=True)
s1=facade(FAC,18,-WD,180,B1[1:],'s1',back=bk,rows=('01','02'));s2=facade(APT,L,-WD,180,A1[:5],'s2',back=bk,rows=('01','02','03'));print('south widths',s1,s2,flush=True)
facade(APT,3,-WD,180,[A1[1]],'s0',back=bk,rows=('01','02'));facade(APT,0,-WD-1,90,A1[:4],'w1',back=bk,rows=('01','02'));facade(FAC,L,1,-90,[B1[1],B1[3],B1[4],B1[1]],'e1',back=bk,rows=('01','02'))
world_hdri('potsdamer_platz',1.5,40)
# street furniture along both pavements
for x in (4.6,13.4):place('exterior_aircon_unit',x,-.22,z=4.75,scale=.6,name='aircon')
place('metal_trash_can',2.6,-.55,z=.12,only=['rust'],name='trash');place('metal_trash_can',24.,-.55,z=.12,skip=['rust'],name='trash');place('utility_box_02',16.7,-.42,z=.12,name='ubox');place('utility_box_01',17.6,-.42,z=.12,name='ubox');place('utility_box_02',6.2,-WD+.42,z=.12,yaw=180,name='ubox')
place('fire_hydrant',6.3,-1.45,z=.12,skip=['aged'],name='hydrant',yaw=rng.uniform(0,360))
for x in (7.5,20.5,29.):place('street_lamp_01',x,-1.55,z=.12,yaw=180,scale=1.35,name='slamp')
for x in (3.,15.,25.):place('street_lamp_01',x,-WD+1.55,z=.12,scale=1.35,name='slamp')
place('covered_car',12.2,-WD+3.2,yaw=88,name='car');place('covered_car',26.,-3.15,yaw=-90,name='car')
place('old_tyre',28.4,-1.05,z=.12,yaw=20,name='tyre');place('planter_box_01',10.3,-.5,z=.12,name='plant');place('shrub_03',10.3,-.5,z=.5,only=['_a_'],name='shrub');place('planter_box_01',30.2,-WD+.55,z=.12,name='plant');place('shrub_03',30.2,-WD+.55,z=.5,only=['_b_'],name='shrub')
place('water_manhole_cover',9.5,-5.2,z=.001,name='manhole');place('water_manhole_cover',22.,-4.9,z=.001,name='manhole')
for x,y in ((31.,-1.3),(31.6,-.9)):place('Barrel_02',x,y,z=.12,name='barrel')
for x,y,z in ((14.8,-WD+.7,.12),(15.3,-WD+.6,.12),(15.05,-WD+.65,.46)):place('cardboard_box_01',x,y,z=z,yaw=rng.uniform(-20,20),name='boxes')
finish(ROOT/'scenes'/'street.blend',['ubox','trash','car','slamp','boxes','barrel','plant','hydrant'],[.8,-WD+.5,L-.8,-.5],dict(kind='street',floor_max=.2))
preview(ROOT/'previews'/'street',[((3,-5,1.55),(25,-2.5,3.5)),((28,-6,1.55),(10,-4,3.5)),((16,-3.5,1.55),(16,-WD,4.)),((16,-6.5,1.55),(20,0,4.))])
