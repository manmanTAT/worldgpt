# Static world batch renderer

This directory packages the **actual server production scripts** from
`/home/nvme03/gjl/world_pilot_20261101/scripts` and all 49 scene builders from
`codex_scenes`. `data/split_manifest.json` is the completed production split
record: **6,313 static scenes**, comprising **5,682 train** and **631 eval**.

## Re-render the current 6,313 scenes on the server

The current dataset already contains every approved `geometry/scene.blend` and
camera route. The entry point below reads those frozen inputs and renders the
four A/B color/white tracks into a **separate** output directory. It preserves
the production settings: Blender 5.2.1, Cycles, 576×320, 16 fps, 81 frames,
96 color samples, 16 white samples, and H.264 `libx264 -g 1 -qp 18`.

```bash
cd worldgpt/get_blender/static
python3 run_static.py check
python3 run_static.py run --output-root /path/with/enough/space/static_rerender
```

`check` reads all frozen source IDs and required files without rendering. The
`run` command uses GPUs 0–7 and the server's GPU lease manager by default. To
render one sample first:

```bash
python3 run_static.py run --id antique_shop_t01 \
  --output-root /path/with/enough/space/static_rerender
```

The runner writes `train/<id>` and `eval/<id>` under the output root, with the
Blender file, camera files, 324 PNG frames, four MP4 files, and completion
metadata. It skips complete output and resumes a recognized partial scene.
It will not write into the source dataset. A full second copy requires ample
disk space; choose `--output-root` deliberately. Use `--gpus 0,1,2,3,4,5`,
`--split train`, or `--limit N` to narrow a run. `config.server.json` records
the current server paths; copy and edit it for another environment and pass
`--config`.

## What the production snapshot covers

- `codex_scenes/`: 49 original base-scene builders.
- `production/build_plan.sh`, `pilot_plan.py`, `pilot_lib.py`: build scenes and
  plan A/B camera routes.
- `production/make_all_variants.sh`, `make_variant.py`, `auto_variants.sh`:
  appearance variants.
- `production/pilot_sched.py`, `pilot_render.py`, `render_queue.sh`: GPU
  scheduling, four-track frame rendering, and video encoding.
- `production/qc_pairs.py`, `pilot_verify_cam.py`: original checks.
- `data/catalog_models.json`, `model_sizes.json`, `heldout_scenes.txt`,
  `scheduler_config.json`: small production metadata snapshots.

The files under `production/` are byte-for-byte server snapshots. Their old
entry points refer to the original server working directory and should be
treated as provenance; `run_static.py` is the entry point for the **current**
train/eval dataset. The large model, texture, and HDRI asset library is not
in Git. It remains at `/home/nvme03/gjl/world_pilot_20261101/assets` on the
current server and is referenced by absolute paths inside the saved Blender
scenes.

This recipe **re-renders the saved 6,313 scenes**. It does not reconstruct the
same geometry and camera routes from scratch: the full historical per-scene
planning seed and accepted-route inventory was not preserved in this bundle.
No full 6,313-scene re-render is performed by the upload or by `check`.
