"""Model loading, inference and sample output for the evaluation pipeline."""
import json
import multiprocessing as mp
import os
from pathlib import Path
import queue
import subprocess
import time
import traceback

from eval_plan import config_for_checkpoint, NEGATIVE, PROMPT, complete, outputs_for, prepare_jobs, write_json
from memory_schema import B_HISTORY_POLICY, b_history_valid


def load_pipeline(cfg, model):
    import torch
    from safetensors.torch import load_file
    from pair_wan_runtime import paths, install_mode_labels
    import pair_wan_runtime_aligned as aligned
    import pair_wan_runtime_corr as corr
    from diffsynth.pipelines.wan_video import WanVideoPipeline, ModelConfig
    if cfg['masked_memory'] and cfg['masked_memory'] is not False:
        saved = config_for_checkpoint(cfg['run']).get('memory_validity_schema')
        if saved != aligned.MEMORY_VALIDITY_SCHEMA:
            raise ValueError('Unsupported memory validity schema: ' + str(saved))
    limit = float(os.environ.get('WGPT_SAMPLE_VRAM_GIB', '48'))
    cap = os.environ.get('WGPT_SAMPLE_CUDA_CAP_GIB')
    if cap:
        total = torch.cuda.get_device_properties(0).total_memory
        torch.cuda.set_per_process_memory_fraction(min(1., float(cap)*1024**3/total), 0)
    models, tokenizer = paths('both')
    storage = dict(offload_dtype=torch.bfloat16, offload_device='cpu', onload_dtype=torch.bfloat16,
                   onload_device='cpu', preparing_dtype=torch.bfloat16, preparing_device='cuda',
                   computation_dtype=torch.bfloat16, computation_device='cuda')
    pipe = WanVideoPipeline.from_pretrained(torch_dtype=torch.bfloat16, device='cuda', use_usp=False,
        model_configs=[ModelConfig(path=m, **storage) for m in models],
        tokenizer_config=ModelConfig(path=tokenizer), vram_limit=limit)
    info = {}
    corr.CTX['E'] = None
    if model == 'original':
        return pipe, info
    info.update(aligned=True, memory_validity=cfg['masked_memory'])
    for expert, module in (('high', pipe.dit), ('low', pipe.dit2)):
        files = cfg['weights'][expert]
        pipe.load_lora(module, files['step']['path'], alpha=1, hotload=True)
        assert sum(bool(getattr(m, 'lora_A_weights', [])) for m in module.modules()) == 160
        install_mode_labels(module, 'cpu')
        with torch.no_grad():
            module.route_mode_embedding.copy_(load_file(files['mode']['path'])['route_mode_embedding'])
        module.route_mode_embedding.requires_grad_(False)
        info[expert] = dict(lora=files['step']['path'], lora_sha256=files['step']['sha256'],
                            labels=files['mode']['path'], labels_sha256=files['mode']['sha256'])
        if cfg['corr_attention']:
            corr.install_corr(module, beta_init=0.)
            state = load_file(files['corr']['path'])
            with torch.no_grad():
                for i, block in enumerate(module.blocks):
                    block.self_attn.corr_b.data.copy_(state[f'blocks.{i}.self_attn.corr_b'])
            info[expert].update(corr=files['corr']['path'], corr_sha256=files['corr']['sha256'])
    info['corr'] = cfg['corr_attention']
    return pipe, info


def video(path):
    import av
    from PIL import Image
    path = Path(path)
    if path.is_dir():
        frames = [Image.open(p).convert('RGB') for p in sorted(path.glob('*.png'))]
    else:
        with av.open(str(path)) as container:
            frames = [f.to_image().convert('RGB') for f in container.decode(video=0)]
    assert len(frames) == 81 and all(im.size == (576, 320) for im in frames), path
    return frames


