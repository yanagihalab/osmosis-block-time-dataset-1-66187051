"""Package, download and reproduce all 63 completed proposer windows."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import tarfile
import tempfile
from urllib.request import urlopen

from package_raw_subset import privacy_check
from raw_headers import (adjacent, analyze_window, decode, hex_value, load_subset,
                         parse_response, read_tsv, require, safe_path, sha256, write_tsv)
from reproduce_raw_subset import reconcile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'metadata/all_windows_manifest.json'
RELEASE = 'https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/download/v1.2.0/'
SOURCE_ALIASES = {'dataset_02': 'mac_40003', 'dataset_03': 'mac_fixed5',
                  'dataset_04': 'ubuntu16_fixed5', 'dataset_05': 'ubuntu16_timeout22'}


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def windows():
    rows = read_tsv(ROOT / 'data/proposer/analysis_windows.tsv')
    require(len(rows) == 63 and len({r['window_id'] for r in rows}) == 63, 'expected 63 unique windows')
    for row in rows:
        for key in ('interval_start_height', 'interval_end_height', 'fetch_start_height',
                    'fetch_end_height', 'interval_count', 'headers_with_context'):
            row[key] = int(row[key])
        require(row['interval_end_height'] - row['interval_start_height'] + 1 == row['interval_count'], 'window width differs')
    require(sum(r['interval_count'] for r in rows) == 2610000, 'wrong full sample size')
    ordered = sorted(rows, key=lambda r: r['interval_start_height'])
    require(all(a['interval_end_height'] < b['interval_start_height'] for a, b in zip(ordered, ordered[1:])), 'overlapping analysis windows')
    return rows


def merged_ranges(group):
    ranges = []
    for w in sorted(group, key=lambda r: r['fetch_start_height']):
        lo, hi = w['fetch_start_height'], w['fetch_end_height']
        if ranges and lo <= ranges[-1][1] + 1:
            ranges[-1][1] = max(ranges[-1][1], hi)
        else:
            ranges.append([lo, hi])
    return ranges


def private_text(text):
    return re.search(r'(?i)(/Users/|/home/|/private/|192\.168\.|10\.146\.|password|authorization|access_token|secret_key)', text)


def projection_row(record):
    require(set(record) == {'type', 'height', 'source_record_sha256', 'header', 'block_id'}, 'unexpected projection fields')
    require(record['type'] == 'header', 'not a projected header')
    h = record['height']
    require(type(h) is int and h > 0, 'invalid projected height')
    hex_value(record['source_record_sha256'], 64, 'source-record hash')
    # Schema adaptation for validation only; no fabricated RPC response is saved.
    adapted = dict(result=dict(block_metas=[dict(header=record['header'], block_id=record['block_id'])]))
    return parse_response(json.dumps(adapted), h, h)[0]


def read_projection(path, ranges):
    previous = None
    ri, expected = 0, ranges[0][0]
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        for line in stream:
            record = decode(line)
            require(not private_text(line), 'private text in projected input')
            row = projection_row(record)
            require(ri < len(ranges) and row['height'] == expected, 'missing/duplicate/out-of-range projected height')
            if previous is not None and previous['height'] + 1 == row['height']:
                adjacent(previous, row)
            yield row
            previous = row
            if expected == ranges[ri][1]:
                ri += 1
                if ri < len(ranges):
                    expected = ranges[ri][0]
            else:
                expected += 1
    require(ri == len(ranges), 'incomplete projected coverage')


def tar_add(archive, source, name):
    info = tarfile.TarInfo(name)
    info.size = source.stat().st_size
    info.mode = 0o644
    info.mtime = 0
    with source.open('rb') as stream:
        archive.addfile(info, stream)


def package(source, assets, manifest_path):
    require(not assets.exists() and not manifest_path.exists(), 'use new asset and manifest destinations')
    plan = windows()
    assets.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    catalog = []
    with tempfile.TemporaryDirectory(prefix='.all63-package-', dir=assets.parent) as temp:
        staging = Path(temp) / 'assets'
        staging.mkdir()
        for dataset, dirname in SOURCE_ALIASES.items():
            src = source / dirname
            original = decode((src / 'source_manifest.json').read_text(encoding='utf-8'))
            group = [w for w in plan if w['dataset_id'] == dataset]
            for original_window in original['windows']:
                directory = original_window['directory']
                require(Path(directory).name == directory, 'unsafe source directory')
                validation = original_window['validation']
                lo = validation.get('fetch_start_height', validation['start_height'])
                hi = validation.get('fetch_end_height', validation['end_height'])
                selected = [w for w in group if lo <= w['fetch_start_height'] and w['fetch_end_height'] <= hi]
                require(bool(selected), 'unmapped source acquisition')
                candidates = sorted((decode(p.read_text(encoding='utf-8'))['start_height'], p)
                                    for p in (src / directory).glob('**/chunks/*.manifest.json'))
                require(bool(candidates), 'no original chunks')
                name = f'all63_{dataset}_{directory}.tar'
                target = staging / name
                expected, raw_count, chunks = lo, 0, []
                with tarfile.open(target, 'w') as archive:
                    for start, mp in candidates:
                        meta_text = mp.read_text(encoding='utf-8')
                        require(not private_text(meta_text), 'private text in original chunk manifest')
                        meta = decode(meta_text)
                        require(start == expected and meta['end_height'] <= hi and meta['status'] == 'COMPLETE', 'bad original chunk coverage')
                        require(Path(meta['raw_file']).name == meta['raw_file'], 'unsafe raw filename')
                        raw = mp.parent / meta['raw_file']
                        require(sha256(raw) == meta['raw_sha256'], 'original chunk checksum differs')
                        with gzip.open(raw, 'rt', encoding='utf-8') as stream:
                            for line in stream:
                                record = decode(line)
                                require(set(record) == {'start_height', 'end_height', 'raw_response_utf8'}, 'unexpected raw envelope')
                                privacy_check(record['raw_response_utf8'])
                                raw_count += 1
                        item = dict(path=f'chunks/{raw.name}', manifest_path=f'chunks/{mp.name}',
                                    start_height=start, end_height=meta['end_height'], bytes=raw.stat().st_size,
                                    sha256=sha256(raw), manifest_sha256=sha256(mp))
                        chunks.append(item)
                        tar_add(archive, raw, item['path'])
                        tar_add(archive, mp, item['manifest_path'])
                        expected = meta['end_height'] + 1
                require(expected == hi + 1, 'incomplete acquisition')
                catalog.append(dict(asset=name, kind='ORIGINAL_RPC', dataset_id=dataset,
                                    bytes=target.stat().st_size, sha256=sha256(target),
                                    window_ids=[w['window_id'] for w in selected],
                                    rpc_response_count=raw_count,
                                    package=dict(header_start_height=lo, header_end_height=hi,
                                                 header_count=hi-lo+1, chunks=chunks)))
                print(f'packaged {name}: {len(selected)} windows', flush=True)
        source_projection = source / 'ubuntu15_snapshot_complete_20260930T1045/block_header_projection.jsonl.gz'
        source_validation = decode((source_projection.parent / 'snapshot_validation.json').read_text())
        require(sha256(source_projection) == source_validation['gzip_sha256'], 'original projection checksum differs')
        name = 'all63_dataset_01_header_projection.jsonl.gz'
        target = staging / name
        header_lines = 0
        excluded_types = Counter()
        with gzip.open(source_projection, 'rb') as incoming, target.open('wb') as handle:
            with gzip.GzipFile(fileobj=handle, filename='', mode='wb', mtime=0, compresslevel=6) as outgoing:
                for line in incoming:
                    record = decode(line)
                    if record.get('type') != 'header':
                        require(record.get('type') in ('metadata', 'validation'), 'unexpected projection wrapper')
                        excluded_types[record['type']] += 1
                        continue
                    require(not private_text(line.decode('utf-8')), 'private text in header projection')
                    projection_row(record)
                    outgoing.write(line)
                    header_lines += 1
        group = [w for w in plan if w['dataset_id'] == 'dataset_01']
        ranges = merged_ranges(group)
        require(header_lines == source_validation['header_count'] == sum(b-a+1 for a,b in ranges), 'projection count differs')
        catalog.append(dict(asset=name, kind='HEADER_PROJECTION', dataset_id='dataset_01',
                            bytes=target.stat().st_size, sha256=sha256(target),
                            window_ids=[w['window_id'] for w in group], header_count=header_lines,
                            ranges=ranges, original_private_file_sha256=sha256(source_projection),
                            omitted_wrapper_counts=dict(excluded_types),
                            transformation='Only original header lines retained byte-for-byte; private wrapper records omitted; gzip recompressed',
                            original_rpc_bodies_included=False))
        require(sorted(w for a in catalog for w in a['window_ids']) == sorted(w['window_id'] for w in plan), 'not all 63 windows mapped exactly once')
        result = dict(schema_version=1, release='v1.2.0', date='2026-12-02',
                      base_url=RELEASE, chain_id='osmosis-1', windows=63, intervals=2610000,
                      original_rpc_windows=33, projected_header_windows=30,
                      source_unique_headers=sum(a.get('header_count', a.get('package', {}).get('header_count', 0)) for a in catalog),
                      assets=sorted(catalog, key=lambda a: a['asset']))
        require(result['source_unique_headers'] == 2610065, 'source header total differs')
        staging.rename(assets)
        dump(manifest_path, result)
    print(f'Packaged {len(catalog)} assets covering all 63 windows', flush=True)


def checked_asset(directory, item):
    path = safe_path(directory, item['asset'])
    require(path.is_file() and path.stat().st_size == item['bytes'] and sha256(path) == item['sha256'],
            f'asset missing or checksum differs: {item["asset"]}')
    return path


def unpack_rpc(path, item, destination):
    expected = {c['path'] for c in item['package']['chunks']} | {c['manifest_path'] for c in item['package']['chunks']}
    seen = set()
    with tarfile.open(path, 'r:') as archive:
        for member in archive:
            require(member.isfile() and member.name in expected and member.name not in seen, 'unexpected or unsafe archive member')
            target = safe_path(destination, member.name)
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(member) as incoming, target.open('xb') as outgoing:
                shutil.copyfileobj(incoming, outgoing)
            seen.add(member.name)
    require(seen == expected, 'missing archive member')
    return load_subset(destination, item['package'])


def write_gzip_table(path, records):
    with path.open('wb') as handle, gzip.GzipFile(fileobj=handle, filename='', mode='wb', mtime=0, compresslevel=1) as zipped:
        with io.TextIOWrapper(zipped, encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]), delimiter='\t', lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)


def reproduce(assets, destination, manifest_path=MANIFEST):
    require(not destination.exists(), 'output exists; choose a new directory')
    manifest = decode(manifest_path.read_text())
    require(manifest['schema_version'] == 1 and manifest['windows'] == 63 and manifest['intervals'] == 2610000, 'wrong manifest')
    plan = {w['window_id']: w for w in windows()}
    published = {r['window_id']: r for r in read_tsv(ROOT / 'data/proposer/window_summary.tsv')}
    reference_bins = read_tsv(ROOT / 'data/proposer/histogram_bins.tsv')
    require(sorted(w for a in manifest['assets'] for w in a['window_ids']) == sorted(plan), 'asset/window mapping differs')
    destination.parent.mkdir(parents=True, exist_ok=True)
    summaries, bins, evidence = [], [], []
    with tempfile.TemporaryDirectory(prefix='.all63-reproduce-', dir=destination.parent) as temp:
        out = Path(temp) / 'results'
        (out / 'windows').mkdir(parents=True)
        for item in manifest['assets']:
            asset = checked_asset(assets, item)
            with tempfile.TemporaryDirectory(prefix='headers-', dir=temp) as unpacked:
                if item['kind'] == 'ORIGINAL_RPC':
                    headers = unpack_rpc(asset, item, Path(unpacked))
                else:
                    require(item['kind'] == 'HEADER_PROJECTION', 'unknown evidence kind')
                    headers = list(read_projection(asset, item['ranges']))
                    require(len(headers) == item['header_count'], 'projected count differs')
                for wid in item['window_ids']:
                    window = plan[wid]
                    subset = [dict(r) for r in headers if window['fetch_start_height'] <= r['height'] <= window['fetch_end_height']]
                    require(len(subset) == window['headers_with_context'], 'context header count differs')
                    records, summary, hist = analyze_window(subset, window)
                    reconcile(summary, hist, published[wid], [r for r in reference_bins if r['window_id'] == wid])
                    for row in subset:
                        h = row['height']
                        row['role'] = ('left_boundary' if h < window['interval_start_height'] else
                                       'right_boundary' if h > window['interval_end_height'] else 'analysis')
                    write_gzip_table(out / 'windows' / f'{wid}.headers.tsv.gz', subset)
                    write_gzip_table(out / 'windows' / f'{wid}.intervals.tsv.gz', records)
                    summaries.append(summary)
                    bins.extend(hist)
                    evidence.append(dict(window_id=wid, evidence_kind=item['kind'], asset=item['asset'],
                                         interval_count=len(records), headers_with_context=len(subset),
                                         consecutive_intervals=summary['same_proposer_pairs'],
                                         histogram_cells_matched=len(hist), status='PASS'))
                    print(f'validated {wid}: {len(records):,} intervals ({len(summaries)}/63)', flush=True)
        require(len(summaries) == 63 and sum(s['interval_count'] for s in summaries) == 2610000, 'incomplete analysis')
        require(sum(s['same_proposer_pairs'] for s in summaries) == 47987 and len(bins) == 7686, 'totals differ')
        write_tsv(out / 'window_summary.tsv', summaries)
        write_tsv(out / 'histogram_bins.tsv', bins)
        write_tsv(out / 'evidence_by_window.tsv', evidence)
        audit = dict(status='PASS', windows=63, interval_count=2610000, consecutive_intervals=47987,
                     histogram_cells_matched=7686, evidence_windows=dict(Counter(r['evidence_kind'] for r in evidence)),
                     source_unique_headers=manifest['source_unique_headers'],
                     exported_headers_with_context=sum(r['headers_with_context'] for r in evidence),
                     raw_rpc_bodies_complete_for_all_windows=False, round_and_gas='NOT_COLLECTED',
                     consensus_signatures_verified=False, original_75_case_audit_included=False,
                     source_manifest_sha256=sha256(manifest_path),
                     code_sha256={f'scripts/{n}': sha256(ROOT/'scripts'/n) for n in ('all_windows.py','raw_headers.py','reproduce_raw_subset.py')},
                     output_sha256={str(p.relative_to(out)): sha256(p) for p in sorted(out.rglob('*')) if p.is_file()})
        dump(out / 'validation.json', audit)
        out.rename(destination)
    print('PASS: all 63 windows, 2,610,000 intervals, 47,987 consecutive intervals, 7,686 histogram cells', flush=True)


def download(assets, manifest_path=MANIFEST):
    manifest = decode(manifest_path.read_text())
    require(manifest['base_url'] == RELEASE, 'unexpected download destination')
    assets.mkdir(parents=True, exist_ok=True)
    for item in manifest['assets']:
        name = item['asset']
        require(Path(name).name == name and re.fullmatch(r'all63_[A-Za-z0-9_.-]+', name), 'unsafe asset name')
        target = assets / name
        if target.exists():
            checked_asset(assets, item)
            print(f'reuse verified {name}', flush=True)
            continue
        with tempfile.NamedTemporaryFile(dir=assets, prefix='.download-', delete=False) as output:
            temporary = Path(output.name)
            try:
                with urlopen(RELEASE + name, timeout=60) as response:
                    size = 0
                    while chunk := response.read(1024 * 1024):
                        size += len(chunk)
                        require(size <= item['bytes'], 'download exceeds expected size')
                        output.write(chunk)
                output.flush()
                require(size == item['bytes'] and sha256(temporary) == item['sha256'], 'download checksum differs')
                temporary.rename(target)
            finally:
                temporary.unlink(missing_ok=True)
        print(f'downloaded and verified {name}', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('package')
    p.add_argument('--source', required=True, type=Path)
    p.add_argument('--assets', required=True, type=Path)
    p.add_argument('--manifest', type=Path, default=MANIFEST)
    p = sub.add_parser('reproduce')
    p.add_argument('--assets', required=True, type=Path)
    p.add_argument('--out', required=True, type=Path)
    p = sub.add_parser('download')
    p.add_argument('--assets', required=True, type=Path)
    args = parser.parse_args()
    if args.command == 'package':
        package(args.source.resolve(), args.assets.resolve(), args.manifest.resolve())
    elif args.command == 'reproduce':
        reproduce(args.assets.resolve(), args.out.resolve())
    else:
        download(args.assets.resolve())


if __name__ == '__main__':
    main()
