# Evaluation

The default plan covers 891 world pairs, 510 text clips and 1,000 hand clips. It uses the evaluation IDs in [release.json](../data/release.json). Select a fresh model run trained on the corrected split for held-out reporting.

Run from the repository root after activating your Python environment. Set `WORLDGPT_TRAIN_ROOT` and `WORLDGPT_DATASET` if you store runs or data elsewhere.

```bash
PY="${WORLDGPT_PYTHON:-python3}"
RUN="${WORLDGPT_TRAIN_ROOT:-$PWD/worldgpt_state}/runs/release_10000"
"$PY" train/eval/eval.py --model trained --run "$RUN" --stage plan
```

For a small smoke test on an allocated GPU, select a clip and use the same arguments for both stages.

```bash
ARGS=(--model trained --run "$RUN" --datasets text --clips text_0001_0010 --output "$RUN/text_smoke")
"$PY" train/eval/eval.py "${ARGS[@]}" --stage sample --gpus 0
"$PY" train/eval/eval.py "${ARGS[@]}" --stage metrics --gpus 0
```

For all examples, omit the subset arguments and choose a new output directory. Use `--model both` to sample the original and trained models. The default self mode and video protocol score decoded RGB frames and write per-sample MAE, MSE and pooled PSNR in `video_metrics.json`. A zero MSE yields a null PSNR.

The optional geometry protocol needs geoflow, correspondence and visibility arrays. Cross-view sampling and some memory experiments also need pixel maps. The MP4 archives do not include those inputs. The video scores measure a different quantity from correspondence-based metrics. Label the protocol with every result.

The optional finger VAE worker uses the VAE under `$WORLDGPT_DIFFSYNTH/models/`. Use `--baseline` to override the default `result/wan_original/finger_eval_1000/{id}.mp4` template.
