#!/usr/bin/env python3
"""Multi-GPU scheduling and final-count-controlled dataset assembly."""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import time
import traceback
from contextlib import closing, contextmanager
from pathlib import Path

from crop import Appender
from settings import Config, load_config

ROOT = Path(__file__).resolve().parent


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def verify_committed(root, job):
    """A published manifest is the commit marker, never a video by itself."""
    output = Path(root) / "outputs"
    name = f"{job['number']:04d}"
    path = output / "metadata" / f"{name}.json"
    if not path.exists():
        return False
    report = json.loads(path.read_text(encoding="utf-8"))
    if report["name"] != name or report["source"]["episode"] != job["episode"]:
        raise ValueError(f"Existing output {name} belongs to a different job")
    if set(report["videos"]) != {"grain", "white"}:
        raise ValueError("Unexpected output video set")
    for video in report["videos"].values():
        if video["frames"] != 81 or video["fps"] != 16:
            raise ValueError("Output timing mismatch")
    required = {f"{kind}/{name}.mp4" for kind in ("grain", "white")} | {
        f"blender/{name}.blend",
        f"mask/{name}/metadata.json",
    }
    required |= {
        f"mask/{name}/{kind}/{frame:04d}.png"
        for kind in ("union", "left", "right", "labels")
        for frame in range(1, 82)
    }
    checksums = report["checksums"]
    if not required.issubset(checksums):
        raise ValueError("Incomplete committed manifest")
    for relative, expected in checksums.items():
        artifact = (output / relative).resolve()
        if not artifact.is_relative_to(output.resolve()):
            raise ValueError("Unsafe manifest path")
        with artifact.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != expected:
            raise ValueError(f"Committed artifact changed: {relative}")
    return True


class JobStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as db:
            db.executescript(
                "\n                PRAGMA journal_mode=WAL;\n                CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);\n                CREATE TABLE IF NOT EXISTS episodes (idx INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, state TEXT NOT NULL DEFAULT 'pending');\n                CREATE TABLE IF NOT EXISTS slots (number INTEGER PRIMARY KEY, state TEXT NOT NULL DEFAULT 'pending', episode_idx INTEGER,\n                    attempts INTEGER NOT NULL DEFAULT 0, gpu TEXT, error TEXT, updated REAL);\n                CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, time REAL, number INTEGER, episode_idx INTEGER, kind TEXT, detail TEXT);\n            "
            )

    def connect(self):
        db = sqlite3.connect(self.path, timeout=30)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout=30000")
        db.execute("PRAGMA synchronous=FULL")
        return db

    @contextmanager
    def transaction(self):
        db = self.connect()
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def config(self):
        with closing(self.connect()) as db:
            row = db.execute("SELECT value FROM settings WHERE key='config'").fetchone()
        return json.loads(row[0]) if row else None

    def initialize(self, episodes, start, end, cursor):
        if not (1 <= start <= end and 0 <= cursor < len(episodes)):
            raise ValueError("Invalid output range or source cursor")
        if len(episodes) != len(set(episodes)):
            raise ValueError("Source queue contains duplicate episodes")
        config = {
            "start": start,
            "end": end,
            "source_cursor": cursor,
            "frames": 81,
            "fps": 16,
            "queue_sha256": hashlib.sha256(json.dumps(episodes).encode()).hexdigest(),
        }
        with self.transaction() as db:
            row = db.execute("SELECT value FROM settings WHERE key='config'").fetchone()
            if row:
                if json.loads(row[0]) != config:
                    raise ValueError(
                        "Run configuration changed; resume with the original range and queue"
                    )
                return
            db.execute("INSERT INTO settings VALUES (?,?)", ("config", json.dumps(config)))
            db.executemany(
                "INSERT INTO episodes(idx,name) VALUES (?,?)", enumerate(episodes[cursor:], cursor)
            )
            db.executemany(
                "INSERT INTO slots(number) VALUES (?)", ((n,) for n in range(start, end + 1))
            )

    def recover_interrupted(self):
        with self.transaction() as db:
            db.execute("UPDATE slots SET state='pending',gpu=NULL WHERE state='running'")

    def retry_errors(self):
        with self.transaction() as db:
            db.execute("UPDATE slots SET state='pending',attempts=0,gpu=NULL WHERE state='blocked'")

    def claim(self, gpu):
        with self.transaction() as db:
            slot = db.execute(
                "SELECT * FROM slots WHERE state='pending' ORDER BY episode_idx IS NULL,number LIMIT 1"
            ).fetchone()
            if slot is None:
                return None
            if slot["episode_idx"] is None:
                episode = db.execute(
                    "SELECT * FROM episodes WHERE state='pending' ORDER BY idx LIMIT 1"
                ).fetchone()
                if episode is None:
                    return None
                db.execute("UPDATE episodes SET state='reserved' WHERE idx=?", (episode["idx"],))
            else:
                episode = db.execute(
                    "SELECT * FROM episodes WHERE idx=?", (slot["episode_idx"],)
                ).fetchone()
            db.execute(
                "UPDATE slots SET state='running',episode_idx=?,attempts=attempts+1,gpu=?,updated=? WHERE number=?",
                (episode["idx"], str(gpu), time.time(), slot["number"]),
            )
            return {
                "number": slot["number"],
                "episode_idx": episode["idx"],
                "episode": episode["name"],
                "attempt": slot["attempts"] + 1,
                "gpu": str(gpu),
            }

    def finish(self, job, outcome, detail="", max_attempts=3):
        with self.transaction() as db:
            slot = db.execute("SELECT * FROM slots WHERE number=?", (job["number"],)).fetchone()
            if (
                slot["state"] != "running"
                or slot["episode_idx"] != job["episode_idx"]
                or slot["attempts"] != job["attempt"]
            ):
                raise ValueError("Stale worker result")
            if outcome == "accepted":
                db.execute("UPDATE episodes SET state='done' WHERE idx=?", (job["episode_idx"],))
                db.execute(
                    "UPDATE slots SET state='done',gpu=NULL,error=NULL,updated=? WHERE number=?",
                    (time.time(), job["number"]),
                )
            elif outcome == "rejected":
                db.execute(
                    "UPDATE episodes SET state='rejected' WHERE idx=?", (job["episode_idx"],)
                )
                db.execute(
                    "UPDATE slots SET state='pending',episode_idx=NULL,attempts=0,gpu=NULL,error=NULL,updated=? WHERE number=?",
                    (time.time(), job["number"]),
                )
            elif outcome == "error":
                state = "blocked" if slot["attempts"] >= max_attempts else "pending"
                db.execute(
                    "UPDATE slots SET state=?,gpu=NULL,error=?,updated=? WHERE number=?",
                    (state, detail, time.time(), job["number"]),
                )
            else:
                raise ValueError("Unknown outcome")
            db.execute(
                "INSERT INTO events(time,number,episode_idx,kind,detail) VALUES (?,?,?,?,?)",
                (time.time(), job["number"], job["episode_idx"], outcome, detail),
            )

    def summary(self):
        with closing(self.connect()) as db:
            slots = {
                r["state"]: r["n"]
                for r in db.execute("SELECT state,count(*) n FROM slots GROUP BY state")
            }
            episodes = {
                r["state"]: r["n"]
                for r in db.execute("SELECT state,count(*) n FROM episodes GROUP BY state")
            }
            active = [
                dict(r)
                for r in db.execute(
                    "SELECT number,episode_idx,gpu,state,error FROM slots WHERE state IN ('running','blocked') ORDER BY number"
                )
            ]
        config = self.config()
        return {
            "config": config,
            "slots": slots,
            "sources": episodes,
            "active": active,
            "cumulative_generated": config["start"] - 1 + slots.get("done", 0) if config else 0,
        }


def query_gpu_memory(fields, subject="gpu"):
    output = subprocess.check_output(
        ["nvidia-smi", f"--query-{subject}={fields}", "--format=csv,noheader,nounits"],
        text=True,
        timeout=20,
    )
    return [tuple((field.strip() for field in line.split(","))) for line in output.splitlines()]


