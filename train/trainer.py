#!/home/nvme02/jm/envs/wanfun/bin/python
"""Aligned gtfm8L training: high and low experts, three ranks each."""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from data_paths import ROOT, REPO, PYTHON
TRAINING_PYTHON = PYTHON
if __name__ == '__main__' and Path(sys.prefix).resolve() != TRAINING_PYTHON.parent.parent.resolve():
    if not TRAINING_PYTHON.is_file():
        raise SystemExit('Missing training Python: ' + str(TRAINING_PYTHON))
    os.execv(str(TRAINING_PYTHON), [str(TRAINING_PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]])
import fcntl, subprocess
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone

SHANGHAI_TZ = timezone(timedelta(hours=8))
import argparse, gc, importlib.util, json, os, random, signal, sys, time, traceback
from pathlib import Path
import numpy as np
import torch
from safetensors.torch import save_file
sys.path.insert(0, str(Path(__file__).resolve().parent / 'runtime'))
from schedule import rounds, schedule, ddp_plan
from memory_schema import B_HISTORY_POLICY, MEMORY_VALIDITY_SCHEMA
WORLD_CACHE = ROOT / 'encoded'
CLIP_CACHE = ROOT / 'encoded_clips'
SLOT_DIR = ROOT / 'surface_slots'
EDIT_DIR = ROOT / 'edit_memory_text'

