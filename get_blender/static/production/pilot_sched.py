#!/usr/bin/env python3
"""Bounded shared-GPU production scheduler; keeps the original render contract.

One scheduler, locked pairs, atomic MP4 publication. SIGTERM drains running jobs.
Runtime limits can be changed in logs/scheduler_config.json without restarting.
"""
import fcntl
import hashlib
import json
import os
import re
from pathlib import Path
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid

P = Path('/home/nvme03/gjl/world_pilot_20261101')
R = P / 'renders'
L = P / 'logs'
OCCR = Path('/home/nvme01/gjl/anchor81_3500_v2511/project')
LEASE = OCCR / 'runtime/node_gpu_occupancy_v2511'
lock = threading.RLock()
busy = {}
stop = threading.Event()
retry_after = {}
CS, WS = '96', '16'
DEFAULT_MAX = 8
ENV = None
SINGLETON_FD = None
PROC = Path('/proc')
GUARD_POLL_SECONDS = 1.0


def pair_blenders(d):
    """Exact executable/scene argv tokens; never inspect or log process environments."""
    executable = os.fsencode(ENV['BL'])
    scene = os.fsencode(str(d / 'geometry/scene.blend'))
    pids = []
    for proc in PROC.iterdir():
        if not proc.name.isdigit():
            continue
        try:
            argv = (proc / 'cmdline').read_bytes().split(b'\0')
        except (FileNotFoundError, ProcessLookupError):
            continue  # Exited during this scan. Zombies have an empty cmdline.
        if argv[0] == executable and scene in argv[1:]:
            pids.append(int(proc.name))
    return sorted(pids)


def wait_pair_blenders(d):
    """Keep the pair/singleton locks even during drain or unavailable /proc reads."""
    previous = None
    while True:
        try:
            pids = pair_blenders(d)
        except OSError as error:
            detail = 'proc_error=' + type(error).__name__
        else:
            if not pids:
                return
            detail = 'pids=' + ','.join(map(str, pids))
        if detail != previous:
            try:
                log(f'WAIT_BLENDER {d.name} {detail}')
            except OSError:
                pass  # A log failure must not release a live renderer's locks.
            previous = detail
        time.sleep(GUARD_POLL_SECONDS)


def atomic(path, value):
    tmp = path.with_name(path.name + '.pending')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2))
    os.replace(tmp, path)


def config():
    try:
        c = json.loads((L / 'scheduler_config.json').read_text())
    except FileNotFoundError:
        c = {}
    return dict(max_jobs=max(1, min(16, int(c.get('max_jobs', DEFAULT_MAX)))),
                per_gpu=max(1, min(2, int(c.get('per_gpu', 1)))),
                threads=max(2, min(16, int(c.get('threads', 8)))),
                min_free_mib=max(16000, int(c.get('min_free_mib', 16000))))


def order(d):
    v = d.name.rsplit('_v', 1)
    return (int(v[1]) if len(v) == 2 else 0, hashlib.md5(d.name.encode()).hexdigest())


def finished(d):
    if not (d / 'render_timing.json').is_file():
        return False
    for t in 'AB':
        for k in ('color', 'white'):
            f = d / t / f'{t}_{k}.mp4'
            try:
                if f.stat().st_size < 512:
                    return False
                with f.open('rb') as h:
                    if h.read(12)[4:8] != b'ftyp':
                        return False
            except OSError:
                return False
    return True


def free(g):
    try:
        tokens = json.loads((LEASE / f'gpu{g}/reservation.json').read_text())['tokens']
    except FileNotFoundError:
        return True
    except (OSError, ValueError, KeyError):
        return False
    # Share only with the two inspected JM render pipelines on this exact GPU.
    # New diverse50 jobs use a different lease owner than the earlier text50 run.
    return all(v.get('owner') in ('world_pilot', f'jm_text50_gpu{g}',
                                  f'jm_diverse50_gpu{g}') for v in tokens.values())


def log(s):
    with lock, (L / 'sched.log').open('a') as f:
        f.write(time.strftime('%H:%M:%S ') + s + '\n')


