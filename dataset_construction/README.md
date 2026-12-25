# WorldGPT Dataset Construction

This project constructs three types of video data and reproduces the release layout of 24,030 samples.

| Task | Train | Evaluation | Total |
|---|---:|---:|---:|
| Text | 4,600 | 510 | 5,110 |
| Hand motion | 9,000 | 1,000 | 10,000 |
| Static consistency | 5,682 | 631 | 6,313 |
| Dynamic consistency | 2,347 | 260 | 2,607 |
| **Total** | **21,629** | **2,401** | **24,030** |

Each video has 81 frames at 576 × 320 and 16 fps. Text and hand motion contain a pair of white and RGB videos. Consistency contains two camera routes with two tracks each. The full release comprises 65,900 MP4 files.

## Run / 运行

Resource paths in `common/build.local.json` are relative to `dataset_construction/` unless absolute. Store static and animated assets in `consistency/static/assets/` and `consistency/dynamic/assets/`. Keep the mother scenes, catalog and fonts together in `text/scene_library/` with fonts in its `fonts/` subdirectory. Hand models, tools and the Python environment live in `finger/assets/models/`, `finger/tools/` and `finger/.venv/`. Shared Blender, FFmpeg and their dependencies live in `runtime/`. Keep native inputs in the separate dataset directory. Use `asset_remap` for paths embedded in historical Blender files. Each key is an original path prefix and each value identifies the current resource directory.

Set paths in `common/build.local.json` using `common/build_config.json` as a template. Supply the original assets, Blender with Cycles CUDA, FFmpeg and the frozen native dataset. Install the hand dependencies using `finger/environment.yml` and `finger/requirements.txt`, or supply a compatible existing Python environment.

```bash
python3 -B build.py all --check
python3 -B build.py text --output /path/to/output --gpus 0
python3 -B build.py finger --output /path/to/output --gpus 0
python3 -B build.py consistency --output /path/to/output --gpus 0
# Run all three sequentially:
python3 -B build.py all --output /path/to/output --gpus 0
```

Use `--limit 1` with a fresh output directory for a small test. Outputs contain paired videos and construction records. Temporary render frames and intermediate geometry are cleaned after successful publication. Raw data and runtime state remain physically separate.

## Directory layout

- `text/` contains unique scene builders, text-slot normalization, Chinese lettering generation, appearance variation, camera visibility checks and paired rendering. Supply the 101 original mother scenes and fonts under `text/scene_library`.
- `finger/` contains EgoDex source selection, depth estimation, hand segmentation, Blender surface reconstruction, cropping and publication. Supply weights under `finger/assets/models`; the installer obtains missing supported dependencies and weights. See [third-party notices](finger/THIRD_PARTY_NOTICES.md).
- `consistency/` contains static scene builders, A/B route planning, appearance variants, moving-object and human-motion placement, and a renderer for frozen geometry. Static models and materials are shared with text in `consistency/static/assets`. Dynamic assets live in `consistency/dynamic/assets`.
- `common/` contains the shared configuration, construction manifests, validation, packaging, and shared Blender asset-path utilities.

The hand pipeline uses `finger/work/vendor/` for pinned source dependencies. New construction runs keep their state with the selected output. Historical hand queues and databases are provenance records stored separately from the construction project. The native train and evaluation samples stay in the dataset directory.

### Construction details and reproduction scope

Text uses 51 × 51 + 50 × 50 + 9 original-lettering samples. It regenerates new artwork and appearance variations from mother scenes when possible. For retained original lettering, undocumented layout adjustments or a rejected variant, it rerenders the corresponding **single merged Blender project** with GRAIN and WHITE scenes and records the reason. The source lettering plans have been verified for 5,101 jobs. In the final set of 5,110 merged projects, 5,005 passed pixel equality checks against the original pair. The 105 remaining projects passed scene and camera checks and retain documented pixel differences. The original 20 commercial/public layouts share one signage builder; the 50 diverse layouts and independent residential/shop builders also remain.

Hand motion reconstructs visible surfaces from EgoDex source-view footage with relative depth and hand segmentation. New accepted clips are deterministically split 9,000 / 1,000. Historical source windows and the exact old split cannot be regenerated in full. The release includes 916 known source episodes shared across the train/eval boundary as separate halves.

Consistency rerenders all 8,920 approved scenes and A/B cameras from frozen Blender geometry. Static source builders preserve the original scene generation, ray-tested camera planning and appearance variation methods. Dynamic source planners retain the original 23 × 50 placements and the final human root-motion implementation. Original human model and animation packages, their licenses, and the 16 pre-correction animated models with native root tracks are stored in `consistency/dynamic/assets/original_sources/`. The source routine `consistency/dynamic/production/human_rootmotion_v2_20261107/fix_assets.py` regenerates the corrected model from these inputs. The final recipe manifest covers 2,607 dynamic cases, including the 700 additional object cases and 757 human cases. Some historical planning attempts and original accepted seeds are missing, so the source planners cannot guarantee identical geometry and camera trajectories in a fresh generation.

The official release remains available at [WorldGPT-Dataset](https://huggingface.co/datasets/manmanjiangTAT/WorldGPT-Dataset). The source code retains the original construction logic and the frozen sample identifiers. Reconstructed videos can differ in appearance and encoded bytes.

## Validate and package

```bash
python3 -B build.py inspect check
python3 -B build.py inspect show text train 0200_0000
python3 -B build.py test
python3 -B build.py pack /path/to/train_dataset --reference
```

The final command checks the native 65,900-video inventory and 32-shard reference layout without writing archives. To pack regenerated data, use `build.py pack /path/to/output --layout release --output /path/to/shards`.

## 中文说明

只用根目录的 `build.py` 运行文字、手指和一致性构造。三个模块保留必要的原始建模与生成逻辑，共享文件放在 `common`。正式训练集留在独立路径，文字仅以 GRAIN/WHITE 双场景单文件作为历史重渲染输入。不能原样复现的历史样本在构造记录里说明。
