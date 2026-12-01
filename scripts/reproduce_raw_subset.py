"""Re-extract representative raw headers and reconcile against v1.0.0 aggregates."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path
import tempfile

from raw_headers import analyze_window, decode, load_subset, read_tsv, require, sha256, write_tsv

ROOT = Path(__file__).resolve().parents[1]


def reconcile(summary, bins, expected, published_bins):
    for key, value in summary.items():
        require(key in expected, f'missing comparison field: {key}')
        if key == 'window_id':
            require(value == expected[key], 'window ID mismatch')
        elif value is None:
            require(expected[key] == '', f'undefined metric differs: {key}')
        elif isinstance(value, int):
            require(int(expected[key]) == value, f'integer metric differs: {key}')
        else:
            require(math.isclose(value, float(expected[key]), rel_tol=1e-10, abs_tol=1e-10),
                    f'floating metric differs: {key}')
    actual = {(row['group'], float(row['bin_start_seconds'])): row['count'] for row in bins}
    target = {(row['group'], float(row['bin_start_seconds'])): int(row['count']) for row in published_bins}
    require(len(published_bins) == len(target) == 122 and actual == target, 'histogram counts differ')


def run(source, destination):
    require(not destination.exists(), 'output exists; choose a new directory to avoid replacing results')
    manifest = decode((source / 'manifest.json').read_text(encoding='utf-8'))
    require(manifest['schema_version'] == 1 and manifest['chain_id'] == 'osmosis-1', 'wrong manifest schema/chain')
    headers = load_subset(source, manifest)
    index_path = source / 'response_index.tsv'
    require(sha256(index_path) == manifest['response_index_sha256'], 'response index checksum mismatch')
    response_index = read_tsv(index_path)
    actual_index = []
    for chunk in manifest['chunks']:
        with gzip.open(source / chunk['path'], 'rt', encoding='utf-8') as stream:
            for line_no, line in enumerate(stream, 1):
                record = decode(line)
                actual_index.append(dict(chunk=chunk['path'], line=str(line_no),
                                         min_height=str(record['start_height']), max_height=str(record['end_height']),
                                         body_sha256=hashlib.sha256(record['raw_response_utf8'].encode('utf-8')).hexdigest()))
    require(actual_index == response_index and len(actual_index) == manifest['rpc_response_count'], 'response index differs')
    summary_path = ROOT / 'data/proposer/window_summary.tsv'
    bins_path = ROOT / 'data/proposer/histogram_bins.tsv'
    published = {row['window_id']: row for row in read_tsv(summary_path)}
    published_bins = read_tsv(bins_path)
    intervals, summaries, bins = [], [], []
    occupied = set()
    for window in manifest['windows']:
        rows, summary, group_bins = analyze_window(headers, window)
        heights = {row['height'] for row in rows}
        require(not (occupied & heights), 'overlapping analysis windows')
        occupied.update(heights)
        reconcile(summary, group_bins, published[window['window_id']],
                  [row for row in published_bins if row['window_id'] == window['window_id']])
        intervals.extend(rows)
        summaries.append(summary)
        bins.extend(group_bins)
    require(len(intervals) == manifest['interval_count'], 'wrong retained interval count')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.reproduce-', dir=destination.parent) as temp:
        out = Path(temp) / 'results'
        out.mkdir()
        write_tsv(out / 'headers.tsv', headers)
        write_tsv(out / 'intervals.tsv', intervals)
        write_tsv(out / 'window_summary.tsv', summaries)
        write_tsv(out / 'histogram_bins.tsv', bins)
        audit = dict(status='PASS', scope='Two representative header windows only; not a full-archive or 75-case audit',
                     header_count=len(headers), interval_count=len(intervals), windows=len(summaries),
                     raw_rpc_response_count=len(actual_index), raw_chunks=len(manifest['chunks']),
                     consecutive_intervals=sum(row['same_proposer_as_previous'] for row in intervals),
                     exact_histogram_cells_matched=len(bins), nanosecond_timestamp_differences=True,
                     header_hash_links_checked=len(headers) - 1, independently_verified_consensus_signatures=False,
                     rich_fields={'commit_round': 'NOT_COLLECTED', 'execution_gas': 'NOT_COLLECTED'},
                     source_manifest_sha256=sha256(source / 'manifest.json'),
                     comparison_inputs={'data/proposer/window_summary.tsv': sha256(summary_path),
                                        'data/proposer/histogram_bins.tsv': sha256(bins_path)},
                     code_sha256={f'scripts/{name}': sha256(ROOT / 'scripts' / name)
                                  for name in ('raw_headers.py', 'reproduce_raw_subset.py')},
                     output_sha256={path.name: sha256(path) for path in sorted(out.glob('*.tsv'))})
        (out / 'validation.json').write_text(json.dumps(audit, indent=2, allow_nan=False) + '\n', encoding='utf-8')
        out.rename(destination)
    print(json.dumps({key: audit[key] for key in ('status', 'header_count', 'interval_count', 'windows',
                                                'consecutive_intervals', 'exact_histogram_cells_matched')}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'raw/representative_headers')
    parser.add_argument('--out', type=Path, default=ROOT / 'outputs/raw_subset')
    args = parser.parse_args()
    run(args.source.resolve(), args.out.resolve())


if __name__ == '__main__':
    main()
