import os
import bpy,json,numpy as np
from pathlib import Path
D=Path(os.environ.get('WORLDGPT_DYNAMIC_ROOT',str(Path(__file__).resolve().parents[2])));Q=D/'work/human_rootmotion_v2_20261107';Q.mkdir(exist_ok=True)
ids=['human_walk','human_sprint','human_crouch_walk','human_roll','human_push','human_jump','human_ranger_slide','human_ranger_swim'];result={}
for aid in ids:
 p=D/'assets'/aid/'animated.blend'
 if not p.exists():p=D/'work/human_batch05_20261107/built'/aid/'animated.blend'
 bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False);s=bpy.context.scene;rig=next(o for o in s.objects if o.type=='ARMATURE');names=[b.name for b in rig.pose.bones if any(x in b.name.lower() for x in ['foot','ball','toe'])];data=[]
 for f in range(1,82):
  s.frame_set(f);bpy.context.view_layer.update();data.append({n:[list(rig.matrix_world@rig.pose.bones[n].head),list(rig.matrix_world@rig.pose.bones[n].tail)] for n in names})
 result[aid]=dict(source=str(p),bone_names=names,feet=data);print(aid,names,flush=True)
(Q/'feet_original.json').write_text(json.dumps(result))