def gpu_memory_budget(
    gpus,
    active,
    reserve_gib,
    headroom_gib,
    gpu_rows,
    app_rows,
    process_group,
    max_gpu_jobs=None,
):
    devices = {}
    for index, uuid, free in gpu_rows:
        device = {"index": index, "uuid": uuid, "free_mib": int(free)}
        devices[index] = device
        devices[uuid] = device
    groups = {task["process"].pid: task for task in active.values()}
    used = {}
    for pid, uuid, memory in app_rows:
        try:
            group = process_group(int(pid))
        except (OSError, ValueError):
            continue
        if group in groups:
            key = (group, uuid)
            used[key] = used.get(key, 0) + int(memory)
    reserve_mib = max(reserve_gib * 1024, max(used.values(), default=0) * 1.15)
    result = {}
    for gpu in gpus:
        device = devices[gpu]
        outstanding = 0
        for group, task in groups.items():
            if devices[task["job"]["gpu"]]["uuid"] == device["uuid"]:
                outstanding += max(0, reserve_mib - used.get((group, device["uuid"]), 0))
        if max_gpu_jobs is not None:
            # CPU preparation and queued jobs cannot all occupy the GPU together.
            allocated = sum(
                memory for (group, gpu_uuid), memory in used.items() if gpu_uuid == device["uuid"]
            )
            outstanding = min(outstanding, max(0, max_gpu_jobs * reserve_mib - allocated))
        result[gpu] = {
            "free_mib": device["free_mib"],
            "reserved_growth_mib": outstanding,
            "available_mib": device["free_mib"] - headroom_gib * 1024 - outstanding,
        }
    return (result, reserve_mib / 1024)


def gpu_memory_snapshot(gpus, active, reserve_gib, headroom_gib, max_gpu_jobs=None):
    def group(pid):
        stat = (Path("/proc") / str(pid) / "stat").read_text()
        return int(stat.rsplit(")", 1)[1].split()[2])

    return gpu_memory_budget(
        gpus,
        active,
        reserve_gib,
        headroom_gib,
        query_gpu_memory("index,uuid,memory.free"),
        query_gpu_memory("pid,gpu_uuid,used_memory", "compute-apps"),
        group,
        max_gpu_jobs=max_gpu_jobs,
    )


def worker_command(args, gpu, worker_args, label, run_id):
    env = os.environ.copy()
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env.get("PATH", "")
    env.update(
        OMP_NUM_THREADS=str(args.threads),
        OPENBLAS_NUM_THREADS=str(args.threads),
        NUMEXPR_NUM_THREADS=str(args.threads),
        MKL_NUM_THREADS=str(args.threads),
        OPENCV_FFMPEG_THREADS=str(args.threads),
        EGODEX_MODEL_JOBS_PER_GPU=str(args.model_jobs_per_gpu),
        EGODEX_RENDER_JOBS_PER_GPU=str(args.render_jobs_per_gpu),
        PYTHONUNBUFFERED="1",
        EGODEX_FFMPEG=args.ffmpeg,
        CUDA_VISIBLE_DEVICES=str(gpu),
    )
    name = re.sub("[^a-zA-Z0-9_.-]", "-", f"{run_id}-{gpu}-{label}")[:120]
    cmd = [sys.executable, "worker.py"]
    cmd += worker_args + ["--blender", args.blender, "--threads", str(args.threads)]
    return (cmd, env, name)


def stop_worker(process):
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        process.wait(timeout=20)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=20)
    deadline = time.monotonic() + 15
    while True:
        try:
            os.killpg(process.pid, 0)
        except ProcessLookupError:
            break
        if time.monotonic() >= deadline:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            break
        time.sleep(0.1)


def start_worker(args, gpu, worker_args, label, run_id, log, lock_fd):
    cmd, env, name = worker_command(args, gpu, worker_args, label, run_id)
    stream = log.open("w", encoding="utf-8")
    try:
        process = subprocess.Popen(
            cmd,
            cwd=ROOT,
            env=env,
            stdout=stream,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            pass_fds=(lock_fd,),
        )
    except BaseException:
        stream.close()
        raise
    return (process, stream, name)


def run_worker_command(args, gpu, worker_args, label, run_id, logs, lock_fd, timeout):
    log = logs / f"{label}-gpu-{re.sub('[^a-zA-Z0-9_-]', '-', gpu)}.log"
    process, stream, name = start_worker(args, gpu, worker_args, label, run_id, log, lock_fd)
    try:
        code = process.wait(timeout=timeout)
        if code:
            raise RuntimeError(
                f"{label} failed; see {log}\n"
                + log.read_text(encoding="utf-8", errors="replace")[-3000:]
            )
    except BaseException:
        stop_worker(process)
        raise
    finally:
        stream.close()


