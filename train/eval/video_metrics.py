"""CPU video fidelity metrics. These are not the legacy geometry or OCR scores."""
import argparse
import json
import math
from pathlib import Path

import av
import numpy as np

from eval_plan import write_json, jobs_for, outputs_for


def score(pred, truth):
    total = pixels = 0
    l1 = l2 = 0.0
    with av.open(str(pred)) as a, av.open(str(truth)) as b:
        for p,t in zip(a.decode(video=0), b.decode(video=0), strict=True):
            x,y = p.to_ndarray(format='rgb24'), t.to_ndarray(format='rgb24')
            if x.shape != y.shape or x.shape != (320,576,3):
                raise ValueError('Expected matched 576x320 RGB frames')
            diff=x.astype(np.float32)-y
            l1+=np.abs(diff).sum(dtype=np.float64)
            l2+=np.square(diff).sum(dtype=np.float64)
            pixels+=diff.size
            total+=1
    if total!=81:
        raise ValueError(f'expected 81 frames, received {total}')
    return dict(frames=total,mae=float(l1/pixels),mse=float(l2/pixels),
                psnr_db=10*math.log10(255**2*pixels/l2) if l2 else None,
                identical=bool(l2==0))


def evaluate(cfg):
    groups={}
    rows=[]
    for model in cfg['models']:
        for job in jobs_for(cfg):
            for folder in outputs_for(cfg,model,job):
                if job['kind']=='world':
                    world=Path(cfg['world_paths'][job['id']])
                    route='A' if folder.name.startswith('A_') else 'B'
                    truth=world/route/f'{route}_color.mp4'
                    kind=world.parent.parent.name
                    mode=('sms/' if '_sms' in folder.parent.parent.name else '')+folder.name
                else:
                    truth=Path(job['grain'])
                    kind=job['category']
                    mode='self'
                metrics=score(folder/'video.mp4',truth)
                rows.append(dict(id=job['id'],model=model,subset=kind,mode=mode,**metrics))
                groups.setdefault('/'.join([model,kind,mode]),[]).append(metrics)
    summary={}
    for name,g in groups.items():
        mse=sum(v['mse'] for v in g)/len(g)
        summary[name]=dict(count=len(g),mae=sum(v['mae'] for v in g)/len(g),
                           pooled_psnr_db=10*math.log10(255**2/mse) if mse else None)
    target=Path(cfg['output'])/'video_metrics.json'
    write_json(target,dict(protocol='decoded RGB, 0-255, 81 frames, null PSNR for zero MSE',
                           summary=summary,results=rows))
    print('Video metrics:',len(rows),target)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('prediction',type=Path)
    p.add_argument('reference',type=Path)
    a=p.parse_args()
    print(json.dumps(score(a.prediction,a.reference),indent=2))
