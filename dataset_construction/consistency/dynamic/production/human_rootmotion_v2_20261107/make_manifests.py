import os
import pathlib,json,hashlib,collections,time
D=pathlib.Path(os.environ.get('WORLDGPT_DYNAMIC_ROOT',str(pathlib.Path(__file__).resolve().parents[2])));Q=D/'work/human_rootmotion_v2_20261107';R=pathlib.Path(os.environ.get('WORLDGPT_STATIC_PAIR_ROOT',str(pathlib.Path(__file__).resolve().parents[3]/'static/source/renders')));ids=json.loads((Q/'asset_ids.json').read_text());pool=collections.defaultdict(dict)
for folder in ['plans_original','plans_original_extra','plans_fullframes','plans_seeded','plans_swim_variants']:
 for p in (Q/folder).glob('*.json'):
  d=json.loads(p.read_text())
  for aid,v in d['assets'].items():
   for r in v['candidates']:
    row=pool[aid].setdefault(r['source'],dict(source=r['source'],family=d['family'],placements=[]))
    for g in r['placements']:
     if not any(g['transform']==a['transform'] for a in row['placements']):row['placements'].append(g)
legacy=json.loads((Q/'superseded/old_manifest.json').read_text())['groups'];priority=json.loads((Q/'priority_repair/manifest.json').read_text())['groups'];priority_by_asset={j['asset']:j for j in priority};hashes={};all_summaries={}
for batch,aids in [('human_8x50_20261107',ids[:8]),('human_ranger_8x50_20261107',ids[8:])]:
 jobs=[];counts={};families={}
 for aid in aids:
  rows=list(pool[aid].values());want=min(50,len(rows));assert want>=12,(aid,len(rows));old_sources={j['source'] for j in legacy if j['asset']==aid};chosen=[];seen=set()
  if aid in priority_by_asset:
   j=priority_by_asset[aid];jobs.append(j);chosen.append(pool[aid][j['source']]);seen.add(j['source'])
  buckets=collections.defaultdict(list)
  for r in rows:
   for g in r['placements']:g.setdefault('score',0)
   r['placements'].sort(key=lambda g:-g['score']);r['score']=r['placements'][0]['score']
   if r['source'] not in seen:buckets[r['family']].append(r)
  for fam in buckets:buckets[fam].sort(key=lambda r:(r['source'] not in old_sources,'_v' in r['source'],-r['score']))
  while len(chosen)<want:
   for fam in sorted(buckets):
    if len(chosen)>=want:break
    if buckets[fam]:chosen.append(buckets[fam].pop(0))
  for row in chosen:
   if aid in priority_by_asset and row['source']==priority_by_asset[aid]['source']:continue
   src=R/row['source'];hashes.setdefault(row['source'],None)
   if hashes[row['source']] is None:hashes[row['source']]=hashlib.sha256((src/'geometry/scene.blend').read_bytes()).hexdigest()
   jid=aid+'__'+row['source'];jobs.append(dict(id=jid,asset=aid,batch=batch,source=row['source'],family=row['family'],source_dir=str(src),source_scene_sha256=hashes[row['source']],output=str(D/'renders'/jid),placements=row['placements'][:12],route_variant=1,root_motion_version='v2'))
  counts[aid]=len(chosen);families[aid]=dict(collections.Counter(r['family'] for r in chosen));print('SELECTED',aid,len(chosen),'distinct sources',flush=True)
 assert len(jobs)==len({j['id'] for j in jobs})==sum(counts.values())
 assert all(len({j['source'] for j in jobs if j['asset']==a})==counts[a] for a in aids)
 B=D/'work'/batch;B.mkdir(exist_ok=True);manifest=dict(batch=batch,root_motion_version='v2',camera_policy='source A/B unchanged',target_per_asset=50,per_asset_counts=counts,group_count=len(jobs),video_target=4*len(jobs),frames=81,fps=16,resolution=[576,320],repeated_source_variants=False,source_family_counts=families,selection_notes='Use only valid source scenes; do not duplicate routes to force 50. Swimming restricted to 12 accepted original harbor camera pairs. Actor may leave the image.',groups=jobs,created=time.time());tmp=B/'manifest.json.tmp';tmp.write_text(json.dumps(manifest,ensure_ascii=False,indent=2));tmp.replace(B/'manifest.json');all_summaries[batch]=dict(groups=len(jobs),per_asset_counts=counts)
(Q/'selection_summary.json').write_text(json.dumps(all_summaries,indent=2));print('MANIFESTS_DONE',json.dumps(all_summaries),flush=True)
