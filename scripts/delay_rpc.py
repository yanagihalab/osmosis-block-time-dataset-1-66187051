"""Strict rich-RPC extraction with explicit field states and height alignment."""
import base64
from collections import Counter
import gzip
import hashlib
import json
import re

from raw_headers import decode, hex_value, parse_response, require, seconds_text

ENVELOPE = {'window_id', 'method', 'height', 'role', 'ok', 'http_status',
            'error_kind', 'error_message', 'elapsed_seconds', 'attempts',
            'response_bytes', 'response_sha256', 'raw_response_utf8'}
METHODS = {'block', 'commit', 'block_results'}


def field_state(obj, key):
    if key not in obj:
        return 'ABSENT', None
    value = obj[key]
    if value is None:
        return 'NULL', None
    if isinstance(value, bool) or not re.fullmatch(r'0|[1-9][0-9]*', str(value)):
        return 'INVALID', None
    value = int(value)
    return ('PRESENT_ZERO' if value == 0 else 'PRESENT_NONZERO'), value


class Fields:
    def __init__(self):
        self.counts = Counter()
        self.problems = []

    def note(self, method, height, digest, field, state, detail=''):
        self.counts[method, height, digest, field, state] += 1
        if state in {'ABSENT', 'NULL', 'INVALID', 'QUERY_NOT_COLLECTED'}:
            self.problems.append(dict(method=method, query_height=height, response_sha256=digest,
                                      field=field, state=state, detail=detail))

    def number(self, method, height, digest, field, obj, key, detail=''):
        state, value = field_state(obj, key)
        self.note(method, height, digest, field, state, detail)
        return value, state

    def table(self):
        return [dict(method=m, query_height=h, response_sha256=d, field=f, state=s, count=n)
                for (m, h, d, f, s), n in sorted(self.counts.items())]

    def summary(self):
        counts = Counter()
        for (m, h, d, f, s), n in self.counts.items():
            counts[m, f, s] += n
        return [dict(method=m, field=f, state=s, count=n)
                for (m, f, s), n in sorted(counts.items())]


def load_records(path):
    opener = gzip.open if path.suffix == '.gz' else open
    records, index = {}, []
    with opener(path, 'rt', encoding='utf-8') as stream:
        for line_number, line in enumerate(stream, 1):
            r = decode(line)
            require(set(r) == ENVELOPE, f'unexpected envelope fields at line {line_number}')
            require(r['window_id'] == 'validator_150_to_120_pre100k'
                    and r['role'] == 'validator_transition_delay_detail', 'wrong study')
            m, h = r['method'], r['height']
            require(m in METHODS and type(h) is int and h > 1, 'invalid query identity')
            require(r['ok'] is True and r['http_status'] == 200 and not r['error_kind']
                    and not r['error_message'], 'QUERY_FAILED: do not replace failed data with zero')
            body = r['raw_response_utf8'].encode('utf-8')
            require(len(body) == r['response_bytes'], 'response byte-count mismatch')
            require(hashlib.sha256(body).hexdigest() == r['response_sha256'], 'response checksum mismatch')
            payload = decode(r['raw_response_utf8'])
            require(set(payload) == {'jsonrpc', 'id', 'result'} and isinstance(payload['result'], dict), 'RPC error or malformed response')
            require((m, h) not in records, 'duplicate method/height; never silently overwrite')
            records[m, h] = dict(record=r, result=payload['result'])
            index.append(dict(line=line_number, method=m, height=h, http_status=r['http_status'],
                              response_bytes=len(body), response_sha256=r['response_sha256']))
    return records, index


