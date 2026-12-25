"""Import only reusable, train-only cache entries into a fresh state directory."""
import argparse
from pathlib import Path
import json
import os
import tempfile
from reproduce import ROOT, frozen, records, dump, pending, require


def link_training_caches(src, destination, plan):
    """Publish a fresh directory of hard links only after every link succeeds."""
    src = src.resolve(strict=True)
    require(not os.path.lexists(destination), 'use a fresh WORLDGPT_TRAIN_ROOT')
    destination.parent.mkdir(parents=True, exist_ok=True)
    require(src.stat().st_dev == destination.parent.stat().st_dev,
            'hard links require the source and destination on the same filesystem')
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix='.worldgpt-import-') as tmp:
        staging = Path(tmp) / 'state'
        staging.mkdir()
        for sub in ('encoded', 'encoded_clips', 'edit_memory_text'):
            (staging / sub).mkdir()
        for rel in plan:
            require(len(rel.parts) == 2 and rel.parts[0] in ('encoded', 'encoded_clips', 'edit_memory_text')
                    and rel.suffix == '.pt', 'unexpected cache path')
            source = src / rel
            require(source.is_file() and source.resolve(strict=True) == source,
                    'expected a regular cache file: ' + str(source))
            target = staging / rel
            target.hardlink_to(source)
            require(not target.is_symlink() and target.samefile(source), str(target))
        require(not os.path.lexists(destination), 'destination appeared during import')
        staging.rename(destination)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path,help='existing pre_calculate directory (read only)')
    src=p.parse_args().source.resolve(strict=True)
    require(src!=ROOT.resolve() and not ROOT.exists(),'use a fresh WORLDGPT_TRAIN_ROOT')
    import torch
    groups=frozen()
    idx=records(groups,'train')
    text={'text_'+x for x in groups['train']['text']}
    eval_text={'text_'+x for x in groups['eval']['text']}
    plan=[]
    skipped={}
    for sub,rows in [('encoded',idx['worlds']),('encoded_clips',idx['clips']),
                     ('edit_memory_text',[dict(id=k) for k in sorted(text)])]:
        for row in rows:
            key=row['id']
            rel=Path(sub)/(key+'.pt')
            path=src/rel
            if not path.is_file():
                continue
            require(path.resolve(strict=True)==path, str(path))
            c=torch.load(path,map_location='cpu',weights_only=True,mmap=True)
            if sub=='edit_memory_text':
                peer=c.get('peer','')
                if (peer not in text or peer==key or peer.split('_')[1]!=key.split('_')[1]
                    or c.get('memory_validity_schema')!='pixel_coverage_4x16x16_gte095_v1'):
                    skipped[key]='eval peer' if peer in eval_text else 'invalid edit'
                    continue
            else:
                meta=c.get('meta',{})
                if '/eval/' in str(meta) or '/eval/' in str(c.get('live_source','')):
                    skipped[key]='eval source'
                    continue
                if sub=='encoded_clips':
                    require(meta.get('clip')==key and meta.get('category')==row['category'],key)
                    require(tuple(c['loss_mask'].shape)==(1,1,21,40,72),key)
                else:
                    require(meta.get('world',key)==key,key)
                    require(meta.get('memory_validity_schema')=='pixel_coverage_4x16x16_gte095_v1',key)
                require(tuple(c['shared']['input_latents'].shape)==(1,16,21,40,72),key)
            plan.append(rel)
    link_training_caches(src, ROOT, plan)
    report=dict(links=len(plan),link_type='hardlink',excluded=skipped,pending=pending(groups))
    dump(ROOT/'import_report.json',report)
    from collections import Counter
    print('linked',len(plan),'excluded',Counter(skipped.values()),
          'pending',{k:len(v) for k,v in report['pending'].items()})


if __name__=='__main__':
    main()
