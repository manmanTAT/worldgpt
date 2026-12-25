"""Correspondence attention: tokens that see the same surface attend to each other.
Continuous views stay consistent under joint denoising because neighbouring frames see a surface at nearby
(t,h,w) and attention finds it; after the surface leaves the view, RoPE distance and image displacement hide it.
The executable world gives every token its surface (voxel slot), so self-attention gets an additive bias
beta_h * [same surface] - implemented exactly-in-expectation by appending a random unit code e_s (m dims) per
surface to q (scaled by beta_h) and k, so the fast SDPA kernel is kept. beta is per layer and head."""
import math
import torch
import torch.nn.functional as F
from einops import rearrange
CTX={'E':None}
M=64
def codes(cur,with_ref=True,mem=None,device='cuda',seed=0,memory_keep=None):
 """cur/mem: (vox (21,20,36,3), ok (21,20,36)). Layout [ref (=cur frame 0) | mem | video]. Rows of tokens
 without a valid surface are zero (no bias)."""
 parts=([(cur[0][0],cur[1][0])] if with_ref else [])+([mem] if mem is not None else [])+[cur]
 vox=torch.cat([v.reshape(-1,3) for v,_ in parts]);ok=torch.cat([o.reshape(-1) for _,o in parts]).bool()
 key=((vox[:,0]+(1<<20))<<42)|((vox[:,1]+(1<<20))<<21)|(vox[:,2]+(1<<20))
 u,inv=torch.unique(key,return_inverse=True)
 g=torch.Generator().manual_seed(seed);E=F.normalize(torch.randn(len(u),M,generator=g),dim=1)[inv]
 E[~ok]=0
 if memory_keep is not None:
  if mem is None or tuple(memory_keep.shape)!=tuple(mem[1].shape):raise ValueError('Invalid memory token mask')
  keep=torch.cat([torch.ones(cur[1][0].numel() if with_ref else 0,dtype=torch.bool),memory_keep.cpu().flatten(),torch.ones(cur[1].numel(),dtype=torch.bool)])
  E=E[keep]
 return E.to(device)
def install_corr(dit,beta_init=0.,scale=100.):
 """beta_h = scale * corr_b (corr_b trainable, init beta_init/scale)."""
 for blk in dit.blocks:
  at=blk.self_attn
  if hasattr(at,'corr_b'):continue
  at.corr_b=torch.nn.Parameter(torch.full((at.num_heads,),beta_init/scale,dtype=torch.float32));at.corr_scale=scale
  def fwd(x,freqs,at=at):
   from diffsynth.models.wan_video_dit import rope_apply
   q=at.norm_q(at.q(x));k=at.norm_k(at.k(x));v=at.v(x)
   q=rope_apply(q,freqs,at.num_heads);k=rope_apply(k,freqs,at.num_heads)
   E=CTX['E']
   if E is None or E.shape[0]!=x.shape[1]:return at.o(at.attn(q,k,v))
   n,d=at.num_heads,at.head_dim
   qh,kh,vh=(rearrange(t,'b s (n d) -> b n s d',n=n) for t in (q,k,v))
   Eb=E.to(device=q.device,dtype=q.dtype)[None,None].expand(qh.shape[0],n,-1,-1)
   beta=(at.corr_scale*at.corr_b).to(device=q.device,dtype=q.dtype).view(1,n,1,1)
   qa=torch.cat([qh,beta*Eb*math.sqrt(d)],-1);ka=torch.cat([kh,Eb],-1);va=F.pad(vh,(0,M))
   o=F.scaled_dot_product_attention(qa,ka,va,scale=1/math.sqrt(d))[...,:d]
   return at.o(rearrange(o,'b n s d -> b s (n d)'))
  at.forward=fwd
 return [blk.self_attn.corr_b for blk in dit.blocks]