def parse_commit(commit, expected, method, digest, fields, prefix):
    require(isinstance(commit, dict), 'missing commit object')
    height_state, height_value = field_state(commit, 'height')
    require(height_state == 'PRESENT_NONZERO' and height_value == expected, 'commit height mismatch')
    query_height = expected+1 if method == 'block' else expected
    round_value, round_state = fields.number(method, query_height, digest, prefix+'.round', commit, 'round')
    block_hash = hex_value((commit.get('block_id') or {}).get('hash'), 64, 'committed block hash')
    sigs = commit.get('signatures')
    state = 'ABSENT' if 'signatures' not in commit else 'NULL' if sigs is None else 'PRESENT_LIST' if isinstance(sigs, list) and sigs else 'INVALID'
    fields.note(method, query_height, digest, prefix+'.signatures', state)
    counts = Counter(); addresses = set()
    if state == 'PRESENT_LIST':
        for i, sig in enumerate(sigs):
            require(isinstance(sig, dict), 'invalid signature record')
            value, status = fields.number(method, query_height, digest, prefix+'.block_id_flag', sig, 'block_id_flag', f'signature_index={i}')
            require(value is None or value in {0, 1, 2, 3}, 'invalid block ID flag')
            counts[value] += 1
            if value in {2, 3}:
                address = hex_value(sig.get('validator_address'), 40, 'signer address')
                require(address not in addresses, 'duplicate signer address')
                addresses.add(address)
                require(isinstance(sig.get('signature'), str) and bool(base64.b64decode(sig['signature'], validate=True)), 'missing signature bytes')
    valid_flags = state == 'PRESENT_LIST' and not counts[None] and not counts[0]
    return dict(height=expected, round=round_value, round_state=round_state, block_hash=block_hash,
                signature_slots=len(sigs) if state == 'PRESENT_LIST' else None,
                committed_slots=counts[2] if valid_flags else None,
                absent_slots=counts[1] if valid_flags else None,
                nil_slots=counts[3] if valid_flags else None,
                signature_state='COMPLETE_FLAGS' if valid_flags else 'INCOMPLETE_FLAGS')


def parse_block(entry, height, fields):
    result, record = entry['result'], entry['record']
    block = result.get('block')
    require(isinstance(block, dict), 'missing block')
    header = block.get('header')
    row = parse_response(json.dumps(dict(result=dict(block_metas=[dict(header=header, block_id=result.get('block_id'))]))), height, height)[0]
    data = block.get('data')
    require(isinstance(data, dict) and 'txs' in data, 'missing block transaction container')
    txs = data['txs']
    require(txs is None or isinstance(txs, list), 'invalid transaction list')
    fields.note('block', height, record['response_sha256'], 'data.txs', 'NULL_EMPTY_BLOCK' if txs is None else 'PRESENT_LIST')
    decoded = [base64.b64decode(tx, validate=True) for tx in txs or []]
    row['tx_count'] = len(decoded)
    row['tx_payload_bytes'] = sum(map(len, decoded))
    row['last_commit'] = parse_commit(block.get('last_commit'), height-1, 'block', record['response_sha256'], fields, 'last_commit')
    require(row['last_commit']['block_hash'] == row['last_block_hash'], 'LastCommit block hash differs from parent hash')
    return row


def parse_results(entry, expected, block_tx_count, fields):
    result, digest = entry['result'], entry['record']['response_sha256']
    require(field_state(result, 'height')[1] == expected, 'execution-result height mismatch')
    missing = 'txs_results' not in result
    txs = result.get('txs_results')
    state = 'ABSENT' if missing else 'NULL' if txs is None else 'PRESENT_LIST' if isinstance(txs, list) else 'INVALID'
    fields.note('block_results', expected, digest, 'txs_results', state)
    empty_confirmed = not missing and txs is None and block_tx_count == 0
    if state != 'PRESENT_LIST' and not empty_confirmed:
        return dict(tx_count=None, gas_wanted=None, gas_used=None, failed_tx_count=None, status=state)
    txs = txs or []
    require(len(txs) == block_tx_count, 'block/results transaction-count mismatch')
    totals = {}; states = []
    for key in ('gas_wanted', 'gas_used', 'code'):
        values = []
        for i, tx in enumerate(txs):
            require(isinstance(tx, dict), 'invalid transaction result')
            value, status = fields.number('block_results', expected, digest, 'tx.'+key, tx, key, f'tx_index={i}')
            values.append(value)
            if value is None:
                states.append(status)
        totals['failed_tx_count' if key == 'code' else key] = (None if None in values else
                  sum(v != 0 for v in values) if key == 'code' else sum(values))
    return dict(tx_count=len(txs), **totals, status=('EMPTY_BLOCK_NO_TRANSACTIONS' if not txs else
                'COMPLETE' if not states else '+'.join(sorted(set(states)))))