def load_wan_module():
    path = str(REPO / 'examples/wanvideo/model_training/train.py')
    spec = importlib.util.spec_from_file_location('wan_upstream_training', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.WanTrainingModule

def cache_path(cfg, name):
    root = Path(cfg['cache_clip'] if name.startswith(('text_', 'finger_')) else cfg['cache_world'])
    return root / (name + '.pt')

def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.pending')
    tmp.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    tmp.replace(path)

def verify_cache(path, kind):
    c = torch.load(path, map_location='cpu', weights_only=True, mmap=True)
    meta = c.get('meta', {})
    key = meta.get('clip') if kind == 'clip' else meta.get('world', path.stem)
    if key != path.stem or '/eval/' in str(meta) or '/eval/' in str(c.get('live_source', '')):
        raise ValueError('Wrong training cache source: ' + str(path))
    s = c['shared']
    assert tuple(s['input_latents'].shape) == (1, 16, 21, 40, 72), (path, 'input_latents')
    assert tuple(s['y'].shape) == (1, 36, 21, 40, 72), (path, 'control')
    assert tuple(s['reference_latents'].shape) == (1, 16, 1, 40, 72), (path, 'reference')
    assert tuple(c['pos']['context'].shape) == (1, 512, 4096), (path, 'context')
    if kind == 'world':
        if meta.get('b_history_policy') != B_HISTORY_POLICY:
            raise ValueError(f'{path}: B-history cache must be refreshed by precompute')
        for n in ('cross', 'k41'):
            assert tuple(c[n].shape) == (16, 21, 40, 72), (path, n)
            mask=c.get('memory_keep',{}).get(n)
            assert isinstance(mask,torch.Tensor) and mask.dtype==torch.bool and tuple(mask.shape)==(21,20,36), (path,n,'memory_keep')
        assert c['meta'].get('memory_validity_schema')==MEMORY_VALIDITY_SCHEMA,(path,'memory_validity_schema')
    else:
        assert tuple(c['loss_mask'].shape) == (1, 1, 21, 40, 72), (path, 'mask')

def verify_full_conditions(index, edit_cross, corr_attn):
    """Check every cache tensor and required memory/slot against the training contract."""
    for w in index['worlds']:
        name = w['id']
        verify_cache(WORLD_CACHE / (name + '.pt'), 'world')
        if corr_attn:
            with np.load(SLOT_DIR / (name + '.npz'), allow_pickle=False) as z:
                for route in ('A', 'B'):
                    assert tuple(z[route + '_vox'].shape) == (21, 20, 36, 3), (name, route, 'vox')
                    assert tuple(z[route + '_ok'].shape) == (21, 20, 36), (name, route, 'ok')
    for c in index['clips']:
        verify_cache(CLIP_CACHE / (c['id'] + '.pt'), 'clip')
    if edit_cross > 0:
        text = [c['id'] for c in index['clips'] if c['category'] == 'text']
        groups = {}
        for name in text:
            groups.setdefault(name.split('_')[1], []).append(name)
        for name in text:
            if len(groups[name.split('_')[1]]) < 2:
                continue
            memory = torch.load(EDIT_DIR / (name + '.pt'), map_location='cpu', weights_only=True, mmap=True)
            assert tuple(memory['edit'].shape) == (16, 21, 40, 72), (name, 'edit')
            keep=memory.get('memory_keep')
            assert isinstance(keep,torch.Tensor) and keep.dtype==torch.bool and tuple(keep.shape)==(21,20,36),(name,'edit_memory_keep')
            assert memory.get('memory_validity_schema')==MEMORY_VALIDITY_SCHEMA,(name,'memory_validity_schema')
            if memory['peer'] not in groups[name.split('_')[1]]:
                raise ValueError('Text memory peer outside training split: '+name)
            assert memory['peer'] != name, (name, 'peer')
    print('FULL_CONDITIONS_OK', len(index['worlds']), len(index['clips']), flush=True)

def validate_strategy(cfg):
    """This core implements aligned gtfm8L; reject unsupported experimental modes."""
    from reproduce import guard
    guard(cfg)
    opt = cfg['training']
    if not opt.get('aligned_mem', False):
        raise ValueError('This trainer requires aligned_mem=True')
    disabled = ('rgb_consistency', 'geo', 'surf', 'progressive', 'mem_control', 'train_ref_conv', 'persist_lambda', 'mem_lambda', 'slot_consistency')
    active = [name for name in disabled if opt.get(name, False)]
    if active:
        raise ValueError('Unsupported experimental options in this trainer: ' + ', '.join(active))

def synchronize_trainable_parameters(named, world_size):
    """All ranks of one expert must start from rank 0's identical trainable weights."""
    if world_size > 1:
        import torch.distributed as dist
        for parameter in named.values():
            dist.broadcast(parameter.data, src=0)

def average_gradients(named, world_size):
    """Preserve the previous flat gradient average and unused-parameter handling."""
    if world_size <= 1:
        return
    import torch.distributed as dist
    parameters = list(named.values())
    for parameter in parameters:
        if parameter.grad is None:
            parameter.grad = torch.zeros_like(parameter)
    flat = torch.cat([parameter.grad.reshape(-1) for parameter in parameters])
    dist.all_reduce(flat)
    flat /= world_size
    offset = 0
    for parameter in parameters:
        parameter.grad.copy_(flat[offset:offset + parameter.numel()].view_as(parameter))
        offset += parameter.numel()

def validate_run(run):
    cfg = json.loads((run / 'config.json').read_text())
    validate_strategy(cfg)
    if Path(cfg['cache_world']) != WORLD_CACHE or Path(cfg['cache_clip']) != CLIP_CACHE:
        raise ValueError('This project uses the final caches under ' + str(ROOT))
    opt = cfg['training']
    if opt.get('memory_validity_schema')!=MEMORY_VALIDITY_SCHEMA:raise ValueError('Prepared config predates the masked memory runtime; create a new run')
    if Path(opt['slot_dir']) != SLOT_DIR or Path(opt['edit_dir']) != EDIT_DIR:
        raise ValueError("The configured condition directories must match this project's final caches")
    verify_full_conditions(cfg, opt['edit_cross'], opt['corr_attn'])
    print('RUN_VALIDATED', run, len(cfg['worlds']), len(cfg['clips']), flush=True)

def train(cfg, expert, out):
    """Train one high/low expert with the aligned-memory gtfm8L strategy."""
    validate_strategy(cfg)
    from pair_wan_runtime import paths, move, install_mode_labels
    opt = cfg['training']
    if opt.get('memory_validity_schema')!=MEMORY_VALIDITY_SCHEMA:
        raise ValueError('This runtime requires a new masked-memory run config; previous runs stay unchanged')
    forced_world_memory = opt.get('force_world_memory_kind')
    if forced_world_memory not in (None, 'cross', 'k41'):
        raise ValueError('force_world_memory_kind must be cross or k41')
    rgb = bool(opt['rgb_consistency']) and expert == 'low'
    W = int(os.environ.get('WORLD_SIZE', '1'))
    rank = int(os.environ.get('RANK', '0'))
    main_rank = rank == 0
    if opt.get('expected_world_size') is not None and W != opt['expected_world_size']:
        raise ValueError(f"Configured for {opt['expected_world_size']} ranks per expert, got {W}; sample coverage would change")
    if W > 1:
        import torch.distributed as dist
        torch.cuda.set_device(int(os.environ['LOCAL_RANK']))
        dist.init_process_group('nccl')
        assert not rgb, 'rgb consistency is single-process only'
    out.mkdir(parents=True, exist_ok=True)
    statusfile = out / 'status.json'
    started = time.monotonic()
    done = 0

    def status(stage, **kw):
        if main_rank:
            write_json(statusfile, dict(stage=stage, expert=expert, pid=os.getpid(), world_size=W, completed_steps=done, total_steps=opt['steps'], seconds=time.monotonic() - started, **kw))

    def stop(*_):
        raise KeyboardInterrupt('SIGTERM')
    signal.signal(signal.SIGTERM, stop)
    status('loading')
    try:
        WanTrainingModule = load_wan_module()
        seed = opt['seed'] + int(expert == 'low') + 1000 * rank
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        if W > 1:
            devices = [torch.device('cuda', int(os.environ['LOCAL_RANK']))]
        else:
            n = torch.cuda.device_count()
            assert n == 1, (n, rgb)
            devices = [torch.device(f'cuda:{i}') for i in range(n)]
        dd = devices[0]
        files, tok = paths(expert)
        module = WanTrainingModule(model_paths=json.dumps(files[:1]), tokenizer_path=tok, lora_base_model='dit', lora_rank=opt['lora_rank'], lora_target_modules=opt['lora_targets'], task='sft:train', device='cpu', use_gradient_checkpointing=True)
        pipe = module.pipe
        pipe.device = str(dd)
        dit = pipe.dit.to(dd)
        for name, p in dit.named_parameters():
            if p.requires_grad:
                assert 'lora_' in name
                p.data = p.data.float()
        install_mode_labels(dit, dd)
        geo = bool(opt.get('geo'))
        surf = bool(opt.get('surf'))
        slots = {}
        aligned = bool(opt.get('aligned_mem'))
        import pair_wan_runtime_aligned as al
        assert not surf and (not geo)
        fn = al.model_fn
        corr = bool(opt.get('corr_attn'))
        if corr:
            import pair_wan_runtime_corr as cr, pair_wan_runtime_surf as sf
            cr.install_corr(dit, beta_init=float(opt.get('corr_init', 0)))
            for blk in dit.blocks:
                blk.self_attn.corr_b.data = blk.self_attn.corr_b.data.to(dd)
        prog = bool(opt.get('progressive'))
        named = {k: p for k, p in dit.named_parameters() if p.requires_grad}
        assert named and all(('lora_' in k or k == 'route_mode_embedding' or k.startswith(('geo_embed.', 'surface_ops.', 'ref_conv.')) or k.endswith('self_attn.corr_b') for k in named))
        synchronize_trainable_parameters(named, W)
        import hashlib
        h=hashlib.sha256()
        for parameter in named.values():h.update(parameter.detach().cpu().contiguous().numpy().tobytes())
        initial_hash=h.hexdigest()
        if W>1:
            gathered=[None]*W
            dist.all_gather_object(gathered,initial_hash)
            assert len(set(gathered))==1, 'Trainable initialization differs across ranks'
        write_json(out/f'initial_rank{rank}.json',dict(rank=rank,expert=expert,sha256=initial_hash,rank0_broadcast=True))
        optimizer = torch.optim.AdamW(list(named.values()), lr=opt['learning_rate'], weight_decay=0.01)
        ids = torch.where(pipe.scheduler.timesteps >= opt['boundary'] * 1000 if expert == 'high' else pipe.scheduler.timesteps < opt['boundary'] * 1000)[0]
        worlds = {w['id']: w for w in cfg['worlds']}
        clips = {c['id']: c for c in cfg.get('clips', [])}
        if W > 1:
            plan = [s[rank] for s in ddp_plan(sorted(worlds), cfg.get('clips', []), opt['steps'], W, opt['seed'])]
        else:
            plan = schedule(sorted(worlds), opt['steps'], opt['seed'], cfg.get('clips', []))
        cache = {}
        for k in {n for n, _ in plan}:
            path = cache_path(cfg, k)
            cache[k] = torch.load(path, map_location='cpu', weights_only=True, mmap=True)
            if k in worlds and cache[k]['meta'].get('b_history_policy') != B_HISTORY_POLICY:
                raise ValueError(f'{path}: B-history cache must be refreshed by precompute')
        if corr and (not surf):
            for k in {n for n, _ in plan if n in worlds}:
                slots[k] = {r: sf.load_slots(Path(opt['slot_dir']) / (k + '.npz'), r) for r in 'AB'}
        p_edit = float(opt.get('edit_cross', 0))
        allowed_text_edits = set(opt['allowed_text_edit_ids'])
        log = (out / ('steps.jsonl' if main_rank else f'steps_rank{rank}.jsonl')).open('a', buffering=1)
        status('ready', trainable_parameters=sum((p.numel() for p in named.values())), rgb_consistency=rgb)
        for name, mode in plan:
            tick = time.monotonic()
            c = cache[name]
            shared = move(c['shared'], dd, torch.bfloat16)
            positive = move(c['pos'], dd, torch.bfloat16)
            clean = shared['input_latents']
            if mode == 'CROSS' and 'cross_target_latents' in c:
                clean = c['cross_target_latents'].to(dd, dtype=torch.bfloat16)
            history = None
            memmask = None
            memory_kind = None
            if mode == 'CROSS' and name in worlds:
                m = c
                memory_kind = forced_world_memory or ('cross' if float(torch.rand(1)) < 0.5 else 'k41')
                history = m[memory_kind][None].to(dd, dtype=torch.bfloat16)
                memmask = m['memory_keep'][memory_kind]
            tm = Path(opt['edit_dir']) / (name + '.pt')
            if name.startswith('text_') and name in allowed_text_edits and tm.exists() and (float(torch.rand(1)) < p_edit):
                mode = 'CROSS'
                edit = torch.load(tm, map_location='cpu', weights_only=True)
                if edit['peer'] not in allowed_text_edits or edit['peer']==name or edit['peer'].split('_')[1]!=name.split('_')[1]:
                    raise ValueError('Invalid text memory peer: '+name)
                history = edit['edit'][None].to(dd, dtype=torch.bfloat16)
                memmask = edit['memory_keep']
                memory_kind = 'text_edit'
            pass
            k = ids[torch.randint(len(ids), (1,)).item()]
            timestep = pipe.scheduler.timesteps[k].reshape(1).to(dd, dtype=torch.float32)
            sigma = float(pipe.scheduler.sigmas[k])
            noise = torch.randn_like(clean)
            noisy = pipe.scheduler.add_noise(clean, noise, timestep)
            target = pipe.scheduler.training_target(clean, noise, timestep)
            frame_t = None
            inr = None
            for d in devices:
                torch.cuda.reset_peak_memory_stats(d)
            hist = None
            decoded_frames = []
            with torch.autocast('cuda', dtype=torch.bfloat16):
                gk = {}
                if corr:
                    cr.CTX['E'] = cr.codes(slots[name]['B'], mem=slots[name]['B'] if aligned and history is not None else None, device=dd, seed=done, memory_keep=memmask) if name in slots else None
                pred = fn(dit=dit, **dict(shared, **positive, latents=noisy, use_gradient_checkpointing=True), timestep=timestep, history_mode=mode.lower(), history_latents=history, history_keep=memmask, **gk)
                err = (pred.float() - target.float()).square()
                fm = err.mean()
                region = None
                fmask = torch.ones_like(err)
                if name in clips and bool(c['loss_mask'].any()):
                    m = c['loss_mask'].to(dd).float().expand_as(err) * fmask
                    region = (err * m).sum() / m.sum().clamp_min(1)
                    lam = opt['region_lambda']
                    fm = (fm + lam * region) / (1 + lam)
                loss = fm * pipe.scheduler.training_weight(timestep).to(dd)
                cons = None
            assert bool(torch.isfinite(loss))
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            average_gradients(named, W)
            norm = torch.nn.utils.clip_grad_norm_(list(named.values()), 1.0)
            if not bool(torch.isfinite(norm)):
                raise FloatingPointError('nonfinite gradient')
            optimizer.step()
            done += 1
            rec = dict(step=done, world=name, mode=mode, memory_kind=memory_kind, memory_tokens=int(memmask.sum()) if memmask is not None else 0, kind=clips[name]['category'] if name in clips else 'world', sigma=sigma, loss=float(loss.detach()), fm=float(fm.detach()), region=float(region.detach()) if region is not None else None, cons=float(cons.detach()) if cons is not None else None, rgb={kk: float(v.detach()) for kk, v in hist.items()} if hist else None, decoded_frames=len(decoded_frames), grad_norm=float(norm), seconds=round(time.monotonic() - tick, 2), dit_peak_GiB=round(torch.cuda.max_memory_allocated(dd) / 2 ** 30, 1))
            log.write(json.dumps(rec) + '\n')
            if done % 10 == 0:
                print('STEP', json.dumps(rec), flush=True)
                status('training', last=rec)
            if main_rank and (done % opt['save_every'] == 0 or done == opt['steps']):
                save_file({k: p.detach().cpu().contiguous() for k, p in named.items() if 'lora_' in k}, str(out / f'step-{done:06d}.safetensors'))
                save_file({'route_mode_embedding': dit.route_mode_embedding.detach().cpu().contiguous()}, str(out / f'mode-{done:06d}.safetensors'))
                if corr:
                    save_file({k: p.detach().cpu().contiguous() for k, p in named.items() if k.endswith('self_attn.corr_b')}, str(out / f'corr-{done:06d}.safetensors'))
                print('SAVED', done, flush=True)
            del shared, positive, clean, history, pred, fm, loss, noisy, target, noise, hist, err, region, cons
            if done % 20 == 0:
                gc.collect()
                torch.cuda.empty_cache()
        log.close()
        status('complete')
    except BaseException as e:
        status('stopped' if isinstance(e, KeyboardInterrupt) else 'failed', error=str(e), traceback=traceback.format_exc())
        raise

def resolve_run_directory(value):
    runs = (ROOT / 'runs').resolve()
    path = Path(value)
    run = (runs / path).resolve()
    if run == runs or not run.is_relative_to(runs) or not (run/'config.json').is_file():
        raise ValueError('Use a release run prepared by reproduce.py train --run NAME')
    return run


def protect_training_outputs(run):
    """Prepared configs are reusable; trained weights and step logs are never overwritten."""
    for expert in ('high', 'low'):
        folder = run / expert
        if not folder.exists():
            continue
        weights = list(folder.glob('*.safetensors'))
        records = [p for p in folder.glob('steps*.jsonl') if p.stat().st_size]
        status = folder / 'status.json'
        progressed = status.exists() and json.loads(status.read_text()).get('completed_steps', 0) > 0
        if weights or records or progressed:
            raise ValueError(str(folder) + ' already has training output; select a new --run name')
    path = run / 'config.json'
    if path.exists():
        cfg = json.loads(path.read_text())
        if cfg['training'].get('expected_world_size', 3) != 3:
            raise ValueError('Automatic launch uses three ranks per expert')

def gpu_free_memory():
    result = subprocess.run(['nvidia-smi', '--query-gpu=index,memory.free', '--format=csv,noheader,nounits'], check=True, capture_output=True, text=True, timeout=15)
    free = {}
    for line in result.stdout.splitlines():
        index, amount = line.split(',', 1)
        free[int(index.strip())] = int(amount.strip())
    if not set(range(6)).issubset(free):
        raise RuntimeError('Six GPUs with physical indices 0..5 are required')
    return free

def wait_for_six_gpus(minimum_free_mib=60000):
    previous = None
    while True:
        free = gpu_free_memory()
        available = sum((free[i] >= minimum_free_mib for i in range(6)))
        if all(free[i] >= minimum_free_mib for i in range(6)):
            print('GPUS_READY 6/6', flush=True)
            return
        if available != previous:
            print(f'WAIT_GPU {available}/6 have at least {minimum_free_mib} MiB free', flush=True)
            previous = available
        time.sleep(30)

def stop_expert_processes(processes):
    """Only signal process groups created by this launcher."""
    for process in processes.values():
        if process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
    for process in processes.values():
        try:
            process.wait(timeout=20)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait(timeout=5)

def run_expert_processes(run):
    log_dir = run / 'logs'
    log_dir.mkdir(parents=True, exist_ok=True)
    script = str(Path(__file__).resolve())
    processes = {}
    groups = (('high', '0,1,2', 29811), ('low', '3,4,5', 29812))
    with ExitStack() as streams:
        try:
            for expert, devices, port in groups:
                environment = os.environ.copy()
                environment.update(CUDA_VISIBLE_DEVICES=devices, WORLDGPT_RUN=str(run), DIFFSYNTH_SKIP_DOWNLOAD='True', PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1')
                command = [str(TRAINING_PYTHON), '-m', 'torch.distributed.run', '--nproc_per_node', '3', '--master_port', str(port), script, '--stage', 'train', '--expert', expert]
                stream = streams.enter_context((log_dir / (expert + '.log')).open('a'))
                processes[expert] = subprocess.Popen(command, env=environment, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
                print('EXPERT_STARTED', expert, 'pid', processes[expert].pid, 'GPUs', devices, 'log', log_dir / (expert + '.log'), flush=True)
            pending = set(processes)
            while pending:
                for expert in list(pending):
                    code = processes[expert].poll()
                    if code is None:
                        continue
                    if code != 0:
                        raise RuntimeError(f"{expert} expert failed (exit {code}); see {log_dir / (expert + '.log')}")
                    pending.remove(expert)
                    print('EXPERT_COMPLETE', expert, flush=True)
                if pending:
                    time.sleep(1)
        finally:
            stop_expert_processes(processes)

def launch_training(args):
    """One Python entry handles preparation, two torchrun groups, and cleanup."""
    if 'LOCAL_RANK' in os.environ or 'RANK' in os.environ:
        raise ValueError('Distributed workers must use --stage train; do not recursively launch')
    if args.world_size != 3:
        raise ValueError('The six-GPU launcher requires --world-size 3')
    reports = ROOT / 'reports'
    reports.mkdir(parents=True, exist_ok=True)
    with (reports / '.training.launch.lock').open('w') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('Another training launcher is active') from None
        run = resolve_run_directory(args.run)
        protect_training_outputs(run)
        print('RUN', run, flush=True)
        def terminate(*_):
            raise KeyboardInterrupt('training launcher terminated')
        previous = signal.signal(signal.SIGTERM, terminate)
        try:
            validate_run(run)
            wait_for_six_gpus(args.min_free_mib)
            write_json(run/'launch_status.json',dict(stage='training',started=datetime.now(SHANGHAI_TZ).isoformat()))
            run_expert_processes(run)
            cfg=json.loads((run/'config.json').read_text())
            if cfg.get('evaluate_after_training',False):
                evaluation=run/'evaluation'
                write_json(run/'launch_status.json',dict(stage='evaluating',output=str(evaluation)))
                environment=dict(os.environ,WGPT_RUN=str(run),WGPT_EVAL_BASE=str(evaluation),
                    WGPT_EVAL_MODEL='gtfm8L_masked',WGPT_EVAL_STEP=str(cfg['training']['steps']))
                with (run/'logs/evaluation.log').open('a') as stream:
                    job=subprocess.Popen([str(TRAINING_PYTHON),'-u',str(Path(__file__).resolve().parent/'eval/eval.py'),'--run',str(run),'--step',str(cfg['training']['steps']),'--model','both','--stage','all'],env=environment,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
                    try:
                        if job.wait()!=0:raise RuntimeError('Evaluation failed; see '+str(run/'logs/evaluation.log'))
                    finally:
                        if job.poll() is None:
                            os.killpg(job.pid,signal.SIGTERM)
                            try:job.wait(timeout=20)
                            except subprocess.TimeoutExpired:
                                os.killpg(job.pid,signal.SIGKILL);job.wait()
            write_json(run/'launch_status.json',dict(stage='complete',finished=datetime.now(SHANGHAI_TZ).isoformat()))
        except BaseException as error:
            write_json(run/'launch_status.json',dict(stage='failed',error=repr(error),finished=datetime.now(SHANGHAI_TZ).isoformat()))
            raise
        finally:
            signal.signal(signal.SIGTERM, previous)
    print('TRAINING_COMPLETE run=' + str(run), flush=True)

def main():
    parser = argparse.ArgumentParser(description='Validate caches and launch high and low experts on six GPUs.')
    parser.add_argument('--stage', choices=['launch','plan','check','validate','train'])
    preview = parser.add_mutually_exclusive_group()
    preview.add_argument('--dry-run', action='store_true', help='show the release plan')
    preview.add_argument('--check', action='store_true', help='check the prepared training caches')
    parser.add_argument('--run', help='directory prepared by reproduce.py')
    parser.add_argument('--expert', choices=['high', 'low'], help='internal rank-worker argument')
    parser.add_argument('--min-free-mib', type=int, default=60000)
    parser.add_argument('--world-size', type=int, default=3)
    args = parser.parse_args()
    if args.min_free_mib <= 0 or args.world_size != 3:
        parser.error('Use positive --min-free-mib and --world-size 3')
    if args.stage and (args.dry_run or args.check):
        parser.error('Use either --stage or a preview flag')
    args.stage = 'plan' if args.dry_run else 'check' if args.check else args.stage or 'launch'
    if bool(args.expert) != (args.stage == 'train'):
        parser.error('The internal --stage train worker requires --expert')
    torch.set_num_threads(4)
    if args.stage == 'plan':
        from reproduce import release_plan
        print(json.dumps(release_plan(), indent=2))
    elif args.stage in ('check', 'validate'):
        validate_run(Path(args.run) if args.run else ROOT/'current')
    elif args.stage == 'launch':
        if not args.run:
            parser.error('Use reproduce.py train --run NAME')
        launch_training(args)
    else:
        run = resolve_run_directory(args.run or os.environ['WORLDGPT_RUN'])
        cfg = json.loads((run/'config.json').read_text())
        train(cfg, args.expert, run/args.expert)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('TRAINING_INTERRUPTED', flush=True)
        raise SystemExit(130)
