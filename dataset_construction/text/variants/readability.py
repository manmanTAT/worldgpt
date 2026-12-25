"""Fit the existing camera path to readable lettering without moving physical assets."""
import bpy,math
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view

def projected(s,r,box=None):
 F=Matrix(r['frame']);w,h=r['width_m'],r['height_m']
 if box:
  W,H=r['artwork']['size_px'];x0,y0,x1,y1=box
  xy=[(x0/W-.5,.5-y0/H),(x1/W-.5,.5-y0/H),(x1/W-.5,.5-y1/H),(x0/W-.5,.5-y1/H)]
 else:xy=[(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]
 return [world_to_camera_view(s,s.camera,F@Vector((x*w,y*h,0))) for x,y in xy]

def reframe(s,records):
 r=next((r for r in records if r.get('construction_primary')),next((r for r in records if r['id']=='main'),records[0]));center=Matrix(r['frame']).translation
 cam=s.camera;locations=[]
 # A horizontal stroke such as the character yi is naturally short; size other glyph bodies.
 W,H=r['artwork']['size_px'];gs=[g for g in r['artwork']['glyphs'] if g['char'] not in '一二三' and not g['char'].isspace()]
 nominal=min(g['box'][3]-g['box'][1] for g in gs)/W*220
 target_width=max(220,220*20/nominal)
 assert target_width<=300,('Font cannot be readable with sufficient scene context',target_width)
 for f in range(1,82):s.frame_set(f);locations.append(cam.matrix_world.translation.copy())
 # Reject foreground pipes, ladders and pendant lamps crossing the writing area.
 F=Matrix(r['frame'])
 from PIL import Image
 import numpy as np
 ob=bpy.data.objects[r['object_name']];path=ob.active_material.node_tree.nodes['BATCH_GLYPH_RGBA'].image.filepath
 alpha=np.asarray(Image.open(path))[:,:,3];points=[];groups=[]
 for gi,g in enumerate(r['artwork']['glyphs']):
  x0,y0,x1,y1=[int(round(v)) for v in g['box']];ys,xs=np.where(alpha[max(0,y0):min(H,y1),max(0,x0):min(W,x1)]>190)
  for k in np.linspace(0,max(0,len(xs)-1),min(18,len(xs))).astype(int):
   x=(xs[k]+max(0,x0)+.5)/W-.5;y=.5-(ys[k]+max(0,y0)+.5)/H
   points.append(F@Vector((x*r['width_m'],y*r['height_m'],0)));groups.append(gi)
 dg=bpy.context.evaluated_depsgraph_get()
 def clear(origin):
  misses={};total=0
  for pt,gi in zip(points,groups):
   d=pt-origin;hit,loc,*_=s.ray_cast(dg,origin,d.normalized(),distance=d.length+.003)
   if hit and (loc-pt).length>=.012:
    total+=1;misses[gi]=misses.get(gi,0)+1
    if misses[gi]>1 or total>len(points)*.02:return False
  return True
 offsets=[Vector((0,0,0))]+[Vector((x,y,z)) for z in [0,.3,-.3,.6,-.5,.9] for x,y in [(0,0),(.6,0),(-.6,0),(1.0,0),(-1.0,0),(1.6,0),(-1.6,0),(2,0),(-2,0),(0,.8)]]
 offset=next((v for v in offsets if all(clear(locations[i]+v) for i in [0,40,80]) and all(clear(loc+v) for loc in locations)),None)
 assert offset is not None,'No unobstructed readable camera path'
 locations=[loc+offset for loc in locations]
 cam.animation_data_clear();cam.data.animation_data_clear()
 for c in list(cam.constraints):cam.constraints.remove(c)
 cam.rotation_mode='QUATERNION'
 for f,loc in enumerate(locations,1):
  cam.location=loc;cam.rotation_quaternion=(center+Vector((0,0,-r.get('camera_aim_drop',.55)))-loc).to_track_quat('-Z','Y');cam.data.lens=35
  bpy.context.view_layer.update();uv=projected(s,r);width=(max(v.x for v in uv)-min(v.x for v in uv))*576
  cam.data.lens=35*target_width/max(width,1)
  cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);cam.data.keyframe_insert('lens',frame=f)

def audit(s,records):
 r=next((r for r in records if r.get('construction_primary')),next((r for r in records if r['id']=='main'),records[0]));checks=[];F=Matrix(r['frame'])
 for f in range(1,82):
  s.frame_set(f);bpy.context.view_layer.update();uv=projected(s,r)
  assert all(.025<v.x<.975 and .025<v.y<.975 and v.z>0 for v in uv),('Main board cropped',f)
  heights=[]
  for g in r['artwork']['glyphs']:
   if g['char'].isspace() or g['char'] in '一二三':continue
   v=projected(s,r,g['box']);heights.append((max(x.y for x in v)-min(x.y for x in v))*320)
  minimum=min(heights);assert minimum>=18,('Main glyph too small',f,minimum)
  visible=0;dg=bpy.context.evaluated_depsgraph_get();origin=s.camera.matrix_world.translation
  for x in [-.6,0,.6]:
   for y in [-.6,0,.6]:
    pt=F@Vector((x*r['width_m']/2,y*r['height_m']/2,0));d=pt-origin
    hit,loc,*_=s.ray_cast(dg,origin,d.normalized(),distance=d.length+.003)
    visible+=not hit or (loc-pt).length<.012
  assert visible>=8,('Main board occluded',f,visible)
  checks.append({'frame':f,'min_glyph_height_px':minimum,'visible_samples':visible,'board_width_px':(max(v.x for v in uv)-min(v.x for v in uv))*576})
 return {'passed':True,'minimum_glyph_height_px':min(c['min_glyph_height_px'] for c in checks),'excluded_short_stroke_characters':'一二三','frames':checks,'camera_policy':'source camera path; bounded offset avoids foreground occluders, lens fitted to primary lettering; same policy in both branches'}
