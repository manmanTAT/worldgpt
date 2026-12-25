#!/usr/bin/env python3
"""Export only evaluation correspondence maps for selected world-pilot scenes."""
import argparse
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=None)
    parser.add_argument('worlds', nargs='+')
    args = parser.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'offline'))
    import numpy as np
    import torch
    import prepare_world as prep

    from reproduce import frozen
    from data_paths import DATASET, ROOT
    args.output = args.output or ROOT/"eval/pixel_maps"
    groups=frozen()['eval']
    allowed={n:k for k in ('static','dynamic') for n in groups[k]}
    import os
    args.output.mkdir(parents=True, exist_ok=True)
    prep.TEMP_ROOT.mkdir(parents=True, exist_ok=True)
    for world in dict.fromkeys(args.worlds):
        if not prep.valid_world_name(world):
            parser.error(f'Invalid world ID: {world}')
        if world not in allowed:
            parser.error('Unknown evaluation world '+world)
        category=allowed[world]
        os.environ['WORLDGPT_WORLD_IS_STATIC']='1' if category=='static' else '0'
        source=DATASET/'consistency'/category/'eval'/world
        destination = args.output / (world + '.npz')
        if destination.exists():
            raise FileExistsError(destination)
        with tempfile.TemporaryDirectory(prefix=f'pair_{world}-', dir=prep.TEMP_ROOT) as temporary:
            workspace = Path(temporary)
            blend, camera = prep.prepare_source(world, source, workspace)
            geometry = prep.export_scene(workspace, blend, camera)
            routes = prep.raster_routes(geometry, source, dynamic_memory=category=='dynamic')
            options = SimpleNamespace(frames=prep.COUNT, width=prep.WIDTH, height=prep.HEIGHT,
                                      depth_abs_tol=.02, depth_rel_tol=.003)
            maps = prep.compute_maps(options, routes['A'], routes['B'], torch.device('cuda'))
            arrays = {}
            for route in 'AB':
                src, xy = maps[route]
                arrays[route + '_src'] = src.cpu().numpy()
                arrays[route + '_xy'] = xy.half().cpu().numpy()
            prep.save_pixel_maps(destination, arrays)
        del routes, maps, arrays, src, xy
        torch.cuda.empty_cache()
        print('MAP_READY', destination, flush=True)

if __name__ == '__main__':
    main()
