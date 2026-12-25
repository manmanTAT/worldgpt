"""Build the WorldGPT release index, prepare missing caches and launch training."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from data_paths import ROOT, REPO, PYTHON, DATASET
from splits import NATIVE, compare, validate, require
from runtime.memory_schema import B_HISTORY_POLICY, has_current_b_history

LOCK = HERE/'data/release.json'
TEMPLATE = HERE/'data/train_10000_lambda2_config.json'
RELEASE = '7c911f8701df7921a9b09c9cc568f18ab026d1ec4d733b0d463685542b557e90'


def frozen():
    raw = LOCK.read_bytes().replace(b'\r\n', b'\n')
    require(hashlib.sha256(raw).hexdigest()==RELEASE, 'release.json differs from the verified TAR member list')
    groups = json.loads(raw)
    validate(groups)
    return groups


def records(groups, split):
    worlds, clips = [], []
    for kind, names in groups[split].items():
        base = DATASET/NATIVE[kind]/split
        if kind in ('static','dynamic'):
            worlds += [dict(id=n, root=str(base/n), dataset=kind, source_split=split,
                            has_correspondence=False) for n in names]
        else:
            clips += [dict(id=kind+'_'+n, category=kind, source_split=split,
                           source=str(base/'grain'/(n+'.mp4'))) for n in names]
    require(len({i['id'] for i in worlds+clips})==len(worlds)+len(clips), 'duplicate cache key')
    return dict(worlds=worlds,clips=clips)


def configuration(groups, output):
    cfg = json.loads(TEMPLATE.read_text())
    cfg.update(records(groups,'train'), run=str(output), index=str(output/'train_index.json'),
               dataset_source_config=str(LOCK), split_sha256=RELEASE,
               cache_world=str(ROOT/'encoded'), cache_clip=str(ROOT/'encoded_clips'))
    cfg['training'].update(b_history_policy=B_HISTORY_POLICY,
                           mem_dir=cfg['cache_world'], edit_dir=str(ROOT/'edit_memory_text'),
                           slot_dir=str(ROOT/'surface_slots'),
                           allowed_text_edit_ids=['text_'+x for x in groups['train']['text']])
    return cfg


def guard(cfg):
    expected = configuration(frozen(), Path(cfg['run']))
    for key in ('worlds','clips','split_sha256','cache_world','cache_clip','index','dataset_source_config'):
        require(cfg.get(key)==expected[key], 'not the release training split: '+key)
    for key in ('allowed_text_edit_ids','edit_dir','mem_dir','slot_dir'):
        require(cfg['training'].get(key)==expected['training'][key], 'unexpected '+key)
    disk = json.loads(Path(cfg['index']).read_text())
    for k in ('worlds','clips'):
        require(disk[k]==expected[k], 'on-disk training index changed: '+k)


def dump(dest, value):
    with dest.open('x',encoding='utf8') as f:
        json.dump(value,f,indent=2)
        f.write('\n')


def install(groups, output, include_eval=False):
    cfg = configuration(groups,output)
    output.mkdir(parents=True,exist_ok=False)
    dump(output/'train_index.json', {k:cfg[k] for k in ('worlds','clips','prompt','negative_prompt')})
    if include_eval:
        dump(output/'eval_index.json',records(groups,'eval'))
    dump(output/'config.json',cfg)
    guard(cfg)
    print('Train only:',len(cfg['worlds']), 'worlds and',len(cfg['clips']),'clips',output)


def pending(groups):
    todo = {}
    for kind,names in groups['train'].items():
        world = kind in ('static','dynamic')
        cache = ROOT/('encoded' if world else 'encoded_clips')
        if world:
            todo[kind] = [name for name in names if not has_current_b_history(cache / (name + '.pt'))]
        else:
            todo[kind] = [name for name in names if not (cache / (kind+'_'+name+'.pt')).is_file()]
    todo['edits']=[n for n in groups['train']['text'] if not (ROOT/'edit_memory_text'/('text_'+n+'.pt')).is_file()]
    return todo


def release_plan():
    groups = frozen()
    opt = json.loads(TEMPLATE.read_text())['training']
    return dict(train={k:len(v) for k,v in groups['train'].items()},
                missing={k:len(v) for k,v in pending(groups).items()},
                steps=opt['steps'], ranks_per_expert=opt['expected_world_size'],
                save_every=opt['save_every'], schedule=opt['mix'])


def run_script(script, args, **paths):
    env = dict(os.environ,WORLDGPT_TRAIN_ROOT=str(ROOT),WORLDGPT_DATASET=str(DATASET),
               WORLDGPT_DIFFSYNTH=str(REPO),WORLDGPT_PYTHON=str(PYTHON))
    env.update({name:str(path) for name,path in paths.items()})
    subprocess.run([str(PYTHON),'-B','-u',str(HERE/script),*args],env=env,check=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=['inspect','index','precompute','check','train'])
    p.add_argument('--gpus',default='0')
    p.add_argument('--run',help='fresh run name for training')
    p.add_argument('--deep',action='store_true',help='check duplicate textured videos across splits')
    p.add_argument('--dry-run',action='store_true',help='list work without launching GPU processes')
    p.add_argument('--min-free-mib',type=int,default=60000)
    p.add_argument('--only',choices=['static','dynamic','edits','clips'])
    a=p.parse_args()
    groups=frozen()
    compare(groups,DATASET,a.deep)
    todo=pending(groups)
    counts={k:len(v) for k,v in todo.items()}
    print('Missing or outdated caches:',counts,flush=True)
    if a.dry_run or a.stage=='inspect':
        return
    current=ROOT/'current'
    if a.stage=='index':
        install(groups,current,include_eval=True)
        return
    if a.stage=='precompute':
        ops=['--gpus',a.gpus]
        for kind in ('dynamic','static'):
            if todo[kind] and a.only in (None,kind):
                for i in range(0,len(todo[kind]),256):
                    run_script('offline/prepare_world.py',todo[kind][i:i+256]+ops,
                               WORLDGPT_WORLD_SOURCE=DATASET/NATIVE[kind]/'train',
                               WORLDGPT_WORLD_IS_STATIC=int(kind=='static'))
        paths=dict(WORLDGPT_TEXT_SOURCE=DATASET/NATIVE['text']/'train',
                   WORLDGPT_FINGER_SOURCE=DATASET/NATIVE['finger']/'train')
        if (todo['text'] or todo['finger']) and a.only in (None,'clips'):
            run_script('offline/encode_clips.py',ops,**paths)
        if todo['edits'] and a.only in (None,'edits'):
            run_script('offline/prepare_text_memory.py',ops,**paths)
        outstanding={k:len(v) for k,v in pending(groups).items() if v}
        if outstanding and not a.only:
            raise RuntimeError(f'incomplete caches: {outstanding}')
        print('Outstanding:',outstanding)
        return
    if any(counts.values()):
        raise SystemExit('Precompute missing or outdated caches first. No training run created.')
    if not current.exists():
        install(groups,current,include_eval=True)
    guard(json.loads((current/'config.json').read_text()))
    run_script('trainer.py',['--stage','validate','--run',str(current)])
    if a.stage=='check':
        return
    if not a.run or Path(a.run).name!=a.run or a.run.startswith('.'):
        p.error('train requires a new --run name')
    out=ROOT/'runs'/a.run
    install(groups,out)
    run_script('trainer.py',['--run',str(out),'--world-size','3','--min-free-mib',str(a.min_free_mib)])


if __name__=='__main__':
    main()
