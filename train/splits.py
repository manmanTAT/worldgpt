"""Rebuild the immutable release split directly from the published MP4 archives."""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
import tarfile

FOLDERS = {'static': 'consistency/static', 'dynamic': 'consistency/dynamic',
           'text': 'text', 'finger': 'finger'}
COUNTS = {'static': (5682,631), 'dynamic': (2347,260),
          'text': (4600,510), 'finger': (9000,1000)}
NATIVE = dict(FOLDERS, text='sample_576', finger='finger/sample')
SPLITS = ('train','eval')


def files(kind, ident):
    if kind in ('static','dynamic'):
        return [f'{ident}/{r}/{r}_{color}.mp4' for r in 'AB' for color in ('color','white')]
    return [f'{key}/{ident}.mp4' for key in ('grain','white')]


def require(test, message):
    if not test:
        raise ValueError(message)


def published(root):
    groups = {s:{} for s in SPLITS}
    for kind, folder in FOLDERS.items():
        for split in SPLITS:
            seen = set()
            for part in sorted((root/folder/split).glob('part-*.tar')):
                with tarfile.open(part, 'r:') as tar:
                    for entry in tar:
                        if entry.isdir():
                            continue
                        key = Path(entry.name)
                        require(entry.isfile() and entry.size>0 and not key.is_absolute()
                                and '..' not in key.parts and key.suffix == '.mp4'
                                and entry.name not in seen, entry.name)
                        seen.add(entry.name)
            ids = {path.split('/')[0] if kind in ('static','dynamic') else Path(path).stem
                   for path in seen}
            expected = {file for name in ids for file in files(kind,name)}
            require(expected==seen, f'incomplete or unexpected archive members in {folder}/{split}')
            groups[split][kind]=sorted(ids)
    validate(groups)
    return groups


def validate(groups):
    require(set(groups)==set(SPLITS), 'expected train and eval')
    for split in SPLITS:
        require(set(groups[split])==set(FOLDERS), 'unexpected categories')
        for kind, names in groups[split].items():
            require(names==sorted(set(names)) and len(names)==COUNTS[kind][SPLITS.index(split)],
                    f'wrong count or duplicate in {kind}/{split}')
            require(all(n and not n.startswith('.') and Path(n).name==n and '\\' not in n for n in names),
                    'invalid sample ID')
        require(not set(groups[split]['static']).intersection(groups[split]['dynamic']), 'world ID collision')
    for kind in ('static','dynamic','text'):
        require(not set(groups['train'][kind]).intersection(groups['eval'][kind]), f'{kind} split overlap')
    # Finger numbering restarts at 0001 in each split. Its identity includes the split.


def compare(groups, root, deep=False):
    """Match IDs and paths. Compare colored video content for cross-split duplicates."""
    buckets=defaultdict(list)
    for split in SPLITS:
        for kind, names in groups[split].items():
            d=root/NATIVE[kind]/split
            if kind in ('static','dynamic'):
                actual={p.name for p in d.iterdir() if p.is_dir()}
            else:
                actual={p.stem for p in (d/'grain').glob('*.mp4')}
                for key in ('white','mask'):
                    other={p.stem for p in (d/key).glob('*.mp4')} if key=='white' else {p.name for p in (d/key).iterdir() if p.is_dir()}
                    require(actual==other, f'{d} {key} does not match grain')
            want=set(names)
            require(actual==want, f'{d}: missing {sorted(want-actual)[:4]}, extra {sorted(actual-want)[:4]}')
            for name in names:
                targets=files(kind,name)
                if kind in ('static','dynamic'):
                    targets+= [name+'/geometry/scene.blend',name+'/A/camera_A.json',name+'/B/camera_B.json']
                for rel in targets:
                    f=d/rel
                    size=f.stat().st_size
                    require(size>0 and not f.is_symlink(), f'empty file or symbolic link: {f}')
                    if deep and (rel.startswith('grain/') or rel.endswith('_color.mp4')):
                        buckets[size].append((split,f))
            print(kind,split,len(names),flush=True)
    for rows in buckets.values():
        if len({s for s,p in rows})<2:
            continue
        hashes={}
        for split,path in rows:
            digest=hashlib.sha256(path.read_bytes()).digest()
            require(hashes.setdefault(digest,split)==split, f'cross-split duplicate color video {path}')
    if deep:
        print('No byte-identical textured MP4 shared between train and eval.')


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archives',type=Path)
    p.add_argument('--native',type=Path)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    groups=published(args.archives)
    if args.native:
        compare(groups,args.native,deep=True)
    with args.output.open('x',encoding='utf8') as handle:
        json.dump(groups,handle,indent=2)
        handle.write('\n')