def coordinator_arguments():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--gpus", help="GPU indices/UUIDs, e.g. 0,1,2,3")
    p.add_argument("--blender")
    p.add_argument("--ffmpeg", default="ffmpeg")
    p.add_argument(
        "--log-dir",
        type=Path,
        help="Task/preflight log directory; defaults to work/server/task_reports",
    )
    p.add_argument("--threads", type=int, default=4)
    p.add_argument(
        "--workers-per-gpu",
        type=int,
        default=1,
        help="Concurrent independent jobs on each physical GPU",
    )
    p.add_argument("--max-active", type=int, help="Limit total simultaneous jobs across GPUs")
    p.add_argument("--model-jobs-per-gpu", type=int, default=4)
    p.add_argument("--render-jobs-per-gpu", type=int, default=2)
    p.add_argument(
        "--gpu-memory-guard",
        action="store_true",
        help="Admit jobs using live NVIDIA memory and per-job peak reservations",
    )
    p.add_argument("--gpu-job-reserve-gib", type=float, default=4)
    p.add_argument("--gpu-headroom-gib", type=float, default=4)
    p.add_argument("--start", type=int)
    p.add_argument("--end", type=int)
    p.add_argument("--source-cursor", type=int)
    p.add_argument("--queue", type=Path)
    p.add_argument(
        "--max-new", type=int, help="Stop after this many accepted outputs in this invocation"
    )
    p.add_argument("--max-attempts", type=int, default=3)
    p.add_argument("--retry-errors", action="store_true")
    p.add_argument("--min-free-gib", type=float, default=60)
    p.add_argument("--job-reserve-gib", type=float, default=8)
    p.add_argument("--job-timeout-hours", type=float, default=8)
    a = p.parse_args()
    if not a.gpus:
        p.error("--gpus is required")
    a.gpus = [s.strip() for s in a.gpus.split(",") if s.strip()]
    if (
        not a.gpus
        or len(a.gpus) != len(set(a.gpus))
        or any((not re.fullmatch("[A-Za-z0-9_.-]+", g) for g in a.gpus))
    ):
        p.error("Invalid or duplicate GPU list")
    if (
        a.workers_per_gpu < 1
        or a.model_jobs_per_gpu < 1
        or a.render_jobs_per_gpu < 1
        or a.threads < 1
        or a.max_attempts < 1
        or (a.min_free_gib < 0)
        or (a.job_reserve_gib < 0)
        or (a.job_timeout_hours <= 0)
    ):
        p.error("Invalid resource limit")
    if a.max_new is not None and a.max_new < 1:
        p.error("--max-new must be positive")
    if a.max_active is not None and a.max_active < 1:
        p.error("--max-active must be positive")
    if a.gpu_job_reserve_gib <= 0 or a.gpu_headroom_gib < 0:
        p.error("Invalid GPU memory reservation")
    a.blender = a.blender or str(ROOT / "render.py")
    return a


def worker_limits(generation):
    """Return validated concurrency limits from the project configuration."""
    workers = generation["workers_per_gpu"]
    maximum = generation["max_active"]
    threads = generation["threads"]
    models = generation.get("model_jobs_per_gpu", 4)
    renders = generation.get("render_jobs_per_gpu", 2)
    if any(type(value) is not int or value < 1 for value in (models, renders)):
        raise ValueError("GPU stage limits must be positive integers")
    if type(workers) is not int or workers < 1 or type(threads) is not int or threads < 1:
        raise ValueError("Worker and thread limits must be positive integers")
    if maximum is not None and (type(maximum) is not int or maximum < 1):
        raise ValueError("Maximum active workers must be a positive integer")
    return workers, maximum, threads, models, renders


