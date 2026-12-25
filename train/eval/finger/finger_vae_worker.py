#!/usr/bin/env python3
"""Full-clip Wan VAE reconstruction followed by the frozen three-metric evaluator."""
import argparse, importlib.util, json, os, subprocess, sys, time, traceback
from pathlib import Path
import av
import numpy as np
import torch
from PIL import Image
from safetensors.torch import load_file
from finger_common import sha256, write_json, parse_ids

WEIGHT = "/home/nvme02/jm/models/DiffSynth-Studio/Wan-Series-Converted-Safetensors/Wan2.1_VAE.safetensors"
_VENDOR = Path(__file__).resolve().parents[2] / "vendor" / "DiffSynth-Studio"
_REPO = Path(os.environ.get("WORLDGPT_DIFFSYNTH", _VENDOR))
VAE_CODE = str(_REPO / "diffsynth/models/wan_video_vae.py")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--ids",required=True)
    p.add_argument("--gpu",type=int,required=True)
    p.add_argument("--root",required=True)
    args=p.parse_args()
    os.environ["CUDA_VISIBLE_DEVICES"]=str(args.gpu)
    torch.set_num_threads(2)
    root=Path(args.root);root.mkdir(parents=True,exist_ok=True)
    spec=importlib.util.spec_from_file_location("finger_wan_video_vae",VAE_CODE)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    # Suppress per-tile progress; retain per-clip timing and failures.
    module.tqdm=lambda iterable,**kwargs: iterable
    device="cuda"
    vae=module.WanVideoVAE()
    vae.load_state_dict({"model."+k:v for k,v in load_file(WEIGHT).items()},strict=True)
    vae=vae.to(device=device,dtype=torch.bfloat16).eval().requires_grad_(False)
    provenance={"weight":WEIGHT,"weight_sha256":sha256(WEIGHT),
        "vae_code":VAE_CODE,"vae_code_sha256":sha256(VAE_CODE),
        "dtype":"bfloat16","tiled":True,"tile_size":[30,52],"tile_stride":[15,26],
        "encoding":"posterior mean; full 81-frame temporal clip",
        "pixel_conversion":"cast RGB to bfloat16, multiply 2/255 and subtract 1; decode clamp [-1,1], multiply 127.5 after +1, truncate uint8",
        "torch":torch.__version__,"shape_t_h_w_c":[81,320,576,3],"fps":16,
        "worker_script_sha256":sha256(__file__)}
    failures=[]
    for clip_id in parse_ids(args.ids):
        started=time.time()
        folder=root/"vae"/clip_id
        meta=folder/"reconstruction.json"
        report=root/"per_clip_reports"/clip_id
        source=Path("/home/nvme02/jm/train_dataset/finger/sample/eval/grain")/(clip_id+".mp4")
        try:
            source_hash=sha256(source)
            expected=dict(provenance,source=str(source),source_sha256=source_hash)
            if meta.exists():
                old=json.loads(meta.read_text())
                if old["provenance"]!=expected:
                    raise RuntimeError("Existing reconstruction provenance differs")
                if len(list((folder/"frames").glob("*.png")))!=81:
                    raise RuntimeError("Incomplete existing reconstruction")
                reconstruction_seconds=old["seconds"]
            else:
                with av.open(str(source)) as container:
                    stream=container.streams.video[0]
                    assert abs(float(stream.average_rate)-16)<1e-3
                    rgb=np.stack([frame.to_ndarray(format="rgb24") for frame in container.decode(video=0)])
                assert rgb.shape==(81,320,576,3),rgb.shape
                tensor=torch.from_numpy(rgb).permute(3,0,1,2).unsqueeze(0).to(dtype=torch.bfloat16)
                tensor=tensor*(2.0/255.0)-1.0
                with torch.inference_mode():
                    latent=vae.encode(tensor,device=device,tiled=True,tile_size=(30,52),tile_stride=(15,26))
                    decoded=vae.decode(latent,device=device,tiled=True,tile_size=(30,52),tile_stride=(15,26))
                    assert tuple(decoded.shape)==(1,3,81,320,576),decoded.shape
                    assert torch.isfinite(decoded).all()
                    result=((decoded[0].permute(1,2,3,0)+1)*127.5).clamp(0,255).to("cpu",torch.uint8).numpy()
                destination=folder/"frames";destination.mkdir(parents=True,exist_ok=True)
                for index,im in enumerate(result):
                    Image.fromarray(im).save(destination/f"{index:06d}.png",compress_level=1)
                reconstruction_seconds=time.time()-started
                write_json(meta,{"provenance":expected,"seconds":reconstruction_seconds,
                                 "latent_shape":list(latent.shape),"frames":81})
                del tensor,latent,decoded,result,rgb
            summary=report/"summary.json"
            if summary.exists():
                saved=json.loads(summary.read_text())
                if saved["status"]!="complete":
                    raise RuntimeError("Existing metric report is incomplete")
                for name,hashed in saved["protocol"]["script_sha256"].items():
                    if sha256(Path(__file__).resolve().parent/name)!=hashed:
                        raise RuntimeError("Metric script changed; use a fresh root")
            else:
                cmd=[sys.executable,str(Path(__file__).resolve().with_name("finger_evaluate.py")),
                     "--ids",clip_id,
                     "--prediction","baseline=/home/nvme02/jm/result/wan_original/finger_eval_1000/{id}.mp4",
                     "--prediction","vae="+str(root/"vae"/"{id}"/"frames"),
                     "--cache-dir",str(root/"cache"/f"gpu{args.gpu}"),
                     "--output",str(report)]
                with (root/f"metrics_gpu{args.gpu}.log").open("a") as log:
                    subprocess.run(cmd,stdout=log,stderr=log,check=True)
            status={"id":clip_id,"gpu":args.gpu,"status":"complete",
                    "vae_seconds":reconstruction_seconds,"total_seconds":time.time()-started}
            write_json(root/"status"/(clip_id+".json"),status)
            print(json.dumps(status),flush=True)
        except Exception:
            failure={"id":clip_id,"gpu":args.gpu,"status":"failed","traceback":traceback.format_exc()}
            failures.append(failure);write_json(root/"failures"/(clip_id+".json"),failure)
            print(json.dumps(failure),flush=True)
    if failures:
        raise SystemExit(1)
if __name__=="__main__":
    main()
