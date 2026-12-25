"""Original, stroke-authored Chinese lettering. No font rendering.
Coordinates describe pen trajectories, with pressure, dry-brush and chalk grain.
"""
from pathlib import Path
import json, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import argparse
parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path)
opts=parser.parse_args()
OUT=opts.out or ((Path(__file__).parent.parent if Path(__file__).parent.name=='scripts' else Path(__file__).parent)/'textures'); OUT.mkdir(parents=True,exist_ok=True)
# Each stroke is explicitly authored in a 100 x 100 handwriting cell.
G={
'老': ['24,25 77,23','49,9 48,46','12,46 88,42','76,16 61,40 39,59 13,71','39,57 37,84 45,89 77,86 82,75','75,55 61,65 39,71'],
'李': ['16,29 85,26','50,8 49,56','46,29 34,44 13,56','54,29 69,43 87,48','28,60 70,58 52,73','51,69 53,90 44,94','15,79 87,75'],
'面': ['11,16 88,13','53,15 45,33','19,35 19,89','20,35 83,32 83,88 20,90','38,37 38,86','64,35 63,87','40,52 63,51','40,70 63,69'],
'馆': ['18,11 8,31','14,27 34,25 26,41','20,42 20,86 35,74','61,9 67,17','44,24 42,38','44,26 87,24 85,38','49,41 78,40 78,58 49,60','49,43 49,89','50,70 83,68 83,88 50,89'],
'今': ['49,9 36,30 12,46','51,12 67,30 89,38','44,33 55,43','26,54 73,51 60,74 45,92'],
'日': ['26,13 25,88','27,15 76,12 76,87 26,89','27,49 74,47'],
'牛': ['32,11 24,30 13,43','30,28 81,25','49,9 49,93','11,55 90,51'],
'肉': ['16,24 16,91','17,24 85,22 84,91 75,88','49,8 47,31 35,46 27,51','48,32 64,41 74,50','50,52 44,70 27,81','48,66 62,74 74,82'],
'鸡': ['10,27 37,26 28,55 10,76','13,39 26,51 39,68','64,8 57,22','47,24 81,21 80,51 68,51','59,31 67,39','46,24 45,64 89,61 85,88 72,92','37,78 73,76'],
'蛋': ['16,14 82,12 75,28','49,17 49,49','50,31 76,29','30,28 23,44 10,52','27,38 45,48 67,50 90,49','23,61 23,78 79,75 79,59 23,61','50,51 49,88','14,91 80,85','73,80 87,94'],
'加': ['30,12 28,48 22,73 10,90','11,35 45,32 42,85 33,89','61,31 60,85','62,32 87,30 87,83 61,85'],
'元': ['25,16 77,14','12,39 88,36','37,40 34,65 25,81 12,91','60,39 59,82 63,89 81,88 88,75'],
'手': ['74,11 55,18 22,23','20,41 80,37','10,62 90,57','50,19 51,87 43,93'],
'工': ['22,21 80,18','50,22 49,82','11,87 90,82'],
'自': ['51,8 42,23','24,25 24,90','25,25 79,23 78,89 24,90','27,46 77,44','27,66 77,64'],
'取': ['9,18 51,16','20,20 20,76','41,18 40,92','21,38 40,37','21,57 40,56','8,80 51,72','54,29 85,26 79,55 66,77 49,90','56,36 63,57 75,78 92,87'],
'修': ['26,9 18,29 7,45','18,30 18,92','33,27 32,74','57,10 47,28 39,36','49,25 80,22 66,42 47,53 36,57','48,30 63,43 81,51 92,53','72,52 58,63 43,70','78,65 62,77 44,83','85,78 67,90 41,96'],
'车': ['15,24 87,20','46,7 34,32 20,51 81,47','55,31 54,94','9,73 92,68'],
'1': ['26,29 46,13 44,88'],
'2': ['18,28 25,15 50,11 72,20 73,36 61,51 21,87 79,84'],
'8': ['48,49 27,38 23,22 38,11 61,13 74,27 63,41 48,49 26,61 22,78 36,90 62,87 76,74 68,60 48,49'],
'0': ['48,11 28,19 21,48 24,77 40,89 63,83 76,60 75,33 65,15 48,11'],
'·': ['48,49 49,50'],
}
G={k:[[(float(a),float(b)) for a,b in (p.split(',') for p in s.split())] for s in v] for k,v in G.items()}