def extract(records, fields):
    blocks = {h: parse_block(e, h, fields) for (m, h), e in records.items() if m == 'block'}
    commits = {}
    for (m, h), entry in records.items():
        if m != 'commit':
            continue
        signed = entry['result'].get('signed_header')
        require(isinstance(signed, dict) and h in blocks, 'missing signed header or block')
        require(signed.get('header') == records['block', h]['result']['block']['header'], 'signed header differs from block header')
        commits[h] = parse_commit(signed.get('commit'), h, m, entry['record']['response_sha256'], fields, 'commit')
        require(commits[h]['block_hash'] == blocks[h]['block_hash'], 'direct commit block hash differs')
    targets = sorted(commits)
    require(set(h for m,h in records if m=='block_results') == set(targets), 'target commit/results sets differ')
    require(set(blocks) == set(targets) | {h-1 for h in targets}, 'missing or unexpected endpoint block')
    results = {h: parse_results(records['block_results',h], h, blocks[h]['tx_count'], fields) for h in targets}
    overlap = []
    for h, row in blocks.items():
        if h-1 in commits:
            observed = records['block',h]['result']['block']['last_commit']
            direct = records['commit',h-1]['result']['signed_header']['commit']
            require(observed == direct, 'LastCommit versus direct commit mismatch at predecessor height')
            overlap.append(dict(containing_block_height=h, commit_height=h-1, match='EXACT_FULL_OBJECT',
                                block_response_sha256=records['block',h]['record']['response_sha256'],
                                direct_commit_response_sha256=records['commit',h-1]['record']['response_sha256']))
    rows = []
    for h in targets:
        b, previous = blocks[h], blocks[h-1]
        require(b['last_block_hash'] == previous['block_hash'], 'interval endpoint hash mismatch')
        delta = b['time_ns'] - previous['time_ns']
        require(delta > 0, 'nonpositive interval')
        group = 'slow_ge10s' if delta >= 10_000_000_000 else 'reference_lt5s' if delta < 5_000_000_000 else 'other'
        prior_results = results.get(h-1)
        if prior_results is None:
            fields.note('block_results', h-1, '', 'response_for_predecessor', 'QUERY_NOT_COLLECTED')
        row = dict(interval_end_height=h, interval_start_height=h-1, sample_group=group,
                   previous_time_utc=previous['time'], time_utc=b['time'], delta_ns=delta,
                   delta_seconds=seconds_text(delta), proposer_address=b['proposer_address'],
                   previous_proposer_address=previous['proposer_address'],
                   consecutive_proposer=int(b['proposer_address']==previous['proposer_address']),
                   current_round_height=h, current_round=commits[h]['round'], current_round_state=commits[h]['round_state'],
                   predecessor_round_height=h-1, predecessor_round=b['last_commit']['round'],
                   predecessor_round_state=b['last_commit']['round_state'],
                   current_absent_slots=commits[h]['absent_slots'], predecessor_absent_slots=b['last_commit']['absent_slots'],
                   current_committed_slots=commits[h]['committed_slots'], predecessor_committed_slots=b['last_commit']['committed_slots'],
                   current_nil_slots=commits[h]['nil_slots'], predecessor_nil_slots=b['last_commit']['nil_slots'],
                   current_signature_slots=commits[h]['signature_slots'], predecessor_signature_slots=b['last_commit']['signature_slots'],
                   current_signature_state=commits[h]['signature_state'], predecessor_signature_state=b['last_commit']['signature_state'],
                   tx_count=b['tx_count'], tx_payload_bytes=b['tx_payload_bytes'],
                   previous_tx_count=previous['tx_count'], previous_tx_payload_bytes=previous['tx_payload_bytes'],
                   current_gas_height=h, current_gas_wanted=results[h]['gas_wanted'], current_gas_used=results[h]['gas_used'],
                   current_failed_tx_count=results[h]['failed_tx_count'], current_results_state=results[h]['status'],
                   predecessor_gas_height=h-1, predecessor_gas_wanted=prior_results['gas_wanted'] if prior_results else None,
                   predecessor_gas_used=prior_results['gas_used'] if prior_results else None,
                   predecessor_results_state=prior_results['status'] if prior_results else 'QUERY_NOT_COLLECTED',
                   block_response_sha256=records['block',h]['record']['response_sha256'],
                   previous_block_response_sha256=records['block',h-1]['record']['response_sha256'],
                   commit_response_sha256=records['commit',h]['record']['response_sha256'],
                   results_response_sha256=records['block_results',h]['record']['response_sha256'])
        rows.append(row)
    return rows, overlap, blocks