def run_coordinator(args, lock_fd, run_id, batch):
    logs = args.log_dir.resolve() if args.log_dir else batch / "task_reports"
    logs.mkdir(parents=True, exist_ok=True)
    store = JobStore(batch / "jobs.sqlite3")
    old = store.config()
    queue_path = args.queue or batch / "queue.json"
    if not queue_path.exists():
        if args.queue:
            raise FileNotFoundError(queue_path)
        run_worker_command(args, args.gpus[0], ["--index"], "index", run_id, logs, lock_fd, 1800)
    episodes = json.loads(queue_path.read_text(encoding="utf-8-sig"))["episodes"]
    start = args.start if args.start is not None else old["start"] if old else 1
    end = args.end if args.end is not None else old["end"] if old else 1000
    cursor = (
        args.source_cursor if args.source_cursor is not None else old["source_cursor"] if old else 0
    )
    if not 1 <= start <= end or not 0 <= cursor < len(episodes):
        raise ValueError("Invalid output range or source cursor")
    if not old:
        for number in range(start, end + 1):
            if (ROOT / "outputs/metadata" / f"{number:04d}.json").exists():
                raise ValueError(f"Output {number:04d} already exists; select an unused range")
    store.initialize(episodes, start, end, cursor)
    atomic_json(batch / "queue.json", {"episodes": episodes})
    store.recover_interrupted()
    if args.retry_errors:
        store.retry_errors()
    initial_done = store.summary()["slots"].get("done", 0)
    worker_slots = [(gpu, lane) for lane in range(args.workers_per_gpu) for gpu in args.gpus]
    active = {}
    last_print = 0
    last_limit_check = 0
    configured_limits = worker_limits(load_config().generation)
    pause_reason = None
    try:
        while True:
            if time.monotonic() - last_limit_check >= 15:
                last_limit_check = time.monotonic()
                try:
                    latest_limits = worker_limits(load_config().generation)
                    if latest_limits != configured_limits:
                        (
                            args.workers_per_gpu,
                            args.max_active,
                            args.threads,
                            args.model_jobs_per_gpu,
                            args.render_jobs_per_gpu,
                        ) = latest_limits
                        worker_slots = [
                            (gpu, lane) for lane in range(args.workers_per_gpu) for gpu in args.gpus
                        ]
                        configured_limits = latest_limits
                        print(f"Concurrency settings updated: {latest_limits}", flush=True)
                except (OSError, ValueError) as exc:
                    print(
                        f"Invalid concurrency update; keeping current limits: {exc}",
                        flush=True,
                    )
            for slot, task in list(active.items()):
                gpu, lane = slot
                process = task["process"]
                job = task["job"]
                if (
                    process.poll() is None
                    and time.monotonic() - task["started"] > args.job_timeout_hours * 3600
                ):
                    stop_worker(process)
                    task["timeout"] = True
                if process.poll() is None:
                    continue
                stop_worker(process)
                task["stream"].close()
                result_path = task["path"].with_suffix(".result.json")
                outcome, detail = (
                    "error",
                    f"Worker exited {process.returncode}; see {task['log']}",
                )
                if task.get("timeout"):
                    detail = "Worker exceeded job timeout"
                elif result_path.exists():
                    result = json.loads(result_path.read_text(encoding="utf-8"))
                    if any(
                        (
                            result.get(k) != job[k]
                            for k in ("number", "episode_idx", "episode", "attempt")
                        )
                    ):
                        raise ValueError("Worker result identity mismatch")
                    outcome, detail = (result["outcome"], result["detail"])
                store.finish(job, outcome, detail, args.max_attempts)
                if (
                    args.gpu_memory_guard
                    and outcome == "error"
                    and ("out of memory" in detail.lower())
                ):
                    args.gpu_job_reserve_gib *= 1.5
                    print(
                        f"GPU OOM: raising per-job reservation to {args.gpu_job_reserve_gib:.2f} GiB",
                        flush=True,
                    )
                print(
                    f"GPU {gpu} worker {lane + 1}: {job['number']:04d} {outcome}; {job['episode']}",
                    flush=True,
                )
                del active[slot]
            summary = store.summary()
            done = summary["slots"].get("done", 0)
            blocked = summary["slots"].get("blocked", 0) > 0
            limit = args.max_new is not None and done - initial_done >= args.max_new
            stopping = (batch / "STOP").exists() or blocked or limit
            pause_reason = None
            gpu_budget = None
            if not stopping and args.gpu_memory_guard:
                try:
                    gpu_budget, args.gpu_job_reserve_gib = gpu_memory_snapshot(
                        args.gpus,
                        active,
                        args.gpu_job_reserve_gib,
                        args.gpu_headroom_gib,
                        max_gpu_jobs=args.model_jobs_per_gpu + args.render_jobs_per_gpu,
                    )
                except Exception as exc:
                    pause_reason = "gpu_telemetry"
                    print(f"GPU telemetry unavailable; delaying new jobs: {exc}", flush=True)
            if not stopping:
                for slot in worker_slots:
                    gpu, lane = slot
                    if slot in active:
                        continue
                    if args.max_active is not None and len(active) >= args.max_active:
                        break
                    if pause_reason == "gpu_telemetry":
                        break
                    if (
                        gpu_budget is not None
                        and gpu_budget[gpu]["available_mib"] < args.gpu_job_reserve_gib * 1024
                    ):
                        pause_reason = "gpu_memory"
                        continue
                    if (
                        args.max_new is not None
                        and done - initial_done + len(active) >= args.max_new
                    ):
                        break
                    required = args.min_free_gib + args.job_reserve_gib * (len(active) + 1)
                    if shutil.disk_usage(ROOT).free < required * 1024**3:
                        pause_reason = "low_disk"
                        break
                    job = store.claim(gpu)
                    if job is None:
                        break
                    job["worker_lane"] = lane + 1
                    job_path = (
                        batch
                        / "jobs"
                        / f"{job['number']:04d}-{job['attempt']}-{job['episode_idx']}.json"
                    )
                    atomic_json(job_path, job)
                    result_path = job_path.with_suffix(".result.json")
                    if result_path.exists():
                        result_path.unlink()
                    log = logs / f"{job_path.stem}.log"
                    try:
                        process, stream, name = start_worker(
                            args,
                            gpu,
                            ["--job", job_path.relative_to(ROOT).as_posix()],
                            job_path.stem,
                            run_id,
                            log,
                            lock_fd,
                        )
                    except Exception as exc:
                        store.finish(job, "error", str(exc), args.max_attempts)
                        raise
                    active[slot] = {
                        "process": process,
                        "stream": stream,
                        "name": name,
                        "job": job,
                        "path": job_path,
                        "log": log,
                        "started": time.monotonic(),
                    }
                    if gpu_budget is not None:
                        gpu_budget[gpu]["available_mib"] -= args.gpu_job_reserve_gib * 1024
                    print(
                        f"GPU {gpu} worker {lane + 1}: start {job['number']:04d}, source {job['episode_idx']}",
                        flush=True,
                    )
            summary = store.summary()
            summary["workers_per_gpu"] = args.workers_per_gpu
            summary["worker_capacity"] = min(
                len(worker_slots), args.max_active or len(worker_slots)
            )
            summary["gpu_memory_budget"] = gpu_budget
            summary["gpu_job_reserve_gib"] = (
                args.gpu_job_reserve_gib if args.gpu_memory_guard else None
            )
            summary["status"] = (
                "running"
                if active
                else "complete"
                if summary["slots"].get("done", 0) == end - start + 1
                else "blocked"
                if blocked
                else "waiting_" + pause_reason
                if pause_reason in ("gpu_memory", "gpu_telemetry")
                else "paused_low_disk"
                if pause_reason
                else "stopped"
                if stopping
                else "source_queue_exhausted"
            )
            atomic_json(batch / "status.json", summary)
            if time.monotonic() - last_print >= 30:
                print(json.dumps(summary, ensure_ascii=False), flush=True)
                last_print = time.monotonic()
            if not active:
                if summary["status"] == "paused_low_disk":
                    time.sleep(15)
                    continue
                if summary["status"] in ("waiting_gpu_memory", "waiting_gpu_telemetry"):
                    time.sleep(5)
                    continue
                if summary["status"] in ("blocked", "paused_low_disk", "source_queue_exhausted"):
                    return 2
                return 0
            time.sleep(2)
    finally:
        for task in active.values():
            try:
                stop_worker(task["process"])
            except Exception as exc:
                print(f"Worker shutdown failed: {task['name']}: {exc}", file=sys.stderr)
            finally:
                task["stream"].close()


