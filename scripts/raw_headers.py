"""Strict, standard-library extraction of archived /blockchain responses."""
from __future__ import annotations

import calendar
from collections import Counter
import csv
from datetime import datetime
from fractions import Fraction
import gzip
import hashlib
import json
from pathlib import Path
import re
import statistics

NS = 1_000_000_000
BIN_NS = 250_000_000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f'duplicate JSON key: {key}')
        result[key] = value
    return result


def decode(text):
    return json.loads(text, object_pairs_hook=unique_object)


def integer(value, label, minimum=0):
    require(isinstance(value, (str, int)) and not isinstance(value, bool)
            and re.fullmatch(r'[0-9]+', str(value)) is not None,
            f'invalid integer: {label}')
    result = int(value)
    require(result >= minimum, f'out-of-range integer: {label}')
    return result


def hex_value(value, length, label):
    require(isinstance(value, str)
            and re.fullmatch(r'[0-9a-fA-F]{%d}' % length, value) is not None,
            f'invalid hex field: {label}')
    return value.upper()


def timestamp_ns(value):
    require(isinstance(value, str), 'timestamp must be a string')
    match = re.fullmatch(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,9}))?Z', value)
    require(match is not None, 'timestamp must be UTC with at most 9 fractional digits')
    base = datetime.strptime(match[1], '%Y-%m-%dT%H:%M:%S')
    return calendar.timegm(base.timetuple()) * NS + int((match[2] or '').ljust(9, '0'))


def seconds_text(value):
    require(value >= 0, 'negative duration')
    return f'{value // NS}.{value % NS:09d}'


def adjacent(previous, current):
    require(current['height'] == previous['height'] + 1, 'nonconsecutive heights')
    require(current['last_block_hash'] == previous['block_hash'], 'broken block-hash linkage')
    require(current['time_ns'] > previous['time_ns'], 'non-increasing timestamp')


def parse_response(text, start, end):
    require(1 <= start <= end and end - start < 20, 'invalid RPC batch range')
    payload = decode(text)
    require(isinstance(payload, dict) and payload.get('error') is None, 'RPC error or invalid object')
    result = payload.get('result')
    require(isinstance(result, dict), 'missing result')
    metas = result.get('block_metas')
    require(isinstance(metas, list) and len(metas) == end - start + 1, 'missing block metadata')
    rows = []
    for meta in metas:
        require(isinstance(meta, dict) and isinstance(meta.get('header'), dict), 'missing header')
        header = meta['header']
        require(header.get('chain_id') == 'osmosis-1', 'wrong chain ID')
        h = integer(header.get('height'), 'height', 1)
        row = dict(height=h, time=header.get('time'), time_ns=timestamp_ns(header.get('time')),
                   proposer_address=hex_value(header.get('proposer_address'), 40, 'proposer'),
                   block_hash=hex_value((meta.get('block_id') or {}).get('hash'), 64, 'block hash'),
                   last_block_hash=(header.get('last_block_id') or {}).get('hash') or '')
        if h > 1:
            row['last_block_hash'] = hex_value(row['last_block_hash'], 64, 'previous block hash')
        rows.append(row)
    rows.sort(key=lambda row: row['height'])
    require([row['height'] for row in rows] == list(range(start, end + 1)),
            'duplicate, missing or out-of-range height')
    for previous, current in zip(rows, rows[1:]):
        adjacent(previous, current)
    return rows


def read_chunk(path, start, end):
    expected, previous = start, None
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        for line in stream:
            record = decode(line)
            require(isinstance(record, dict)
                    and set(record) == {'start_height', 'end_height', 'raw_response_utf8'},
                    'unexpected raw-envelope fields')
            lo = integer(record['start_height'], 'batch start', 1)
            hi = integer(record['end_height'], 'batch end', 1)
            require(lo == expected and hi <= end, 'nonconsecutive or excessive RPC batch')
            require(isinstance(record['raw_response_utf8'], str), 'missing original response body')
            for row in parse_response(record['raw_response_utf8'], lo, hi):
                if previous is not None:
                    adjacent(previous, row)
                yield row
                previous = row
            expected = hi + 1
    require(expected == end + 1, 'incomplete chunk')


def safe_path(root, name):
    path = (root / name).resolve()
    require(path.is_relative_to(root.resolve()), 'path escapes package')
    return path


