"""Pixel-aligned memory on top of the v1 SELF/CROSS runtime.
CROSS memory is a MEMORY RENDER of the current view: the white-model video of the current route painted with
previously generated colours wherever the executable world has an exact correspondence (a previous visit,
an earlier chunk of the same clip, or the unedited part of the world before an edit). Its tokens are given
the SAME (t,h,w) RoPE positions as the video tokens they are aligned with, so persistence becomes a local
copy - like text following the clean white model. Everything else is the v1 runtime.
"""
import inspect
import pair_wan_runtime as base
from pair_wan_runtime import paths,hash_file,install_mode_labels
def _patch(src,old,new):
 if src.count(old)!=1:raise RuntimeError('runtime patch anchor not found: '+old[:60])
 return src.replace(old,new,1)
_OLD_T="torch.arange(ordinary_frames+video_f,ordinary_frames+video_f+history_frames),"
_NEW_T="torch.arange(ordinary_frames,ordinary_frames+history_frames),   # aligned: memory frame t sits at video frame t"
def _compile():
 src=inspect.getsource(base._NATIVE)
 src=_patch(src,"def model_fn_wan_video(","def model_fn_wan_aligned(")
 src=_patch(src,"    reference_latents = None,","    reference_latents = None,\n    history_latents = None,\n    mode_label = 0,\n    history_keep = None,")
 src=_patch(src,base._REFERENCE,_patch(base._REPLACEMENT,_OLD_T,_NEW_T))
 src=_patch(src,base._REMOVE,base._REMOVE_NEW)
 src=_patch(src,"dit.freqs[0][:f].view(f, 1, 1, -1)","dit.freqs[0][time_indices].view(f, 1, 1, -1)")
 src=_patch(src,"    # VAP \n","""    # Remove unknown memory tokens before every Transformer block. Keep original RoPE.
    # This is key masking by sequence compaction; no quadratic attention mask allocation.
    if history_keep is not None:
        if history_latents is None:
            raise ValueError("Memory validity supplied without memory")
        if tuple(history_keep.shape) != (history_frames,h,w) or history_keep.dtype != torch.bool:
            raise ValueError("Expected bool history_keep on the memory token grid")
        token_keep = torch.cat([
            torch.ones(ordinary_frames*h*w,device=x.device,dtype=torch.bool),
            history_keep.to(x.device).flatten(),
            torch.ones(video_f*h*w,device=x.device,dtype=torch.bool),
        ])
        x = x[:,token_keep]
        freqs = freqs[token_keep]
        prefix_tokens = ordinary_frames*h*w + int(history_keep.sum())
    # VAP
""")
 ns=dict(base._NATIVE.__globals__);exec(compile(src,__file__+':generated','exec'),ns)
 return ns['model_fn_wan_aligned']
_ALIGNED=_compile()
def model_fn(*args,history_mode='self',history_latents=None,history_keep=None,**kwargs):
 if not hasattr(kwargs.get('dit'),'route_mode_embedding'):raise RuntimeError('aligned runtime requires mode labels')
 if history_mode=='self':
  if history_latents is not None:raise ValueError('SELF mode must not receive memory')
  return _ALIGNED(*args,history_latents=None,mode_label=0,**kwargs)
 if history_mode!='cross' or history_latents is None:raise ValueError('CROSS mode requires a memory render')
 if history_latents.shape[2:]!=kwargs['latents'].shape[2:]:raise ValueError('memory render must be aligned with the video latents')
 return _ALIGNED(*args,history_latents=history_latents,history_keep=history_keep,mode_label=1,**kwargs)
def attach(pipe,history_mode,history_latents=None,history_keep=None):
 from functools import partial
 pipe.model_fn=partial(model_fn,history_mode=history_mode,history_latents=history_latents,history_keep=history_keep);return pipe
# Memory as CONTROL: the memory render replaces the white-model control video (same VAE latents, channels
# y[:, :16]), so remembered colours reach every token through the exact path that makes text follow the white
# model. No memory tokens; the mode label tells the model whether the control carries memory (CROSS) or not.
def model_fn_ctrl(*args,history_mode='self',history_latents=None,**kwargs):
 if not hasattr(kwargs.get('dit'),'route_mode_embedding'):raise RuntimeError('memory-control runtime requires mode labels')
 if history_latents is not None:raise ValueError('memory-control mode carries memory in the control video, not as tokens')
 return _ALIGNED(*args,history_latents=None,mode_label=1 if history_mode=='cross' else 0,**kwargs)
def attach_ctrl(pipe,history_mode):
 from functools import partial
 pipe.model_fn=partial(model_fn_ctrl,history_mode=history_mode);return pipe
# Memory commitment at sampling time (no training): in memory-covered latents, during the coarse (high-noise)
# steps only, the sample is pulled back to the noised memory latent: x <- m*((1-s')*mem + s'*eps) + (1-m)*x.
# Fine (low-noise) steps are free, so view-dependent detail (shading, highlights) is regenerated, not pasted.
def attach_commit(pipe,mem_latents,mask,until_sigma=.5,strength=1.):
 """mem_latents (1,16,21,40,72) VAE latents of the memory render; mask (1,1,21,40,72) in [0,1] = memory coverage."""
 sch=pipe.scheduler;orig_step=sch.step;st=dict(eps=None)
 def step(model_output,timestep,sample,**kw):
  out=orig_step(model_output,timestep,sample,**kw)
  i=int(torch.argmin((sch.timesteps-timestep.to(sch.timesteps.device)).abs()));s_next=float(sch.sigmas[i+1]) if i+1<len(sch.sigmas) else 0.
  if s_next>=until_sigma:
   if st['eps'] is None:st['eps']=torch.randn_like(out)
   tgt=(1-s_next)*mem_latents.to(out)+s_next*st['eps']
   m=(mask*strength).to(out);out=m*tgt+(1-m)*out
  return out
 sch.step=step
 def restore():sch.step=orig_step
 return restore
import torch

# Validity contract shared by offline, training and evaluation.
MEMORY_VALIDITY_SCHEMA = "pixel_coverage_4x16x16_gte095_v1"
def memory_keep(pixel_valid):
 """81 RGB masks -> 21x20x36 bool token mask. Frame 0 is separate, then causal groups of 4.
 This is RGB support per token, not a claim about the full VAE receptive field.
 Tokens containing more than 5% unavailable RGB support are excluded.
 """
 import torch.nn.functional as F
 m=torch.as_tensor(pixel_valid,dtype=torch.float32)
 if m.ndim!=3 or m.shape[0]%4!=1 or m.shape[1]%16 or m.shape[2]%16:
  raise ValueError("Expected (4n+1,H,W) validity with spatial dimensions divisible by 16")
 m=m[None,None]
 pooled=torch.cat([F.avg_pool3d(m[:,:,:1],(1,16,16)),F.avg_pool3d(m[:,:,1:],(4,16,16))],2)
 return (pooled[0,0]>=.95).cpu()