def world_inputs(world, route):
    """Read native renders or the paired MP4s from the public release."""
    directory = world / route
    white_frames = directory / f'render_{route}_white'
    control = video(white_frames if white_frames.is_dir() else directory / f'{route}_white.mp4')
    color_frame = directory / f'render_{route}_color' / '0001.png'
    if color_frame.is_file():
        from PIL import Image
        with Image.open(color_frame) as image:
            return control, image.convert('RGB')

    import av
    color_video = directory / f'{route}_color.mp4'
    with av.open(str(color_video)) as stream:
        frame = next(stream.decode(video=0), None)
        if frame is None or (frame.width, frame.height) != control[0].size:
            raise ValueError(f'Expected a 576x320 reference frame in {color_video}')
        return control, frame.to_image().convert('RGB')


def render_memory(white, source_frames, src, xy, limit=None):
    # Same bilinear color lookup and float16 map coordinates as the completed benchmark.
    import torch
    out = white.clone()
    ok = src >= 0
    if limit is not None:
        ok &= src < limit
    t, y, x = torch.nonzero(ok, as_tuple=True)
    s = src[t, y, x].long()
    u = xy[t, y, x, 0].clamp(0, white.shape[2] - 1)
    v = xy[t, y, x, 1].clamp(0, white.shape[1] - 1)
    x0, y0 = u.floor().long(), v.floor().long()
    x1, y1 = (x0 + 1).clamp(max=white.shape[2] - 1), (y0 + 1).clamp(max=white.shape[1] - 1)
    fx, fy = (u - x0)[:, None], (v - y0)[:, None]
    f = source_frames
    values = f[s, y0, x0] * (1-fx) * (1-fy) + f[s, y0, x1] * fx * (1-fy) + f[s, y1, x0] * (1-fx) * fy + f[s, y1, x1] * fx * fy
    out[t, y, x] = values
    return out, float(ok.float().mean())


def encode_memory(pipe, rendered):
    import torch
    from PIL import Image
    images = [Image.fromarray(frame.clamp(0, 255).byte().cpu().numpy()) for frame in rendered]
    with torch.inference_mode():
        return pipe.vae.encode(pipe.preprocess_video(images), device='cuda', tiled=True)[0].to(torch.bfloat16).cpu()


def sampling_args(cfg, control, reference, prompt=PROMPT):
    return dict(prompt=prompt, negative_prompt=NEGATIVE, control_video=control, reference_image=reference,
                height=320, width=576, num_frames=81, seed=cfg['seed'], cfg_scale=cfg['cfg_scale'],
                num_inference_steps=cfg['sampling_steps'], switch_DiT_boundary=.875, tiled=True)


def save_output(frames, output, metadata):
    from diffsynth.utils.data import save_video
    output.mkdir(parents=True, exist_ok=True)
    folder = output / 'frames'
    folder.mkdir(exist_ok=True)
    assert len(frames) == 81
    for i, image in enumerate(frames):
        image.save(folder / f'{i:06d}.png')
    save_video(frames, str(output / 'video.mp4'), fps=16, quality=7)
    write_json(output / 'meta.json', metadata)


