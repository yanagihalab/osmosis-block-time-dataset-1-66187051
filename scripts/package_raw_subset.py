"""Package existing RPC chunks byte-for-byte; never query a network endpoint."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile

from raw_headers import decode, load_subset, read_chunk, require, sha256, write_tsv

START, END = 41320001, 41340001
WINDOWS = [
    dict(window_id='w10000_04133', interval_start_height=41320002, interval_end_height=41330001,
         original_panel='c', selection='Previously published lower-rate comparison'),
    dict(window_id='w10000_04134', interval_start_height=41330002, interval_end_height=41340001,
         original_panel='d', selection='Previously published higher-rate comparison'),
]


def privacy_check(body):
    require(re.search(r'(?i)(/Users/|/home/|/private/|https?://|password|authorization|access_token|secret_key)', body) is None,
            'unexpected non-chain/private text in raw response')
    payload = decode(body)
    require(set(payload) == {'jsonrpc', 'id', 'result'}, 'unexpected response fields')
    require(set(payload['result']) == {'last_height', 'block_metas'}, 'unexpected result fields')
    allowed_header = {'version', 'chain_id', 'height', 'time', 'last_block_id', 'last_commit_hash',
                      'data_hash', 'validators_hash', 'next_validators_hash', 'consensus_hash',
                      'app_hash', 'last_results_hash', 'evidence_hash', 'proposer_address'}
    for meta in payload['result']['block_metas']:
        require(set(meta) == {'block_id', 'block_size', 'header', 'num_txs'}, 'unexpected metadata fields')
        require(set(meta['header']) <= allowed_header, 'unexpected header fields')


def build(source, target):
    require(not target.exists(), 'destination exists; use a new directory')
    candidates = []
    for mp in source.glob('shards/*/chunks/*.manifest.json'):
        meta = decode(mp.read_text(encoding='utf-8'))
        lo, hi = meta['start_height'], meta['end_height']
        if START <= lo <= hi <= END:
            require(Path(meta['raw_file']).name == meta['raw_file'], 'unsafe source filename')
            candidates.append((lo, hi, mp, meta))
    candidates.sort(key=lambda item: item[0])
    require(len(candidates) == 11, 'expected exactly 11 original chunks')
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.raw-subset-', dir=target.parent) as temp:
        out = Path(temp) / 'package'
        (out / 'chunks').mkdir(parents=True)
        items, response_index, dates = [], [], []
        expected = START
        for lo, hi, mp, meta in candidates:
            require(lo == expected, 'overlap or missing source chunk')
            raw = mp.parent / meta['raw_file']
            require(sha256(raw) == meta['raw_sha256'], 'original raw checksum mismatch')
            rows = list(read_chunk(raw, lo, hi))
            require(rows[0] == meta['first_row'] and rows[-1] == meta['last_row'], 'original endpoints differ')
            require(meta['status'] == 'COMPLETE' and meta['row_count'] == len(rows), 'original coverage differs')
            # Preserve both the gzip bytes and the original collection manifest.
            shutil.copyfile(raw, out / 'chunks' / raw.name)
            shutil.copyfile(mp, out / 'chunks' / mp.name)
            item = dict(path=f'chunks/{raw.name}', manifest_path=f'chunks/{mp.name}',
                        start_height=lo, end_height=hi, bytes=raw.stat().st_size,
                        sha256=sha256(raw), manifest_sha256=sha256(mp))
            items.append(item)
            dates.append(meta['completed_at'])
            with gzip.open(raw, 'rt', encoding='utf-8') as stream:
                for line_no, line in enumerate(stream, 1):
                    record = decode(line)
                    body = record['raw_response_utf8']
                    privacy_check(body)
                    response_index.append(dict(chunk=item['path'], line=line_no,
                                               min_height=record['start_height'], max_height=record['end_height'],
                                               body_sha256=hashlib.sha256(body.encode('utf-8')).hexdigest()))
            expected = hi + 1
        require(expected == END + 1, 'incomplete raw range')
        write_tsv(out / 'response_index.tsv', response_index)
        manifest = dict(schema_version=1, supplement_version='1.1.0', aggregate_version='1.0.0',
                        packaged_date='2026-12-02', chain_id='osmosis-1',
                        header_start_height=START, header_end_height=END, header_count=END - START + 1,
                        interval_count=END - START, rpc_response_count=len(response_index),
                        method='blockchain', maximum_headers_per_request=20,
                        collection_endpoint_recorded='https://rpc.archive.osmosis.zone',
                        original_chunk_completed_at_min=min(dates), original_chunk_completed_at_max=max(dates),
                        raw_bytes_unchanged=True, raw_response_bodies_unchanged=True,
                        source_node_endpoint_retested=False, consensus_signatures_verified=False,
                        contains_commit_round=False, contains_execution_gas=False,
                        selection_basis='Previously published paired panels c/d; illustrative, not a random validation sample',
                        windows=WINDOWS, chunks=items,
                        response_index_sha256=sha256(out / 'response_index.tsv'))
        load_subset(out, manifest)
        (out / 'manifest.json').write_text(json.dumps(manifest, indent=2, allow_nan=False) + '\n', encoding='utf-8')
        out.rename(target)
    print(f'Packaged {END - START + 1} original headers in {len(items)} chunks; no RPC requests made')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path, help='Original headers_41320001_41340001 collection directory')
    parser.add_argument('--out', required=True, type=Path, help='New destination directory; existing directories refused')
    args = parser.parse_args()
    build(args.source.resolve(), args.out.resolve())


if __name__ == '__main__':
    main()
