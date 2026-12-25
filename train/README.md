# Training WorldGPT

Run `train/reproduce.py` from the directory containing `train/`. On the NJ server this is `/home/nvme02/jm`. In a full clone it is the repository root. The training index contains 8,029 world pairs and 13,600 clips. Evaluation uses a separate index. The runner checks the split digest, the complete list of IDs and source paths, and the text-edit peer assignments before training.

## Server environment

```bash
cd /home/nvme02/jm
export WORLDGPT_DATASET=/home/nvme02/jm/train_dataset
export WORLDGPT_TRAIN_ROOT=/home/nvme02/jm/worldgpt_state
export WORLDGPT_DIFFSYNTH=/home/nvme02/jm/train/vendor/DiffSynth-Studio
export WORLDGPT_PYTHON=/home/nvme02/jm/envs/wanfun/bin/python
PY="$WORLDGPT_PYTHON"
"$PY" train/reproduce.py inspect --deep
"$PY" train/reproduce.py precompute --dry-run
```

The default DiffSynth checkout is `train/vendor/DiffSynth-Studio` relative to the directory containing `train/`. Its files and pretrained weights are excluded from Git. Set `WORLDGPT_DIFFSYNTH` to use a separate checkout. Model runs, evaluation caches and reports live under `WORLDGPT_TRAIN_ROOT` in `runs/`, `eval/` and `reports/`. Keep historical runs separate from the corrected training split. Use absolute paths on other hosts. The server environment includes PyTorch 2.6.0+cu124, safetensors, PyAV, NumPy and Pillow. The pipeline depends on the server's modified DiffSynth-Studio checkout, Wan2.2 Fun A14B Control high and low weights, T5, Wan 2.1 VAE and the tokenizer under its `models/` tree. See [model_paths.py](runtime/model_paths.py) for the layout and [prepare_world.py](offline/prepare_world.py) for the Blender 5.2.1 and library paths. The Blender and production scripts need server-specific assets and tools.

| Native dataset path under WORLDGPT_DATASET | Train | Evaluation |
| --- | ---: | ---: |
| `consistency/static` | 5,682 | 631 |
| `consistency/dynamic` | 2,347 | 260 |
| `sample_576` | 4,600 | 510 |
| `finger/sample` | 9,000 | 1,000 |

Each directory contains `train/` and `eval/`. The release ID list was derived from TAR member names. To rebuild it independently, run `"$PY" train/splits.py /path/to/WorldGPT-Dataset --native "$WORLDGPT_DATASET" --output /tmp/new-split.json` with a fresh output path.

## Prepare a fresh state

The server already has `current/train_index.json`, `current/eval_index.json` and `current/config.json` under `WORLDGPT_TRAIN_ROOT`. Skip setup when reusing this state.

On a new host set an unused state root. If importing trusted historical caches, first run `"$PY" train/import_cache.py /path/to/pre_calculate`. It creates hard links for reusable training caches and records exclusions in `import_report.json`. The source and destination must share a filesystem. Removing one file name leaves the other intact. Treat shared files as immutable and replace regenerated files atomically. Keep evaluation maps and slots separate under `$WORLDGPT_TRAIN_ROOT/eval/`. Next run `"$PY" train/reproduce.py index` once. It refuses to overwrite an existing index directory.

## Prepare caches and train

B-history uses the earliest valid source frame among the first 41 frames of B with
source index strictly below the target index. Old world caches are reported as
outdated. Run precomputation to re-encode their B-history latents before starting
a new training run. Existing target, control, and CROSS latents are preserved
during this migration. Existing evaluation maps can be reused because sampling
filters their B source indices before rendering and token masking.

Run GPU commands only on allocated devices. The following example uses GPU 0 for preprocessing. Select `--only dynamic`, `--only static`, `--only clips` or `--only edits` to prepare one group at a time.

```bash
"$PY" train/reproduce.py precompute --gpus 0
"$PY" train/reproduce.py check
"$PY" train/reproduce.py train --run release_10000
```

The launcher requires all training caches. Text edits must use another training variant of the same scene. Each invocation needs a fresh run name. The high and low experts each run 10,000 optimizer steps on three ranks, using GPUs 0–2 and 3–5 respectively. Each step uses a world pair, a text clip and a hand clip. The launcher waits for 60,000 MiB free per device by default. The recipe starts from base weights with fresh rank-16 LoRA, seed 42, learning rate 0.0001, region weight 2 and checkpoints every 1,000 steps.

See [the configuration template](data/train_10000_lambda2_config.json) and [release IDs](data/release.json). Runs are written to `$WORLDGPT_TRAIN_ROOT/runs/`. A historical mixed checkpoint should never initialize this clean training run.
