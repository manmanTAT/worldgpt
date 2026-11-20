# Dynamic world dataset generator

This repository reproduces the **approved 1,150 dynamic scenes** in the current
`consistency/dynamic/{train,eval}` dataset: 23 animated assets × 50 source scenes,
with the original 1,035/115 train/eval split. It uses the frozen accepted job
plan in `data/manifest.json`; it does not rerun candidate selection or visual
approval. Each completed scene has a Blender file, A/B color and white videos,
81 frames at 16 fps and 576×320, cameras and verification metadata.

## One command on the current server

From anywhere on the current server:

```bash
/home/nvme02/jm/envs/wanfun/bin/python /home/nvme02/jm/dynamic_generator/run_dynamic.py run
```

The command is resumable. It skips complete, verified scenes. To generate a
separate copy, append `--output-root /path/to/new/dynamic`.
Inspect inputs and progress without rendering by replacing `run` with `check`.

`config.server.json` points to the current server's input and tool locations.
For another machine, copy and edit that JSON and pass `--config /path/to/config.json`.
`--gpus 0,1,2,3,4,5,6,7` is the default. The server config uses the existing
GPU lease manager so unrelated GPU jobs can coexist.

## Required inputs

- Static source scenes under `static/{train,eval}/<source>/geometry/scene.blend`,
  including their A/B camera files. The current server has all 1,150 sources.
- 23 approved `assets/<asset>/animated.blend` files. These total roughly 1.2 GiB
  for the full library and are **not** included in Git.
- Blender 5.2.1 with Cycles and CUDA; Python with Pillow and
  `imageio-ffmpeg` (the current `wanfun` environment has them).

The first fresh run bakes the desk lamp's wire placement asset into the work
directory automatically. Rendered scenes and logs stay outside the repository.
The frozen job plan, profile data, eval IDs, and exterior source catalog are in
`data/`. The original batch generator lives on the server at
`/home/nvme03/jm/dynamic/scripts/expansion_23x50_20261107`; this repository
packages the final accepted plan with its scene builder and renderer.

## Layout

- `run_dynamic.py`: input checks, train/eval layout, build and render queue.
- `src/build_expansion.py`: Blender scene construction and camera export.
- `src/render_pair.py`: A/B color and white frame rendering.
- `src/render_all.py`: frame validation, encoding and GPU lease execution.
- `src/exterior.py`, `src/bake_wires.py`: special scene and asset handling.
- `data/manifest.json`: approved placements for all 1,150 jobs.
- `data/profiles.json`: approved asset geometry and checksums.

If a build leaves an incomplete output directory, the runner stops that job and
reports its log. Inspect or move that partial directory before retrying; it
never overwrites a scene directory without inspection.
