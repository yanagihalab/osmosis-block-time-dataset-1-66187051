"""Package and independently reproduce the 75 slow-case RPC evidence audit."""
import argparse
import base64
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import statistics
import tempfile
from urllib.request import urlopen

from delay_rpc import Fields, extract, load_records
from raw_headers import decode, read_tsv, require, sha256, write_tsv

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'raw/delay_cases'
RELEASE = 'https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/download/v1.3.0/'
START, END = 29694616, 29794615


def dump(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def privacy_screen(records):
    tested = Counter()
    pattern = re.compile(r'(?i)/Users/|/home/|/private/|10\.146\.|192\.168\.|authorization|bearer\s+|private[_ ]key|access[_ ]token|password\s*[:=]')
    for (method, height), entry in records.items():
        body = entry['record']['raw_response_utf8']
        require(not pattern.search(body), f'potential private material in response {method}/{height}')
        tested['response_bodies'] += 1
        if method == 'block':
            for tx in entry['result']['block']['data']['txs'] or []:
                text = base64.b64decode(tx, validate=True).decode('utf-8', 'replace')
                require(not pattern.search(text), f'potential private material in decoded transaction at {height}')
                tested['decoded_transactions'] += 1
    return dict(tested)


def episodes(rows):
    slow = sorted((r for r in rows if r['sample_group']=='slow_ge10s'), key=lambda r:r['interval_end_height'])
    groups = []; previous = None
    for row in slow:
        h = row['interval_end_height']
        if previous is None or h-previous > 100:
            groups.append([])
        groups[-1].append(row)
        row['episode_id'] = len(groups)
        previous = h
    for row in rows:
        if row['sample_group'] != 'slow_ge10s':
            row['episode_id'] = None
    return [dict(episode_id=i, first_interval_end_height=g[0]['interval_end_height'],
                 last_interval_end_height=g[-1]['interval_end_height'],
                 first_time_utc=g[0]['time_utc'], last_time_utc=g[-1]['time_utc'],
                 slow_intervals=len(g), maximum_gap_blocks=100)
            for i,g in enumerate(groups,1)]


def summarize(rows):
    output=[]
    for group in ('slow_ge10s','reference_lt5s'):
        selected=[r for r in rows if r['sample_group']==group]
        one=dict(sample_group=group, intervals=len(selected),
                 median_delta_seconds=statistics.median(r['delta_ns'] for r in selected)/1e9,
                 consecutive_count=sum(r['consecutive_proposer'] for r in selected),
                 median_tx_count=statistics.median(r['tx_count'] for r in selected))
        for field in ('current_round','predecessor_round','current_absent_slots','predecessor_absent_slots',
                      'current_gas_used','predecessor_gas_used'):
            values=[r[field] for r in selected if r[field] is not None]
            one[field+'_available']=len(values)
            one[field+'_missing']=len(selected)-len(values)
            one[field+'_positive']=sum(v>0 for v in values)
            one[field+'_median']=statistics.median(values) if values else None
        output.append(one)
    return output


def cross_tabs(rows):
    counts=Counter()
    for r in rows:
        for alignment, key in [('current_h','current_round'),('predecessor_h_minus_1','predecessor_round')]:
            counts[r['sample_group'],alignment,str(r[key]) if r[key] is not None else 'UNAVAILABLE',r['consecutive_proposer']]+=1
    return [dict(sample_group=g,alignment=a,round=r,consecutive_proposer=c,count=n)
            for (g,a,r,c),n in sorted(counts.items())]


def check_claims(summary, episode_rows):
    known=decode((PUBLIC/'reported_claims.json').read_text())
    groups={r['sample_group']:r for r in summary}
    output=[]
    for claim in known['claims']:
        if claim['group']=='episodes':
            observed=len(episode_rows) if claim['metric']=='episode_count' else max(r['slow_intervals'] for r in episode_rows)
        else:
            observed=groups[claim['group']][claim['metric']]
        digits=claim.get('rounding_decimals')
        matched=(round(observed,digits)==claim['reported'] if digits is not None and observed is not None else observed==claim['reported'])
        output.append(dict(group=claim['group'],metric=claim['metric'],reported=claim['reported'],
                           rounding_decimals=digits,observed=observed,status='MATCH' if matched else 'DIFFERS'))
    return output


def audit(raw, out):
    require(not out.exists(), 'output exists; use a new directory')
    records,index=load_records(raw)
    counts=Counter(m for m,h in records)
    require(counts=={'block':344,'commit':225,'block_results':225}, 'unexpected method/record inventory')
    require(all(START<=h<=END for m,h in records), 'record outside original pre-transition window')
    privacy=privacy_screen(records)
    fields=Fields()
    rows,overlap,blocks=extract(records,fields)
    require(Counter(r['sample_group'] for r in rows)=={'slow_ge10s':75,'reference_lt5s':150}, 'case/reference counts differ')
    episode_rows=episodes(rows)
    summary=summarize(rows)
    claims=check_claims(summary,episode_rows)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.delay-audit-',dir=out.parent) as temp:
        work=Path(temp)/'results'; work.mkdir()
        for name,data in [('response_index',index),('intervals',rows),('group_summary',summary),
                          ('round_proposer_crosstab',cross_tabs(rows)),('episodes',episode_rows),
                          ('field_presence_by_response',fields.table()),('field_presence_summary',fields.summary()),
                          ('commit_crosschecks',overlap),('reported_claims_reconciliation',claims)]:
            write_tsv(work/(name+'.tsv'),data)
        # Null transaction containers in empty blocks and unqueried predecessor
        # results are exposed here; they are not silently imputed gas fields.
        write_tsv(work/'field_exceptions.tsv',fields.problems)
        manifest=decode((PUBLIC/'manifest.json').read_text()) if (PUBLIC/'manifest.json').exists() else None
        if manifest:
            expected_hash=manifest['asset_sha256'] if raw.suffix=='.gz' else manifest['original_jsonl_sha256']
            require(sha256(raw)==expected_hash, 'raw asset differs from public manifest')
        uncompressed=hashlib.sha256()
        opener=gzip.open if raw.suffix=='.gz' else open
        with opener(raw,'rb') as stream:
            while chunk:=stream.read(1024*1024):uncompressed.update(chunk)
        if manifest:require(uncompressed.hexdigest()==manifest['original_jsonl_sha256'], 'uncompressed source checksum differs')
        result=dict(status='PASS_WITH_SCOPE_LIMITATIONS', date='2026-12-02', records=len(records), methods=dict(counts),
                    intervals=225,slow_cases=75,reference_intervals=150,original_window_blocks=100000,
                    original_window_start_height=START,original_window_end_height=END,
                    uncompressed_input_sha256=uncompressed.hexdigest(), input_asset_sha256=sha256(raw),
                    reported_claims_matched=sum(r['status']=='MATCH' for r in claims),reported_claims_tested=len(claims),
                    exact_commit_crosschecks_all_blocks=len(overlap),
                    exact_commit_crosschecks_target_intervals=sum(('commit',r['interval_end_height']-1) in records for r in rows),
                    original_selection_manifest_available=False,full_window_selection_reproduced=False,
                    original_control_pairing_reproduced=False,window_wide_workload_percentiles_reproduced=False,
                    consensus_signatures_cryptographically_verified=False,
                    all_63_window_round_coverage=False,privacy_screen=privacy,
                    code_sha256={f'scripts/{name}':sha256(ROOT/'scripts'/name) for name in ('delay_rpc.py','audit_delay_cases.py','raw_headers.py')},
                    output_sha256={p.name:sha256(p) for p in sorted(work.iterdir())})
        dump(work/'validation.json',result)
        work.rename(out)
    print(json.dumps({k:result[k] for k in ('status','records','slow_cases','reference_intervals','exact_commit_crosschecks_all_blocks','reported_claims_matched')},indent=2))


def package(source, asset_dir):
    require(not (PUBLIC/'manifest.json').exists(), 'public manifest already exists')
    asset_dir.mkdir(parents=True,exist_ok=True)
    target=asset_dir/'delay75_rpc_details.jsonl.gz'
    require(not target.exists(),'asset already exists')
    records,index=load_records(source)
    privacy=privacy_screen(records)
    with source.open('rb') as incoming,target.open('xb') as handle:
        with gzip.GzipFile(fileobj=handle,filename='',mode='wb',mtime=0,compresslevel=6) as output:
            shutil.copyfileobj(incoming,output)
    PUBLIC.mkdir(parents=True,exist_ok=True)
    dump(PUBLIC/'manifest.json',dict(schema_version=1,release='v1.3.0',packaged_date='2026-12-02',
         asset=target.name,base_url=RELEASE,asset_sha256=sha256(target),asset_bytes=target.stat().st_size,
         original_jsonl_sha256=sha256(source),original_jsonl_bytes=source.stat().st_size,
         transformation='Lossless gzip compression; uncompressed JSONL bytes and response bodies unchanged',
         records=len(records),methods=dict(Counter(m for m,h in records)),chain_id='osmosis-1',
         role='75 slow cases and 150 duration-selected references before 150-to-120 transition',
         collection_time_recorded=False,source_node_version_recorded=False,
         original_selection_files_included=False,privacy_screen=privacy))
    print('Packaged',target.name,target.stat().st_size,'bytes; no RPC query performed')


def download(asset_dir):
    meta=decode((PUBLIC/'manifest.json').read_text())
    require(meta['base_url']==RELEASE and meta['asset']=='delay75_rpc_details.jsonl.gz','unexpected download target')
    asset_dir.mkdir(parents=True,exist_ok=True)
    target=asset_dir/meta['asset']
    if target.exists():
        require(target.stat().st_size==meta['asset_bytes'] and sha256(target)==meta['asset_sha256'],'existing asset checksum differs')
        print('Reused verified',target.name); return
    with tempfile.TemporaryDirectory(prefix='.download-',dir=asset_dir) as temp:
        path=Path(temp)/'asset'
        size=0
        with urlopen(RELEASE+meta['asset'],timeout=60) as incoming,path.open('wb') as output:
            while chunk:=incoming.read(1024*1024):
                size+=len(chunk); require(size<=meta['asset_bytes'],'oversized download'); output.write(chunk)
        require(size==meta['asset_bytes'] and sha256(path)==meta['asset_sha256'],'download checksum differs')
        path.rename(target)
    print('Downloaded and verified',target.name)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('package');p.add_argument('--source',required=True,type=Path);p.add_argument('--assets',required=True,type=Path)
    p=sub.add_parser('reproduce');p.add_argument('--raw',required=True,type=Path);p.add_argument('--out',required=True,type=Path)
    p=sub.add_parser('download');p.add_argument('--assets',required=True,type=Path)
    args=parser.parse_args()
    if args.command=='package':package(args.source,args.assets)
    elif args.command=='reproduce':audit(args.raw,args.out)
    else:download(args.assets)
