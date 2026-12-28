<h1 align="center">WorldGPT</h1>

<p align="center"><strong>Geometry-Grounded Video Synthesis with Revisit Consistency and Input Fidelity</strong></p>

<p align="center">
  <a href="https://arxiv.org/abs/2612.41293"><img src="https://img.shields.io/badge/arXiv-b31b1b?style=flat-square&amp;logo=arxiv&amp;logoColor=white" alt="Paper on arXiv"></a>
  <a href="https://huggingface.co/manmanjiangTAT/WorldGPT"><img src="https://img.shields.io/badge/Model-f4be43?style=flat-square&amp;logo=huggingface&amp;logoColor=black" alt="Model weights on Hugging Face"></a>
  <a href="https://huggingface.co/datasets/manmanjiangTAT/WorldGPT-Dataset"><img src="https://img.shields.io/badge/Dataset-2c6b53?style=flat-square&amp;logo=huggingface&amp;logoColor=white" alt="WorldGPT Dataset on Hugging Face"></a>
  <a href="https://manmantat.github.io/worldgpt-site/"><img src="https://img.shields.io/badge/Project%20Page-385b84?style=flat-square" alt="Project page and interactive demos"></a>
</p>

WorldGPT generates a textured video from a textureless geometry render, an RGB reference image, and a text prompt. Region-aware training helps preserve lettering and hand poses. Geometry-aligned appearance memory carries scene details across camera revisits.

<p align="center">
  <img src="docs/figure2.png" width="900" alt="WorldGPT overview showing geometry-conditioned video synthesis and appearance memory across camera views.">
</p>

[Quick start](#quick-start) · [Dataset](#dataset) · [Training](#training) · [Evaluation](#evaluation) · [Citation](#citation)

## Quick start

### Install dependencies

Run these commands from the repository root on Linux with an NVIDIA GPU. The [requirements file](requirements.txt) installs the CUDA 12.4 builds of PyTorch and torchvision and the pinned DiffSynth-Studio revision.

```bash
conda create -n WorldGPT python=3.11 pip
conda activate WorldGPT
pip install -r requirements.txt
```

### Download the model weights

Download the base model and the WorldGPT step-10,000 checkpoint with [one script](download_weights.sh). [Model card](https://huggingface.co/manmanjiangTAT/WorldGPT)

```bash
bash download_weights.sh
```

### Optional: Run an example

Use an 81-frame white-model video and an RGB reference image, both at 576 × 320.

```bash
bash sampling/run.sh single --checkpoint checkpoints/WorldGPT \
  --white white.mp4 --reference reference.png --output result/example
```

The generated video is saved to `result/example/video.mp4`.

## Dataset

The public release contains **24,030 samples** in 32 TAR archives. Text and hand samples each have one white-model and textured video pair. Consistency samples have paired renders for two camera routes. [Dataset card and downloads](https://huggingface.co/datasets/manmanjiangTAT/WorldGPT-Dataset) · [Dataset construction guide](dataset_construction/README.md)

| Subset | Train | Evaluation | Total |
| --- | ---: | ---: | ---: |
| Text | 4,600 | 510 | 5,110 |
| Hand motion | 9,000 | 1,000 | 10,000 |
| Static revisit consistency | 5,682 | 631 | 6,313 |
| Dynamic revisit consistency | 2,347 | 260 | 2,607 |
| **Total** | **21,629** | **2,401** | **24,030** |

The Hugging Face archives contain MP4s. To reconstruct the dataset or reproduce training, prepare the native data with geometry, cameras, frames, and masks. Follow the [construction guide](dataset_construction/README.md) for Blender, assets, and configuration.

## Training

Training is optional when using the released checkpoint.

<details>
<summary>Train a new checkpoint</summary>

Prepare the native dataset in `train_dataset/` or set `WORLDGPT_DATASET` to its location. Configure Blender 5.2.1 in `dataset_construction/common/build.local.json`. Precomputation requires the CUDA 12.4 toolkit and a C++ compiler. The training recipe uses six GPUs.

```bash
export WORLDGPT_DIFFSYNTH="${WORLDGPT_DIFFSYNTH:-$PWD/train/vendor/DiffSynth-Studio}"
DIFFSYNTH_REV=974cfa37f27ac55eba3b6d10efa21f876900572d
git init "$WORLDGPT_DIFFSYNTH"
git -C "$WORLDGPT_DIFFSYNTH" fetch --depth 1 https://github.com/modelscope/DiffSynth-Studio.git "$DIFFSYNTH_REV"
git -C "$WORLDGPT_DIFFSYNTH" checkout --detach "$DIFFSYNTH_REV"

pip install setuptools wheel ninja
pip install --no-build-isolation "git+https://github.com/NVlabs/nvdiffrast.git@v0.4.0"
python -B train/reproduce.py precompute --gpus 0
python -B train/reproduce.py check
python -B train/reproduce.py train --run heldout_10000_v1
```

</details>

## Evaluation

Download the published evaluation split (13.86 GB), then sample and score the videos with the released checkpoint.

```bash
bash evaluation/run.sh download
WORLDGPT_DATASET="$PWD/eval_data" bash evaluation/run.sh all \
  --model trained --run checkpoints/WorldGPT --output result/release_eval
```

## Citation

Find the citation and BibTeX export on the [arXiv paper page](https://arxiv.org/abs/2612.41293).
