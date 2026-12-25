#!/usr/bin/env python3
"""All numerical evaluation and report writing; used by eval.py."""
import os,json,math,re,argparse,traceback,queue,multiprocessing as mp
from pathlib import Path
import numpy as np
from PIL import Image
import av
OUT=None
_ocr=None
dis=None
FRAMES=[8,24,40,56,72]
WORLD_DEFINITION="WorldGPT v1 bench metrics on exact geometric correspondences (no optical flow).\nrevisit : B frame j vs earlier B frame (B_to_B, revisit_valid: seen, absent >= 8 frames, back)\nrevisit_unseen_ref : subset whose surface is not visible in the reference (B frame 0)\ncross   : B frame j vs A frame (A_to_B): does the later visit agree with the first visit?\nsharp   : mean Laplacian variance / that of the GT render (1.0 = as sharp as GT)\nAll errors are MAE in 0-255 on bilinearly sampled source pixels. 'gt' rows apply\nthe same metric to the GT renders: the floor set by view-dependent shading."
CLIP_DEFINITION='Text / hand precision metrics.\nregion_mae / region_psnr : error vs the GT render inside the structure mask (all 81 frames)\ntext_cer / text_exact    : OCR of the generated sign crop vs OCR of the GT crop, on 5 frames;\n                           crop = GT text-mask bbox (+4 px), upscaled 3x; frames with no GT\n                           OCR reading are skipped (the GT itself is unreadable there).'

def load(folder):
 files=sorted(Path(folder).glob('*.png'));assert len(files)==81,(folder,len(files))
 return np.stack([np.asarray(Image.open(p).convert('RGB'),dtype=np.float32) for p in files])

def bilinear(img,xy):
 H,W=img.shape[:2];x=np.clip(xy[:,0],0,W-1);y=np.clip(xy[:,1],0,H-1)
 x0=np.floor(x).astype(int);y0=np.floor(y).astype(int);x1=np.minimum(x0+1,W-1);y1=np.minimum(y0+1,H-1)
 fx=(x-x0)[:,None];fy=(y-y0)[:,None]
 return (img[y0,x0]*(1-fx)*(1-fy)+img[y0,x1]*fx*(1-fy)+img[y1,x0]*(1-fx)*fy+img[y1,x1]*fx*fy)

def relation(path):
 with np.load(path,allow_pickle=False) as d:
  r=dict(ptr=d['frame_ptr'],flat=d['target_flat_index'].astype(np.int64),src=d['source_index'].astype(np.int64),xy=d['source_xy'].astype(np.float32))
  if 'revisit_valid' in d.files:r['revisit']=d['revisit_valid'].astype(bool)
 return r

def mae(target,source,r,select=None):
 """Vectorised on GPU when available (same result as mae_cpu, ~1000x faster)."""
 import torch
 if not torch.cuda.is_available():return mae_cpu(target,source,r,select)
 dev='cuda';T=torch.as_tensor(target,device=dev);S=T if source is target else torch.as_tensor(source,device=dev)
 ptr=torch.as_tensor(r['ptr'],device=dev);N=int(ptr[-1])
 j=torch.repeat_interleave(torch.arange(len(ptr)-1,device=dev),ptr[1:]-ptr[:-1])
 keep=torch.ones(N,dtype=torch.bool,device=dev) if select is None else torch.as_tensor(select,device=dev)
 if not bool(keep.any()):return 0.,0
 j=j[keep];flat=torch.as_tensor(r['flat'],device=dev)[keep];src=torch.as_tensor(r['src'],device=dev)[keep]
 xy=torch.as_tensor(r['xy'],device=dev)[keep];H,W=S.shape[1:3]
 cur=T.reshape(T.shape[0],-1,3)[j,flat]
 x=xy[:,0].clamp(0,W-1);y=xy[:,1].clamp(0,H-1);x0=x.floor().long();y0=y.floor().long()
 x1=(x0+1).clamp(max=W-1);y1=(y0+1).clamp(max=H-1);fx=(x-x0)[:,None];fy=(y-y0)[:,None]
 val=S[src,y0,x0]*(1-fx)*(1-fy)+S[src,y0,x1]*fx*(1-fy)+S[src,y1,x0]*(1-fx)*fy+S[src,y1,x1]*fx*fy
 return float((cur-val).abs().mean(1).mean()),int(len(j))

