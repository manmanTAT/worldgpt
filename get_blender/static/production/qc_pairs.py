"""Check finished pairs. Wrong-size renders go back in the render queue; other failures move to renders_rejected/ and are listed in logs/qc_bad.txt. usage: blender -b --python qc_pairs.py"""
import sys;sys.path.insert(0,'/home/nvme01/gjl/anchor81_3500_v2511/project/.pretraining_deps')
import shutil
from pathlib import Path
import numpy as np
from PIL import Image
P=Path('/home/nvme03/gjl/world_pilot_20261101');R=P/'renders';X=P/'renders_rejected';X.mkdir(exist_ok=True);OK=P/'logs/qc_ok.txt';OK.touch();seen=set(OK.read_text().split());ok=bad=req=0
def wrong_size(d):
 for t in 'AB':
  for k in ('color','white'):
   for f in (1,41,81):
    p=d/t/f'render_{t}_{k}/{f:04d}.png'
    if p.exists() and Image.open(p).size!=(576,320):return True
 return False
def requeue(d):
 for t in 'AB':
  for k in ('color','white'):
   shutil.rmtree(d/t/f'render_{t}_{k}',ignore_errors=True);(d/t/f'{t}_{k}.mp4').unlink(missing_ok=True)
 (d/'render_timing.json').unlink(missing_ok=True);(d/'fail_count.txt').unlink(missing_ok=True)
def why(d):
 for t in 'AB':
  for k in ('color','white'):
   if len(list((d/t/f'render_{t}_{k}').glob('*.png')))!=81:return f'{t} {k} frames'
   if not (d/t/f'{t}_{k}.mp4').is_file():return f'{t} {k} mp4'
 if (d/'A/render_A_color/0001.png').read_bytes()!=(d/'B/render_B_color/0001.png').read_bytes():return 'first frame differs'
 for t in 'AB':
  for f in (1,41,81):
   a=np.asarray(Image.open(d/t/f'render_{t}_color/{f:04d}.png').convert('RGB')).astype(np.int16)
   if ((a[...,0]>220)&(a[...,1]<50)&(a[...,2]>220)).mean()>.001:return f'missing texture {t}{f}'
   m=a.mean()
   if m<18 or m>225:return f'exposure {m:.0f} {t}{f}'
 return None
keep=set()
with open(P/'logs/qc_bad.txt','a') as bad_f:
 for d in sorted(R.iterdir()):
  if not (d/'render_timing.json').exists():continue
  if wrong_size(d):requeue(d);req+=1;continue
  if d.name in seen:keep.add(d.name);continue
  if not (d/'B/B_white.mp4').exists():continue
  w=why(d)
  if w:bad_f.write(f'{d.name} {w}\n');shutil.rmtree(X/d.name,ignore_errors=True);shutil.move(str(d),str(X/d.name));bad+=1
  else:keep.add(d.name);ok+=1
T=OK.with_suffix('.tmp');T.write_text(''.join(n+'\n' for n in sorted(keep)));T.replace(OK)
print('QC new_ok',ok,'rejected',bad,'requeued_wrong_size',req,'total_ok',len(keep),flush=True)
