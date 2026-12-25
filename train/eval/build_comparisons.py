#!/usr/bin/env python3
"""Build an Original/Trained server gallery from completed evaluation outputs."""
import argparse,concurrent.futures,json,subprocess,tempfile,time
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import av
import imageio_ffmpeg
FFMPEG=Path(imageio_ffmpeg.get_ffmpeg_exe())
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
W,H,BAND,FPS,FRAMES=576,320,40,16,81
TAG='gtfm8L_masked_s1000'
COLORS={'gt':'#cbd5e1','baseline':'#88baff','new':'#81ebba'}
FORCE_RENDER=False

def write_json(path,value):
 tmp=path.with_suffix('.pending.json');tmp.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n');tmp.replace(path)

def image_at(source,index):
 if source.is_dir():
  files=sorted(source.glob('*.png'));assert len(files)==81,(source,len(files))
  return Image.open(files[index]).convert('RGB')
 with av.open(str(source)) as c:
  for i,f in enumerate(c.decode(video=0)):
   if i==index:return f.to_image().convert('RGB')
 raise ValueError((source,index))

def input_command(source):
 if source.is_dir():
  files=sorted(source.glob('*.png'));assert len(files)==81,(source,len(files))
  with Image.open(files[0]) as im:assert im.size==(576,320),(source,im.size)
  return ['-threads','1','-framerate','16','-pattern_type','glob','-i',str(source/'*.png')]
 if not source.is_file():raise FileNotFoundError(source)
 with av.open(str(source)) as c:
  st=c.streams.video[0];assert (st.width,st.height)==(576,320),(source,st.width,st.height)
 return ['-threads','1','-i',str(source)]

