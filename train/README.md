# WorldGPT training: train-only, 10,000 steps, λ=2

This directory contains the six-GPU training code and the frozen **train-only** sample list. The command sequence is:

```bash
cd worldgpt/train
PY=/home/nvme02/jm/envs/wanfun/bin/python
$PY reproduce.py inspect
$PY reproduce.py precompute --gpus 0,1,2,3,4,5
$PY reproduce.py train --run lambda2_train_only_10000
```

`precompute` resumes existing caches under `/home/nvme02/jm/train`; it reads only the train source directories. To preview pending work, run `$PY reproduce.py precompute --dry-run`. `train` first validates all required caches, then launches high on GPUs 0–2 and low on GPUs 3–5. Each expert trains **10,000 optimizer steps**, with `region_lambda=2.0`, three DDP ranks, learning rate `1e-4`, LoRA rank 16, seed 42, and checkpoints every 1,000 steps. Output goes to `/home/nvme02/jm/train/runs/lambda2_train_only_10000`. Choose a new `--run` name for every run; existing training output is never overwritten. The launcher waits until each of the six cards has at least 60,000 MiB free; use `--min-free-mib` to adjust this threshold.

For dynamic worlds alone, `$PY offline/run_dynamic_precompute.py --dry-run` checks the frozen 1,035 train IDs at their real path. Omit `--dry-run` to prepare missing caches. This command does not include the 115 dynamic eval worlds.

## Data used

| Category | Train source | Samples |
| --- | --- | ---: |
| Static worlds | `/home/nvme02/jm/train_dataset/consistency/static/train` | 5,682 |
| Dynamic worlds | `/home/nvme02/jm/train_dataset/consistency/dynamic/train` | 1,035 |
| Text clips | `/home/nvme02/jm/train_dataset/sample_576/train` | 4,600 |
| Finger clips | `/home/nvme02/jm/train_dataset/finger/sample/train` | 9,000 |

The complete IDs, source paths, text-edit eligibility, and model settings are frozen in [`data/train_10000_lambda2_config.json`](data/train_10000_lambda2_config.json). `reproduce.py` checks the source IDs before precomputing or training. It does not use any eval samples.

**Difference from the historical final run:** `/home/nvme02/jm/train/runs/six_gpu_mixed_10000_20261111` included 631 static eval worlds and 510 text eval clips under a prior source policy. This repository recipe excludes them as requested. Consequently it reproduces the 10,000-step λ=2 method and train split, but it is **not the identical sample sequence or checkpoints** from that historical run.

## Runtime requirements

- Linux, six 80 GiB NVIDIA GPUs with CUDA, Python environment `/home/nvme02/jm/envs/wanfun/bin/python` (observed: PyTorch `2.6.0+cu124`, safetensors `0.8.0`, PyAV `18.1.0`, NumPy `2.4.6`).
- DiffSynth-Studio at `/home/nvme02/jm/DiffSynth-Studio`, server checkout commit `974cfa37f27ac55eba3b6d10efa21f876900572d`, plus its Wan 2.2 Fun A14B Control high/low weights, Wan T5, Wan 2.1 VAE, and tokenizer under that checkout's `models/` tree. The server checkout has local changes, so a clean upstream clone at that commit has **not** been established as equivalent. Keep the existing server checkout for this recipe.
- Blender at `/home/nvme01/gjl/anchor81_3500_v2511/tools/blender-5.2.1-linux-x64/blender` for world precomputation.
- `WORLDGPT_TRAIN_ROOT`, `WORLDGPT_PYTHON`, and `WORLDGPT_DIFFSYNTH` may override the default train cache root, Python, and DiffSynth checkout. The frozen source paths still refer to the server dataset layout above.

The repository contains source code and frozen metadata, not the 20,317 training scenes/clips, encoded caches, pretrained model weights, or trained LoRA checkpoints. Existing server caches make the precompute stage resumable. A fresh machine needs those assets before it can train.
