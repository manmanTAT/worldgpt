"""Prepare physical text-slot geometry for the 101 registered mother scenes."""
import hashlib
import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import SCENES, ASSETS, NORMALIZED
from slots import read_slots


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    if len(arguments) != 1:
        raise ValueError("Provide a new output JSON path after --")
    output = Path(arguments[0])
    if output.exists():
        raise FileExistsError(output)
    registry = json.loads(NORMALIZED.read_text(encoding="utf8"))
    index = json.loads((SCENES / "current_scene_index.json").read_text(encoding="utf8"))
    result = {}
    for key, old in registry.items():
        entry = index[key]
        source = Path(entry["blend"])
        if hashlib.sha256(source.read_bytes()).hexdigest() != entry["blend_sha256"]:
            raise ValueError(f"Mother scene changed: {key}")
        if old["batch"] == "diverse":
            slots = json.loads(Path(entry["text_slots"]).read_text(encoding="utf8"))
            for slot in slots:
                slot.update(adapter="existing_uv", layout="max_fitted", original_text="")
        else:
            bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
            slots = read_slots(entry)
        result[key] = dict(entry=entry, slots=slots, status="ready",
                           registry_id=old["registry_id"], batch=old["batch"])
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8")
    print("NORMALIZED", len(result), flush=True)


if __name__ == "__main__":
    main()
