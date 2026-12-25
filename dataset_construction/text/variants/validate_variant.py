import sys,pathlib,json,subprocess,re,hashlib,os
if os.environ.get("WORLDGPT_PYTHON_DEPS"):
 sys.path.insert(0,os.environ["WORLDGPT_PYTHON_DEPS"])
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from paths import FFMPEG
from PIL import Image
import numpy as np
out=pathlib.Path(sys.argv[sys.argv.index('--')+1]);mode=sys.argv[-1];root=out/mode;m=json.loads((root/'metadata.json').read_text())
report={'id':out.name,'mode':mode,'counts':{},'mask_ink_pixels':[],'videos':{},'camera_matches':m['camera_matches_all_passes']};assert report['camera_matches']
for kind in ['grain','mask']+(['white'] if mode=='full' else []):
 files=sorted((root/kind).glob('*.png'));assert [p.stem for p in files]==[f'{f:04d}' for f in m['frames']];report['counts'][kind]=len(files)
 for p in files:
  im=Image.open(p);im.load();assert im.size==(576,320);a=np.asarray(im)
  if kind=='mask':
   assert im.mode=='L';ink=int((a<160).sum());report['mask_ink_pixels'].append(ink);assert 8<=ink<576*320*.4,(p,ink);assert (a>245).mean()>.55
  if kind=='grain':assert not (((a[:,:,0]>230)&(a[:,:,1]<30)&(a[:,:,2]>230)).mean()>.003),'missing texture'
if mode=='full':
 ff=FFMPEG
 for kind in ['grain','white']:
  video=root/(kind+'.mp4');subprocess.run([ff,'-y','-v','error','-framerate','16','-start_number','1','-i',str(root/kind/'%04d.png'),'-frames:v','81','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],check=True)
  proc=subprocess.run([ff,'-v','info','-i',str(video),'-vf','showinfo','-vsync','0','-f','rawvideo','-pix_fmt','rgb24','pipe:1'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
  assert len(proc.stdout)==81*576*320*3
  pts=[float(x) for x in re.findall(r'\bn:\s*\d+.*?pts_time:([-\d.]+)',proc.stderr.decode())];assert len(pts)==81 and max(abs(t-i/16) for i,t in enumerate(pts))<.0001
  report['videos'][kind]={'frames':81,'fps':16,'resolution':[576,320],'duration':81/16,'decoded_to_eof':True,'sha256':hashlib.sha256(video.read_bytes()).hexdigest()}
primary=[]
build=json.loads((out/'build.json').read_text());primary_id=next((x['id'] for x in build['slots'] if x.get('construction_primary')),'main')
for a in m['annotations']:
 p=next(p for p in a['text'] if p['id']==primary_id);q=np.asarray(p['quad_pixels']);x0,y0=np.floor(q.min(axis=0)).astype(int);x1,y1=np.ceil(q.max(axis=0)).astype(int)
 mask=np.asarray(Image.open(root/'mask'/f"{a['frame']:04d}.png"));crop=mask[max(0,y0):min(320,y1),max(0,x0):min(576,x1)]
 ink=int((crop<160).sum());assert ink>=300,('Primary lettering missing or too sparse',a['frame'],ink)
 primary.append(ink)
report['primary_ink_pixels']=primary
report['readability']=json.loads((out/'build.json').read_text())['readability'];assert report['readability']['passed']
report['passed']=True;(root/'validation.json').write_text(json.dumps(report,indent=2));print('VALIDATED',out.name,mode,flush=True)
