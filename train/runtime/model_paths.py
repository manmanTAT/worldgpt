import os
from pathlib import Path
_VENDOR = Path(__file__).resolve().parents[1] / 'vendor' / 'DiffSynth-Studio'
REPO = Path(os.environ.get('WORLDGPT_DIFFSYNTH', _VENDOR))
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
