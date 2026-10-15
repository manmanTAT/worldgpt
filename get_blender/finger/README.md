# EgoDex 数据生成

从 EgoDex 素材自动生成三维动画、两路视频和手部掩码，裁剪后按连续编号写入 `sample`，最终完整样本总数达到 **10000 条**后停止生成与入库。每条为 **81 帧、16 fps、576 × 320**，不生成 comparison、overlay 或额外预览图。

需要 Linux x86_64、支持 bfloat16 的 NVIDIA GPU 和兼容 CUDA 12.4 的驱动，以及足够的磁盘空间。第一次运行需要联网下载环境、四个公开模型、固定版本的上游源码、Blender 和素材。

## 运行

在项目目录执行：

```bash
bash run.sh
```

脚本自动准备 Conda / Python 3.11 环境、PyTorch 2.6.0 / CUDA 12.4、FFmpeg、运行库、四个公开模型、上游依赖源码和 Blender 5.2.0，然后执行下载、建模、渲染、裁剪、连续编号入库。已有服务器 `.venv` 或显式指定的 `EGODEX_PYTHON` 会直接复用。已下载的依赖和模型会复用，无需重复下载。

手部分割权重从[作者公开地址](https://github.com/guglielmocamporese/hands-segmentation-pytorch/blob/master/scripts/download_model_checkpoint.sh)自动下载，处理 Google Drive 大文件确认并校验 SHA256。运行环境需要能访问 Google Drive；若无法访问，可通过 `HANDSEG_CHECKPOINT_URL` 指定同一权重的可访问镜像，或通过 `HANDSEG_CHECKPOINT` 使用已有文件。下载失败会明确报错，不会使用缺失或校验不符的权重继续生成。

默认使用所有可见物理显卡，每卡最多 12 个总任务，总任务并发最多 96。每卡默认最多 4 个模型处理进程、2 个 Blender 渲染进程，其余任务等待对应阶段的空闲位置，避免 GPU 驱动初始化拥堵；可用 `model_jobs_per_gpu`、`render_jobs_per_gpu` 调整。深度、SAM 和辅助手部分割推理使用 GPU；辅助手部分割保持完整 float32 精度。视频编解码线程数随任务配置限制，避免多进程重复创建大量线程。路径、并发和最终数量在 `config.toml` 中配置；`config.local.toml` 可覆盖本机设置并被 Git 忽略。修改 `workers_per_gpu`、`max_active`、`threads`、`model_jobs_per_gpu`、`render_jobs_per_gpu` 后，调度器每 15 秒读取一次，新任务按新设置启动，现有任务继续完成。最终数量包含 `sample` 中已有完整样本，排除的素材不计入。原生成批次完成后若数量不足，程序自动扩展生成任务，直到达到最终目标。

GPU 推理额度在 CPU 预检查完成后才获取，使素材准备与 CUDA 推理重叠。Blender 按显卡和渲染槽常驻复用，任务之间保留 GPU 上下文，空闲 900 秒后自动退出；最终样本达到目标后，空闲渲染器立即退出。每条仍保存包含全部 81 帧形变的独立 `.blend`，再从该文件读取场景并逐帧校验几何与渲染结果。批量顶点写入使用 Blender 的优化接口，运行日志记录模型准备、保存、重载和渲染耗时。

程序按需读取 EgoDex Part 1 ZIP 中的成员，无需先下载整包。先检查 30 Hz 标注的帧数，时长不足 81 / 16 秒的素材在提取 RGB 视频前淘汰。被质量筛选或无法完整裁剪的素材会跳过。生成原始数据放在 `sample_new`；通过裁剪、文件校验并入库后删除对应中间文件。中断后重新执行同一条 bash 命令可继续：已完整通过质量检查的输入，以及已完成全部 81 帧几何验证的渲染结果会复用，未完成步骤重新执行。达到目标后再次执行不会新增样本。

## 输出和源码

```text
sample/
├── grain/0001.mp4
├── white/0001.mp4
├── blender/0001.blend
└── mask/0001/
    ├── union/0001.png ... 0081.png
    ├── left/0001.png ... 0081.png
    ├── right/0001.png ... 0081.png
    ├── labels/0001.png ... 0081.png
    └── metadata.json
```

训练样本使用四位编号 `0001`、`0002` 等。若已有评估集放在 `sample/eval` 下，该目录使用相同结构并独立编号；停止数量按训练集与评估集的完整样本数之和计算，新增训练样本从训练集末尾编号继续。

`union` 的黑色区域为手部保留区域，`left/right` 的白色区域为对应手部；`labels` 为 0 背景、1 左手、2 右手。`.blend` 保存原三维场景，视频以裁剪后的尺寸交付。

自有 Python 代码仅六个文件：`settings.py` 配置与模型准备，`pipeline.py` 多卡调度与数量控制，`worker.py` 素材与打包，`generate.py` 深度与手部处理，`render.py` GPU 绑定与动画渲染，`crop.py` 裁剪与入库。模型依赖源码从 Depth Anything V2 和 SAM 2 的上游仓库自动下载到 `runtime/work/vendor`，使用固定提交版本并逐文件校验 SHA256。仓库不包含源码压缩包、模型或数据；来源见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

模型、环境、素材缓存、运行日志和断点状态放在项目旁的 `runtime` 目录；源码目录中的 `assets/data/tools/work` 是指向运行资源的链接，不会提交到 Git。运行中的数据库和缓存用于恢复任务，请保留。环境清单为 `environment.yml`，安装器来自 [Miniforge](https://github.com/conda-forge/miniforge)。