def mae_cpu(target,source,r,select=None):
 W=target.shape[2];tot=0.;n=0
 for j in range(target.shape[0]):
  lo,hi=int(r['ptr'][j]),int(r['ptr'][j+1])
  if hi<=lo:continue
  idx=np.arange(lo,hi)
  if select is not None:idx=idx[select[lo:hi]]
  if not len(idx):continue
  flat=r['flat'][idx];cur=target[j].reshape(-1,3)[flat]
  for s in np.unique(r['src'][idx]):
   m=r['src'][idx]==s
   tot+=float(np.abs(cur[m]-bilinear(source[s],r['xy'][idx][m])).mean(1).sum());n+=int(m.sum())
 return tot/max(n,1),n

def sharp(v):
 g=v.mean(-1);lap=g[:,1:-1,1:-1]*4-g[:,:-2,1:-1]-g[:,2:,1:-1]-g[:,1:-1,:-2]-g[:,1:-1,2:]
 return float(lap.reshape(len(g),-1).var(1).mean())

def gt(path):
 with av.open(str(path)) as c:return np.stack([np.asarray(f.to_image().convert('RGB'),dtype=np.float32) for f in c.decode(video=0)])

def gen(folder):return np.stack([np.asarray(Image.open(p).convert('RGB'),dtype=np.float32) for p in sorted(Path(folder).glob('*.png'))])

def mask(folder):return np.stack([np.asarray(Image.open(Path(folder)/f'{i:04d}.png').convert('L'))<128 for i in range(1,82)])

def norm(s):return ''.join(re.findall(r'[一-鿿A-Za-z0-9]',s)).upper()

def edit(a,b):
 prev=list(range(len(b)+1))
 for i,x in enumerate(a,1):
  cur=[i]
  for j,y in enumerate(b,1):cur.append(min(cur[-1]+1,prev[j]+1,prev[j-1]+(x!=y)))
  prev=cur
 return prev[-1]

def ocr(img):
 global _ocr
 if _ocr is None:
  from rapidocr_onnxruntime import RapidOCR;_ocr=RapidOCR(intra_op_num_threads=8,inter_op_num_threads=1)
 im=Image.fromarray(img.astype(np.uint8));im=im.resize((im.width*3,im.height*3),Image.Resampling.BICUBIC)
 res,_=_ocr(np.asarray(im)[:,:,::-1].copy());return norm(''.join(r[1] for r in (res or [])))

def clip(c,tags):
 G=gt(c['grain']);M=mask(c['mask']);row=dict(id=c['id'],category=c['category'],mask_fraction=float(M.mean()))
 cache=OUT/'_gt_ocr'/(c['id']+'.json');gtext=json.loads(cache.read_text()) if cache.exists() else {}
 boxes={}
 for f in FRAMES:
  ys,xs=np.where(M[f])
  if len(ys):boxes[f]=(max(0,xs.min()-4),max(0,ys.min()-4),min(576,xs.max()+5),min(320,ys.max()+5))
 if c['category']=='text':
  for f,(x0,y0,x1,y1) in boxes.items():
   if str(f) not in gtext:gtext[str(f)]=ocr(G[f,y0:y1,x0:x1])
  cache.parent.mkdir(exist_ok=True);cache.write_text(json.dumps(gtext))
 for t in tags:
  d=OUT/t/c['id']
  if not (d/'meta.json').exists():continue
  X=gen(d/'frames');err=np.abs(X-G).mean(-1)[M];mse=((X-G)**2).mean(-1)[M]
  r=dict(region_mae=float(err.mean()) if len(err) else None,region_psnr=float(10*np.log10(255**2/max(mse.mean(),1e-6))) if len(mse) else None)
  if c['category']=='text':
   cers=[];ex=[]
   for f,(x0,y0,x1,y1) in boxes.items():
    ref=gtext[str(f)]
    if not ref:continue
    hyp=ocr(X[f,y0:y1,x0:x1]);cers.append(min(1.,edit(hyp,ref)/len(ref)));ex.append(hyp==ref)
   r.update(text_cer=float(np.mean(cers)) if cers else None,text_exact=float(np.mean(ex)) if ex else None,ocr_frames=len(cers))
  row[t]=r
 return row

