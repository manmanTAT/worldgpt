# Third-party components

Dependency source, model checkpoints and tools are downloaded at runtime, not
redistributed in this Git repository. `settings.py` pins upstream source commits
and checks each downloaded source file against its SHA256 digest. Upstream
license files are downloaded alongside the corresponding source.

| Component | Upstream | Pinned source revision |
| --- | --- | --- |
| Depth Anything V2 | https://github.com/DepthAnything/Depth-Anything-V2 | `a561b849ebae10a6f5ef49e26c83cbbcd36c71bf` |
| SAM 2 | https://github.com/facebookresearch/sam2 | `2b90b9f5ceec907a1c18123530e92e794ad901a4` |

Model and dataset references:

- [Depth Anything V2 Large](https://huggingface.co/depth-anything/Depth-Anything-V2-Large):
  downloaded separately; consult the checkpoint's published terms.
- [SAM 2](https://github.com/facebookresearch/sam2): official SAM 2.1 Tiny checkpoint.
- [MediaPipe Hand Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker):
  official `.task` model, downloaded separately.
- [Hands Segmentation in PyTorch](https://github.com/guglielmocamporese/hands-segmentation-pytorch):
  the RGB DeepLabV3 checkpoint is downloaded from the Google Drive file specified
  in the author's `scripts/download_model_checkpoint.sh`. Its expected SHA256 is
  `53faaed054fd65018d42eec2d8999d9443d44da19f8d3a049a653902fe5b463f`.
- [EgoDex](https://github.com/apple-aiml-research/ml-egodex): dataset source.
- [Blender](https://www.blender.org/about/license/): installed separately.
- [Miniforge](https://github.com/conda-forge/miniforge): automatic Conda installation.

No repository-wide license for first-party code is assigned by this notice.
