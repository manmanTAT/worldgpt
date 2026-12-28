# Evaluation

The default plan covers 891 world pairs, 510 text clips and 1,000 hand clips. It uses the evaluation IDs in [release.json](../data/release.json).

## Evaluate the public release

Complete the [quick start](../../README.md#quick-start) to install dependencies and download the checkpoint. Download the five evaluation archives (13.86 GB) and unpack the paired MP4s into a separate directory. [WorldGPT-Dataset](https://huggingface.co/datasets/manmanjiangTAT/WorldGPT-Dataset)

```bash
hf download manmanjiangTAT/WorldGPT-Dataset --repo-type dataset \
  --include "*/eval/part-*.tar" --local-dir WorldGPT-Dataset

export WORLDGPT_DATASET="$PWD/eval_data"
for subset in consistency/static consistency/dynamic text finger; do
  case "$subset" in
    text) destination=sample_576 ;;
    finger) destination=finger/sample ;;
    *) destination="$subset" ;;
  esac
  mkdir -p "$WORLDGPT_DATASET/$destination/eval"
  for shard in WorldGPT-Dataset/"$subset"/eval/part-*.tar; do
    tar -xf "$shard" -C "$WORLDGPT_DATASET/$destination/eval"
  done
done
```

Sample and score the released checkpoint using the video protocol.

```bash
python -B train/eval/eval.py --stage all --model trained --protocol video \
  --run checkpoints/WorldGPT --output result/release_eval
```

Use `--datasets text --clips text_0001_0010` with a separate output directory for a one-clip run. Set `--model both` to include the original Wan control model, or point `--run` at your own trained checkpoint. The video protocol scores decoded RGB frames and writes MAE, MSE and pooled PSNR to `video_metrics.json`. A zero MSE yields a null PSNR.

## Geometry and cross-route evaluation

The geometry protocol requires native renders plus geoflow, correspondence and visibility arrays. Cross-view sampling and some memory experiments also need pixel maps. Use the prepared native evaluation data for these protocols. The video scores measure a different quantity from correspondence-based metrics. Label the protocol with every result.

The optional finger VAE worker uses the VAE under `$WORLDGPT_DIFFSYNTH/models/`. Use `--baseline` to override the default `result/wan_original/finger_eval_1000/{id}.mp4` template.
