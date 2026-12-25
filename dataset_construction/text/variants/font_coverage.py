"""Read Unicode cmap format 4/12 without installing an extra runtime package."""
import struct,pathlib,json,hashlib
def cmap(path):
 b=path.read_bytes();u16=lambda o:struct.unpack_from('>H',b,o)[0];u32=lambda o:struct.unpack_from('>I',b,o)[0]
 offset=None
 for i in range(u16(4)):
  tag,checksum,off,size=struct.unpack_from('>4sIII',b,12+16*i)
  if tag==b'cmap':offset=off
 assert offset is not None;points=set()
 for i in range(u16(offset+2)):
  plat,enc,off=struct.unpack_from('>HHI',b,offset+4+i*8);p=offset+off
  if plat not in [0,3]:continue
  fmt=u16(p)
  if fmt==12:
   for j in range(u32(p+12)):
    lo,hi,gid=struct.unpack_from('>III',b,p+16+j*12)
    points.update(range(lo+(gid==0),hi+1))
  elif fmt==4:
   n=u16(p+6)//2;ends=p+14;starts=ends+2*n+2;deltas=starts+2*n;roffs=deltas+2*n
   for j in range(n):
    lo,hi,delta,ro=u16(starts+2*j),u16(ends+2*j),u16(deltas+2*j),u16(roffs+2*j)
    for code in range(lo,min(hi,65534)+1):
     gid=u16(roffs+2*j+ro+2*(code-lo)) if ro else code
     if gid:gid=(gid+delta)%65536
     if gid:points.add(code)
 return sorted(points)
if __name__=='__main__':
 from paths import FONTS
 r=FONTS;out={}
 for d in r.iterdir():
  if d.is_dir() and list(d.glob('*.ttf')):out[d.name]=cmap(next(d.glob('*.ttf')))
 (r/'coverage.json').write_text(json.dumps(out));print([(k,len(v)) for k,v in out.items()])
