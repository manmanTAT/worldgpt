"""Validate paired videos and optionally write fresh, sample-aligned USTAR shards."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile

from common.dataset import NATIVE_DIR, RELEASE_DIR, SPLITS, SIZES, frozen, read, require, tracks


def padded(n):
    # tarfile pads the two terminating blocks to the next 10 KiB record.
    return ((n + 1024 + 10239) // 10240) * 10240


def groups(root, kind, keys):
    if kind in ("finger", "text"):
        for side in ("grain", "white"):
            actual = {f.stem for f in (root / side).glob("*.mp4")}
            require(actual == set(keys), f"Missing or unexpected IDs at {root / side}")
    else:
        actual = {f.name for f in root.iterdir() if f.is_dir()}
        require(actual == set(keys), f"Missing or unexpected scene directories at {root}")
    for key in sorted(keys):
        files = []
        for name in tracks(kind, key):
            path = root / name
            require(not path.is_symlink() and path.is_file(), f"Missing file or symlink at {path}")
            size = path.stat().st_size
            require(size > 0, f"Empty video at {path}")
            tarfile.TarInfo(name).tobuf(tarfile.USTAR_FORMAT)
            files.append((path, name, size))
        yield files


def shards(sequence, limit=5_000_000_000):
    used, pending = 0, []
    for group in sequence:
        cost = sum(512 + ((n + 511) // 512) * 512 for _, _, n in group)
        require(group and padded(cost) <= limit, "Empty or oversized example")
        if padded(used + cost) > limit:
            yield padded(used), pending
            used, pending = 0, []
        used += cost
        pending.extend(group)
    if pending:
        yield padded(used), pending


def plan(root, layout, release):
    mapping = NATIVE_DIR if layout == "native" else RELEASE_DIR
    for kind in SIZES:
        for split in SPLITS:
            grouped = groups(root / mapping[kind] / split, kind, release[split][kind])
            for i, (size, entries) in enumerate(shards(grouped)):
                name = f"{RELEASE_DIR[kind]}/{split}/part-{i:05d}.tar"
                yield name, size, entries


class DigestWriter:
    def __init__(self, file):
        self.file = file
        self.digest = hashlib.sha256()

    def write(self, data):
        self.digest.update(data)
        return self.file.write(data)

    def tell(self):
        return self.file.tell()


def write_shard(path, size, entries, expected=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    require(not path.exists(), f"Output exists at {path}")
    pending = path.with_suffix(".tar.partial")
    with pending.open("xb") as output:
        writer = DigestWriter(output)
        with tarfile.open(fileobj=writer, mode="w", format=tarfile.USTAR_FORMAT) as tar:
            for video, name, length in entries:
                info = tarfile.TarInfo(name)
                info.size = length
                info.mode = 0o644
                with video.open("rb") as src:
                    tar.addfile(info, src)
    require(pending.stat().st_size == size, f"Size changed for {path}")
    with tarfile.open(pending, "r:") as tar:
        require([(f.name, f.size) for f in tar] == [(n, z) for _, n, z in entries],
                f"Member verification failed for {path}")
    result = dict(size=size, files=len(entries), sha256=writer.digest.hexdigest())
    require(expected is None or result == expected, f"Reference checksum mismatch for {path}")
    pending.rename(path)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--layout", choices=["native", "release"], default="native")
    parser.add_argument("--output", type=Path, help="New folder. Omit to inspect without writing.")
    parser.add_argument("--reference", action="store_true", help="Check published shard counts and sizes. "
                        "When writing, also require exact SHA-256 digests.")
    args = parser.parse_args()
    planned = list(plan(args.root, args.layout, frozen()))
    reference = read("common/manifests/archives.json")
    if args.reference:
        require({name: (size, len(group)) for name, size, group in planned} ==
                {name: (v["size"], v["files"]) for name, v in reference.items()}, "Different shard plan")
    print(json.dumps(dict(shards=len(planned), files=sum(len(g) for _, _, g in planned),
                          tar_bytes=sum(z for _, z, _ in planned))))
    if args.output is None:
        return
    output = args.output.resolve()
    require(not output.is_relative_to(args.root.resolve()), "Choose a separate output directory")
    output.mkdir(parents=True, exist_ok=False)
    report = {}
    for name, size, entries in planned:
        report[name] = write_shard(output / name, size, entries, reference[name] if args.reference else None)
    (output / "manifest.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
