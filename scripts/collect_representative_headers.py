"""Optional serial re-acquisition of the two representative windows (20,001 headers)."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen

from package_raw_subset import START, END, WINDOWS
from raw_headers import adjacent, load_subset, parse_response, require, sha256, write_tsv


def request(rpc, lo, hi, attempts=3):
    url = rpc.rstrip('/') + '/blockchain?' + urlencode({'minHeight': lo, 'maxHeight': hi})
    for attempt in range(attempts):
        try:
            with urlopen(url, timeout=30) as response:
                body = response.read(8 * 1024 * 1024 + 1)
                require(len(body) <= 8 * 1024 * 1024, 'RPC response exceeds size limit')
                text = body.decode('utf-8')
                return text, parse_response(text, lo, hi)
        except (URLError, TimeoutError) as error:
            retryable = not isinstance(error, HTTPError) or error.code in (429, 500, 502, 503, 504)
            if isinstance(error, HTTPError):
                error.close()
            if not retryable or attempt + 1 == attempts:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError('no RPC response')


def collect(rpc, target, delay=.1, start=START, end=END):
    parsed = urlsplit(rpc)
    require(parsed.scheme in ('http', 'https') and parsed.hostname
            and parsed.username is None and parsed.password is None
            and not parsed.query and not parsed.fragment, 'use a plain RPC base URL without credentials/query')
    require(1 <= start <= end and end - start <= 20000, 'collector is limited to 20,001 headers')
    require(delay >= 0, 'negative request delay')
    require(not target.exists(), 'destination exists; use a new output directory')
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.collect-', dir=target.parent) as temporary:
        out = Path(temporary) / 'package'
        (out / 'chunks').mkdir(parents=True)
        raw = out / 'chunks' / f'headers_{start}_{end}.jsonl.gz'
        index, first, previous = [], None, None
        started = datetime.now(timezone.utc).isoformat()
        # Keep network results in staging; failed collections never become COMPLETE.
        with raw.open('wb') as handle, gzip.GzipFile(fileobj=handle, mode='wb', filename='', mtime=0) as stream:
            for ordinal, lo in enumerate(range(start, end + 1, 20), 1):
                hi = min(lo + 19, end)
                body, rows = request(rpc, lo, hi)
                if previous is not None:
                    adjacent(previous, rows[0])
                first = rows[0] if first is None else first
                previous = rows[-1]
                stream.write((json.dumps(dict(start_height=lo, end_height=hi, raw_response_utf8=body),
                                         separators=(',', ':')) + '\n').encode('utf-8'))
                index.append(dict(chunk=f'chunks/{raw.name}', line=ordinal, min_height=lo, max_height=hi,
                                  body_sha256=hashlib.sha256(body.encode('utf-8')).hexdigest()))
                if ordinal % 100 == 0:
                    print(f'verified headers through {hi}', flush=True)
                time.sleep(delay)
        completed = datetime.now(timezone.utc).isoformat()
        meta = dict(status='COMPLETE', start_height=start, end_height=end, row_count=end - start + 1,
                    raw_file=raw.name, raw_sha256=sha256(raw), raw_bytes=raw.stat().st_size,
                    first_row=first, last_row=previous, completed_at=completed)
        mp = raw.with_suffix('.manifest.json')
        mp.write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
        write_tsv(out / 'response_index.tsv', index)
        windows = [w for w in WINDOWS if start <= w['interval_start_height'] - 1 and w['interval_end_height'] <= end]
        manifest = dict(schema_version=1, chain_id='osmosis-1', method='blockchain',
                        header_start_height=start, header_end_height=end, header_count=end - start + 1,
                        interval_count=sum(w['interval_end_height'] - w['interval_start_height'] + 1 for w in windows),
                        rpc_response_count=len(index), maximum_headers_per_request=20,
                        collection_started_at=started, collection_completed_at=completed,
                        endpoint_omitted=True, reacquired=True, consensus_signatures_verified=False,
                        contains_commit_round=False, contains_execution_gas=False, windows=windows,
                        chunks=[dict(path=f'chunks/{raw.name}', manifest_path=f'chunks/{mp.name}',
                                     start_height=start, end_height=end, bytes=raw.stat().st_size,
                                     sha256=sha256(raw), manifest_sha256=sha256(mp))],
                        response_index_sha256=sha256(out / 'response_index.tsv'))
        (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
        load_subset(out, manifest)
        out.rename(target)
    print(f'Collected and structurally verified {end - start + 1} headers; no consensus-signature verification')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rpc', required=True, help='Archive RPC base URL; not stored in exported metadata')
    parser.add_argument('--out', required=True, type=Path, help='New destination; never use the published raw/ directory')
    parser.add_argument('--delay', type=float, default=.1, help='Delay in seconds between successful requests')
    args = parser.parse_args()
    collect(args.rpc, args.out.resolve(), args.delay)


if __name__ == '__main__':
    main()
