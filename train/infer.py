"""Generate a single 81-frame WorldGPT video from white geometry and a reference image."""
import argparse
from pathlib import Path
import json
import os
import sys

if __package__:
    from .worldgpt_paths import TRAIN_DIR
else:
    from worldgpt_paths import TRAIN_DIR

sys.path.insert(0, str(TRAIN_DIR / 'eval'))
from eval_plan import config_for_checkpoint, expert_files, PROMPT, TEXT_PROMPT, FINGER_PROMPT
from sampling import load_pipeline, sampling_args, save_output, video


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--checkpoint',required=True,type=Path)
    parser.add_argument('--step',type=int,default=10000)
    parser.add_argument('--white',type=Path,required=True,help='MP4 or 81 ordered PNGs at 576x320')
    parser.add_argument('--reference',type=Path,required=True,help='576x320 RGB image or reference MP4 (first frame)')
    parser.add_argument('--task',choices=['world','text','finger'],default='world')
    parser.add_argument('--prompt')
    parser.add_argument('--seed',type=int,default=42)
    parser.add_argument('--sampling-steps',type=int,default=20)
    parser.add_argument('--cfg-scale',type=float,default=5.)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--check',action='store_true',help='validate weights and inputs without allocating a GPU')
    a=parser.parse_args()
    if a.sampling_steps<1 or a.step<1 or not (a.output or a.check):
        parser.error('use positive step counts and supply --output or --check')
    from PIL import Image
    from safetensors import safe_open
    checkpoint=a.checkpoint.resolve(strict=True)
    options=config_for_checkpoint(checkpoint)
    if options.get('corr_attn'):
        parser.error('this single-clip path is for the aligned release checkpoint')
    weights=expert_files(checkpoint,a.step)
    for expert,files in weights.items():
        with safe_open(files['mode']['path'],framework='pt',device='cpu') as f:
            if f.get_slice('route_mode_embedding').get_shape()!=[2,5120]:
                raise ValueError('unexpected route embedding: '+expert)
        with safe_open(files['step']['path'],framework='pt',device='cpu') as f:
            if len(f.keys())!=320 or any('lora_' not in name for name in f.keys()):
                raise ValueError('expected 160 LoRA pairs for '+expert)
    control=video(a.white)
    if a.reference.suffix.lower()=='.mp4':
        import av
        with av.open(str(a.reference)) as stream:
            image=next(stream.decode(video=0)).to_image().convert('RGB')
    else:
        with Image.open(a.reference) as source:
            image=source.convert('RGB')
    if image.size!=(576,320):
        raise ValueError('reference must be 576x320')
    cfg=dict(run=str(checkpoint),weights=weights,corr_attention=False,
             masked_memory=bool(options.get('memory_validity_schema')),
             seed=a.seed,cfg_scale=a.cfg_scale,sampling_steps=a.sampling_steps)
    if a.check:
        print('Verified four expert files, 81 control frames and reference image.')
        return
    if a.output.exists():
        raise FileExistsError('Choose a new output directory: '+str(a.output))
    os.environ['DIFFSYNTH_SKIP_DOWNLOAD']='True'
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError('A CUDA GPU is required for generation')
    pipe,info=load_pipeline(cfg,'trained')
    import pair_wan_runtime as base
    base.attach(pipe,'self',None)
    prompt=a.prompt or dict(world=PROMPT,text=TEXT_PROMPT,finger=FINGER_PROMPT)[a.task]
    with torch.inference_mode():
        frames=pipe(**sampling_args(cfg,control,image,prompt))
    a.output.mkdir(parents=True,exist_ok=False)
    save_output(frames,a.output,dict(mode='self',task=a.task,step=a.step,seed=a.seed,
                steps=a.sampling_steps,cfg_scale=a.cfg_scale,prompt=prompt,checkpoints=info))


if __name__=='__main__':
    main()