def claim(g, slot, c):
    with lock:
        if stop.is_set() or (L / 'sched.stop').exists() or slot >= c['per_gpu'] or len(busy) >= c['max_jobs']:
            return None
        if not free(g):
            return None
        # Do not crowd an already resource-starved host with a second lane.
        if slot and os.getloadavg()[0] > 110:
            return None
        for d in sorted(R.iterdir(), key=order):
            if not d.is_dir() or d.name in busy or retry_after.get(d.name, 0) > time.time():
                continue
            if not (d / 'geometry/scene.blend').is_file() or not all((d / t / f'camera_{t}.json').is_file() for t in 'AB'):
                continue
            if finished(d) or (d / 'failed.txt').exists():
                continue
            h = (L / 'pair_locks' / (d.name + '.lock')).open('a')
            try:
                fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB)
                if pair_blenders(d):
                    h.close()
                    continue
            except BlockingIOError:
                h.close()
                continue
            except BaseException:
                h.close()
                raise
            busy[d.name] = dict(gpu=g, slot=slot, started=time.time(), stage='starting')
            return d, h
    return None


def stage(d, value):
    with lock:
        busy[d.name]['stage'] = value


def frames_ready(d):
    for t in 'AB':
        for k in ('color', 'white'):
            for f in range(1, 82):
                p = d / t / f'render_{t}_{k}' / f'{f:04d}.png'
                if not p.is_file() or p.stat().st_size == 0:
                    return False
    return True