def stats(G,geo,valid):
 e_all=[];e_tex=[]
 for k in range(80):
  fl=dis.calc(G[k],G[k+1],None);gx=cv2.Sobel(G[k],cv2.CV_32F,1,0);gy=cv2.Sobel(G[k],cv2.CV_32F,0,1)
  tex=cv2.blur(np.hypot(gx,gy),(7,7))>20
  m=valid[k].copy();m[:,:6]=False;m[:,-6:]=False
  e=np.linalg.norm(fl-geo[k].astype(np.float32),axis=-1)
  e_all.append(e[m]);e_tex.append(e[m&tex])
 a=np.concatenate(e_all);t=np.concatenate(e_tex)
 return dict(epe=float(a.mean()),faithful1=float((a<1).mean()),faithful3=float((a<3).mean()),
  epe_textured=float(t.mean()),faithful1_textured=float((t<1).mean()),faithful3_textured=float((t<3).mean()),textured_frac=len(t)/max(len(a),1))


def safe_mae(target, source, relation_data, selection=None):
    count = len(relation_data['src']) if selection is None else int(np.asarray(selection).sum())
    return mae(target, source, relation_data, selection)[0] if count else None


def geometric_metrics(folder, path):
    global dis, cv2
    if not path.is_file():
        raise FileNotFoundError('Missing precomputed geometric flow: ' + str(path))
    import cv2
    if dis is None:
        dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    grayscale = [np.asarray(Image.open(p).convert('L')) for p in sorted(folder.glob('*.png'))]
    with np.load(path) as flow:
        return stats(grayscale, flow['flow'], flow['valid'])


def fidelity(prediction, truth, covered):
    error = np.abs(prediction-truth).mean(-1)
    color = truth.max(-1)-truth.min(-1) > 40
    gray = prediction.max(-1)-prediction.min(-1) < 10
    return dict(gt_mae=float(error.mean(dtype=np.float64)),
                covered_gt_mae=float(error[covered].mean(dtype=np.float64)) if covered.any() else None,
                unknown_gt_mae=float(error[~covered].mean(dtype=np.float64)) if (~covered).any() else None,
                colored_gt_turned_gray_fraction=float((color & gray).sum()/color.sum()) if color.any() else None)


def output_folder(cfg, model):
    return Path(cfg['output'])/'worlds'/('original' if model == 'original' else cfg['trained_tag'])


def world_row(cfg, world):
    root = Path(cfg['world_paths'][world])
    bb = relation(root/'correspondence/B_to_B.npz')
    ab = relation(root/'correspondence/A_to_B.npz')
    unseen = np.load(root/'correspondence/B_to_B_unseen_in_ref.npy')
    revisit = bb['revisit']
    hidden_revisit = revisit & unseen
    target_frames = np.repeat(np.arange(len(bb['ptr'])-1), np.diff(bb['ptr']))
    late = revisit & (target_frames >= 41) & (bb['src'] < 41)
    gt_a, gt_b = load(root/'A/render_A_color'), load(root/'B/render_B_color')
    sharpness = sharp(gt_b)
    def consistency(b, a=None):
        result = dict(revisit=safe_mae(b,b,bb,revisit), sharp=sharp(b)/sharpness,
                      revisit_unseen_ref=safe_mae(b,b,bb,hidden_revisit))
        if a is not None:
            result['cross'] = safe_mae(b,a,ab)
        return result
    row = dict(world=world, records=dict(revisit=int(revisit.sum()), revisit_unseen_ref=int(hidden_revisit.sum()), cross=len(ab['src'])))
    row['gt'] = consistency(gt_b, gt_a)
    flow_path = root/'geoflow_B.npz'
    geometric = dict(world=world, gt=geometric_metrics(root/'B/render_B_color',flow_path))
    gray = dict(world=world)
    extras = dict(world=world, gt=dict(revisit=row['gt']['revisit'], revisit_unseen_ref=row['gt']['revisit_unseen_ref']))
    with np.load(Path(cfg['maps'])/(world+'.npz')) as memory_map:
        covered = memory_map['A_src'] >= 0
    for model in cfg['models']:
        tag = 'original' if model == 'original' else cfg['trained_tag']
        folder = output_folder(cfg,model)/world
        a = load(folder/'A_self/frames')
        values = {}
        for mode in ('B_self','B_cross'):
            if not (folder/mode/'meta.json').is_file():
                continue
            b = load(folder/mode/'frames')
            values[mode] = consistency(b,a)
            if model == 'trained':
                gray[mode] = fidelity(b,gt_b,covered)
            if mode == 'B_self':
                geometric[tag] = geometric_metrics(folder/mode/'frames',flow_path)
        row[tag] = values
        if model == 'trained':
            for mode in ('B_selfmem41','B_chunk41'):
                if mode == 'B_selfmem41' and 'k41' not in cfg['extras']:
                    continue
                if mode == 'B_chunk41' and 'k41' not in cfg['extras']:
                    continue
                path = folder/mode/'frames'
                if not path.is_dir():
                    continue
                b = load(path)
                extras[mode] = dict(revisit=safe_mae(b,b,bb,revisit),
                    revisit_unseen_ref=safe_mae(b,b,bb,hidden_revisit), late_revisit=safe_mae(b,b,bb,late))
            if 'sms' in cfg['extras']:
                path = Path(cfg['output'])/'worlds'/(tag+'_sms')/world/'B_self/frames'
                b = load(path)
                extras['sms'] = dict(revisit=safe_mae(b,b,bb,revisit), revisit_unseen_ref=safe_mae(b,b,bb,hidden_revisit))
                geometric[tag+'_sms'] = geometric_metrics(path,flow_path)
    return dict(consistency=row, geometric=geometric, gray=gray, extras=extras)