def smooth(p):
    a=np.array([p[0],*p,p[-1]],float); result=[]
    for i in range(1,len(a)-2):
        p0,p1,p2,p3=a[i-1:i+3]
        for t in np.linspace(0,1,max(8,int(np.linalg.norm(p2-p1)*2)),endpoint=False):
            result.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t))
    return np.array([*result,a[-2]])

records=[]
def line(mask,text,x,y,size,style,seed,spacing=1.03):
    rng=random.Random(seed); dr=ImageDraw.Draw(mask)
    for ci,ch in enumerate(text):
        if ch==' ': x+=size*.4; continue
        base=x; ang=rng.uniform(-.035,.035); sy=rng.uniform(.95,1.04); sx=rng.uniform(.94,1.03)
        dy=rng.uniform(-.022,.022)*size
        for si,path in enumerate(G[ch]):
            pts=smooth(path); phase=rng.uniform(0,6.28); width=(5.8 if style=='paint' else 2.5)*size/100
            for j,p in enumerate(pts):
                u=j/max(1,len(pts)-1)
                pressure=(.65+.35*math.sin(math.pi*u)**.4)*(1+.14*math.sin(u*9+phase))
                xx,yy=(p-50)*[sx,sy]
                xx,yy=xx-ang*yy,yy+ang*xx
                xx=base+(xx+50)*size/100+math.sin(u*17+phase)*size*.0012
                yy=y+(yy+50)*size/100+dy
                r=width*pressure*.5
                dr.ellipse((xx-r,yy-r,xx+r,yy+r),fill=rng.randint(210,255) if style=='chalk' else 255)
        x+=size*spacing*(.73 if ch.isnumeric() else 1)
    return x

def save(name,size,lines,style,seed):
    m=Image.new('L',size); rng=np.random.default_rng(seed)
    for i,(s,x,y,h) in enumerate(lines):line(m,s,x,y,h,style,seed+i*53)
    a=np.asarray(m).astype(float)/255
    noise=rng.random((size[1],size[0]))
    if style=='chalk':
        grain=np.asarray(Image.fromarray((rng.random((size[1]//3+1,size[0]//3+1))*255).astype('uint8')).resize(size,Image.Resampling.BILINEAR))/255
        a*=.3+.7*grain; a[noise<.075]=0
    else:
        a*=.86+.14*noise; a[noise<.012]=0
        scratches=Image.new('L',size); d=ImageDraw.Draw(scratches)
        for _ in range(140):
            x,y=rng.integers(0,size[0]),rng.integers(0,size[1]);d.line((int(x),int(y),int(x+rng.integers(2,16)),int(y+rng.integers(-2,3))),fill=255,width=int(rng.integers(1,3)))
        a[np.asarray(scratches)>0]*=.15
    Image.fromarray((a*255).astype('uint8')).save(OUT/(name+'_mask.png'))
    # Non-font material preview for inspection.
    fg=np.array([224,210,165] if style=='paint' else [224,226,209]); bg=np.array([84,30,23] if style=='paint' else [28,38,34])
    im=bg[None,None,:]*(1-a[:,:,None])+fg[None,None,:]*a[:,:,None]
    Image.fromarray(im.astype('uint8')).save(OUT/(name+'_preview.jpg'))
    records.append(dict(id=name,medium=style,text=[l[0] for l in lines],image_size=list(size),method='original authored pen trajectories; no font',seed=seed))

save('shop_sign',(2560,544),[('老李面馆',210,50,440)],'paint',812)
save('menu',(1200,1680),[('今日',340,100,220),('牛肉面',85,470,205),('18元',765,485,170),('鸡蛋面',85,810,205),('12元',765,825,170),('加蛋',100,1170,200),('2元',865,1190,170)],'chalk',732)
save('handmade',(440,1000),[('手',65,65,315),('工',70,570,305)],'paint',55)
save('self_service',(800,500),[('自取',85,75,300)],'chalk',183)
save('repair_sign',(1200,460),[('修车',230,45,360)],'paint',932)
(OUT/'lettering_manifest.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
# A single inspection contact sheet.
sheet=Image.new('RGB',(1280,920),(225,224,217))
for name,xy,sz in [('shop_sign',(0,0),(1280,272)),('menu',(0,292),(420,588)),('handmade',(450,292),(259,588)),('self_service',(755,350),(500,313))]:
    im=Image.open(OUT/(name+'_preview.jpg'));im.thumbnail(sz);sheet.paste(im,xy)
sheet.save(OUT/'lettering_review.jpg')
print(OUT)
