"""Missing-value, alignment, tamper and empty-block regression tests."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from delay_rpc import Fields, extract, field_state, load_records, parse_commit, parse_results
from audit_delay_cases import episodes


def header(h):
    return dict(chain_id='osmosis-1',height=str(h),time=f'2025-02-16T00:00:{h:02d}.000000001Z',
                proposer_address='A'*40,last_block_id=dict(hash=f'{h-1:064X}'))


def commit(h,round_value=0):
    return dict(height=str(h),round=round_value,block_id=dict(hash=f'{h:064X}'),
                signatures=[dict(block_id_flag=2,validator_address='B'*40,signature='YQ==')])


def wrap(method,h,result):
    body=json.dumps(dict(jsonrpc='2.0',id=-1,result=result))
    r=dict(window_id='validator_150_to_120_pre100k',method=method,height=h,
           role='validator_transition_delay_detail',ok=True,http_status=200,error_kind='',error_message='',
           elapsed_seconds=.01,attempts=1,response_bytes=len(body.encode()),
           response_sha256=hashlib.sha256(body.encode()).hexdigest(),raw_response_utf8=body)
    return dict(record=r,result=result)


def records():
    data={}
    for h in (10,11,12):
        b=dict(header=header(h),data=dict(txs=None),evidence=dict(evidence=None),
               last_commit=commit(h-1,2 if h==12 else 0))
        data['block',h]=wrap('block',h,dict(block_id=dict(hash=f'{h:064X}'),block=b))
    for h in (11,12):
        data['commit',h]=wrap('commit',h,dict(signed_header=dict(header=header(h),commit=commit(h,2 if h==11 else 0)),canonical=True))
        data['block_results',h]=wrap('block_results',h,dict(height=str(h),txs_results=None))
    return data


class DelayFieldTests(unittest.TestCase):
    def test_numeric_states_distinguish_zero_missing_null_invalid(self):
        for obj,state,value in [({},'ABSENT',None),({'x':None},'NULL',None),({'x':0},'PRESENT_ZERO',0),
                               ({'x':'2'},'PRESENT_NONZERO',2),({'x':False},'INVALID',None),
                               ({'x':'-1'},'INVALID',None),({'x':'1.0'},'INVALID',None)]:
            self.assertEqual(field_state(obj,'x'),(state,value))

    def test_absent_round_is_not_zero(self):
        c=commit(10);del c['round']
        out=parse_commit(c,10,'commit','x',Fields(),'commit')
        self.assertIsNone(out['round']);self.assertEqual(out['round_state'],'ABSENT')

    def test_null_round_is_not_zero(self):
        out=parse_commit(commit(10,None),10,'commit','x',Fields(),'commit')
        self.assertIsNone(out['round']);self.assertEqual(out['round_state'],'NULL')

    def test_wrong_commit_height_rejected(self):
        with self.assertRaisesRegex(ValueError,'height mismatch'):
            parse_commit(commit(10),11,'block','x',Fields(),'last_commit')

    def test_missing_signature_flag_not_inferred_from_address(self):
        c=commit(10);del c['signatures'][0]['block_id_flag']
        out=parse_commit(c,10,'commit','x',Fields(),'commit')
        self.assertIsNone(out['committed_slots']);self.assertEqual(out['signature_state'],'INCOMPLETE_FLAGS')

    def test_duplicate_signers_rejected(self):
        c=commit(10);c['signatures']*=2
        with self.assertRaisesRegex(ValueError,'duplicate signer'):
            parse_commit(c,10,'commit','x',Fields(),'commit')

    def test_empty_block_null_results_has_explicit_empty_sum(self):
        e=wrap('block_results',10,dict(height='10',txs_results=None))
        out=parse_results(e,10,0,Fields())
        self.assertEqual(out['gas_used'],0)
        self.assertEqual(out['status'],'EMPTY_BLOCK_NO_TRANSACTIONS')

    def test_null_results_nonempty_block_unknown_not_zero(self):
        e=wrap('block_results',10,dict(height='10',txs_results=None))
        out=parse_results(e,10,1,Fields())
        self.assertIsNone(out['gas_used']);self.assertEqual(out['status'],'NULL')

    def test_missing_results_container_unknown_even_for_empty_block(self):
        e=wrap('block_results',10,dict(height='10'))
        out=parse_results(e,10,0,Fields())
        self.assertIsNone(out['gas_used']);self.assertEqual(out['status'],'ABSENT')

    def test_missing_gas_does_not_change_other_valid_total(self):
        e=wrap('block_results',10,dict(height='10',txs_results=[dict(code=0,gas_wanted='5')]))
        out=parse_results(e,10,1,Fields())
        self.assertIsNone(out['gas_used']);self.assertEqual(out['gas_wanted'],5)
        self.assertEqual(out['status'],'ABSENT')

    def test_zero_gas_remains_present_zero(self):
        f=Fields();e=wrap('block_results',10,dict(height='10',txs_results=[dict(code=0,gas_wanted='0',gas_used=0)]))
        out=parse_results(e,10,1,f)
        self.assertEqual(out['status'],'COMPLETE');self.assertEqual(out['gas_used'],0)
        self.assertTrue(all(r['state']=='PRESENT_ZERO' for r in f.table() if r['field'].startswith('tx.')))

    def test_transaction_count_mismatch_fails(self):
        e=wrap('block_results',10,dict(height='10',txs_results=[]))
        with self.assertRaisesRegex(ValueError,'transaction-count mismatch'):
            parse_results(e,10,1,Fields())

    def test_results_height_mismatch_fails(self):
        with self.assertRaisesRegex(ValueError,'height mismatch'):
            parse_results(wrap('block_results',10,dict(height='9')),10,0,Fields())

    def test_correct_lag_and_unavailable_predecessor_workload(self):
        f=Fields();rows,overlap,_=extract(records(),f)
        self.assertEqual(rows[1]['current_round'],0)
        self.assertEqual(rows[1]['predecessor_round'],2)
        self.assertEqual(rows[1]['predecessor_round_height'],11)
        self.assertEqual(rows[0]['predecessor_results_state'],'QUERY_NOT_COLLECTED')
        self.assertIsNone(rows[0]['predecessor_gas_used'])
        self.assertEqual(len(overlap),1)
        self.assertEqual(rows[0]['delta_ns'],1000000000)
        self.assertTrue(any(r['query_height']==12 and r['field']=='last_commit.round' for r in f.table()))

    def test_wrong_lag_never_silently_substituted(self):
        r=records();r['block',12]['result']['block']['last_commit']['height']='12'
        with self.assertRaisesRegex(ValueError,'height mismatch'):extract(r,Fields())

    def test_direct_and_embedded_commit_mismatch_rejected(self):
        r=records();r['commit',11]['result']['signed_header']['commit']['round']=3
        with self.assertRaisesRegex(ValueError,'direct commit mismatch'):extract(r,Fields())

    def test_signed_header_mismatch_rejected(self):
        r=records();r['commit',11]['result']['signed_header']['header']['time']='2025-02-16T00:00:00Z'
        with self.assertRaisesRegex(ValueError,'signed header differs'):extract(r,Fields())

    def test_episode_gap_rule(self):
        rs=[dict(sample_group='slow_ge10s',interval_end_height=h,time_utc='2025-01-01T00:00:00Z') for h in (100,200,301)]
        self.assertEqual([r['slow_intervals'] for r in episodes(rs)],[2,1])

    def test_raw_envelope_hash_duplicates_and_failed_queries(self):
        original=records()['block',10]['record']
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'raw.jsonl'
            p.write_text(json.dumps(original)+'\n')
            self.assertEqual(len(load_records(p)[0]),1)
            variants=[]
            bad=copy.deepcopy(original);bad['response_sha256']='0'*64;variants.append([bad])
            bad=copy.deepcopy(original);bad['ok']=False;variants.append([bad])
            bad=copy.deepcopy(original);bad['response_bytes']+=1;variants.append([bad])
            variants.append([original,original])
            for rows in variants:
                p.write_text(''.join(json.dumps(r)+'\n' for r in rows))
                with self.assertRaises(ValueError):load_records(p)


if __name__=='__main__':unittest.main()