def mean_rows(rows):
    if not rows:
        return {}
    keys = list(dict.fromkeys(key for row in rows for key in row))
    return {key:float(np.mean([row[key] for row in rows if row.get(key) is not None]))
            if any(row.get(key) is not None for row in rows) else None for key in keys}


def world_worker(gpu, cfg, jobs, results):
    os.environ['CUDA_VISIBLE_DEVICES'] = gpu
    import torch
    torch.set_num_threads(2)
    try:
        while True:
            name = jobs.get()
            if name is None:
                break
            results.put(dict(status='ready', world=name, result=world_row(cfg,name)))
    except BaseException:
        results.put(dict(status='failed', error=traceback.format_exc()))
        raise


def compute_worlds(cfg):
    if not cfg['worlds']:
        return [],[],[],[]
    context = mp.get_context('spawn')
    jobs, results = context.Queue(),context.Queue()
    gpus = cfg['gpus'][:len(cfg['worlds'])]
    for world in cfg['worlds']:
        jobs.put(world)
    for _ in gpus:
        jobs.put(None)
    processes = [context.Process(target=world_worker,args=(gpu,cfg,jobs,results)) for gpu in gpus]
    records = []
    try:
        for process in processes:
            process.start()
        while len(records) < len(cfg['worlds']):
            try:
                result = results.get(timeout=2)
            except queue.Empty:
                if not any(p.is_alive() for p in processes):
                    break
                continue
            if result['status'] != 'ready':
                raise RuntimeError(result['error'])
            records.append(result)
            print('WORLD_METRIC',len(records),'/',len(cfg['worlds']),result['world'],flush=True)
        for process in processes:
            process.join()
        if len(records) != len(cfg['worlds']) or any(p.exitcode for p in processes):
            raise RuntimeError('World metrics incomplete')
    finally:
        for process in processes:
            if process.is_alive():
                process.terminate()
        for process in processes:
            if process.pid:
                process.join()
    by_id = {r['world']:r['result'] for r in records}
    ordered = [by_id[name] for name in cfg['worlds']]
    return [[r[k] for r in ordered] for k in ('consistency','geometric','gray','extras')]


def compute_clips(cfg):
    global OUT
    OUT = Path(cfg['output'])/'clips'
    tags = ['original' if m == 'original' else cfg['trained_tag'] for m in cfg['models']]
    rows = []
    for item in cfg['clips']:
        row = clip(item,tags)
        missing = [tag for tag in tags if tag not in row]
        if missing:
            raise RuntimeError('Missing clip outputs: '+item['id']+' '+str(missing))
        rows.append(row)
        print('CLIP_METRIC',item['id'],flush=True)
    summary = {}
    for category in ('text','finger'):
        for tag in tags:
            values = [{k:v for k,v in row[tag].items() if k != 'ocr_frames'}
                      for row in rows if row['category'] == category and tag in row]
            if values:
                summary[category+'/'+tag] = dict(mean_rows(values),clips=len(values))
    return dict(summary=summary,clips=rows,definitions=CLIP_DEFINITION)


