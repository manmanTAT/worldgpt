# Training WorldGPT

Run `train/reproduce.py` from the repository root with the project environment activated. The training index contains 8,029 world pairs and 13,600 clips. Evaluation uses a separate index. The runner checks the split digest, the complete list of IDs and source paths, and the text-edit peer assignments before training.

## Training setup

Complete the [quick start installation](../README.md#1-install-dependencies) and download the base weights first. Training and precomputation also need the DiffSynth-Studio example scripts. Fetch the same revision as `requirements.txt` into the directory that already holds the base weights.

```bash
export WORLDGPT_DIFFSYNTH="${WORLDGPT_DIFFSYNTH:-$PWD/train/vendor/DiffSynth-Studio}"
DIFFSYNTH_REV=974cfa37f27ac55eba3b6d10efa21f876900572d
git init "$WORLDGPT_DIFFSYNTH"
git -C "$WORLDGPT_DIFFSYNTH" fetch --depth 1 https://github.com/modelscope/DiffSynth-Studio.git "$DIFFSYNTH_REV"
git -C "$WORLDGPT_DIFFSYNTH" checkout --detach "$DIFFSYNTH_REV"
```

Geometry precomputation also requires the CUDA 12.4 toolkit (`nvcc`), a C++ compiler, and nvdiffrast. [nvdiffrast installation guide](https://github.com/NVlabs/nvdiffrast/tree/v0.4.0)

```bash
pip install setuptools wheel ninja
pip install --no-build-isolation "git+https://github.com/NVlabs/nvdiffrast.git@v0.4.0"
```

## Environment

```bash
export WORLDGPT_DATASET="$PWD/train_dataset"
export WORLDGPT_TRAIN_ROOT="$PWD/worldgpt_state"
export WORLDGPT_DIFFSYNTH="${WORLDGPT_DIFFSYNTH:-$PWD/train/vendor/DiffSynth-Studio}"
export WORLDGPT_PYTHON="$(python -c 'import sys; print(sys.executable)')"
PY="$WORLDGPT_PYTHON"
"$PY" train/reproduce.py inspect --deep
"$PY" train/reproduce.py precompute --dry-run
```

The default DiffSynth checkout is `train/vendor/DiffSynth-Studio` relative to the repository root. Its files and pretrained weights are excluded from Git. Set `WORLDGPT_DIFFSYNTH` to use a separate checkout. Model runs, evaluation caches and reports live under `WORLDGPT_TRAIN_ROOT` in `runs/`, `eval/` and `reports/`. Keep historical runs separate from the corrected training split. The Python entry points default to the active interpreter. The shell wrappers use `python3` unless `WORLDGPT_PYTHON` is set. See [model_paths.py](runtime/model_paths.py) for the weight layout and [prepare_world.py](offline/prepare_world.py) for Blender 5.2.1 and asset requirements.

| Native dataset path under WORLDGPT_DATASET | Train | Evaluation |
| --- | ---: | ---: |
| `consistency/static` | 5,682 | 631 |
| `consistency/dynamic` | 2,347 | 260 |
| `sample_576` | 4,600 | 510 |
| `finger/sample` | 9,000 | 1,000 |

Each directory contains `train/` and `eval/`. The release ID list was derived from TAR member names. To rebuild it independently, run `"$PY" train/splits.py "$PWD/WorldGPT-Dataset" --native "$WORLDGPT_DATASET" --output "$PWD/new-split.json"` with a fresh output path.

## Prepare a fresh state

If `current/train_index.json`, `current/eval_index.json` and `current/config.json` already exist under `WORLDGPT_TRAIN_ROOT`, skip index creation.

On a new host set an unused state root. If importing trusted historical caches, first run `"$PY" train/import_cache.py "$PWD/pre_calculate"`. It creates hard links for reusable training caches and records exclusions in `import_report.json`. The source and destination must share a filesystem. Removing one file name leaves the other intact. Treat shared files as immutable and replace regenerated files atomically. Keep evaluation maps and slots separate under `$WORLDGPT_TRAIN_ROOT/eval/`. Next run `"$PY" train/reproduce.py index` once. It refuses to overwrite an existing index directory.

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
