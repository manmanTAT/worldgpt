"""Validated native Wan helpers for the ten-pair runner. No reward weights or old trainer are loaded."""
"""Common utilities for the reward B-only temporal-consistency experiment."""
import sys,json,hashlib,os
from pathlib import Path
import torch
REPO=Path(os.environ.get('WORLDGPT_DIFFSYNTH','/home/nvme02/jm/DiffSynth-Studio'))
if str(REPO) not in sys.path:sys.path.insert(0,str(REPO))
TRAIN_EXAMPLE=REPO/'examples/wanvideo/model_training'
if str(TRAIN_EXAMPLE) not in sys.path:sys.path.insert(0,str(TRAIN_EXAMPLE))
def hash_file(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for b in iter(lambda:f.read(8<<20),b''):h.update(b)
 return h.hexdigest()
def paths(expert='both'):
 root=REPO/'models'
 experts=['high','low'] if expert=='both' else [expert]
 items=[]
 for name in experts:
  names=sorted((root/'PAI/Wan2.2-Fun-A14B-Control'/f'{name}_noise_model').glob('diffusion_pytorch_model*.safetensors'))
  if not names:raise FileNotFoundError(name)
  items.append([str(p) for p in names] if len(names)>1 else str(names[0]))
 shared=root/'DiffSynth-Studio/Wan-Series-Converted-Safetensors'
 items += [str(shared/'models_t5_umt5-xxl-enc-bf16.safetensors'),str(shared/'Wan2.1_VAE.safetensors')]
 tok=root/'Wan-AI/Wan2.1-T2V-1.3B/google/umt5-xxl'
 for item in items:
  for path in item if isinstance(item,list) else [item]:
   if not Path(path).is_file():raise FileNotFoundError(path)
 return items,str(tok)
def cpu(x):
 if isinstance(x,torch.Tensor):return x.detach().cpu()
 if isinstance(x,dict):return {k:cpu(v) for k,v in x.items()}
 if isinstance(x,tuple):return tuple(cpu(v) for v in x)
 if isinstance(x,list):return [cpu(v) for v in x]
 return x
def move(x,device,dtype=None):
 if isinstance(x,torch.Tensor):
  return x.to(device=device,dtype=dtype if dtype and x.is_floating_point() else x.dtype)
 if isinstance(x,dict):return {k:move(v,device,dtype) for k,v in x.items()}
 if isinstance(x,tuple):return tuple(move(v,device,dtype) for v in x)
 return x
def stream_decode_selected(vae,z,indices,checkpointing=True):
 """Exact causal decoder with functional checkpointed cache state.
 No temporal reset, no RGB teacher source, no CPU activation computation.
 """
 from torch.utils.checkpoint import checkpoint
 from diffsynth.models.wan_video_vae import count_conv3d
 indices=sorted(set(int(x) for x in indices))
 if not indices:raise ValueError('No decoder frames requested')
 if indices[0]<0 or indices[-1]>=z.shape[2]*4-3:raise ValueError(indices)
 scale=[s.to(dtype=z.dtype,device=z.device) for s in vae.scale]
 normalized=z/scale[1].view(1,16,1,1,1)+scale[0].view(1,16,1,1,1)
 x=vae.model.conv2(normalized)
 state=tuple([None]*count_conv3d(vae.model.decoder))
 selected={}
 for i in range((indices[-1]+3)//4+1):
  chunk=x[:,:,i:i+1]
  def run(part,*previous):
   out,next_cache,_=vae.model.decoder(part,feat_cache=list(previous),feat_idx=[0])
   return out,tuple(next_cache)
  if checkpointing and torch.is_grad_enabled() and chunk.requires_grad:
   out,state=checkpoint(run,chunk,*state,use_reentrant=False,preserve_rng_state=False)
  else:out,state=run(chunk,*state)
  first=0 if i==0 else 1+4*(i-1)
  last=first+out.shape[2]
  for f in indices:
   if first<=f<last:selected[f]=out[:,:,f-first].clamp(-1,1)
 return selected


"""Exact model-parallel Wan2.1 VAE decoder; no temporal crop or detach."""
import torch
from diffsynth.models.wan_video_vae import Decoder3d

def shard_decoder(vae,devices):
 devices=[torch.device(d) for d in devices]
 if len(devices)!=3 or len(set(devices))!=3:
  raise ValueError('Exactly three distinct decoder CUDA devices required')
 decoder=vae.model.decoder
 if not isinstance(decoder,Decoder3d) or len(decoder.upsamples)!=15:
  raise TypeError('This partition is validated only for original Wan2.1 VAE Decoder3d')
 if hasattr(decoder,'_parallel_hooks'):raise RuntimeError('Decoder already partitioned')
 assert all(not isinstance(m,torch.nn.Dropout) or m.p==0 for m in decoder.modules())
 vae.eval().requires_grad_(False)
 vae.model.encoder.cpu();vae.model.conv1.cpu()
 vae.model.conv2.to(devices[0]);decoder.conv1.to(devices[0]);decoder.middle.to(devices[0])
 handles=[]
 def move_first(device):
  def hook(module,args):
   return (args[0].to(device),*args[1:])
  return hook
 for index,layer in enumerate(decoder.upsamples):
  device=(devices[0] if index<7 or index==12 else devices[1] if index<12 or index==13 else devices[2])
  layer.to(device)
  handles.append(layer.register_forward_pre_hook(move_first(device)))
 decoder.head.to(devices[2])
 decoder._parallel_hooks=handles
 decoder._parallel_devices=[str(d) for d in devices]
 return dict(devices=[str(d) for d in devices],stages=[
  dict(device=str(devices[0]),layers='conv2, conv1, middle, upsamples[0:7], full-resolution residual[12]'),
  dict(device=str(devices[1]),layers='upsamples[7:12], full-resolution residual[13]'),
  dict(device=str(devices[2]),layers='full-resolution residual[14], head')],
  cache_gradients_preserved=True,temporal_reset=False)

def memory_snapshot(devices):
 return {str(d):dict(allocated_GiB=torch.cuda.memory_allocated(d)/2**30,
  peak_GiB=torch.cuda.max_memory_allocated(d)/2**30,
  reserved_GiB=torch.cuda.memory_reserved(d)/2**30) for d in devices}


"""Reuse native reference projection for raw A-video tokens. No guide, no adapter."""
import inspect
import torch
from torch import nn

MODE_LABELS = {"self": 0, "cross": 1}

def install_mode_labels(dit, device):
    if hasattr(dit, "route_mode_embedding"):
        raise RuntimeError("Mode labels already installed")
    dit.route_mode_embedding = nn.Parameter(torch.zeros(2,dit.dim,device=device,dtype=torch.float32))
    return dit.route_mode_embedding
from diffsynth.pipelines.wan_video import model_fn_wan_video

_NATIVE = model_fn_wan_video
_REFERENCE = '''    # Reference image
    if reference_latents is not None:
        if len(reference_latents.shape) == 5:
            reference_latents = reference_latents[:, :, 0]
        reference_latents = dit.ref_conv(reference_latents).flatten(2).transpose(1, 2)
        x = torch.concat([reference_latents, x], dim=1)
        f += 1
'''
_REPLACEMENT = '''    # Fixed reference and raw history tokens, using the EXISTING ref_conv.
    # B retains native RoPE positions regardless of the history switch.
    video_f = f
    if hasattr(dit, "route_mode_embedding"):
        x = x + dit.route_mode_embedding[mode_label].to(x).view(1,1,-1)
    prefix = []
    ordinary_frames = 0
    history_frames = 0
    if reference_latents is not None:
        if reference_latents.ndim == 5:
            reference_latents = reference_latents[:, :, 0]
        ref_tokens = dit.ref_conv(reference_latents).flatten(2).transpose(1, 2)
        if ref_tokens.shape[0] != x.shape[0]:
            ref_tokens = ref_tokens.repeat(x.shape[0] // ref_tokens.shape[0], 1, 1)
        prefix.append(ref_tokens)
        ordinary_frames = 1
    if history_latents is not None:
        hist = history_latents.detach().to(device=x.device, dtype=latents.dtype)
        if hist.ndim != 5 or hist.shape[1] != 16:
            raise ValueError("Raw A latent must have shape B,16,T,H,W")
        if hist.shape[-2:] != latents.shape[-2:]:
            raise ValueError("A and B latent spatial grids differ")
        batch, channels, history_frames, hh, ww = hist.shape
        hist = hist.permute(0,2,1,3,4).reshape(batch*history_frames, channels, hh, ww)
        hist_tokens = dit.ref_conv(hist).flatten(2).transpose(1,2)
        hist_tokens = hist_tokens.reshape(batch, history_frames*h*w, -1)
        if batch != x.shape[0]:
            hist_tokens = hist_tokens.repeat(x.shape[0] // batch, 1, 1)
        prefix.append(hist_tokens)
    prefix_frames = ordinary_frames + history_frames
    prefix_tokens = prefix_frames*h*w
    if prefix:
        x = torch.cat([*prefix,x],dim=1)
    f += prefix_frames
    time_indices = torch.cat([
        torch.arange(ordinary_frames),
        torch.arange(ordinary_frames+video_f,ordinary_frames+video_f+history_frames),
        torch.arange(ordinary_frames,ordinary_frames+video_f),
    ]).to(dit.freqs[0].device)
'''
_REMOVE = '''    # Remove reference latents
    if reference_latents is not None:
        x = x[:, reference_latents.shape[1]:]
        f -= 1
'''
_REMOVE_NEW = '''    # Discard condition-token outputs. Only B is denoised and decoded.
    x = x[:, prefix_tokens:]
    f = video_f
'''

def _compile():
    source = inspect.getsource(_NATIVE)
    for old in (_REFERENCE,_REMOVE):
        if source.count(old) != 1:
            raise RuntimeError("Unsupported native pipeline version; no silent patch")
    source = source.replace("def model_fn_wan_video(", "def model_fn_wan_history(",1)
    source = source.replace("    reference_latents = None,","    reference_latents = None,\n    history_latents = None,\n    mode_label = 0,",1)
    source = source.replace(_REFERENCE,_REPLACEMENT,1).replace(_REMOVE,_REMOVE_NEW,1)
    rope = "dit.freqs[0][:f].view(f, 1, 1, -1)"
    if source.count(rope) != 1:
        raise RuntimeError("Unexpected native RoPE implementation")
    source = source.replace(rope,"dit.freqs[0][time_indices].view(f, 1, 1, -1)",1)
    namespace = dict(_NATIVE.__globals__)
    exec(compile(source,__file__+":generated","exec"),namespace)
    return namespace["model_fn_wan_history"]

_HISTORY = _compile()

def model_fn(*args,history_mode="self",history_latents=None,**kwargs):
    if history_mode == "self":
        if history_latents is not None:
            raise ValueError("SELF mode must not receive A")
        if not hasattr(kwargs.get("dit"), "route_mode_embedding"):
            return _NATIVE(*args,**kwargs)
        return _HISTORY(*args,history_latents=None,mode_label=0,**kwargs)
    if history_mode != "cross" or history_latents is None:
        raise ValueError("CROSS mode requires actual A video latents")
    for key in ("use_unified_sequence_parallel","cfg_merge","fuse_vae_embedding_in_latents"):
        if kwargs.get(key):
            raise NotImplementedError("First version does not support "+key)
    for key in ("tea_cache","sliding_window_size","vace","vap","motion_latents"):
        if kwargs.get(key) is not None:
            raise NotImplementedError("Unsupported branch: "+key)
    if not hasattr(kwargs.get("dit"), "route_mode_embedding"):
        raise RuntimeError("CROSS requires explicit trained mode labels")
    return _HISTORY(*args,history_latents=history_latents,mode_label=1,**kwargs)

def attach(pipe,history_mode,history_latents=None):
    from functools import partial
    pipe.model_fn = partial(model_fn,history_mode=history_mode,history_latents=history_latents)
    return pipe

HELPER_SOURCE_SHA256={'common.py': '3f5f17b0edecd58999e3b98995864dd957072d241042955e9aa5717fee1f3d54', 'parallel_decoder.py': '6e7315b787f61643b698723c61f39185b53771e1bba3cae7491adc4134f4d6e9', 'history_tokens.py': '2d9faba4414e0e6157d32161a97cff3893feff43170d5ffbee419598cbd68a16'}