def generate_world(pipe, cfg, info, model, world, route, mode, history_dir, output):
    if complete(output, cfg, model):
        return
    import numpy as np
    import torch
    import pair_wan_runtime as base
    import pair_wan_runtime_aligned as aligned
    import pair_wan_runtime_corr as corr
    import pair_wan_runtime_surf as surface
    started = time.monotonic()
    world = Path(world)
    control, reference = world_inputs(world, route)
    history, keep = None, None
    if mode in ('cross', 'k41'):
        with np.load(Path(cfg['maps']) / (world.name + '.npz')) as maps:
            key = 'A' if mode == 'cross' else 'B'
            src = torch.from_numpy(maps[key + '_src']).cuda()
            xy = torch.from_numpy(maps[key + '_xy'].astype(np.float32)).cuda()
        white = torch.stack([torch.from_numpy(np.asarray(im, dtype=np.float32)) for im in control]).cuda()
        colors = torch.stack([torch.from_numpy(np.asarray(im, dtype=np.float32)) for im in video(history_dir)]).cuda()
        if mode == 'k41':
            targets = torch.arange(src.shape[0], device=src.device)[:, None, None]
            src = src.masked_fill(~b_history_valid(src, targets), -1)
        rendered, _ = render_memory(white, colors, src, xy)
        pipe.load_models_to_device(['vae'])
        history = encode_memory(pipe, rendered)[None].to('cuda', dtype=torch.bfloat16)
        pipe.load_models_to_device([])
        if info.get('memory_validity'):
            keep = aligned.memory_keep(src >= 0)
        del white, colors, rendered, src, xy
    if model == 'original':
        base.attach(pipe, 'self', None)
    else:
        aligned.attach(pipe, 'cross' if history is not None else 'self', history, history_keep=keep)
    if info.get('corr'):
        slots = surface.load_slots(Path(cfg['slots']) / (world.name + '.npz'), route)
        corr.CTX['E'] = corr.codes(slots, mem=slots if history is not None else None,
                                   device='cuda', seed=0, memory_keep=keep)
    try:
        with torch.inference_mode():
            result = pipe(**sampling_args(cfg, control, reference))
    finally:
        corr.CTX['E'] = None
    metadata = dict(world=world.name, route=route, mode=mode,
        history=str(history_dir) if history_dir else None, seed=cfg['seed'], steps=cfg['sampling_steps'],
        cfg_scale=cfg['cfg_scale'], checkpoints=info, memory_tokens=int(keep.sum()) if keep is not None else None,
        seconds=round(time.monotonic()-started, 1))
    if mode == 'k41':
        metadata['b_history_policy'] = B_HISTORY_POLICY
    save_output(result, output, metadata)


def generate_clip(pipe, cfg, info, model, clip, output):
    if complete(output, cfg, model):
        return
    import torch
    import pair_wan_runtime as base
    import pair_wan_runtime_corr as corr
    started = time.monotonic()
    grain, control = video(clip['grain']), video(clip['white'])
    mode, peer = 'self', None
    edit_path = clip.get('edit_memory')
    if edit_path and model == 'trained':
        import pair_wan_runtime_aligned as aligned
        edit = torch.load(edit_path, map_location='cpu', weights_only=True)
        peer = edit['peer']
        if peer != clip['edit_peer']:
            raise ValueError('Unexpected text edit peer')
        history = edit['edit'][None].to('cuda', dtype=torch.bfloat16)
        aligned.attach(pipe, 'cross', history, history_keep=edit['memory_keep'])
        mode = 'cross'
    else:
        base.attach(pipe, 'self', None)
    corr.CTX['E'] = None
    with torch.inference_mode():
        result = pipe(**sampling_args(cfg, control, grain[0], clip['prompt']))
    save_output(result, output, dict(id=clip['id'], category=clip['category'], mode=mode, peer=peer, seed=cfg['seed'],
        steps=cfg['sampling_steps'], cfg_scale=cfg['cfg_scale'], checkpoints=info, seconds=round(time.monotonic()-started, 1)))


