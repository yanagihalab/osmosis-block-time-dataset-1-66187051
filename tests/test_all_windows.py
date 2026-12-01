"""Offline tests for complete-window coverage, projections and release assets."""
import copy
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import all_windows as full
from compare_interval_exports import compare
from test_raw_subset import response


def projected(height):
    meta = response(height, height)['result']['block_metas'][0]
    return dict(type='header', height=height, source_record_sha256='a' * 64,
                header=meta['header'], block_id=meta['block_id'])


class CompleteWindowTests(unittest.TestCase):
    def test_exact_interval_record_comparison(self):
        records = [dict(height='10', delta_ns='1234567890', delta_seconds='1.234567890')]
        self.assertEqual(compare(iter(records), iter(copy.deepcopy(records))), 1)

    def test_interval_comparison_rejects_changed_or_missing_record(self):
        records = [dict(height='10', delta_ns='1')]
        for other in ([], records * 2, [dict(height='10', delta_ns='2')]):
            with self.assertRaises(ValueError):
                compare(iter(records), iter(other))

    def test_all_63_not_representative_selection(self):
        plan = full.windows()
        self.assertEqual(len(plan), 63)
        self.assertEqual(sum(w['interval_count'] for w in plan), 2610000)
        self.assertEqual(sum(w['headers_with_context'] for w in plan), 2610105)
        self.assertEqual(sum(w['dataset_id'] == 'dataset_01' for w in plan), 30)
        self.assertEqual(sum(w['dataset_id'] != 'dataset_01' for w in plan), 33)
        ranges = full.merged_ranges([w for w in plan if w['dataset_id'] == 'dataset_01'])
        self.assertEqual(len(ranges), 13)
        self.assertEqual(sum(hi-lo+1 for lo, hi in ranges), 300013)

    def test_duplicate_window_and_overlap_rejected(self):
        rows = full.read_tsv(ROOT / 'data/proposer/analysis_windows.tsv')
        duplicate = copy.deepcopy(rows)
        duplicate[1]['window_id'] = duplicate[0]['window_id']
        with patch.object(full, 'read_tsv', return_value=duplicate), self.assertRaises(ValueError):
            full.windows()
        overlap = copy.deepcopy(rows)
        overlap[1]['interval_start_height'] = overlap[0]['interval_start_height']
        overlap[1]['interval_end_height'] = overlap[0]['interval_end_height']
        with patch.object(full, 'read_tsv', return_value=overlap), self.assertRaises(ValueError):
            full.windows()

    def test_projection_retains_ns_and_proposer(self):
        row = full.projection_row(projected(10))
        self.assertEqual(row['height'], 10)
        self.assertEqual(row['time_ns'] % 1000000000, 1)
        self.assertEqual(row['proposer_address'], 'A' * 40)

    def read_projected(self, records, ranges):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'headers.gz'
            with gzip.open(p, 'wt') as stream:
                for record in records:
                    stream.write(json.dumps(record) + '\n')
            return list(full.read_projection(p, ranges))

    def test_projection_gaps_not_joined(self):
        rows = self.read_projected([projected(h) for h in (10, 11, 15, 16)], [[10, 11], [15, 16]])
        self.assertEqual([r['height'] for r in rows], [10, 11, 15, 16])

    def test_projection_missing_duplicate_or_wrong_height_rejected(self):
        for heights in ((10,), (10, 10), (10, 12), (11, 12)):
            with self.subTest(heights=heights), self.assertRaises(ValueError):
                self.read_projected([projected(h) for h in heights], [[10, 11]])

    def test_projection_private_wrapper_and_extra_fields_rejected(self):
        for record in (dict(type='metadata', source='/home/private'),
                       dict(projected(10), endpoint='private'),
                       dict(projected(10), source_record_sha256='invalid')):
            with self.assertRaises(ValueError):
                self.read_projected([record], [[10, 10]])

    def test_projection_hash_link_rejected(self):
        bad = projected(11)
        bad['header']['last_block_id']['hash'] = 'F' * 64
        with self.assertRaisesRegex(ValueError, 'linkage'):
            self.read_projected([projected(10), bad], [[10, 11]])

    def test_tar_rejects_traversal_symlink_and_unexpected_file(self):
        for name, kind in (('../outside', tarfile.REGTYPE), ('chunks/x.gz', tarfile.SYMTYPE),
                           ('unexpected', tarfile.REGTYPE)):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                p = root / 'input.tar'
                with tarfile.open(p, 'w') as archive:
                    member = tarfile.TarInfo(name)
                    member.type = kind
                    member.linkname = '../outside'
                    archive.addfile(member, io.BytesIO())
                item = dict(package=dict(chunks=[dict(path='chunks/x.gz', manifest_path='chunks/x.json')]))
                with self.assertRaisesRegex(ValueError, 'unsafe'):
                    full.unpack_rpc(p, item, root / 'output')

    def test_asset_hash_and_size_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = root / 'all63_test.tar'
            p.write_bytes(b'abc')
            item = dict(asset=p.name, bytes=3, sha256=hashlib.sha256(b'abc').hexdigest())
            self.assertEqual(full.checked_asset(root, item), p.resolve())
            p.write_bytes(b'abd')
            with self.assertRaises(ValueError):
                full.checked_asset(root, item)

    def test_downloader_checks_content_and_reuses_only_verified_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / 'manifest.json'
            item = dict(asset='all63_test.tar', bytes=3, sha256=hashlib.sha256(b'abc').hexdigest())
            manifest.write_text(json.dumps(dict(base_url=full.RELEASE, assets=[item])))
            assets = root / 'assets'
            with patch.object(full, 'urlopen', return_value=io.BytesIO(b'abc')) as call:
                full.download(assets, manifest)
                self.assertEqual(call.call_count, 1)
            with patch.object(full, 'urlopen', side_effect=AssertionError('unexpected network')):
                full.download(assets, manifest)
            (assets / item['asset']).write_bytes(b'bad')
            with patch.object(full, 'urlopen', side_effect=AssertionError('unexpected network')), self.assertRaises(ValueError):
                full.download(assets, manifest)

    def test_downloader_never_publishes_bad_or_oversized_download(self):
        for body in (b'ab', b'bad', b'abcd'):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                manifest = root / 'manifest.json'
                item = dict(asset='all63_test.tar', bytes=3, sha256=hashlib.sha256(b'abc').hexdigest())
                manifest.write_text(json.dumps(dict(base_url=full.RELEASE, assets=[item])))
                assets = root / 'assets'
                with patch.object(full, 'urlopen', return_value=io.BytesIO(body)), self.assertRaises(ValueError):
                    full.download(assets, manifest)
                self.assertEqual(list(assets.iterdir()), [])

    def test_downloader_rejects_different_host(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / 'manifest.json'
            manifest.write_text(json.dumps(dict(base_url='https://example.invalid/', assets=[])))
            with patch.object(full, 'urlopen', side_effect=AssertionError('unexpected network')), self.assertRaises(ValueError):
                full.download(root / 'assets', manifest)


if __name__ == '__main__':
    unittest.main()