def coordinator_main():
    args = coordinator_arguments()
    batch = ROOT / "work/server"
    if sys.platform != "linux":
        raise RuntimeError("Linux is required")
    import fcntl

    batch.mkdir(parents=True, exist_ok=True)

    def interrupted(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupted)
    with (batch / "coordinator.lock").open("a+") as lock:
        try:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("This batch already has a coordinator or surviving worker") from None
        run_id = "egodex-" + hashlib.sha256(str(ROOT).encode()).hexdigest()[:10]
        return run_coordinator(args, lock.fileno(), run_id, batch)


def generator_running() -> bool:
    """Detect a coordinator or its surviving workers using the durable lock."""
    (ROOT / "work/server").mkdir(parents=True, exist_ok=True)
    with (ROOT / "work/server/coordinator.lock").open("a+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        fcntl.flock(lock, fcntl.LOCK_UN)
    return False


def generation_counts() -> dict[str, int]:
    """An uninitialized checkout has no batch database yet."""
    database = ROOT / "work/server/jobs.sqlite3"
    if not database.exists():
        return {}
    with sqlite3.connect("file:" + str(database) + "?mode=ro", uri=True) as db:
        table = db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='slots'"
        ).fetchone()
        if table is None:
            return {}
        return dict(db.execute("SELECT state,count(*) FROM slots GROUP BY state"))


