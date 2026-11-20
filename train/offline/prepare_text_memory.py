#!/usr/bin/env python3
"""Encode text-edit memories only; all world preparation lives in prepare_world.py."""


import argparse,json,multiprocessing as mp,os,random,shutil,sys
from pathlib import Path


sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from data_paths import ROOT, TEXT_TRAIN as TEXT_ROOT, REPO




EDIT=ROOT/'edit_memory_text'




sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'runtime'))
from pair_wan_runtime_aligned import memory_keep,MEMORY_VALIDITY_SCHEMA


PYTHON_GPUS='0,1,2,3,4,5,6,7'


def discover():
 text=sorted('text_'+p.stem for p in (TEXT_ROOT/'grain').glob('*.mp4'))
 groups={}
 for cid in text:groups.setdefault(cid.split('_')[1],[]).append(cid)
 return [cid for cid in text if len(groups[cid.split('_')[1]])>1]

def destination(identifier):
 return EDIT/(identifier+'.pt')




def video(path):
 import av
 frames=[]
 with av.open(path) as reader:
  for frame in reader.decode(video=0):frames.append(frame.to_image().convert('RGB'))
 if len(frames)!=81 or any(im.size!=(576,320) for im in frames):
  raise ValueError('Video is not 81 frames 576x320: '+str(path))
 return frames


def edit_peer(cid,all_text):
 peers=[q for q in all_text if q!=cid and q.split('_')[1]==cid.split('_')[1]]
 if not peers:raise ValueError('No text variant peer for '+cid)
 return random.Random(cid).choice(peers)


def make_vae():
 import torch
 sys.path.insert(0,str(REPO))
 from diffsynth.pipelines.wan_video import WanVideoPipeline,ModelConfig
 vae=REPO/'models/DiffSynth-Studio/Wan-Series-Converted-Safetensors/Wan2.1_VAE.safetensors'
 return WanVideoPipeline.from_pretrained(torch_dtype=torch.bfloat16,device='cuda',
       model_configs=[ModelConfig(path=str(vae))],tokenizer_config=None)


def has_validity(path):
 if not path.is_file():return False
 import torch
 c=torch.load(path,map_location="cpu",weights_only=True,mmap=True)
 return c.get("memory_validity_schema")==MEMORY_VALIDITY_SCHEMA and isinstance(c.get("memory_keep"),torch.Tensor) and tuple(c["memory_keep"].shape)==(21,20,36) and c["memory_keep"].dtype==torch.bool

def prepare_edit(cid,all_text,pipe):
 import numpy as np,torch
 import torch.nn.functional as F
 from PIL import Image
 stem=cid[len('text_'):]
 cached=torch.load(destination(cid),map_location='cpu',weights_only=True,mmap=True) if destination(cid).is_file() else None
 peer=cached['peer'] if cached is not None else edit_peer(cid,all_text)
 if peer==cid or peer not in all_text or peer.split('_')[1]!=cid.split('_')[1]:raise ValueError('Invalid cached peer: '+cid)
 pstem=peer[len('text_'):]
 arr=lambda frames:torch.as_tensor(np.stack([np.asarray(im,dtype=np.float32) for im in frames]),device='cuda')
 white_peer=arr(video(TEXT_ROOT/'white'/(pstem+'.mp4')))
 white_target=arr(video(TEXT_ROOT/'white'/(stem+'.mp4')))
 # Existing encoded memories are preserved byte-for-byte as tensors.
 changed=((white_peer-white_target).abs().amax(-1)>24).float()[:,None]
 changed=(F.max_pool2d(changed,9,1,4)>0)[:,0]
 keep=memory_keep(~changed)
 dst=destination(cid)
 if dst.is_file():
  cached=torch.load(dst,map_location='cpu',weights_only=True)
  if cached['peer']!=peer:raise ValueError('Cached peer changed: '+cid)
  cached['memory_keep']=keep;cached['memory_validity_schema']=MEMORY_VALIDITY_SCHEMA
  tmp=dst.with_name('.'+dst.stem+'.validity.pending.pt')
  try:torch.save(cached,tmp);tmp.replace(dst)
  finally:tmp.unlink(missing_ok=True)
  print('EDIT_VALIDITY_READY',cid,int(keep.sum()),flush=True)
  return
 color_peer=arr(video(TEXT_ROOT/'grain'/(pstem+'.mp4')))
 rendered=white_target.clone();rendered[~changed]=color_peer[~changed]
 images=[Image.fromarray(frame.clamp(0,255).byte().cpu().numpy()) for frame in rendered]
 with torch.inference_mode():
  encoded=pipe.vae.encode(pipe.preprocess_video(images),device='cuda',tiled=True)[0].to(torch.bfloat16).cpu()
 dst=destination(cid);dst.parent.mkdir(parents=True,exist_ok=True)
 tmp=dst.with_name('.'+dst.stem+'.pending.pt')
 try:
  torch.save(dict(edit=encoded,peer=peer,valid=float((~changed).float().mean()),memory_keep=keep,memory_validity_schema=MEMORY_VALIDITY_SCHEMA),tmp)
  if dst.exists():return
  tmp.replace(dst)
 finally:tmp.unlink(missing_ok=True)
 print('EDIT_READY',cid,'peer',peer,flush=True)


def worker(gpu,jobs,all_text):
 os.environ['CUDA_VISIBLE_DEVICES']=gpu
 os.environ['TOKENIZERS_PARALLELISM']='false'
 os.environ['DIFFSYNTH_SKIP_DOWNLOAD']='True'
 import torch
 torch.set_num_threads(2)
 if torch.cuda.device_count()!=1:raise RuntimeError('GPU '+gpu+' not available')
 pipe=None
 while True:
  identifier=jobs.get()
  if identifier is None:break
  try:
   if has_validity(destination(identifier)):continue
   if not destination(identifier).is_file() and pipe is None:pipe=make_vae()
   prepare_edit(identifier,all_text,pipe)
  except Exception as error:print('EDIT_FAILED',identifier,repr(error),flush=True)
 print('GPU_DONE',gpu,flush=True)

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--ids',help='comma-separated text IDs')
 parser.add_argument('--gpus',default=PYTHON_GPUS)
 parser.add_argument('--dry-run',action='store_true')
 args=parser.parse_args()
 ids=discover()
 if args.ids:
  requested=list(dict.fromkeys(args.ids.split(',')))
  if any(x not in ids for x in requested):parser.error('requested ID has no eligible text variant')
  ids=requested
 pending=[x for x in ids if not has_validity(destination(x))]
 gpus=[x.strip() for x in args.gpus.split(',')]
 if not gpus or len(set(gpus))!=len(gpus) or any(not x.isdecimal() for x in gpus):
  parser.error('--gpus must be distinct GPU indices')
 print('TEXT_EDIT total',len(ids),'pending',len(pending),'gpus',','.join(gpus),flush=True)
 if args.dry_run or not pending:return
 all_text=discover()
 ctx=mp.get_context('spawn');jobs=ctx.Queue()
 gpus=gpus[:len(pending)]
 for x in pending:jobs.put(x)
 for _ in gpus:jobs.put(None)
 procs=[ctx.Process(target=worker,args=(gpu,jobs,all_text)) for gpu in gpus]
 for p in procs:p.start()
 for p in procs:p.join()
 missing=[x for x in ids if not has_validity(destination(x))]
 print('TEXT_EDIT_DONE ready',len(ids)-len(missing),'missing',len(missing),flush=True)
 if missing or any(p.exitcode!=0 for p in procs):raise SystemExit(1)

if __name__=='__main__':main()
