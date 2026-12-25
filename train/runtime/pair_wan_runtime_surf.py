"""World-anchored latent texture on top of the v1 SELF/CROSS runtime.
The executable world says which surface voxel every token shows. In selected DiT blocks the
renderer WRITES its token features into per-voxel slots (scatter-mean of a 256-d projection over
all tokens of the clip, plus memory tokens in CROSS) and every token READS its slot back through a
zero-initialised projection. Tokens showing the same surface in different frames - or in a previous
visit - therefore share one evolving state throughout joint denoising. No slots (text/hand clips)
-> the model is exactly the v1 model. Token order inside the blocks: [reference | memory | video].
"""
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F
import pair_wan_runtime as base
from pair_wan_runtime import paths,cpu,move,hash_file,install_mode_labels
BLOCKS=tuple(range(0,40,4))
class SurfaceOp(nn.Module):
 def __init__(self,dim,code=256):
  super().__init__()
  self.norm=nn.LayerNorm(dim,elementwise_affine=False);self.down=nn.Linear(dim,code);self.up=nn.Linear(code,dim)
  nn.init.zeros_(self.up.weight);nn.init.zeros_(self.up.bias)
 def forward(self,x,ctx):
  idx,inv,cnt=ctx['idx'],ctx['inv'],ctx['cnt']
  h=self.down(self.norm(x[:,idx].float()))                      # B,n,code  (write)
  pooled=torch.zeros((h.shape[0],cnt.shape[0],h.shape[2]),device=h.device,dtype=h.dtype).index_add_(1,inv,h)/cnt[None,:,None]
  delta=self.up(F.silu(pooled[:,inv]))                             # read back each token's slot
  return x.index_add(1,idx,delta.to(x.dtype))
def install_surface(dit,device):
 if hasattr(dit,'surface_ops'):raise RuntimeError('surface ops already installed')
 dit.surface_ops=nn.ModuleList([SurfaceOp(dit.dim) for _ in BLOCKS]).to(device=device,dtype=torch.float32)
 dit._surf_ctx=None
 for k,b in enumerate(BLOCKS):
  def hook(module,inputs,output,k=k):
   ctx=getattr(dit,'_surf_ctx',None)
   if ctx is None or output.shape[1]!=ctx['n']:return output
   op=dit.surface_ops[k]
   if next(op.parameters()).device!=output.device:op.to(output.device)
   return op(output,ctx)
  dit.blocks[b].register_forward_hook(hook)
 return dit.surface_ops
def load_slots(path,route):
 with np.load(path) as d:return torch.from_numpy(d[route+'_vox'].astype(np.int64)),torch.from_numpy(d[route+'_ok'])
def make_ctx(cur,mem=None,device='cuda'):
 """cur/mem: (vox (21,20,36,3) int64, ok (21,20,36) bool). Layout [ref(=cur t0) | mem | cur]."""
 parts=[(cur[0][0],cur[1][0])]+([(mem[0].reshape(-1,3),mem[1].reshape(-1))] if mem is not None else [])+[(cur[0].reshape(-1,3),cur[1].reshape(-1))]
 vox=torch.cat([v.reshape(-1,3) for v,_ in parts]);ok=torch.cat([o.reshape(-1) for _,o in parts])
 key=((vox[:,0]+(1<<20))<<42)|((vox[:,1]+(1<<20))<<21)|(vox[:,2]+(1<<20))
 idx=torch.nonzero(ok).flatten();_,inv,cnt=torch.unique(key[idx],return_inverse=True,return_counts=True)
 return dict(n=int(len(ok)),idx=idx.to(device),inv=inv.to(device),cnt=cnt.to(device).float(),slots=int(len(cnt)))
def video_groups(cur,device='cuda'):
 """Slot groups over the video tokens only (21*20*36, frame-major), keeping slots that are seen in
 at least two different latent frames - the surfaces whose appearance must persist within the clip."""
 vox,ok=cur[0].reshape(-1,3),cur[1].reshape(-1)
 key=((vox[:,0]+(1<<20))<<42)|((vox[:,1]+(1<<20))<<21)|(vox[:,2]+(1<<20))
 idx=torch.nonzero(ok).flatten();frame=idx//720
 _,inv=torch.unique(key[idx],return_inverse=True);n=int(inv.max())+1 if len(inv) else 0
 fmin=torch.full((n,),99,dtype=torch.long).scatter_reduce(0,inv,frame,'amin');fmax=torch.full((n,),-1,dtype=torch.long).scatter_reduce(0,inv,frame,'amax')
 keep=(fmax>fmin)[inv];idx,inv=idx[keep],inv[keep]
 _,inv=torch.unique(inv,return_inverse=True);cnt=torch.bincount(inv).float()
 return dict(idx=idx.to(device),inv=inv.to(device),cnt=cnt.to(device))
def persist_mask(cur,mem=None,gap=2):
 """Latent mask (21,40,72) of video tokens whose surface is NOT in the reference (frame 0) but is present
 in the memory video (mem given, CROSS) or in a video frame >= gap latent frames earlier (SELF)."""
 key=lambda v:((v[...,0]+(1<<20))<<42)|((v[...,1]+(1<<20))<<21)|(v[...,2]+(1<<20))
 vox,ok=cur;k=key(vox);F_=k.shape[0];ok=ok.bool()
 inref=torch.isin(k,k[0][ok[0]])
 if mem is not None:src=torch.isin(k,key(mem[0])[mem[1].bool()])
 else:
  u,inv=torch.unique(k[ok],return_inverse=True)
  fr=torch.arange(F_)[:,None,None].expand_as(k)[ok]
  first=torch.full((len(u),),F_,dtype=torch.long).scatter_reduce(0,inv,fr,'amin')
  src=torch.zeros_like(ok);src[ok]=fr>=first[inv]+gap
 m=(ok&~inref&src).float()
 return m.repeat_interleave(2,1).repeat_interleave(2,2)
def slot_consistency(x0,clean,g):
 """Within-slot spread of predicted clean latents in excess of the GT's own spread (view-dependent
 appearance legitimately varies). x0/clean: (1,16,21,40,72) -> token features by 2x2 pooling."""
 if len(g['idx'])==0:return x0.sum()*0
 def spread(z):
  t=F.avg_pool3d(z.float(),(1,2,2)).reshape(16,-1).T[g['idx']]                      # n,16
  m=torch.zeros((g['cnt'].shape[0],16),device=t.device).index_add_(0,g['inv'],t)/g['cnt'][:,None]
  d=((t-m[g['inv']])**2).mean(1)
  return torch.zeros_like(g['cnt']).index_add_(0,g['inv'],d)/g['cnt']                 # per slot
 return F.relu(spread(x0)-spread(clean).detach()).mean()
def model_fn(*args,history_mode='self',history_latents=None,surf_ctx=None,**kwargs):
 # The context must outlive this call: gradient checkpointing re-runs the blocks (and their hooks)
 # during backward. Every call sets it afresh (None for clips), so it never leaks between samples.
 dit=kwargs.get('dit');dit._surf_ctx=surf_ctx
 return base.model_fn(*args,history_mode=history_mode,history_latents=history_latents,**kwargs)
def attach(pipe,history_mode,history_latents=None,ctx_high=None,ctx_low=None):
 """Both experts share token layout, so one ctx serves both (ctx_low kept for symmetry)."""
 def fn(*args,**kw):return model_fn(*args,history_mode=history_mode,history_latents=history_latents,surf_ctx=ctx_high,**kw)
 pipe.model_fn=fn;return pipe
