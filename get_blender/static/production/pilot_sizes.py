import sys,json,glob,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from pilot_lib import *
from pilot_lib import _load
reset();out={}
for d in sorted(glob.glob(str(AS/'ph'/'models'/'*'))):
 a=os.path.basename(d)
 try:
  x=size(a);o=_load(a)['objs'];out[a]=dict(size=[round(v,2) for v in x],n=len(o),names=[q.name for q in o][:40] if len(o)>6 else None)
 except Exception as e:out[a]=dict(err=str(e))
 print('SZ',a,json.dumps(out[a]),flush=True)
json.dump(out,open(ROOT/'scenes'/'model_sizes.json','w'),indent=0)