def write_json(path, data):
    tmp = path.with_name('.'+path.name+'.pending')
    tmp.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    tmp.replace(path)


def write_report(cfg, world, clips, gray):
    root = Path(cfg['output'])
    lines = ['# Evaluation: original / trained', '',
        f"Run: {cfg['run']}; checkpoint {cfg['step']}; seed {cfg['seed']}; {cfg['sampling_steps']} sampling steps; CFG {cfg['cfg_scale']}.", '',
        f"Samples: {len(cfg['worlds'])} worlds, {sum(c['category']=='text' for c in cfg['clips'])} text clips, {sum(c['category']=='finger' for c in cfg['clips'])} finger clips.", '',
        '| Result | Cross-visit MAE | Revisit MAE |', '|---|---:|---:|']
    def f(value):
        return 'N/A' if value is None else f'{value:.4f}'
    for label,value in world['summary'].items():
        lines.append(f"| {label} | {f(value.get('cross'))} | {f(value.get('revisit'))} |")
    lines += ['', '| Precision | Region MAE | Text CER |', '|---|---:|---:|']
    for label,value in clips['summary'].items():
        lines.append(f"| {label} | {f(value.get('region_mae'))} | {f(value.get('text_cer'))} |")
    if gray:
        lines += ['', '| Trained fidelity | GT MAE | Uncovered GT MAE | Colored-to-gray fraction |', '|---|---:|---:|---:|']
        for mode,value in gray['summary'].items():
            lines.append(f"| {mode} | {f(value['gt_mae'])} | {f(value['unknown_gt_mae'])} | {f(value['colored_gt_turned_gray_fraction'])} |")
    lines += ['', 'RGB MAE is measured on 0..255; lower is better. Empty correspondence sets are excluded from their means.',
        'CROSS compares B_cross to the same model\'s generated A_self. Text and finger clips use SELF.',
        'Geometry/flow metrics are in faithfulness.json. Optional self-memory experiments are in extra_metrics.json.', '']
    (root/'REPORT.md').write_text('\n'.join(lines))


def run(cfg):
    global OUT
    root = Path(cfg['output'])
    OUT = root/'clips'
    OUT.mkdir(parents=True,exist_ok=True)
    consistency,geometric,grays,extras = compute_worlds(cfg)
    tags = ['original' if m == 'original' else cfg['trained_tag'] for m in cfg['models']]
    summary = {}
    for tag in ['gt']+tags:
        for mode in (['B'] if tag == 'gt' else ['B_self','B_cross']):
            values = [row[tag] if tag == 'gt' else row.get(tag,{}).get(mode) for row in consistency]
            values = [v for v in values if v]
            if values:
                summary[tag+'/'+mode] = dict(mean_rows(values),worlds=len(values))
    world = dict(summary=summary,worlds=consistency,definitions=WORLD_DEFINITION)
    write_json(root/'world_metrics.json',world)
    geometric_tags = list(dict.fromkeys(k for row in geometric for k in row if k != 'world'))
    flow = dict(summary={tag:mean_rows([row[tag] for row in geometric if tag in row]) for tag in geometric_tags},worlds=geometric)
    write_json(root/'faithfulness.json',flow)
    gray = None
    if 'trained' in cfg['models'] and grays:
        modes = list(dict.fromkeys(k for row in grays for k in row if k != 'world'))
        gray = dict(summary={mode:mean_rows([row[mode] for row in grays if mode in row]) for mode in modes},worlds=grays)
        write_json(root/'gray_regression.json',dict(current=gray,definitions='Per-world mean fidelity and missing-memory diagnostics; lower is better.'))
    if cfg['extras']:
        write_json(root/'extra_metrics.json',dict(worlds=extras))
    clips = compute_clips(cfg)
    write_json(root/'clip_metrics.json',clips)
    report = dict(settings=cfg,current=dict(world=world['summary'],faithfulness=flow['summary'],clips=clips['summary'],fidelity=gray))
    write_json(root/'report.json',report)
    write_report(cfg,world,clips,gray)
    print('METRICS_COMPLETE',root/'REPORT.md',flush=True)


def main():
    parser = argparse.ArgumentParser(description='Exact world metrics, geometry/flow, text/finger precision and one report.')
    parser.add_argument('--index',type=Path,required=True)
    args = parser.parse_args()
    run(json.loads(args.index.read_text()))


if __name__ == '__main__':
    main()