def generate_sms(pipe, cfg, info, world_id, output):
    if complete(output, cfg, 'trained'):
        return
    import numpy as np
    import torch
    import pair_wan_runtime_aligned as aligned
    import pair_wan_runtime_corr as corr
    import pair_wan_runtime_surf as surface
    started = time.monotonic()
    world = Path(cfg['world_paths'][world_id])
    control, reference = world_inputs(world, 'B')
    with np.load(Path(cfg['maps']) / (world_id + '.npz')) as maps:
        src = torch.from_numpy(maps['B_src']).cuda().long()
        xy = torch.from_numpy(maps['B_xy'].astype(np.float32)).cuda()
    src = torch.where(src <= torch.arange(81, device='cuda').view(81, 1, 1)-8, src, torch.full_like(src, -1))
    white = torch.stack([torch.from_numpy(np.asarray(im, dtype=np.float32)) for im in control]).cuda()
    keep = aligned.memory_keep(src >= 0) if info.get('memory_validity') else None
    state = dict(memory=None, refresh=[])
    self_codes = memory_codes = None
    if info.get('corr'):
        slots = surface.load_slots(Path(cfg['slots']) / (world_id + '.npz'), 'B')
        self_codes = corr.codes(slots, device='cuda', seed=0)
        memory_codes = corr.codes(slots, mem=slots, device='cuda', seed=0, memory_keep=keep)
    def model_fn(*args, **kwargs):
        corr.CTX['E'] = memory_codes if state['memory'] is not None else self_codes
        return aligned.model_fn(*args, history_mode='cross' if state['memory'] is not None else 'self',
            history_latents=state['memory'], history_keep=keep if state['memory'] is not None else None, **kwargs)
    pipe.model_fn = model_fn
    scheduler, original_step = pipe.scheduler, pipe.scheduler.step
    def step(model_output, timestep, sample, **kwargs):
        i = int(torch.argmin((scheduler.timesteps-timestep.cpu()).abs()))
        sigma = float(scheduler.sigmas[i])
        next_sigma = float(scheduler.sigmas[i+1]) if i+1 < len(scheduler.sigmas) else 0.
        if 0 < next_sigma < .875:
            x0 = (sample-sigma*model_output).to(pipe.torch_dtype)
            pipe.load_models_to_device(['vae'])
            with torch.inference_mode():
                decoded = pipe.vae.decode(x0, device='cuda', tiled=True, tile_size=(30,52), tile_stride=(15,26))
            frames = torch.stack([torch.from_numpy(np.asarray(im, dtype=np.float32)) for im in pipe.vae_output_to_video(decoded)]).cuda()
            rendered, coverage = render_memory(white, frames, src, xy)
            state['memory'] = encode_memory(pipe, rendered)[None].to('cuda', dtype=torch.bfloat16)
            state['refresh'].append((i, round(next_sigma,3), round(coverage,3)))
            pipe.load_models_to_device(pipe.in_iteration_models_2 if next_sigma < .875 else pipe.in_iteration_models)
        return original_step(model_output, timestep, sample, **kwargs)
    scheduler.step = step
    try:
        with torch.inference_mode():
            result = pipe(**sampling_args(cfg, control, reference))
    finally:
        scheduler.step = original_step
        corr.CTX['E'] = None
    save_output(result, output, dict(world=world_id, mode='sms', sigma=.875, gap=8, every=1,
        refresh=state['refresh'], seed=cfg['seed'], steps=cfg['sampling_steps'], cfg_scale=cfg['cfg_scale'],
        checkpoints=info, seconds=round(time.monotonic()-started, 1)))


def execute_job(pipe, cfg, info, model, job):
    paths = outputs_for(cfg, model, job)
    if job['kind'] != 'world':
        generate_clip(pipe, cfg, info, model, job, paths[0])
        return
    by_name = {p.name: p for p in paths if '_sms' not in str(p.parent.parent)}
    world = Path(cfg['world_paths'][job['id']])
    for name in ('A_self', 'B_self', 'B_cross', 'B_selfmem41'):
        if name not in by_name:
            continue
        route = 'A' if name == 'A_self' else 'B'
        mode = 'cross' if name == 'B_cross' else 'k41' if name == 'B_selfmem41' else 'self'
        history = by_name['A_self'] / 'frames' if mode == 'cross' else by_name['B_self'] / 'frames' if mode == 'k41' else None
        generate_world(pipe, cfg, info, model, world, route, mode, history, by_name[name])
    if 'B_chunk41' in by_name and not complete(by_name['B_chunk41'], cfg, model):
        frames = video(by_name['B_self'] / 'frames')[:41] + video(by_name['B_selfmem41'] / 'frames')[41:]
        save_output(frames, by_name['B_chunk41'], dict(world=job['id'], mode='chunk41', seed=cfg['seed'],
            steps=cfg['sampling_steps'], cfg_scale=cfg['cfg_scale'], checkpoints=info,
            chunk1='B_self[0:41]', chunk2='B_selfmem41[41:81]'))
    if 'sms' in cfg['extras'] and model == 'trained':
        generate_sms(pipe, cfg, info, job['id'], paths[-1])