def start_generator(config: Config, extra_args: list[str]) -> subprocess.Popen:
    """Start using this same Conda/Python interpreter and configuration."""
    with (ROOT / "work/pipeline/generation.stdout").open("ab", buffering=0) as log:
        process = subprocess.Popen(
            [
                sys.executable,
                "-u",
                str(ROOT / "pipeline.py"),
                "--coordinator",
                *config.launch_arguments(),
                *extra_args,
            ],
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    (ROOT / "work/pipeline/generator.pid").write_text(str(process.pid) + "\n")
    return process


def final_sample_ids(output: Path) -> set[tuple[str, int]]:
    """Count published video pairs and mask commits across train and eval."""
    result = set()
    for split, base in (("train", output), ("eval", output / "eval")):
        grain = {
            int(path.stem)
            for path in (base / "grain").glob("*.mp4")
            if path.stem.isdigit()
        }
        white = {
            int(path.stem)
            for path in (base / "white").glob("*.mp4")
            if path.stem.isdigit()
        }
        masks = {
            int(path.name)
            for path in (base / "mask").glob("*")
            if path.name.isdigit() and (path / "metadata.json").is_file()
        }
        complete = grain & white & masks
        result.update((split, number) for number in complete)
    return result


def stop_generation() -> dict:
    """Persist the stop request and signal only this checkout's coordinator."""
    marker = ROOT / "work/server/STOP"
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.touch(exist_ok=True)
    pid_file = ROOT / "work/pipeline/generator.pid"
    if not pid_file.exists():
        return {"method": "stop_marker", "reason": "no_coordinator_pid"}
    try:
        pid = int(pid_file.read_text().strip())
        process = Path("/proc") / str(pid)
        argv = process.joinpath("cmdline").read_bytes().split(b"\x00")
        if (
            pid == os.getpid()
            or process.joinpath("cwd").resolve() != ROOT.resolve()
            or (
                not any(
                    (
                        Path(argument.decode(errors="replace")).name == "launch.py"
                        or (
                            Path(argument.decode(errors="replace")).name == "pipeline.py"
                            and b"--coordinator" in argv
                        )
                        for argument in argv
                        if argument
                    )
                )
            )
        ):
            return {"method": "stop_marker", "reason": "coordinator_identity_mismatch"}
        os.kill(pid, signal.SIGTERM)
        return {"method": "SIGTERM", "pid": pid}
    except (ValueError, OSError) as exc:
        return {"method": "stop_marker", "reason": str(exc)}


def extend_generation(extra: int) -> None:
    """Add output slots after a finished batch until the final dataset reaches its cap."""
    store = JobStore(ROOT / "work/server/jobs.sqlite3")
    with store.transaction() as db:
        config = json.loads(
            db.execute("SELECT value FROM settings WHERE key='config'").fetchone()[0]
        )
        if db.execute("SELECT 1 FROM slots WHERE state!='done' LIMIT 1").fetchone():
            raise RuntimeError("Cannot extend an unfinished generation range")
        first, end = (config["end"] + 1, config["end"] + extra)
        db.executemany(
            "INSERT INTO slots(number) VALUES (?)", ((number,) for number in range(first, end + 1))
        )
        config["end"] = end
        db.execute("UPDATE settings SET value=? WHERE key='config'", (json.dumps(config),))
    print(f"Final target not reached; extend generation slots to {end}", flush=True)


def run_pipeline():
    parser = argparse.ArgumentParser(
        description="Generate -> crop -> append to sample with continuous numbering"
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Append the currently committed backlog without starting generation",
    )
    parser.add_argument("--poll-seconds", type=float, default=10)
    parser.add_argument(
        "--target-count", type=int, help="Stop at this total number of final samples"
    )
    args, generation_args = parser.parse_known_args()
    config = load_config()
    target_count = args.target_count if args.target_count is not None else config.final_count_target
    if target_count is not None and target_count < 1:
        parser.error("--target-count must be >= 1")
    config.prepare_outputs()
    if args.poll_seconds < 1:
        parser.error("--poll-seconds must be >= 1")
    work = ROOT / "work/pipeline"
    app = Appender(
        config.generated,
        config.final,
        work,
        ROOT / "work/server/jobs.sqlite3"
        if not args.once or (ROOT / "work/server/jobs.sqlite3").exists()
        else None,
    )
    (work / "pipeline.pid").write_text(str(os.getpid()) + "\n")
    status_path = work / "status.json"
    child = None
    last_start = 0
    try:
        while True:
            last = None
            error = None
            final_ids = final_sample_ids(app.output)
            try:
                for sid in app.ready_ids():
                    if target_count is not None and len(final_ids) >= target_count:
                        row = app.row(sid)
                        if row is None or ("train", row["final_id"]) not in final_ids:
                            continue
                    last = app.process(sid)
                    if last["state"] == "cleaned":
                        final_ids.add(("train", last["final_id"]))
                    print(json.dumps(last), flush=True)
            except Exception as exc:
                traceback.print_exc()
                error = repr(exc)
                final_ids = final_sample_ids(app.output)
            target_reached = target_count is not None and len(final_ids) >= target_count
            generator_stop = stop_generation() if target_reached else None
            counts = generation_counts()
            initialized = bool(counts)
            pending = sum((v for k, v in counts.items() if k != "done"))
            incomplete = (
                not initialized
                or pending > 0
                or (target_count is not None and (not target_reached))
            )
            if (
                initialized
                and (not pending)
                and (not error)
                and (not args.once)
                and (not target_reached)
                and app.ready_ids()
            ):
                continue
            running = generator_running()
            manual_stop = (ROOT / "work/server/STOP").exists()
            if (
                not args.once
                and (not error)
                and (not target_reached)
                and (target_count is not None)
                and initialized
                and (not pending)
                and (not running)
                and (not manual_stop)
            ):
                extend_generation(max(100, min(1000, target_count - len(final_ids))))
                counts = generation_counts()
                pending = sum((value for key, value in counts.items() if key != "done"))
                incomplete = pending > 0
            if (
                not args.once
                and (not target_reached)
                and (not error)
                and (not running)
                and incomplete
                and (not manual_stop)
                and (not counts.get("blocked"))
            ):
                if time.time() - last_start >= 60 and (child is None or child.poll() is not None):
                    child = start_generator(load_config(), generation_args)
                    last_start = time.time()
                    print("Generation coordinator started: " + str(child.pid), flush=True)
            stage = (
                "error"
                if error
                else "target_reached"
                if target_reached
                else "complete"
                if args.once or (initialized and (not pending))
                else "paused"
                if manual_stop
                else "running"
            )
            status = dict(
                status=stage,
                updated=time.time(),
                source=str(app.source),
                output=str(app.output),
                generation=counts,
                final_count=len(final_ids),
                final_count_target=target_count,
                generator_stop=generator_stop,
                append=app.summary(),
                last=last,
                error=error,
            )
            temp = status_path.with_suffix(".tmp")
            temp.write_text(json.dumps(status, ensure_ascii=False, indent=2))
            temp.replace(status_path)
            if args.once or target_reached or (initialized and (not pending) and (not error)):
                if error:
                    raise SystemExit(1)
                break
            time.sleep(max(args.poll_seconds, 30 if error else 1))
    finally:
        app.close()


def main():
    os.chdir(ROOT)
    if "--coordinator" in sys.argv:
        sys.argv.remove("--coordinator")
        return coordinator_main()
    for variable, suffix in {
        "TMPDIR": "work/tmp",
        "XDG_CACHE_HOME": "work/cache",
        "MPLCONFIGDIR": "work/cache/matplotlib",
    }.items():
        directory = ROOT / suffix
        directory.mkdir(parents=True, exist_ok=True)
        os.environ.setdefault(variable, str(directory))
    if not generator_running() and len(final_sample_ids(load_config().final)) < (
        load_config().final_count_target or 10000
    ):
        (ROOT / "work/server/STOP").unlink(missing_ok=True)
    run_pipeline()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BlockingIOError:
        print("The pipeline is already running for this dataset.")
    except KeyboardInterrupt:
        stop_generation()
        print("Stopped; run the same bash command to resume.", file=sys.stderr)
        sys.exit(130)
