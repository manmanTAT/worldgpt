"""Build a queue of distinct known EgoDex episodes for a new generation run."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def queue(split, part):
    seen = {}
    with (ROOT / "common/manifests/construction.jsonl").open(encoding="utf8") as f:
        for line in f:
            row = json.loads(line)
            if row["subset"] != "finger" or split not in ("both", row["split"]):
                continue
            source = row["episode"]
            if source and part in ("both", source.split("/")[0]):
                seen[source] = None
    return list(seen)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", choices=["train", "eval", "both"], default="both")
    parser.add_argument("--part", choices=["part1", "part2", "both"], default="both")
    args = parser.parse_args()
    sources = queue(args.split, args.part)
    with args.output.open("x", encoding="utf8") as file:
        json.dump({"episodes": sources}, file, indent=2)
        file.write("\n")
    print(f"Selected {len(sources)} distinct episodes. Historical halves and numbering are separate.")
