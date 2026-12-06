"""Validate one independently identified code-pointer field in an otherwise raw receipt.

No instructions, oracle memory, compiler outputs or raw receipts are changed.
This establishes finite effects with a symbolic code identity, never byte matching.
"""
import copy
import json
from pathlib import Path
import struct
from audit import sha, save, OUT

NAME='_g_eng1_setup_handlers_72040'
HELPER='eng1.dispatch_local_19440'


def checked(report,fixture,identity):
    assert report['cases_run']==len(fixture['cases'])
    native=bytearray([0x5a]*192)
    for slot,at in identity['handler_targets'].items():
        struct.pack_into('<I',native,int(slot)*4,0x10000000+int(at,0))
    helper=next(r for r in report['functions'] if r['id']==HELPER)
    assert helper['rva']=='0x19440' and helper['status']=='FUNCTION_MATCH_RELOCATED'
    source=bytearray(native)
    struct.pack_into('<I',source,40,helper['candidate_va'])
    assert struct.unpack_from('<I',native,40)[0]==0x10019440
    digests=[sha(native),sha(source)]
    for case in report['cases']:
        assert case['original']['outcome']==case['candidate']['outcome']=={'kind':'returned'}
        assert not case['original']['state_transitions'] and not case['candidate']['state_transitions']
        for side,expected,digest in zip(['original','candidate'],[native,source],digests):
            final=bytearray([0x5a]*192)
            for change in case['memory'][NAME][side]:
                at=change['offset'];old=bytes.fromhex(change['before']);new=bytes.fromhex(change['after'])
                assert final[at:at+len(old)]==old
                final[at:at+len(new)]=new
            assert final==expected
            for call in case[side]['calls']:
                for phase in ['before','after']:
                    # The complete native/source tables must match the predicted
                    # values at EVERY observed service boundary, including holes.
                    assert call[phase][NAME]==digest
        a,b=copy.deepcopy(case['original']),copy.deepcopy(case['candidate'])
        for state in [a,b]:
            for call in state['calls']:
                for phase in ['before','after']:call[phase][NAME]='identified handler table: 19440 body'
        assert a==b
        assert all(m['equal'] for n,m in case['memory'].items() if n!=NAME)
    return dict(passed=len(report['cases']),cases_run=len(report['cases']),
        pointer_field_offset=40,native_pointer='0x10019440',candidate_pointer=hex(helper['candidate_va']),
        expected_native_table_sha256=digests[0],expected_candidate_table_sha256=digests[1])


def run():
    raw=json.loads((OUT/'setup_both.json').read_bytes())
    fixture=json.loads((OUT/'setup_fixture.json').read_bytes())
    identity=json.loads((OUT/'setup_identity_review.json').read_bytes())
    results={k:checked(v,fixture,identity) for k,v in raw['compilers'].items()}
    # Mutation controls must reject wrong function identity, wrong untouched
    # table content, changed calls and a changed ordinary data effect.
    controls={}
    base=raw['compilers']['modern-msvc']
    for kind in ['wrong_pointer','wrong_hole','missing_call','data_effect']:
        bad=copy.deepcopy(base)
        if kind=='wrong_pointer':
            next(r for r in bad['functions'] if r['id']==HELPER)['candidate_va']+=4
        elif kind=='wrong_hole':
            bad['cases'][0]['memory'][NAME]['candidate'].append(
                {'offset':60,'before':'5a','after':'00'})
        elif kind=='missing_call':
            bad['cases'][0]['candidate']['calls'].pop()
        else:
            bad['cases'][0]['memory']['actor']['equal']=False
        try:checked(bad,fixture,identity)
        except AssertionError:controls[kind]='rejected'
        else:raise AssertionError('Negative control accepted: '+kind)
    save('setup_comparison.json',dict(schema=1,kind='finite_effects_with_identified_code_pointer',
        scope='Complete final declared memory and ordered modeled service calls, with exactly one proven function-pointer identity translation. Not strict/masked acceptance or complete ownership.',
        raw_receipt_sha256=sha((OUT/'setup_both.json').read_bytes()),
        fixture_sha256=sha((OUT/'setup_fixture.json').read_bytes()),
        identity_sha256=sha((OUT/'setup_identity_review.json').read_bytes()),
        normalizer_sha256=sha(Path(__file__).read_bytes()),compilers=results,negative_controls=controls,
        passed=sum(r['passed'] for r in results.values()),cases_run=sum(r['cases_run'] for r in results.values())))
    print(results,controls)


if __name__=='__main__':run()
