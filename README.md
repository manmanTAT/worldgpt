# WorldGPT

Geometry-Grounded Video Synthesis with Revisit Consistency and Input Fidelity

![Figure 2. Overview of WorldGPT](docs/figure2.png)

[Paper](https://arxiv.org/abs/2612.41293) · [Dataset](https://huggingface.co/datasets/manmanjiangTAT/WorldGPT-Dataset) · [Model weights](https://huggingface.co/manmanjiangTAT/WorldGPT)

## 1. Create the Conda environment

Run from the repository root on Linux with an NVIDIA GPU, the CUDA 12.4 toolkit (`nvcc`), and a C++ compiler. [PyTorch wheels](https://pytorch.org/get-started/previous-versions/) · [nvdiffrast](https://github.com/NVlabs/nvdiffrast/tree/v0.4.0)

```bash
conda create -n worldgpt -c conda-forge python=3.11 pip ffmpeg ninja
conda activate worldgpt
python -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124

export WORLDGPT_PYTHON="$CONDA_PREFIX/bin/python"
export WORLDGPT_DATASET="$PWD/train_dataset"
export WORLDGPT_TRAIN_ROOT="$PWD/worldgpt_state"
export WORLDGPT_DIFFSYNTH="$PWD/train/vendor/DiffSynth-Studio"

git clone --filter=blob:none --no-checkout https://github.com/modelscope/DiffSynth-Studio.git "$WORLDGPT_DIFFSYNTH"
git -C "$WORLDGPT_DIFFSYNTH" checkout --detach 974cfa37f27ac55eba3b6d10efa21f876900572d
python -m pip install -e "$WORLDGPT_DIFFSYNTH" av numpy pillow opencv-python-headless huggingface_hub setuptools wheel
python -m pip install --no-build-isolation 'git+https://github.com/NVlabs/nvdiffrast.git@v0.4.0'
```

## 2. Prepare weights and data

```bash
BASE="$WORLDGPT_DIFFSYNTH/models"
hf download PAI/Wan2.2-Fun-A14B-Control --include 'high_noise_model/*' 'low_noise_model/*' \
  --local-dir "$BASE/PAI/Wan2.2-Fun-A14B-Control"
hf download DiffSynth-Studio/Wan-Series-Converted-Safetensors \
  models_t5_umt5-xxl-enc-bf16.safetensors Wan2.1_VAE.safetensors \
  --local-dir "$BASE/DiffSynth-Studio/Wan-Series-Converted-Safetensors"
hf download Wan-AI/Wan2.1-T2V-1.3B --include 'google/umt5-xxl/*' \
  --local-dir "$BASE/Wan-AI/Wan2.1-T2V-1.3B"
```

Point `WORLDGPT_DATASET` to a native dataset with the required geometry, cameras, frames, and masks. The public download contains MP4s. For generation inputs and Blender setup, see the [dataset construction guide](dataset_construction/README.md).

## 3. Construct the dataset

```bash
(cd dataset_construction/finger && conda env create -f environment.yml)
conda run -n egodex python -c 'import sys; print(sys.executable)'

cp -n dataset_construction/common/build_config.json dataset_construction/common/build.local.json
# Set native_dataset, asset paths, the absolute Blender path, and finger_python.
"${EDITOR:-vi}" dataset_construction/common/build.local.json
python -B dataset_construction/build.py all --check
python -B dataset_construction/build.py all --output "$PWD/result/construction_run" --gpus 0
```

## 4. Precompute training inputs

```bash
precompute/run.sh --gpus 0
python -B train/reproduce.py check
```

## 5. Train the model

```bash
NAME=heldout_10000_v1
python -B train/reproduce.py train --run "$NAME"
```

## 6. Sample after both experts reach step 10,000

```bash
RUN="$WORLDGPT_TRAIN_ROOT/runs/$NAME"
OUT="$PWD/result/$NAME"
ARGS=(--model trained --run "$RUN" --step 10000 --output "$OUT" --gpus 0 --protocol video)
sampling/run.sh batch "${ARGS[@]}"
```

## 7. Evaluate the sampled videos

```bash
evaluation/run.sh metrics "${ARGS[@]}"
```
