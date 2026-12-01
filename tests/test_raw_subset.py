"""Offline parser, integrity, boundary and reference-reconciliation tests."""
import copy
import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import collect_representative_headers as collector
import raw_headers as raw
import reproduce_raw_subset as reproduce


def response(lo=10, hi=12):
    metas = []
    for h in range(lo, hi + 1):
        metas.append(dict(block_id={'hash': f'{h:064X}'}, block_size='0', num_txs='0',
                          header=dict(chain_id='osmosis-1', height=str(h),
                                      time=f'2025-08-05T00:00:{h:02d}.000000001Z',
                                      proposer_address=('A' if h < 12 else 'B') * 40,
                                      last_block_id={'hash': f'{h-1:064X}'})))
    return dict(jsonrpc='2.0', id=-1, result=dict(last_height=str(hi), block_metas=list(reversed(metas))))


def parsed():
    return raw.parse_response(json.dumps(response()), 10, 12)


class RawExtractionTests(unittest.TestCase):
    def test_nanoseconds_without_float_epoch(self):
        self.assertEqual(raw.timestamp_ns('2025-08-05T00:00:00.000000002Z')
                         - raw.timestamp_ns('2025-08-05T00:00:00.000000001Z'), 1)
        self.assertEqual(raw.timestamp_ns('1970-01-01T00:00:00Z'), 0)

    def test_reject_timestamp_truncation_and_non_utc(self):
        for value in ('2025-01-01T00:00:00.0000000001Z', '2025-01-01T00:00:00+09:00', None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                raw.timestamp_ns(value)

    def test_duplicate_json_keys(self):
        with self.assertRaises(ValueError):
            raw.decode('{"a":1,"a":2}')

    def test_reverse_rpc_order_sorted_and_linked(self):
        self.assertEqual([row['height'] for row in parsed()], [10, 11, 12])

    def test_missing_null_invalid_required_fields(self):
        for field in ('proposer_address', 'time', 'height'):
            for state in ('absent', None, False, ''):
                payload = response()
                header = payload['result']['block_metas'][0]['header']
                if state == 'absent':
                    del header[field]
                else:
                    header[field] = state
                with self.subTest(field=field, state=state), self.assertRaises(ValueError):
                    raw.parse_response(json.dumps(payload), 10, 12)

    def test_rpc_error_wrong_chain_and_duplicate_heights(self):
        payloads = [dict(error=dict(message='unavailable'))]
        wrong = response()
        wrong['result']['block_metas'][0]['header']['chain_id'] = 'other'
        payloads.append(wrong)
        duplicate = response()
        duplicate['result']['block_metas'][0] = copy.deepcopy(duplicate['result']['block_metas'][1])
        payloads.append(duplicate)
        for payload in payloads:
            with self.assertRaises(ValueError):
                raw.parse_response(json.dumps(payload), 10, 12)

    def test_broken_hash_and_time_order(self):
        for key, value in [('last_block_hash', 'F' * 64), ('time_ns', 0), ('height', 20)]:
            rows = parsed()
            rows[1][key] = value
            with self.assertRaises(ValueError):
                raw.adjacent(rows[0], rows[1])

    def test_missing_chunk_batch_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'raw.gz'
            with gzip.open(path, 'wt') as stream:
                stream.write(json.dumps(dict(start_height=10, end_height=11, raw_response_utf8=json.dumps(response(10, 11)))) + '\n')
            with self.assertRaises(ValueError):
                list(raw.read_chunk(path, 10, 12))

    def test_package_path_cannot_escape(self):
        with self.assertRaises(ValueError):
            raw.safe_path(ROOT, '../outside')

    def test_context_header_not_counted_as_an_interval(self):
        rows, stats, bins = raw.analyze_window(parsed(), dict(window_id='test', interval_start_height=11, interval_end_height=12))
        self.assertEqual(len(rows), 2)
        self.assertEqual(stats['same_proposer_pairs'], 1)
        self.assertEqual(sum(row['count'] for row in bins), 2)

    def test_no_context_fails(self):
        with self.assertRaises(ValueError):
            raw.analyze_window(parsed()[1:], dict(window_id='test', interval_start_height=11, interval_end_height=12))

    def test_modal_tie_threshold_equality_and_overflow(self):
        headers = parsed()
        headers.append(dict(headers[-1], height=13, block_hash=f'{13:064X}', last_block_hash=f'{12:064X}'))
        headers[1]['time_ns'] = headers[0]['time_ns'] + 250_000_000
        headers[2]['time_ns'] = headers[1]['time_ns'] + 750_000_000
        headers[3]['time_ns'] = headers[2]['time_ns'] + 15 * raw.NS
        rows, stats, bins = raw.analyze_window(headers, dict(window_id='test', interval_start_height=11, interval_end_height=13))
        self.assertEqual(stats['mode_seconds'], .375)
        self.assertEqual(stats['mode_tied_bin_count'], 3)
        self.assertEqual(stats['ge2mode_count'], 2)
        self.assertEqual(sum(row['count'] for row in bins if row['overflow']), 1)
        self.assertEqual(rows[1]['ge2mode'], 1)

    def test_linear_quantile_and_units(self):
        self.assertEqual(raw.quantile([raw.NS, 3 * raw.NS], .5), 2.0)
        self.assertEqual(raw.quantile([raw.NS, 3 * raw.NS], .95), 2.9)
        self.assertEqual(raw.quantile([3 * raw.NS], .99), 3.0)

    def test_undefined_conditional_denominator(self):
        headers = parsed()
        for i, row in enumerate(headers):
            row['proposer_address'] = f'{i:040X}'
        _, stats, _ = raw.analyze_window(headers, dict(window_id='test', interval_start_height=11, interval_end_height=12))
        self.assertIsNone(stats['ge2mode_given_same_pct'])

    def test_mismatch_not_silently_accepted(self):
        _, stats, bins = raw.analyze_window(parsed(), dict(window_id='test', interval_start_height=11, interval_end_height=12))
        expected = {key: '' if value is None else str(value) for key, value in stats.items()}
        reference = [{key: str(value) for key, value in row.items()} for row in bins]
        reproduce.reconcile(stats, bins, expected, reference)
        expected['same_proposer_pairs'] = '2'
        with self.assertRaises(ValueError):
            reproduce.reconcile(stats, bins, expected, reference)

    def test_real_subset_integrity_and_aggregate_reproduction(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'reproduction'
            reproduce.run(ROOT / 'raw/representative_headers', out)
            audit = json.loads((out / 'validation.json').read_text())
            self.assertEqual(audit['interval_count'], 20000)
            self.assertEqual(audit['consecutive_intervals'], 1196)
            self.assertEqual(audit['exact_histogram_cells_matched'], 244)
            self.assertEqual(audit['rich_fields']['commit_round'], 'NOT_COLLECTED')
            with self.assertRaises(ValueError):
                reproduce.run(ROOT / 'raw/representative_headers', out)

    def test_raw_file_tampering_detected(self):
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'raw'
            shutil.copytree(ROOT / 'raw/representative_headers', target)
            manifest = json.loads((target / 'manifest.json').read_text())
            path = target / manifest['chunks'][0]['path']
            with path.open('ab') as stream:
                stream.write(b'changed')
            with self.assertRaisesRegex(ValueError, 'checksum'):
                raw.load_subset(target, manifest)


class CollectorTests(unittest.TestCase):
    def test_mock_collection_and_reload(self):
        def mocked(rpc, lo, hi):
            text = json.dumps(response(lo, hi))
            return text, raw.parse_response(text, lo, hi)
        with tempfile.TemporaryDirectory() as tmp, patch.object(collector, 'request', side_effect=mocked):
            target = Path(tmp) / 'new'
            collector.collect('https://example.invalid', target, delay=0, start=10, end=30)
            manifest = json.loads((target / 'manifest.json').read_text())
            self.assertEqual(len(raw.load_subset(target, manifest)), 21)
            self.assertEqual(manifest['rpc_response_count'], 2)
            self.assertNotIn('example.invalid', json.dumps(manifest))

    def test_bad_link_across_requests_prevents_publication(self):
        def mocked(rpc, lo, hi):
            text = json.dumps(response(lo, hi))
            rows = raw.parse_response(text, lo, hi)
            if lo == 30:
                rows[0]['last_block_hash'] = 'F' * 64
            return text, rows
        with tempfile.TemporaryDirectory() as tmp, patch.object(collector, 'request', side_effect=mocked):
            target = Path(tmp) / 'new'
            with self.assertRaisesRegex(ValueError, 'linkage'):
                collector.collect('https://example.invalid', target, delay=0, start=10, end=30)
            self.assertFalse(target.exists())

    def test_failure_does_not_publish_partial_collection(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(collector, 'request', side_effect=ValueError('bad RPC')):
            target = Path(tmp) / 'new'
            with self.assertRaises(ValueError):
                collector.collect('https://example.invalid', target, delay=0, start=10, end=12)
            self.assertFalse(target.exists())

    def test_rejects_credential_url_and_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            for url in ('https://user:password@example.invalid', 'https://example.invalid?token=x', 'file:///tmp/x'):
                with self.assertRaises(ValueError):
                    collector.collect(url, Path(tmp) / 'new')
            with self.assertRaises(ValueError):
                collector.collect('https://example.invalid', Path(tmp))

    def test_bounded_retries(self):
        with patch.object(collector, 'urlopen', side_effect=URLError('offline')) as call, patch.object(collector.time, 'sleep'):
            with self.assertRaises(URLError):
                collector.request('https://example.invalid', 10, 12)
            self.assertEqual(call.call_count, 3)

    def test_permanent_error_not_retried(self):
        error = HTTPError('https://example.invalid', 404, 'missing', {}, None)
        with patch.object(collector, 'urlopen', side_effect=error) as call:
            with self.assertRaises(HTTPError):
                collector.request('https://example.invalid', 10, 12)
            self.assertEqual(call.call_count, 1)


if __name__ == '__main__':
    unittest.main()
