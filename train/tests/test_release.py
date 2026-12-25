"""CPU-only release regression tests. No user datasets or model downloads needed."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from worldgpt_paths import TRAIN_DIR
sys.path.insert(0, str(TRAIN_DIR))
from reproduce import configuration, frozen, guard, install, records
from splits import validate
from schedule import ddp_plan


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups=frozen()
        cls.train=records(cls.groups,'train')
        cls.evaluation=records(cls.groups,'eval')

    def test_b_history_rejects_self_future_and_frames_after_41(self):
        from runtime.memory_schema import b_history_valid

        for source, target, expected in (
            (-1, 0, False), (0, 0, False), (0, 1, True),
            (1, 1, False), (2, 1, False), (40, 40, False),
            (40, 41, True), (41, 42, False),
        ):
            with self.subTest(source=source, target=target):
                self.assertEqual(b_history_valid(source, target), expected)

    def test_hard_link_import_survives_source_rename(self):
        from import_cache import link_training_caches
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / 'old'
            dst = Path(tmp) / 'new'
            rel = Path('encoded') / 'example.pt'
            (src / rel).parent.mkdir(parents=True)
            (src / rel).write_bytes(b'cache')
            link_training_caches(src, dst, [rel])
            self.assertFalse((dst / rel).is_symlink())
            self.assertTrue((dst / rel).samefile(src / rel))
            with self.assertRaises(ValueError):
                link_training_caches(src, dst, [rel])
            src.rename(Path(tmp) / 'renamed')
            self.assertEqual((dst / rel).read_bytes(), b'cache')

    def test_cache_import_failure_is_atomic(self):
        from import_cache import link_training_caches
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / 'old'
            dst = Path(tmp) / 'new'
            rel = Path('encoded') / 'example.pt'
            (src / rel).parent.mkdir(parents=True)
            (src / rel).write_bytes(b'cache')
            with self.assertRaises(ValueError):
                link_training_caches(src, dst, [rel, Path('encoded/missing.pt')])
            self.assertFalse(dst.exists())
            self.assertEqual((src / rel).stat().st_nlink, 1)

    def test_split_and_finger_namespaces(self):
        self.assertEqual([len(s['worlds'])+len(s['clips']) for s in [self.train,self.evaluation]],
                         [21629,2401])
        for idx,split in [(self.train,'train'),(self.evaluation,'eval')]:
            self.assertTrue(all(r['source_split']==split for r in idx['worlds']+idx['clips']))
        a={x['id']:x['source'] for x in self.train['clips']}
        b={x['id']:x['source'] for x in self.evaluation['clips']}
        self.assertEqual(len(a.keys() & b.keys()),1000)
        self.assertFalse(set(a.values()) & set(b.values()))

    def test_no_overlap_even_if_counts_match(self):
        g=copy.deepcopy(self.groups)
        g['train']['text'][0]=g['eval']['text'][0]
        g['train']['text'].sort()
        with self.assertRaisesRegex(ValueError,'overlap'):
            validate(g)

    def test_reject_changed_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'run'
            install(self.groups,out)
            cfg=configuration(self.groups,out)
            guard(cfg)
            bad=copy.deepcopy(cfg)
            bad['worlds'][0]=self.evaluation['worlds'][0]
            with self.assertRaises(ValueError):
                guard(bad)
            bad=copy.deepcopy(cfg)
            bad['training']['allowed_text_edit_ids'].append('text_'+self.groups['eval']['text'][0])
            with self.assertRaises(ValueError):
                guard(bad)
            bad=copy.deepcopy(cfg)
            bad['index']=str(out/'eval_index.json')
            with self.assertRaisesRegex(ValueError,'split: index'):
                guard(bad)
            data=json.loads((out/'train_index.json').read_text())
            data['clips'].pop()
            (out/'train_index.json').write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                guard(cfg)

    def test_training_preview_uses_the_full_split(self):
        from reproduce import release_plan
        from unittest.mock import patch
        with patch('reproduce.pending', return_value={}) as check:
            plan=release_plan()
        check.assert_called_once_with(self.groups)
        self.assertEqual(plan['train'],dict(static=5682,dynamic=2347,text=4600,finger=9000))
        self.assertEqual([plan[k] for k in ['ranks_per_expert','steps','save_every']],[3,10000,1000])

    def test_schedule(self):
        names=[w['id'] for w in self.train['worlds']]
        plan=ddp_plan(names,self.train['clips'],10000,3,42)
        self.assertEqual(len(plan),10000)
        self.assertEqual([len({step[rank][0] for step in plan}) for rank in range(3)],
                         [8029,4600,9000])

    def test_construction_checksums(self):
        construction = ROOT.parent / 'dataset_construction'
        manifest = construction / 'common/SHA256SUMS'
        for row in manifest.read_text(encoding='utf-8').splitlines():
            expected, rel = row.split(None, 1)
            self.assertEqual(hashlib.sha256((construction / rel).read_bytes()).hexdigest(), expected, rel)

    def test_inference_cli(self):
        result = subprocess.run([sys.executable, '-B', str(ROOT / 'infer.py'), '--help'],
                                text=True, capture_output=True, check=True)
        self.assertIn('--checkpoint', result.stdout)
        self.assertIn('--check', result.stdout)

    def test_matching_release(self):
        manifest = ROOT.parent / 'dataset_construction/common/manifests/release.json'
        self.assertEqual(manifest.read_bytes(), (TRAIN_DIR / 'data/release.json').read_bytes())

    def test_dynamic_and_static(self):
        dynamic=json.loads((TRAIN_DIR/'offline/dynamic_train_ids.json').read_text())
        self.assertEqual(dynamic,self.groups['train']['dynamic'])
        data=ROOT.parent/'dataset_construction/consistency'
        old=json.loads((data/'dynamic/data/manifest.json').read_text())['groups']
        release={n for s in self.groups.values() for n in s['dynamic']}
        extra=release-{row['id'] for row in old}
        self.assertEqual(len(extra),1457)
        self.assertEqual(sum(x.startswith('human_') for x in extra),757)
        static=json.loads((data/'static/data/split_manifest.json').read_text())
        for split in ('train','eval'):
            self.assertEqual(set(static[split+'_ids']),set(self.groups[split]['static']))


if __name__=='__main__':
    unittest.main()
