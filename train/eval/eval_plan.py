#!/usr/bin/env python3
"""Eight-GPU evaluation: original weights or trained weights, SELF or CROSS input."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / 'runtime'))
from data_paths import DATASET, PYTHON, ROOT
from reproduce import frozen
from memory_schema import B_HISTORY_POLICY
from splits import NATIVE

TEXT_PYTHON = Path(os.environ.get('WORLDGPT_EVAL_PYTHON', str(PYTHON)))
import hashlib
import json
import time
DEFAULT_RUN = ROOT / 'runs/release_10000'
WORLD_ROOT = DATASET / 'consistency'
BENCH_JSON = HERE.parent / 'data/release.json'
MAPS = ROOT / 'eval/pixel_maps'
SLOTS = ROOT / 'eval/surface_slots'
TEXT = DATASET / NATIVE['text'] / 'eval'
FINGER = DATASET / NATIVE['finger'] / 'eval'
PROMPT = 'A realistic indoor scene. Preserve the appearance shown in the reference image and follow the white geometry control video.'
TEXT_PROMPT = 'A video of a scene with signs and text. Preserve the visible lettering and scene structure. Preserve the appearance shown in the reference image and follow the motion in the control video.'
FINGER_PROMPT = 'A natural video of hands performing an action. Preserve the appearance shown in the reference image and follow the motion in the control video.'
NEGATIVE = 'blurry, low quality, distorted'


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name('.' + path.name + '.pending')
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    temporary.replace(path)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def clip_subset(text_root=None):
    groups=frozen()['eval']
    for category, source, prompt in [('text', Path(text_root or TEXT), TEXT_PROMPT),
                                     ('finger', FINGER, FINGER_PROMPT)]:
        if source.resolve() != (DATASET/NATIVE[category]/'eval').resolve():
            raise ValueError('Specify the release eval source. Use WORLDGPT_DATASET for an alternate dataset root')
        for name in groups[category]:
            mask = source/'mask'/name
            if category=='finger':
                mask = mask/'union'
            yield dict(id=category+'_'+name,category=category,grain=str(source/'grain'/(name+'.mp4')),
                       white=str(source/'white'/(name+'.mp4')),mask=str(mask),prompt=prompt)


def config_for_checkpoint(run):
    path = Path(run)/'config.json'
    if path.is_file():
        return json.loads(path.read_text())['training']
    return json.loads((HERE.parent/'data/train_10000_lambda2_config.json').read_text())['training']


def expert_files(run, step, corr=False):
    weights = {}
    for expert in ('high','low'):
        weights[expert] = {}
        for stem in ('step','mode', *(['corr'] if corr else [])):
            path=Path(run)/expert/f'{stem}-{step:06d}.safetensors'
            if not path.is_file():
                raise FileNotFoundError(path)
            weights[expert][stem]=dict(path=str(path),sha256=sha256(path))
    return weights


def make_config(args):
    run = Path(args.run).resolve()
    output = Path(args.output).resolve() if args.output else run / 'evaluation'
    training = config_for_checkpoint(run) if args.model!='original' else {}
    models = ['original', 'trained'] if args.model == 'both' else [args.model]
    if 'trained' in models and not training:
        raise FileNotFoundError('A trained run requires config.json: ' + str(run))
    if args.model == 'original' and args.mode == 'cross':
        raise ValueError('Original supports SELF; CROSS requires the trained memory pathway')
    extras = [x for x in args.extra.split(',') if x]
    if any(x not in ('sms', 'k41') for x in extras):
        raise ValueError('--extra accepts sms,k41')
    if extras and 'trained' not in models:
        raise ValueError('Self-memory experiments require trained weights')
    for feature in ('geo', 'surf', 'progressive', 'mem_control', 'train_ref_conv'):
        if training.get(feature):
            raise ValueError('This evaluator supports the current aligned-memory strategy; unsupported: ' + feature)
    gpus = args.gpus.split(',')
    if not gpus or len(gpus) != len(set(gpus)) or any(not x.isdecimal() for x in gpus):
        raise ValueError('--gpus must contain distinct GPU indices')
    if Path(args.world_root).resolve()!=(DATASET/'consistency').resolve():
        raise ValueError('Use WORLDGPT_DATASET for an alternate dataset root')
    groups=frozen()['eval']
    allowed={w:k for k in ('static','dynamic') for w in groups[k]}
    worlds=list(allowed) if 'world' in args.datasets.split(',') else []
    if worlds and Path(args.bench).resolve()!=BENCH_JSON.resolve():
        worlds=json.loads(Path(args.bench).read_text())['bench']
        if not set(worlds)<=set(allowed):
            raise ValueError('Only release eval IDs may be selected')
    if args.worlds:
        requested = list(dict.fromkeys(args.worlds.split(',')))
        if any(w not in worlds for w in requested):
            raise ValueError('--worlds must be selected from --bench')
        if not args.output:
            raise ValueError('A world subset needs a separate --output directory')
        worlds = requested
    clips = [c for c in clip_subset(args.text_root) if c['category'] in args.datasets.split(',')] if {'text','finger'} & set(args.datasets.split(',')) else []
    if args.clips:
        wanted = set(args.clips.split(','))
        clips = [clip for clip in clips if clip['id'] in wanted]
        if {clip['id'] for clip in clips} != wanted:
            raise ValueError('--clips must be selected from the configured benchmark subset')
    if not worlds and not clips:
        raise ValueError('No evaluation samples selected')
    masked = bool(training.get('memory_validity_schema'))
    tag = 'gtfm8L_masked_s' + str(args.step) if masked else 'gtfm8L_s' + str(args.step)
    cfg = dict(schema='evaluation_v2', run=str(run), output=str(output), models=models, mode=args.mode,
               step=args.step, trained_tag=tag, seed=args.seed, sampling_steps=args.sampling_steps,
               cfg_scale=args.cfg_scale, frames=81, width=576, height=320, fps=16, boundary=.875,
               gpus=gpus, worlds=worlds, clips=clips, world_root=str(Path(args.world_root)),
               maps=str(Path(args.maps)), slots=str(Path(args.slots)), extras=extras,
               masked_memory=masked, corr_attention=bool(training.get('corr_attn')), weights={})
    cfg['world_paths']={n:str(Path(args.world_root)/allowed[n]/'eval'/n) for n in worlds}
    if 'trained' in models:
        cfg['weights']=expert_files(run,args.step,cfg['corr_attention'])
    return cfg


def outputs_for(cfg, model, job):
    root = Path(cfg['output'])
    tag = 'original' if model == 'original' else cfg['trained_tag']
    if job['kind'] != 'world':
        return [root / 'clips' / tag / job['id']]
    base = root / 'worlds' / tag / job['id']
    names = ['A_self']
    if model == 'original' or cfg['mode'] != 'cross' or cfg['extras']:
        names.append('B_self')
    if model == 'trained' and cfg['mode'] != 'self':
        names.append('B_cross')
    if model == 'trained' and 'k41' in cfg['extras']:
        names.extend(['B_selfmem41', 'B_chunk41'])
    paths = [base / name for name in names]
    if model == 'trained' and 'sms' in cfg['extras']:
        paths.append(root / 'worlds' / (tag + '_sms') / job['id'] / 'B_self')
    return paths


def complete(path, cfg, model):
    """Accept compatible completed outputs; refuse to overwrite another sampling protocol."""
    if not (path / 'meta.json').is_file():
        return False
    meta = json.loads((path / 'meta.json').read_text())
    if path.name == 'B_selfmem41' and meta.get('b_history_policy') != B_HISTORY_POLICY:
        raise ValueError(f'{path}: previous B-history policy; choose a separate --output')
    expected = dict(seed=cfg['seed'], steps=cfg['sampling_steps'], cfg_scale=cfg['cfg_scale'])
    if any(key not in meta for key in expected) and (cfg['seed'],cfg['sampling_steps'],cfg['cfg_scale']) != (42,20,5):
        raise ValueError('Legacy output has no full sampling metadata; choose a separate --output: '+str(path))
    for key, value in expected.items():
        if key in meta and meta[key] != value:
            raise ValueError(f'{path}: {key} differs; choose a separate --output')
    if 'checkpoints' in meta and model == 'trained':
        for expert, files in cfg['weights'].items():
            info = meta['checkpoints'].get(expert, {})
            if info.get('lora_sha256') != files['step']['sha256'] or info.get('labels_sha256') != files['mode']['sha256']:
                raise ValueError('Existing output uses different trained weights: ' + str(path))
            if 'corr' in files and info.get('corr_sha256') != files['corr']['sha256']:
                raise ValueError('Existing output uses different correspondence weights: ' + str(path))
        if bool(meta['checkpoints'].get('memory_validity')) != cfg['masked_memory']:
            raise ValueError('Existing output uses another memory validity rule: ' + str(path))
    files = list((path / 'frames').glob('*.png'))
    return (path / 'video.mp4').is_file() and len(files) == 81 and all(p.stat().st_size for p in files)


def canonical_original(cfg,job):
    # No implicit adoption of artifacts from older benchmarks.
    return None


def jobs_for(cfg):
    return [dict(id=w, kind='world') for w in cfg['worlds']] + [dict(c, kind=c['category']) for c in cfg['clips']]


def prepare_jobs(cfg, model, adopt=False):
    pending, reused, linked = [], 0, 0
    for job in jobs_for(cfg):
        outputs = outputs_for(cfg, model, job)
        if all(complete(p, cfg, model) for p in outputs):
            reused += 1
            continue
        source = canonical_original(cfg, job) if model == 'original' else None
        sources = [source / p.name for p in outputs] if source and job['kind'] == 'world' else [source]
        if source and len(sources) == len(outputs) and all(p is not None and complete(p, cfg, 'original') for p in sources):
            linked += 1
            if adopt:
                for src, dst in zip(sources, outputs):
                    if not dst.exists():
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        dst.symlink_to(src, target_is_directory=True)
            continue
        pending.append(job)
    return pending, dict(model=model, total=len(jobs_for(cfg)), reused=reused, canonical_original=linked, pending=len(pending))


