"""Glyph-only RGBA artwork: handwriting fonts, fitted layout, restrained ink variation."""
import pathlib,json,hashlib,random,math,sys,os
if os.environ.get("WORLDGPT_PYTHON_DEPS"):
    sys.path.insert(0,os.environ["WORLDGPT_PYTHON_DEPS"])

from PIL import Image,ImageDraw,ImageFont
import numpy as np
from paths import FONTS
NAMES={'mashanzheng':'MaShanZheng','zhimangxing':'ZhiMangXing','longcang':'LongCang','liujianmaocao':'LiuJianMaoCao'}
def make_art(text,rec,family,output,seed,medium):
    assert family in {'mashanzheng','zhimangxing','longcang','liujianmaocao','xiaolai','maiyuan'}
    path=next((FONTS/family).glob('*.ttf'))
    # Cmap coverage is checked from fontTools when installed; no fallback to print fonts.
    try:
        from fontTools.ttLib import TTFont
        cmap=TTFont(path).getBestCmap();missing=[c for c in text if not c.isspace() and ord(c) not in cmap];assert not missing,(family,missing)
    except ImportError:
        # The separately generated coverage manifest is produced from the same verified font bytes.
        cmap=set(json.loads((FONTS/'coverage.json').read_text())[family]);missing=[c for c in text if not c.isspace() and ord(c) not in cmap];assert not missing,(family,missing)
    w,h=rec['width_m'],rec['height_m'];W=min(2048,max(384,round(1100*w)));H=min(2048,max(192,round(W*h/w)))
    if H==2048:W=max(192,round(H*w/h))
    lines=text.splitlines();hierarchy=rec.get('layout')=='hierarchical'
    left,right,top,bottom=rec.get('artwork_inset',[.045,.045,.05,.05]);usable_w=W*(1-left-right);usable_h=H*(1-top-bottom)
    def measure(size):
        sizes=[max(9,round(size*(1.45 if hierarchy and i==0 else .75 if hierarchy and i>=len(lines)-2 else 1))) for i in range(len(lines))]
        fonts=[ImageFont.truetype(str(path),z) for z in sizes];boxes=[f.getbbox(l,stroke_width=1) for l,f in zip(lines,fonts)]
        return fonts,boxes,[b[2]-b[0] for b in boxes],[b[3]-b[1] for b in boxes],size*.22
    lo,hi=9,max(W,H)
    while lo<hi:
        mid=(lo+hi+1)//2;ff,bb,ww,hh,gg=measure(mid)
        if max(ww)<=usable_w and sum(hh)+gg*(len(lines)-1)<=usable_h:lo=mid
        else:hi=mid-1
    size=lo;fonts,boxes,widths,heights,gap=measure(size);total=sum(heights)+gap*(len(lines)-1)
    canvas=Image.new('L',(W,H),0);draw=ImageDraw.Draw(canvas);y=H*top+(usable_h-total)/2;glyphs=[];colors=Image.new('RGB',(W,H),(255,255,255));cd=ImageDraw.Draw(colors)
    for i,(line,b,ww,hh,font) in enumerate(zip(lines,boxes,widths,heights,fonts)):
        x=W*left+(usable_w-ww)/2
        origin=(x-b[0],y-b[1])
        for k,ch in enumerate(line):
            cb=font.getbbox(ch,stroke_width=1);xx=origin[0]+font.getlength(line[:k]);glyphs.append({'char':ch,'box':[xx+cb[0],origin[1]+cb[1],xx+cb[2],origin[1]+cb[3]],'line':i})
        color=rec.get('ink_palette',[(28,40,49)])[i%len(rec.get('ink_palette',[(28,40,49)]))]
        cd.rectangle((0,max(0,y-gap/2),W,min(H,y+hh+gap/2)),fill=tuple(color))
        draw.text(origin,line,font=font,fill=255,stroke_width=1,stroke_fill=255);y+=hh+gap
    a=np.asarray(canvas,dtype=np.float32)/255
    # Stable, fine deposit variation; never erase or change the glyph shapes arbitrarily.
    rng=np.random.default_rng(seed);variation=rng.uniform(.80 if 'chalk' in medium else .92,1.0,a.shape);a*=variation
    rgba=np.full((H,W,4),255,dtype=np.uint8);rgba[:,:,:3]=np.asarray(colors);rgba[:,:,3]=(a*255).astype(np.uint8);Image.fromarray(rgba).save(output)
    assert (a>.1).sum()>20 and (a<.001).mean()>.35
    return {'font_family':family,'font_path':str(path),'font_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'text':text,'font_size_px':size,
            'glyphs':glyphs,'ink_palette':rec.get('ink_palette'),'size_px':[W,H],'layout':'hierarchical' if hierarchy else 'max_fitted','ink_bbox':canvas.getbbox(),'alpha_only':True,'glyph_coverage_checked':True,'sha256':hashlib.sha256(pathlib.Path(output).read_bytes()).hexdigest()}