def job(g, d, c, pair_fd):
    start = time.time()
    env = dict(ENV, OMP_NUM_THREADS=str(c['threads']), OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
    token = uuid.uuid4().hex
    cmd = [sys.executable, '-B', env['OCC'], '--root', str(OCCR), 'run', '--gpu', str(g), '--token', token,
           '--owner', 'world_pilot', '--min-free-mib', str(c['min_free_mib']), '--timeout', '180', '--',
           env['BL'], '-b', str(d / 'geometry/scene.blend'), '-t', str(c['threads']),
           '--python-exit-code', '1', '--python', str(P / 'scripts/pilot_render.py'),
           '--', str(d), 'CUDA', CS, WS]
    stage(d, 'rendering')
    log(f'START {d.name} gpu{g} threads={c["threads"]}')
    with (L / f'render_{d.name}.log').open('a') as out:
        with lock:
            busy[d.name]['log_offset'] = out.tell()
        rc = None
        try:
            rc = subprocess.call(cmd, env=env, cwd=P, stdout=out, stderr=subprocess.STDOUT,
                                 pass_fds=(pair_fd, SINGLETON_FD))
        finally:
            # OCC can return/raise after launching Blender but before attaching it.
            wait_pair_blenders(d)
            if rc is None or rc != 0:
                subprocess.run([sys.executable, '-B', env['OCC'], '--root', str(OCCR), 'release',
                                '--gpu', str(g), '--token', token, '--timeout', '10'], env=env,
                               stdout=out, stderr=subprocess.STDOUT, timeout=15,
                               pass_fds=(pair_fd, SINGLETON_FD))
    if rc != 0 or not (d / 'render_timing.json').is_file() or not frames_ready(d):
        raise RuntimeError(f'render rc={rc}; complete frames={frames_ready(d)}')
    stage(d, 'encoding')
    for k in ('color', 'white'):
        shutil.copyfile(d / 'A' / f'render_A_{k}' / '0001.png', d / 'B' / f'render_B_{k}' / '0001.png')
        for t in 'AB':
            final = d / t / f'{t}_{k}.mp4'
            tmp = final.with_name(final.stem + '.pending.mp4')
            enc = [env['FF'], '-y', '-nostdin', '-loglevel', 'error', '-xerror', '-err_detect', 'explode', '-threads', '2',
                   '-framerate', '16', '-start_number', '1', '-i', str(d / t / f'render_{t}_{k}' / '%04d.png'),
                   '-frames:v', '81', '-c:v', 'libx264', '-threads', '2', '-g', '1', '-qp', '18',
                   '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-progress', 'pipe:1', str(tmp)]
            result = subprocess.run(enc, env=env, cwd=P, check=True, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=120, pass_fds=(pair_fd, SINGLETON_FD))
            counts = re.findall(rb'(?m)^frame=(\d+)\s*$', result.stdout)
            if not counts or int(counts[-1]) != 81:
                raise RuntimeError(f'Encoding {t}/{k} did not produce exactly 81 frames')
            os.replace(tmp, final)
    (d / 'fail_count.txt').unlink(missing_ok=True)
    log(f'DONE {d.name} gpu{g} rc=0 sec={time.time()-start:.0f}')


def worker(g, slot):
    while not stop.is_set():
        claimed = None
        try:
            c = config()
            claimed = claim(g, slot, c)
            if claimed:
                d, h = claimed
                try:
                    job(g, d, c, h.fileno())
                except Exception as e:
                    # Capacity/lease failures are retriable without poisoning the data.
                    lp = L / f'render_{d.name}.log'
                    tail = ''
                    if lp.exists():
                        with lp.open('rb') as stream:
                            stream.seek(busy[d.name].get('log_offset', lp.stat().st_size))
                            tail = stream.read().decode(errors='replace')[-5000:]
                    capacity = busy[d.name]['stage'] != 'encoding' and any(x in tail for x in ('requested headroom', 'lock busy:', 'CUDA error: out of memory', 'System is out of GPU memory'))
                    if capacity:
                        log(f'RETRY_CAPACITY {d.name} gpu{g} {e}')
                    else:
                        f = d / 'fail_count.txt'
                        n = int(f.read_text()) + 1 if f.exists() else 1
                        f.write_text(str(n))
                        log(f'FAIL {d.name} gpu{g} tries={n} {e}')
                        if n >= 3:
                            (d / 'failed.txt').write_text(str(e))
                    retry_after[d.name] = time.time() + 60
                finally:
                    wait_pair_blenders(d)
                    with lock:
                        busy.pop(d.name, None)
                    h.close()
                continue
        except Exception as e:
            log(f'WORKER_ERROR gpu{g} lane{slot} {e!r}')
        stop.wait(5)


def main():
    global CS, WS, DEFAULT_MAX, ENV, SINGLETON_FD
    DEFAULT_MAX = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    CS = sys.argv[2] if len(sys.argv) > 2 else '96'
    WS = sys.argv[3] if len(sys.argv) > 3 else '16'
    (L / 'pair_locks').mkdir(exist_ok=True)
    singleton = (L / 'scheduler.lock').open('a')
    try:
        fcntl.flock(singleton, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit('An active production scheduler already owns the lock.')
    SINGLETON_FD = singleton.fileno()
    result = subprocess.check_output(['bash', '-c', f'. {shlex.quote(str(P / "scripts/env.sh"))}; env -0'])
    ENV = dict(x.decode().split('=', 1) for x in result.split(b'\0') if x)
    def drain(sig, frame):
        log(f'DRAIN signal={sig}; finishing active pairs')
        stop.set()
    signal.signal(signal.SIGTERM, drain)
    signal.signal(signal.SIGINT, drain)
    ts = [threading.Thread(target=worker, args=(g, s), name=f'gpu{g}-lane{s}') for s in range(2) for g in range(8)]
    log('SCHED_START shared_jm_text50 bounded_jobs=true quality=96/16')
    for t in ts:
        t.start()
    try:
        while any(t.is_alive() for t in ts):
            with lock:
                snapshot = dict(pid=os.getpid(), epoch=time.time(), config=config(), active=dict(busy), draining=stop.is_set())
            atomic(L / 'scheduler_runtime.json', snapshot)
            if (L / 'sched.stop').exists():
                stop.set()
            time.sleep(5)
    finally:
        stop.set()
        for t in ts:
            t.join()
    log('SCHED_EXIT')


if __name__ == '__main__':
    main()