def worker(gpu, cfg, model, jobs, results):
    os.environ.update(CUDA_VISIBLE_DEVICES=gpu, DIFFSYNTH_SKIP_DOWNLOAD='True', TOKENIZERS_PARALLELISM='false')
    import torch
    from contextlib import redirect_stdout, redirect_stderr
    torch.set_num_threads(2)
    log = Path(cfg['output']) / 'logs' / f'{model}_gpu{gpu}.log'
    with log.open('a', buffering=1) as stream, redirect_stdout(stream), redirect_stderr(stream):
        try:
            pipe, info = load_pipeline(cfg, model)
            while True:
                job = jobs.get()
                if job is None:
                    break
                execute_job(pipe, cfg, info, model, job)
                results.put(dict(model=model, id=job['id'], status='complete', gpu=gpu))
        except BaseException:
            traceback.print_exc()
            results.put(dict(model=model, status='failed', gpu=gpu, error=traceback.format_exc()))
            raise


def sample(cfg, on_complete=None):
    (Path(cfg['output']) / 'logs').mkdir(parents=True, exist_ok=True)
    ctx = mp.get_context('spawn')
    for model in cfg['models']:
        pending, counts = prepare_jobs(cfg, model, adopt=True)
        print('SAMPLE_PLAN', json.dumps(counts), flush=True)
        if not pending:
            continue
        wait_for_gpus(cfg['gpus'][:len(pending)])
        jobs, results = ctx.Queue(), ctx.Queue()
        gpus = cfg['gpus'][:len(pending)]
        for job in pending:
            jobs.put(job)
        for _ in gpus:
            jobs.put(None)
        processes = [ctx.Process(target=worker, args=(gpu, cfg, model, jobs, results)) for gpu in gpus]
        rows = []
        try:
            for process in processes:
                process.start()
            while len(rows) < len(pending):
                try:
                    result = results.get(timeout=2)
                except queue.Empty:
                    if not any(p.is_alive() for p in processes):
                        break
                    continue
                rows.append(result)
                print('SAMPLE_PROGRESS', len(rows), '/', len(pending), json.dumps(result), flush=True)
                if result['status'] == 'failed':
                    raise RuntimeError(result['error'])
                if on_complete is not None and result['status'] == 'complete':
                    on_complete(model, result['id'])
            for process in processes:
                process.join()
            if len(rows) != len(pending) or any(p.exitcode for p in processes):
                raise RuntimeError('Sampling incomplete; inspect evaluation/logs')
        finally:
            for process in processes:
                if process.is_alive():
                    process.terminate()
            for process in processes:
                if process.pid:
                    process.join()


def wait_for_gpus(gpus):
    minimum = int(os.environ.get("WGPT_SAMPLE_MIN_FREE_MIB", "60000"))
    announced = False
    while True:
        response = subprocess.run(['nvidia-smi','--query-gpu=index,memory.free','--format=csv,noheader,nounits'],
                                  capture_output=True,text=True,check=True)
        free = {line.split(',')[0].strip():int(line.split(',')[1]) for line in response.stdout.splitlines()}
        if all(free.get(gpu,0)>=minimum for gpu in gpus):
            return
        if not announced:
            print(f'WAIT_GPU: waiting for {minimum} MiB free on selected GPUs; other jobs are untouched',flush=True)
            announced = True
        time.sleep(15)


