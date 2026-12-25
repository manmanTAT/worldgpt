"""Inspect WorldGPT's fixed sample IDs and reconstruct per-sample construction plans."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SIZES = {"text": (4600, 510), "finger": (9000, 1000),
         "static": (5682, 631), "dynamic": (2347, 260)}
SPLITS = ("train", "eval")
RELEASE_DIR = {"text": "text", "finger": "finger", "static": "consistency/static",
               "dynamic": "consistency/dynamic"}
NATIVE_DIR = dict(RELEASE_DIR, text="sample_576", finger="finger/sample")


def require(condition, message):
    if not condition:
        raise ValueError(message)


@lru_cache(maxsize=None)
def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"))


def frozen():
    data = read("common/manifests/release.json")
    require(set(data) == set(SPLITS), "Unexpected splits")
    for idx, split in enumerate(SPLITS):
        require(set(data[split]) == set(SIZES), "Unexpected subsets")
        for kind, sizes in SIZES.items():
            ids = data[split][kind]
            require(len(ids) == len(set(ids)) == sizes[idx], f"Wrong count or duplicate in {kind}/{split}")
            require(all(re.fullmatch(r"[A-Za-z0-9_]+", x) for x in ids), f"Invalid ID in {kind}")
            if kind == "finger":
                require(set(ids) == {f"{i:04d}" for i in range(1, sizes[idx]+1)}, "Finger numbering")
            else:
                require(set(data["train"][kind]).isdisjoint(data["eval"][kind]), f"Overlapping {kind} IDs")
    return data


def tracks(kind, key):
    if kind in ("text", "finger"):
        return [f"{side}/{key}.mp4" for side in ("grain", "white")]
    return [f"{key}/{route}/{route}_{side}.mp4" for route in "AB" for side in ("color", "white")]


def records():
    with (ROOT / "common/manifests/construction.jsonl").open(encoding="utf8") as src:
        for line in src:
            row = json.loads(line)
            yield (row["subset"], row["split"], row["id"]), row


@lru_cache(maxsize=1)
def text_sources():
    # Both historical modules import catalog_content as a sibling.
    sys.path.insert(0, str(ROOT / "text/variants"))
    try:
        import content50
        import scene_content
    finally:
        sys.path.pop(0)
    return content50, scene_content


def lettering(row):
    """Return planned strings, including the superseded plan for seven original imports."""
    scene, index = row["scene"], row["ordinal"]
    if row["branch"] == "original_source":
        return []
    original, diverse = text_sources()
    mother = read("text/data/mothers.json")[scene]
    if mother["batch"] == "diverse":
        function, slots = diverse.content, mother["slots"]
    else:
        function, slots = original.content, original_plan_slots(scene, mother["slots"])
    values = [{"slot": slot["id"], "text": function(scene, slot, index)} for slot in slots]
    raw = json.dumps([v["text"] for v in values], ensure_ascii=False).encode()
    expected = read("text/data/plan_hashes.json")[row["id"]]
    require(hashlib.sha256(raw).hexdigest() == expected, f"Lettering mismatch for {row['id']}")
    return values


def original_plan_slots(scene, records):
    fields = ("id", "height_m", "width_m", "original_text", "layout", "adapter")
    slots = [{k: r[k] for k in fields if k in r} for r in records]
    additions = {
        "laundry": ("service_menu", 1.25, 1.3),
        "kitchen": ("kitchen_notice", 1.1, .95),
        "home_dining": ("home_menu", .8, .9),
        "office": ("office_schedule", .79, 1.35),
        "bookshop": ("book_display", .5, .8),
    }
    if scene == "office":
        slots = [s for s in slots if s["id"] not in {f"legacy_{i}" for i in range(5)}]
    elif scene == "bookshop":
        slots = [s for s in slots if s["id"] != "legacy_1"]
    if scene in additions:
        name, height, width = additions[scene]
        slots.append(dict(id=name, height_m=height, width_m=width))
    return slots


@lru_cache(maxsize=1)
def approved_jobs():
    jobs = read("consistency/dynamic/data/manifest.json")["groups"]
    return {job["id"]: job for job in jobs}


@lru_cache(maxsize=1)
def final_motion_recipes():
    path = ROOT / "consistency/dynamic/data/final_motion_recipes.jsonl"
    with path.open(encoding="utf8") as source:
        rows = [json.loads(line) for line in source]
    recipes = {(row["split"], row["id"]): row for row in rows}
    require(len(rows) == len(recipes) == 2607, "Dynamic motion recipe coverage")
    return recipes


def enrich(record):
    r = dict(record)
    kind, split, key = r["subset"], r["split"], r["id"]
    base = f"{RELEASE_DIR[kind]}/{split}"
    r["videos"] = [base + "/" + path for path in tracks(kind, key)]
    if kind == "text":
        r["planned_strings"] = lettering(r)
        r["keep_source_lettering"] = bool(r["original"])
    elif kind == "dynamic":
        r["static_source"] = key.split("__", 1)[1]
        recipe = final_motion_recipes()[split, key]
        require(recipe["static_source"] == r["static_source"] and recipe["asset"] == r["asset"],
                f"Motion/source mismatch for {key}")
        r["motion_recipe"] = recipe
        if key in approved_jobs():
            r["batch"] = "planned_23x50"
            r["placement_id"] = approved_jobs()[key]["id"]
        else:
            r["batch"] = "human" if r["asset"].startswith("human_") else "additional_object"
    elif kind == "static":
        r["family"] = re.split(r"_t\d+", key)[0]
    return r


def check():
    ids = frozen()
    expected = {(kind, split, key) for split in SPLITS for kind in SIZES for key in ids[split][kind]}
    mothers = read("text/data/mothers.json")
    base = {k: v["registry_id"] for k, v in mothers.items() if v["batch"] == "original"}
    more = {k: v["registry_id"] for k, v in mothers.items() if v["batch"] == "diverse"}
    prefixes = {**base, **more}
    require(len(prefixes) == len(set(prefixes.values())) == 101, "Invalid scene registry")
    static = read("consistency/static/data/split_manifest.json")
    dynamic_eval = set(read("consistency/dynamic/data/eval_ids.json"))
    approved = set(approved_jobs())
    require(len(approved) == 1150 and len(dynamic_eval) == 115, "Dynamic inputs")
    for split in SPLITS:
        require(set(ids[split]["static"]) == set(static[split + "_ids"]), f"Static {split} split")
        require(approved.intersection(ids[split]["dynamic"]) ==
                (dynamic_eval if split == "eval" else approved - dynamic_eval), f"Dynamic {split} split")
    all_static = set(static["train_ids"] + static["eval_ids"])
    branches, crops, actions, families = Counter(), Counter(), Counter(), Counter()
    episodes, suffixes = defaultdict(dict), defaultdict(set)
    static_split = {key: split for split in SPLITS for key in ids[split]["static"]}
    cross_split = Counter()
    seen, videos, planned, missing, imported = set(), 0, 0, 0, 0
    for identity, row in records():
        require(identity in expected and identity not in seen, f"Unexpected or duplicate {identity}")
        seen.add(identity)
        r = enrich(row)
        kind, split, key = identity
        videos += len(r["videos"])
        if kind == "text":
            prefix, suffix = key.split("_")
            require(prefix == prefixes[r["scene"]], f"Wrong scene for {key}")
            suffixes[prefix].add(int(suffix))
            branches[r["branch"]] += 1
            if r["branch"] != "original_source":
                planned += 1
                imported += int(r["original"])
                require(r["seed"] == 810031 + int(suffix), f"Seed mismatch for {key}")
            require(r["branch"] == {"0051": "original_source", "0050": "text_only"}.get(
                    suffix, "appearance_text"), f"Wrong text branch for {key}")
        elif kind == "finger":
            require(r["frames"] == 81 and r["crop"] in ("fixed", "tracking"), f"Crop for {identity}")
            crops[r["crop"]] += 1
            if r["episode"]:
                episodes[split].setdefault(r["episode"], set()).add(r["half"])
            else:
                missing += 1
        else:
            require((r["first"], r["revisit"]) == (17, 65), f"Anchor frames for {key}")
            if kind == "static":
                families[r["family"]] += 1
                require(r["world"] == key, f"Static world for {key}")
            else:
                require(r["static_source"] in all_static and key.startswith(r["asset"]+"__"),
                        f"Dynamic source for {key}")
                if key in approved:
                    require(approved_jobs()[key]["source"] == r["static_source"], f"Placement for {key}")
                if static_split[r["static_source"]] != split:
                    cross_split[split] += 1
                actions[r["batch"]] += 1
    require(seen == expected and videos == 65900, "Release coverage")
    for scene, prefix in prefixes.items():
        samples = set(range(49)) | {50} if scene in more else set(range(51))
        if scene.startswith("full_"):
            samples.add(51)
        require(suffixes[prefix] == samples, f"Variant suffixes for {scene}")
    require(branches == {"appearance_text": 5000, "text_only": 101, "original_source": 9}
            and planned == 5101 and imported == 7, "Text source counts")
    require(len(families) == 52 and actions ==
            {"planned_23x50": 1150, "additional_object": 700, "human": 757}, "Trajectory batches")
    require(len(read("common/manifests/archives.json")) == 32 and
            sum(t["files"] for t in read("common/manifests/archives.json").values()) == videos, "Archive totals")
    shared = episodes["train"].keys() & episodes["eval"].keys()
    different_halves = sum(episodes["train"][e] == {1} and episodes["eval"][e] == {2} for e in shared)
    return {"samples": len(seen), "train": sum(x[0] for x in SIZES.values()),
            "eval": sum(x[1] for x in SIZES.values()), "videos": videos, "video_pairs": videos // 2,
            "split_counts": {k: dict(zip(SPLITS, v)) for k, v in SIZES.items()},
            "text": dict(branches, verified_plans=planned, reused_within_plans=imported),
            "finger": dict(crops, missing_episode=missing,
                           shared_episodes=len(shared), shared_as_separate_halves=different_halves),
            "static_families": len(families), "dynamic": actions,
            "dynamic_using_opposite_static_split": cross_split}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="Verify the manifest and regenerate text plans offline")
    show = commands.add_parser("show", help="Look up one released example")
    show.add_argument("subset", choices=SIZES)
    show.add_argument("split", choices=SPLITS)
    show.add_argument("id")
    export = commands.add_parser("plan", help="Write enriched sample recipes as JSONL")
    export.add_argument("output", type=Path)
    export.add_argument("--subset", choices=SIZES)
    export.add_argument("--split", choices=SPLITS)
    args = parser.parse_args()
    if args.command == "show":
        for identity, row in records():
            if identity == (args.subset, args.split, args.id):
                print(json.dumps(enrich(row), ensure_ascii=False, indent=2))
                return
        parser.error("ID not found in this subset and split")
    summary = check()
    if args.command == "plan":
        count = 0
        with args.output.open("x", encoding="utf8", newline="\n") as out:
            for (kind, split, _), row in records():
                if args.subset and kind != args.subset or args.split and split != args.split:
                    continue
                print(json.dumps(enrich(row), ensure_ascii=False), file=out)
                count += 1
        print(f"Wrote {count} plans to {args.output}")
    else:
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
