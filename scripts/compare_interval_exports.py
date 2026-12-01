"""Maintainer cross-check against the original analysis's per-window interval TSVs."""
import argparse
import csv
import gzip
from itertools import zip_longest
import json
from pathlib import Path

from all_windows import windows
from raw_headers import require, sha256


def compare(expected, actual):
    """Compare complete string-valued records, including exact nanosecond durations."""
    count = 0
    for row_number, (left, right) in enumerate(zip_longest(expected, actual), 1):
        require(left == right, f'interval record differs at data row {row_number}')
        count += 1
    return count


def run(original_windows, reproduced, out):
    require(not out.exists(), 'audit output exists')
    rows = []
    for window in windows():
        wid = window['window_id']
        expected = original_windows / wid / 'intervals.tsv'
        actual = reproduced / 'windows' / f'{wid}.intervals.tsv.gz'
        with expected.open(newline='') as left, gzip.open(actual, 'rt', newline='') as right:
            count = compare(csv.DictReader(left, delimiter='\t'), csv.DictReader(right, delimiter='\t'))
        require(count == window['interval_count'], f'{wid}: wrong row count')
        rows.append(dict(window_id=wid, rows=count, original_tsv_sha256=sha256(expected),
                         reproduced_gzip_sha256=sha256(actual), status='PASS'))
        print(f'exact record match {wid}: {count:,}', flush=True)
    result = dict(status='PASS', windows=len(rows), interval_records=sum(r['rows'] for r in rows),
                  comparison='Exact DictReader record equality against earlier independently generated local interval TSVs',
                  original_interval_tsvs_included=False,
                  original_rich_rpc_evidence_verified=False,
                  rows=rows)
    require(result['windows'] == 63 and result['interval_records'] == 2610000, 'incomplete cross-check')
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('x', encoding='utf-8') as handle:
        handle.write(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original-windows', required=True, type=Path)
    parser.add_argument('--reproduced', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    run(args.original_windows, args.reproduced, args.out)
