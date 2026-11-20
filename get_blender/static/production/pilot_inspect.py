import sys,re,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from pilot_lib import *
from pilot_lib import _load,_world
s=reset()
for a in ('modular_urban_apartments_facade','modular_factory_facade'):
 d=_load(a);print('ASSET',a,len(d['objs']))
 g=collections.Counter(re.sub(r'[._]?\d+(\.\d+)?$','',o.name) for o in d['objs']);print('GROUPS',dict(g))
 for o in d['objs'][:0]:pass
 pts=[]
 for o in d['objs']:
  m=_world(o);bb=[m@Vector(c) for c in o.bound_box];x=[p.x for p in bb];y=[p.y for p in bb];z=[p.z for p in bb];pts.append((o.name,round(min(x),1),round(max(x),1),round(min(y),1),round(max(y),1),round(min(z),1),round(max(z),1)))
 for r in sorted(pts,key=lambda r:(r[3],r[1],r[5]))[:150]:print('OBJ',*r)
 place(a,0,-30 if 'urban' in a else 30,name=a,yaw=0 if 'urban' in a else 180)
world_hdri('canary_wharf',1.2,0);s.view_settings.exposure=.3
preview(ROOT/'previews'/'facades',[((0,-5,8),(0,-30,8)),((0,5,12),(0,30,12))],samples=24)