def load_subset(root, manifest):
    expected = manifest['header_start_height']
    previous = None
    rows = []
    for item in manifest['chunks']:
        path = safe_path(root, item['path'])
        mp = safe_path(root, item['manifest_path'])
        require(sha256(path) == item['sha256'], 'raw chunk checksum mismatch')
        require(sha256(mp) == item['manifest_sha256'], 'original manifest checksum mismatch')
        meta = decode(mp.read_text(encoding='utf-8'))
        lo, hi = item['start_height'], item['end_height']
        require(lo == expected and hi >= lo, 'manifest coverage mismatch')
        require(meta['status'] == 'COMPLETE' and meta['start_height'] == lo
                and meta['end_height'] == hi and meta['row_count'] == hi - lo + 1
                and meta['raw_file'] == path.name and meta['raw_sha256'] == item['sha256']
                and meta['raw_bytes'] == path.stat().st_size, 'original manifest mismatch')
        chunk = list(read_chunk(path, lo, hi))
        require(chunk[0] == meta['first_row'] and chunk[-1] == meta['last_row'], 'endpoint mismatch')
        for row in chunk:
            if previous is not None:
                adjacent(previous, row)
            rows.append(row)
            previous = row
        expected = hi + 1
    require(expected == manifest['header_end_height'] + 1, 'subset endpoint mismatch')
    require(len(rows) == manifest['header_count'], 'subset header count mismatch')
    return rows


def quantile(values, probability):
    ordered = sorted(values)
    require(bool(ordered), 'empty sample')
    rank = (len(ordered) - 1) * Fraction(str(probability))
    i, remainder = divmod(rank.numerator, rank.denominator)
    value = Fraction(ordered[i])
    if remainder:
        value += Fraction(remainder, rank.denominator) * (ordered[i + 1] - ordered[i])
    return float(value / NS)


def analyze_window(headers, window):
    a, b, wid = window['interval_start_height'], window['interval_end_height'], window['window_id']
    require(a >= 2 and b >= a, 'invalid window bounds')
    lookup = {row['height']: row for row in headers}
    require(all(h in lookup for h in range(a - 1, b + 1)), 'window context missing')
    records = []
    for h in range(a, b + 1):
        p, c = lookup[h - 1], lookup[h]
        adjacent(p, c)
        delta = c['time_ns'] - p['time_ns']
        records.append(dict(window_id=wid, height=h, time=c['time'],
                            proposer_address=c['proposer_address'], previous_proposer_address=p['proposer_address'],
                            delta_ns=delta, delta_seconds=seconds_text(delta),
                            same_proposer_as_previous=int(p['proposer_address'] == c['proposer_address'])))
    values = [row['delta_ns'] for row in records]
    frequency = Counter(value // BIN_NS for value in values)
    peak = max(frequency.values())
    tied = sorted(i for i, n in frequency.items() if n == peak)
    mode_ns = tied[0] * BIN_NS + BIN_NS // 2
    threshold = mode_ns * 2
    counts = Counter()
    for row in records:
        row['ge2mode'] = int(row['delta_ns'] >= threshold)
        group = 'consecutive' if row['same_proposer_as_previous'] else 'different'
        counts[group, min(row['delta_ns'] // BIN_NS, 60)] += 1
    n = len(values)
    same = sum(row['same_proposer_as_previous'] for row in records)
    long = sum(row['ge2mode'] for row in records)
    joint = sum(row['ge2mode'] * row['same_proposer_as_previous'] for row in records)
    summary = dict(window_id=wid, interval_count=n,
                   mean_seconds=statistics.fmean(values) / NS,
                   stddev_population_seconds=statistics.pstdev(values) / NS,
                   min_seconds=min(values) / NS, max_seconds=max(values) / NS,
                   p50_seconds=quantile(values, .5), p90_seconds=quantile(values, .9),
                   p95_seconds=quantile(values, .95), p99_seconds=quantile(values, .99),
                   mode_seconds=mode_ns / NS, threshold_ns=threshold, mode_tied_bin_count=len(tied),
                   ge2mode_count=long, ge2mode_percent=100 * long / n,
                   same_proposer_pairs=same, same_proposer_pct=100 * same / n,
                   same_proposer_and_ge2mode_count=joint,
                   ge2mode_given_same_pct=100 * joint / same if same else None,
                   ge2mode_given_different_pct=100 * (long - joint) / (n - same) if n != same else None,
                   at_least_10s_count=sum(v >= 10 * NS for v in values),
                   at_least_60s_count=sum(v >= 60 * NS for v in values))
    bins = [dict(window_id=wid, group=group, bin_start_seconds=i / 4,
                 bin_end_seconds_exclusive=(i + 1) / 4 if i < 60 else '',
                 overflow=int(i == 60), count=counts[group, i])
            for group in ('different', 'consecutive') for i in range(61)]
    return records, summary, bins


def read_tsv(path):
    with Path(path).open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def write_tsv(path, records):
    with Path(path).open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]), delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