def poster(panels,cols,frame):
 rows=(len(panels)+cols-1)//cols
 out=Image.new('RGB',(cols*W,rows*(H+BAND)),'#101827')
 d=ImageDraw.Draw(out);font=ImageFont.truetype(FONT,22)
 for i,p in enumerate(panels):
  x=(i%cols)*W;y=(i//cols)*(H+BAND)
  out.paste(image_at(Path(p['source']),frame),(x,y+BAND))
  d.rectangle((x,y,x+W,y+BAND),fill='#172235')
  d.text((x+12,y+8),p['label'],font=font,fill=COLORS[p['kind']])
 return out

def compose(task):
 start=time.monotonic();panels=task['panels'];cols=task['columns'];rows=(len(panels)+cols-1)//cols
 video=OUT/(task['id']+'.mp4');jpg=OUT/(task['id']+'.jpg')
 needs_render=FORCE_RENDER or not video.exists() or not jpg.exists()
 if not needs_render:
  with av.open(str(video)) as check:
   stream=check.streams.video[0]
   needs_render=stream.frames!=81 or float(stream.average_rate)!=16
 if needs_render:
  with tempfile.TemporaryDirectory(prefix='comparison-',dir=OUT) as tmp:
   header=Image.new('RGBA',(cols*W,rows*(H+BAND)),(0,0,0,0))
   draw=ImageDraw.Draw(header);font=ImageFont.truetype(FONT,22)
   for i,p in enumerate(panels):
    x=(i%cols)*W;y=(i//cols)*(H+BAND)
    draw.rectangle((x,y,x+W-1,y+BAND-1),fill='#172235')
    draw.text((x+12,y+8),p['label'],font=font,fill=COLORS[p['kind']])
   hp=Path(tmp)/'labels.png';header.save(hp)
   command=[str(FFMPEG),'-hide_banner','-loglevel','error','-y']
   for p in panels:command+=input_command(Path(p['source']))
   command+=['-threads','1','-framerate','16','-i',str(hp)]
   filters=[f'[{i}:v]fps=16,setpts=PTS-STARTPTS,pad=iw:ih+{BAND}:0:{BAND}:color=0x172235[c{i}]' for i in range(len(panels))]
   layout='|'.join(f'{(i%cols)*W}_{(i//cols)*(H+BAND)}' for i in range(len(panels)))
   filters.append(''.join(f'[c{i}]' for i in range(len(panels)))+f'xstack=inputs={len(panels)}:layout={layout}[grid]')
   filters.append(f'[grid][{len(panels)}:v]overlay=0:0:format=auto[out]')
   vp=Path(tmp)/'video.mp4'
   command+=['-filter_complex_threads','1','-filter_complex',';'.join(filters),'-map','[out]',
    '-r','16','-frames:v','81','-an','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-threads','2','-movflags','+faststart',str(vp)]
   subprocess.run(command,check=True,timeout=600,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
   with av.open(str(vp)) as c:
    st=c.streams.video[0]
    assert st.frames==81 and float(st.average_rate)==16 and (st.width,st.height)==(cols*W,rows*(H+BAND)),(video,st.frames,st.width,st.height)
   poster(panels,cols,40).save(jpg,quality=91)
   vp.replace(video)
 task.update(video=video.name,poster=jpg.name,frame=41,frames=81,fps=16,seconds=round(time.monotonic()-start,1))
 print('COMPARISON_READY',task['id'],task['seconds'],flush=True)
 return task

def panel(label,kind,path):return dict(label=label,kind=kind,source=str(path))

def build_current(cfg):
    global OUT, FORCE_RENDER
    output = Path(cfg['output'])
    OUT = output/('current_results' if len(cfg['models'])==2 else cfg['models'][0]+'_results')
    OUT.mkdir(parents=True,exist_ok=True)
    tag = cfg['trained_tag']
    old_manifest = OUT/'manifest.json'
    expected = set(cfg['worlds']) | {c['id'] for c in cfg['clips']}
    if old_manifest.is_file() and (OUT/'index.html').is_file():
        cached = json.loads(old_manifest.read_text())
        if (cached.get('run') == cfg['run'] and cached.get('tag') == tag
            and cached.get('seed') == cfg['seed'] and cached.get('sampling_steps') == cfg['sampling_steps']
            and cached.get('cfg') == cfg['cfg_scale'] and cached.get('models',['original','trained']) == cfg['models'] and cached.get('mode','both') == cfg['mode'] and {r['id'] for r in cached.get('items',[])} == expected
            and all((OUT/r['video']).is_file() and (OUT/r['poster']).is_file() for r in cached['items'])):
            print('COMPARISONS_REUSED',OUT/'index.html',flush=True)
            return
    FORCE_RENDER = old_manifest.exists()
    has_trained = 'trained' in cfg['models']
    worlds = sorted(cfg['worlds'],key=lambda w:(0 if w=='pair_0036' else 1 if w=='pair_0958' else 2 if w=='pair_0832' else 3,w))
    world_metrics = json.loads((output/'world_metrics.json').read_text())
    world_by_id = {r['world']:r for r in world_metrics['worlds']}
    clips_metrics = json.loads((output/'clip_metrics.json').read_text())
    clip_by_id = {r['id']:r for r in clips_metrics['clips']}
    gray = json.loads((output/'gray_regression.json').read_text())['current'] if has_trained and (output/'gray_regression.json').is_file() else {'worlds':[],'summary':{}}
    gray_by_id = {r['world']:r for r in gray['worlds']}
    tasks = []
    for wid in worlds:
        trained = output/'worlds'/tag/wid
        baseline = output/'worlds/original'/wid
        panels = []
        if (baseline/'B_self/frames').is_dir():
            panels.append(panel('BASELINE | B_self (unfinetuned Wan)','baseline',baseline/'B_self/frames'))
        if has_trained:
            panels.append(panel(f'TRAINED {cfg["step"]} | A_self (memory source)','new',trained/'A_self/frames'))
            for mode in ('B_self','B_cross'):
                if mode not in world_by_id[wid].get(tag,{}):
                    continue
                panels.append(panel(f'TRAINED {cfg["step"]} | '+mode,'new',trained/mode/'frames'))
        else:
            panels.insert(0,panel('BASELINE | A_self','baseline',baseline/'A_self/frames'))
        details=[]
        scores=world_by_id[wid].get(tag if has_trained else 'original',{})
        for mode,values in scores.items():
            details.extend([[mode+' / Cross-visit MAE',values.get('cross')],[mode+' / Revisit MAE',values.get('revisit')]])
        for mode,values in gray_by_id.get(wid,{}).items():
            if mode!='world':details.extend([[mode+' / GT MAE',values['gt_mae']],[mode+' / Uncovered GT MAE',values['unknown_gt_mae']]])
        tasks.append(dict(id=wid,category='world',columns=2 if len(panels)==4 else len(panels),panels=panels,details=details))
    for c in cfg['clips']:
        cid=c['id'];baseline=output/'clips/original'/cid
        panels=[panel('REFERENCE | ground truth','gt',Path(c['grain']))]
        if (baseline/'frames').is_dir():panels.append(panel('BASELINE | unfinetuned Wan','baseline',baseline/'frames'))
        if has_trained:panels.append(panel(f'TRAINED {cfg["step"]} | generated result','new',output/'clips'/tag/cid/'frames'))
        values=clip_by_id[cid][tag if has_trained else 'original']
        details=[['Region MAE',values['region_mae']],['Region PSNR',values['region_psnr']]]
        if c['category']=='text':details.append(['Text CER',values['text_cer']])
        tasks.append(dict(id=cid,category=c['category'],columns=len(panels),panels=panels,details=details))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:items=list(pool.map(compose,tasks))
    for r in items:
        if r['category']=='world':
            refs=[panel('REFERENCE | A ground truth','gt',Path(cfg['world_paths'][r['id']])/'A/render_A_color'),panel('REFERENCE | B ground truth','gt',Path(cfg['world_paths'][r['id']])/'B/render_B_color')]
            r['gt_reference']=r['id']+'_reference.jpg';poster(refs,2,40).save(OUT/r['gt_reference'],quality=92)
        r['layout']=' / '.join(p['label'] for p in r['panels'])
    summary=[]
    for label,values in world_metrics['summary'].items():
        if label.startswith('gt/'):continue
        summary.extend([[label+' / Cross-visit MAE',values.get('cross')],[label+' / Revisit MAE',values.get('revisit')]])
    for label,values in clips_metrics['summary'].items():summary.append([label+' / Region MAE',values['region_mae']])
    manifest=dict(schema='current_results_v2',created=time.strftime('%F %T'),run=cfg['run'],tag=tag,models=cfg['models'],mode=cfg['mode'],
        steps_per_expert=cfg['step'],seed=cfg['seed'],sampling_steps=cfg['sampling_steps'],cfg=cfg['cfg_scale'],items=items,summary=summary)
    write_json(OUT/'manifest.json',manifest)
    page=HTML.replace('__MANIFEST__',json.dumps(manifest,ensure_ascii=False).replace('</','<\\/'))
    (OUT/'index.html').write_text(page)
    print('COMPARISONS_COMPLETE',OUT/'index.html',flush=True)


HTML=r'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>评估结果：Original / Trained</title><style>
:root{color-scheme:dark}*{box-sizing:border-box}body{margin:0;background:#0b1220;color:#e9f0fc;font:16px/1.65 system-ui,"Microsoft YaHei",sans-serif}main{max-width:1320px;margin:auto;padding:24px}h1{font-size:28px;margin:0 0 8px}p{color:#afbed1}.panel{background:#141f32;border:1px solid #2b3c54;border-radius:12px;padding:18px;margin-top:18px}.toolbar{display:flex;gap:9px;align-items:center;flex-wrap:wrap;margin-bottom:12px}button,select,a.button{font:inherit;background:#22334d;color:inherit;border:1px solid #48617e;border-radius:7px;padding:7px 12px;text-decoration:none;cursor:pointer}button.active{border-color:#81ebba}video{width:100%;display:block;background:black}.note{padding:10px;background:#172a36}.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}.thumb{padding:0;overflow:hidden}.thumb img{width:100%;display:block}.thumb span{display:block;padding:7px}.selected{border-color:#81ebba}input[type=range]{flex:1;min-width:180px}table{width:100%;border-collapse:collapse}th,td{padding:9px;border-bottom:1px solid #30425d;text-align:left}#gt{width:100%}details{margin-top:12px}@media(max-width:760px){main{padding:15px 10px}.grid{grid-template-columns:repeat(2,1fr)}}
</style><main><h1>评估结果：Original / Trained</h1><p id="settings"></p><p>Original / Baseline 为未微调模型；Trained 为所选训练权重。SELF 不使用记忆，CROSS 使用该模型生成的 A_self 作为记忆来源。</p>
<section class="panel"><div class="toolbar" id="categories"></div><div class="toolbar"><button id="prev">← 上一个</button><select id="item"></select><button id="next">下一个 →</button><a id="download" class="button" download>下载视频</a><button id="full">全屏</button></div><p class="note" id="layout"></p><video id="player" playsinline controls preload="metadata"></video><div class="toolbar" style="margin-top:12px"><button id="back">上一帧</button><button id="play">播放 / 暂停</button><button id="forward">下一帧</button><input id="frame" type="range" min="0" max="80" step="1"><span id="time"></span></div><p id="caption"></p><details id="reference"><summary>真实 A/B 参考图：第 41 帧</summary><img id="gt"></details><details><summary>当前样本数值</summary><div id="values"></div></details><p>A 与 B 使用不同相机路线；几何一致性指标通过精确像素对应计算。所有格子按相同帧编号同步播放。</p></section><section class="panel"><h2>全部样本</h2><div class="grid" id="grid"></div></section><section class="panel"><h2>评估均值</h2><div id="summary"></div><p>RGB MAE 范围 0–255，越低越好。全图还原误差和跨访问一致性衡量不同方面，应分别查看。</p></section></main><script>
const data=__MANIFEST__,player=document.getElementById('player'),sel=document.getElementById('item'),grid=document.getElementById('grid');let items=[],current=0;const f=x=>x==null?'—':Number(x).toFixed(3);function table(rows){return '<table><tr><th>指标</th><th>数值</th></tr>'+rows.map(r=>'<tr><td>'+r[0]+'</td><td>'+f(r[1])+'</td></tr>').join('')+'</table>'}
function show(i){const playing=player.src&&!player.paused;player.pause();current=(i+items.length)%items.length;const r=items[current];sel.value=current;player.poster=r.poster;player.src=r.video;player.load();document.getElementById('download').href=r.video;document.getElementById('layout').textContent=r.layout;document.getElementById('caption').textContent=r.id;document.getElementById('frame').value=0;document.getElementById('time').textContent='第 1 / 81 帧';document.getElementById('values').innerHTML=table(r.details);document.getElementById('reference').hidden=!r.gt_reference;if(r.gt_reference)document.getElementById('gt').src=r.gt_reference;Array.from(grid.children).forEach((b,k)=>b.classList.toggle('selected',k===current));if(playing)player.play().catch(()=>{});}
function category(cat){items=data.items.filter(r=>r.category===cat);sel.replaceChildren();grid.replaceChildren();items.forEach((r,i)=>{let o=document.createElement('option');o.value=i;o.textContent=r.id;sel.appendChild(o);let b=document.createElement('button');b.className='thumb';let im=document.createElement('img');im.src=r.poster;im.loading='lazy';let sp=document.createElement('span');sp.textContent=r.id;b.append(im,sp);b.onclick=()=>show(i);grid.appendChild(b)});document.querySelectorAll('[data-cat]').forEach(b=>b.classList.toggle('active',b.dataset.cat===cat));show(0);}
const cats=[...new Set(data.items.map(r=>r.category))];for(const cat of cats){let b=document.createElement('button');b.dataset.cat=cat;b.textContent=({world:'世界',text:'文字',finger:'手指'})[cat]+' · '+data.items.filter(r=>r.category===cat).length;b.onclick=()=>category(cat);document.getElementById('categories').appendChild(b)}
sel.onchange=()=>show(Number(sel.value));document.getElementById('prev').onclick=()=>show(current-1);document.getElementById('next').onclick=()=>show(current+1);document.getElementById('play').onclick=()=>player.paused?player.play():player.pause();document.getElementById('full').onclick=()=>player.requestFullscreen();function seek(n){player.pause();player.currentTime=Math.max(0,Math.min(80,n))/16+.001}document.getElementById('back').onclick=()=>seek(Math.floor(player.currentTime*16)-1);document.getElementById('forward').onclick=()=>seek(Math.floor(player.currentTime*16)+1);document.getElementById('frame').oninput=e=>seek(Number(e.target.value));player.ontimeupdate=()=>{let n=Math.min(80,Math.floor(player.currentTime*16));document.getElementById('frame').value=n;document.getElementById('time').textContent='第 '+(n+1)+' / 81 帧'};document.getElementById('summary').innerHTML=table(data.summary);document.getElementById('settings').textContent='Checkpoint '+data.steps_per_expert+' · Seed '+data.seed+' · '+data.sampling_steps+' sampling steps · CFG '+data.cfg+' · 81 frames / 16 fps';category(cats[0]);
</script></html>'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--index',type=Path,help='evaluation_index.json produced by eval.py')
    parser.add_argument('--current-only',action='store_true',help=argparse.SUPPRESS)
    args=parser.parse_args()
    if not args.index:
        parser.error('--index is required')
    cfg=json.loads(args.index.read_text())
    build_current(cfg)


if __name__=='__main__':main()
