#!/usr/bin/env python3
"""Offline integrity and denominator checks for the public aggregate release."""
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def rows(path):
    with (ROOT / path).open(newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def close(actual, expected, message, tolerance=1e-8):
    require(math.isclose(float(actual), expected, rel_tol=1e-10, abs_tol=tolerance), message)


def check_checksums():
    for line in (ROOT/'SHA256SUMS').read_text().splitlines():
        digest, name = line.split('  ', 1)
        require(hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == digest,
                f'Checksum mismatch: {name}')


def main():
    check_checksums()
    inventory = rows('metadata/datasets.tsv')
    for item in inventory:
        path = ROOT/item['path']
        require(path.stat().st_size == int(item['bytes']), f'Size: {path.name}')
        require(hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256'], f'Digest: {path.name}')
        require(len(rows(item['path'])) == int(item['rows']), f'Row count: {path.name}')
    multiscale = rows('data/archive/multiscale_windows.tsv')
    for width, expected_n in [(10000, 6619), (100000, 662), (1000000, 67)]:
        group = [r for r in multiscale if int(r['window_blocks']) == width]
        require(len(group) == expected_n, 'Multiscale window count')
        end = 1
        for r in group:
            start, stop, n = (int(r[k]) for k in ('start_height', 'end_height', 'interval_count'))
            require(start == end+1 and stop-start+1 == n, 'Multiscale continuity')
            require(0 < n <= width, 'Window denominator')
            close(r['ge2mode_percent'], 100*int(r['ge2mode_count'])/n, 'Modal percentage')
            close(r['threshold_seconds'], 2*float(r['mode_seconds']), 'Modal threshold')
            require(float(r['variance_seconds_squared']) >= 0, 'Negative variance')
            end = stop
        require(end == 66187051, 'Archive endpoint')
        require(sum(int(r['interval_count']) for r in group) == 66187050, 'Archive intervals')
    end = 0
    regimes = rows('data/validators/active_count_regimes.tsv')
    for r in regimes:
        start, stop, n = (int(r[k]) for k in ('start_height','end_height','block_count'))
        require(start == end+1 and stop-start+1 == n, 'Validator regime continuity')
        require(int(r['active_validator_count']) > 0, 'Validator count')
        end = stop
    require(end == 66187051, 'Validator timeline endpoint')
    windows = rows('data/proposer/window_summary.tsv')
    require(len(windows) == len({r['window_id'] for r in windows}) == 63, 'Proposer windows')
    require(sum(int(r['interval_count']) for r in windows) == 2610000, 'Proposer intervals')
    previous_end = 0
    for r in sorted(windows, key=lambda r:int(r['interval_start_height'])):
        start, end, n = (int(r[k]) for k in ('interval_start_height','interval_end_height','interval_count'))
        require(start > previous_end and end-start+1 == n, 'Overlapping proposer intervals')
        previous_end = end
        same, joint, long = (int(r[k]) for k in ('same_proposer_pairs','same_proposer_and_ge2mode_count','ge2mode_count'))
        require(0 <= joint <= min(same, long) <= n, 'Contingency bounds')
        close(r['same_proposer_pct'], 100*same/n, 'Consecutive percentage')
        close(r['ge2mode_percent'], 100*long/n, 'Long percentage')
    for f in rows('data/proposer/family_results.tsv'):
        group = [r for r in windows if r['family'] == f['family']]
        n, same, long, joint = (sum(int(r[k]) for r in group) for k in (
            'interval_count','same_proposer_pairs','ge2mode_count','same_proposer_and_ge2mode_count'))
        require(len(group) == int(f['windows']), 'Family windows')
        require((n,same,long,joint) == tuple(int(f[k]) for k in (
            'interval_count','same_proposer_pairs','ge2mode_count','same_long')), 'Family totals')
        close(f['long_given_same_pct'],100*joint/same,'Conditional long given consecutive')
        close(f['same_given_long_pct'],100*joint/long,'Conditional consecutive given long')
        require(joint+int(f['same_short']) == same, 'Consecutive contingency')
        require(joint+int(f['different_long']) == long, 'Long contingency')
    totals = defaultdict(Counter)
    bins = rows('data/proposer/histogram_bins.tsv')
    for r in bins:
        require(int(r['count']) >= 0, 'Negative histogram count')
        totals[r['window_id']][r['group']] += int(r['count'])
    require(len(bins) == 63*2*61, 'Proposer bin count')
    for r in windows:
        counts = totals[r['window_id']]
        require(counts['consecutive'] == int(r['same_proposer_pairs']), 'Histogram consecutive total')
        require(sum(counts.values()) == int(r['interval_count']), 'Histogram denominator')
    stats = rows('data/timeout/window_statistics.tsv')
    require(len(stats) == 22, 'Timeout sides')
    timeout_bins = rows('data/timeout/histogram_bins.tsv')
    for r in stats:
        n = int(r['interval_count'])
        excluded = r['event_id']=='v12.0.0' and r['side']=='after'
        require(n == 99999-int(excluded), 'Filtered interval denominator')
        require(int(r['end_height'])-int(r['start_height'])+1 == 100000, 'Block-window width')
        require(float(r['buffer_hours_each_side']) == 48, 'Buffer width')
        close(r['variance_seconds_squared'],float(r['stddev_population_seconds'])**2,'Variance vs SD')
        group = [b for b in timeout_bins if (b['event_id'],b['side']) == (r['event_id'],r['side'])]
        require(len(group)==41 and sum(int(b['count']) for b in group)==n, 'Timeout bins')
        for b in group:
            close(b['percentage_of_all_side_intervals'],100*int(b['count'])/n,'Timeout frequency')
    for r in rows('data/timeout/mode_exceedance.tsv'):
        close(r['threshold_seconds'],2*float(r['mode_seconds']),'Timeout modal threshold')
        close(r['ge2mode_percent'],100*int(r['ge2mode_count'])/int(r['interval_count']),'Timeout modal rate')
    result = {'status':'PASS','data_files':len(inventory),'archive_intervals':66187050,
              'multiscale_windows':len(multiscale),'validator_regimes':len(regimes),
              'targeted_windows':63,'targeted_distinct_intervals':2610000,
              'timeout_comparisons':11,'raw_data_reanalysis':False}
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
