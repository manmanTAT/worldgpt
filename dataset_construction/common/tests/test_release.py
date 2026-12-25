"""Offline release checks. The tar tests use tiny byte fixtures and never render."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

from common import dataset
from finger.source_queue import queue
from common import pack_release as pack


class ConstructionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = dict(dataset.records())

    def test_all_release_examples(self):
        summary = dataset.check()
        self.assertEqual((summary["samples"], summary["videos"]), (24030, 65900))
        self.assertEqual(summary["finger"]["shared_episodes"], 916)
        self.assertEqual(summary["text"]["verified_plans"], 5101)
        self.assertEqual(summary["finger"]["missing_episode"], 2)

    def test_text_branches(self):
        variants = {k: v for (s, _, k), v in self.rows.items() if s == "text"}
        self.assertNotIn("0200_0049", variants)
        self.assertEqual(variants["0200_0050"]["ordinal"], 49)
        self.assertEqual(variants["0100_0050"]["ordinal"], 50)
        self.assertEqual(dataset.lettering(variants["0135_0051"]), [])
        self.assertTrue(dataset.enrich(variants["0001_0000"])["keep_source_lettering"])
        self.assertEqual(dataset.lettering(variants["0200_0000"])[0]["text"], "木工制作\n先量后切")
        with self.assertRaisesRegex(ValueError, "Lettering mismatch"):
            dataset.lettering(dict(variants["0200_0000"], ordinal=1))

    def test_hand_sources(self):
        a = self.rows["finger", "train", "0001"]
        b = self.rows["finger", "eval", "0001"]
        self.assertEqual((a["half"], b["half"]), (1, 2))
        self.assertNotEqual(dataset.enrich(a)["videos"], dataset.enrich(b)["videos"])
        self.assertEqual(len(queue("both", "both")), 9082)
        self.assertEqual(len(queue("both", "part2")), 144)
        self.assertTrue(all(v.startswith("part1/") for v in queue("eval", "part1")))

    def test_trajectory_membership(self):
        kinds = Counter()
        for identity, row in self.rows.items():
            if identity[0] == "dynamic":
                record = dataset.enrich(row)
                self.assertEqual(len(record["videos"]), 4)
                kinds[record["batch"]] += 1
        self.assertEqual(kinds, {"planned_23x50": 1150, "additional_object": 700, "human": 757})

    def test_hand_environment_excludes_blender_extensions(self):
        import os
        from unittest.mock import patch
        from build import environment

        config = dict(scene_library="scenes", static_assets="static", dynamic_assets="dynamic",
                      ffmpeg="ffmpeg", blender_python_deps="runtime/python_deps")
        with patch.dict(os.environ, {"PYTHONPATH": "host"}, clear=True):
            hand = environment(config, "finger")
            text = environment(config, "text")
        self.assertEqual(hand["PYTHONPATH"], "host")
        self.assertNotIn("WORLDGPT_PYTHON_DEPS", hand)
        self.assertEqual(text["PYTHONPATH"].split(os.pathsep)[0], text["WORLDGPT_PYTHON_DEPS"])

    def test_static_sources(self):
        root = dataset.ROOT
        for line in (root / "common/SHA256SUMS").read_text().splitlines():
            digest, name = line.split(None, 1)
            self.assertEqual(hashlib.sha256((root / name).read_bytes()).hexdigest(), digest, name)

    def test_json_and_python_sources(self):
        for line in (dataset.ROOT / "common/SHA256SUMS").read_text().splitlines():
            _, name = line.split(None, 1)
            file = dataset.ROOT / name
            if file.suffix == ".py":
                compile(file.read_bytes(), str(file), "exec")
            elif file.suffix == ".json":
                json.loads(file.read_text(encoding="utf8"))


class PackTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.keys = ["0001", "0002"]
        for key in self.keys:
            for name in dataset.tracks("finger", key):
                path = self.root / name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(b"w" * 2700)

    def test_never_split_pairs(self):
        groups = pack.groups(self.root, "finger", self.keys)
        shards = list(pack.shards(groups, limit=10240))
        self.assertEqual([len(a) for _, a in shards], [2, 2])
        tar = self.root / "part.tar"
        result = pack.write_shard(tar, *shards[0])
        self.assertEqual(result["sha256"], hashlib.sha256(tar.read_bytes()).hexdigest())
        with tarfile.open(tar) as archive:
            self.assertEqual(archive.getnames(), ["grain/0001.mp4", "white/0001.mp4"])
        with self.assertRaises(ValueError):
            pack.write_shard(tar, *shards[0])
        with self.assertRaisesRegex(ValueError, "checksum"):
            pack.write_shard(self.root / "bad.tar", *shards[0], expected={})

    def test_fail_on_missing_or_empty_file(self):
        path = self.root / "white/0001.mp4"
        path.write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "Empty"):
            list(pack.groups(self.root, "finger", self.keys))
        path.unlink()
        with self.assertRaisesRegex(ValueError, "Missing"):
            list(pack.groups(self.root, "finger", self.keys))

    def test_reject_oversized_example(self):
        groups = pack.groups(self.root, "finger", self.keys)
        with self.assertRaisesRegex(ValueError, "oversized"):
            list(pack.shards(groups, limit=1024))


if __name__ == "__main__":
    unittest.main()
