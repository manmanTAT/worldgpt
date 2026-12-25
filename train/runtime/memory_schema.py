from zipfile import BadZipFile, ZipFile

MEMORY_VALIDITY_SCHEMA = "pixel_coverage_4x16x16_gte095_v1"
B_HISTORY_POLICY = "b_history_strictly_earlier_v1"
B_HISTORY_FRAMES = 41


def b_history_valid(source, target_frame):
    """Allow zero-based source frames in the first 41 strictly before the target."""
    return (source >= 0) & (source < B_HISTORY_FRAMES) & (source < target_frame)


def has_current_b_history(path):
    """Fast preflight using torch's ZIP metadata, without importing torch or reading tensors."""
    try:
        with ZipFile(path) as archive:
            metadata = next((name for name in archive.namelist() if name.endswith("/data.pkl")), None)
            return metadata is not None and B_HISTORY_POLICY.encode() in archive.read(metadata)
    except (FileNotFoundError, BadZipFile):
        return False

def memory_keep(pixel_valid):
 """81 RGB masks -> 21x20x36 bool token mask. Frame 0 is separate, then causal groups of 4.
 This is RGB support per token, not a claim about the full VAE receptive field.
 Tokens containing more than 5% unavailable RGB support are excluded.
 """
 import torch
 import torch.nn.functional as F
 m=torch.as_tensor(pixel_valid,dtype=torch.float32)
 if m.ndim!=3 or m.shape[0]%4!=1 or m.shape[1]%16 or m.shape[2]%16:
  raise ValueError("Expected (4n+1,H,W) validity with spatial dimensions divisible by 16")
 m=m[None,None]
 pooled=torch.cat([F.avg_pool3d(m[:,:,:1],(1,16,16)),F.avg_pool3d(m[:,:,1:],(4,16,16))],2)
 return (pooled[0,0]>=.95).cpu()
