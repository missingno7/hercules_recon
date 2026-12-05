"""Freeze finite receipts and a review-only package; never publish matching status."""
import collections
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'evidence/own4_eng1_extents'
WORK=ROOT/'work/own4'
PACKAGE=WORK/'package'


def sha(b):return hashlib.sha256(b).hexdigest()
def dump(path,value,compact=False):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes((json.dumps(value,separators=(',',':')) if compact else json.dumps(value,indent=2)).encode()+b'\n')
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT)


def run():
    inventory=json.loads((OUT/'client_inventory.json').read_bytes())
    ledger=json.loads((ROOT/'recovery.json').read_bytes())['functions']
    byid={r['id']:r for r in ledger}
    qualified={};attempted={};contexts={};fixture_cases=0;single_cases=0;final_calls=5
    reports_on_disk=sorted(WORK.glob('*_both.json')) or sorted(OUT.glob('*_both.json'))
    for path in reports_on_disk:
        value=json.loads(path.read_bytes()); family=path.stem[:-5]
        fixture=OUT/(family+'_fixture.json')
        reports=value['compilers'];final_calls+=value['compiler_calls']
        dest=OUT/path.name
        dump(dest,value,compact=True)
        for mode,report in reports.items():
            if 'provenance' not in report:continue
            assert report['provenance']['fixture_sha256']==sha(fixture.read_bytes()),fixture
            for name,digest in report['provenance']['source_sha256'].items():
                if name.startswith(('src/','config/')):
                    assert sha((ROOT/name).read_bytes())==digest,name
                    assert sha(git('show','HEAD:'+name))==digest,name
                    contexts[name]=digest
        successful=all(not r.get('error') and r.get('first_divergence') is None for r in reports.values())
        ids={c['entry'] for r in reports.values() for c in r.get('cases',[])}
        for rid in ids:
            attempted[rid]=dict(path=dest.relative_to(ROOT).as_posix(),compilers={
                m:dict(error=r.get('error'),cases=sum(c['entry']==rid for c in r.get('cases',[])),
                       passed=sum(c['entry']==rid and c['first_divergence'] is None for c in r.get('cases',[]))) for m,r in reports.items()})
            if successful:qualified[rid]=attempted[rid]
        if successful:fixture_cases+=value['cases_run']
        else:single_cases+=value['passed']
    missing={
        'ENG1:02ff0':'No new dual-compiler tile-grid/packet fixture. Full grid indices, run segmentation and frame-list alias domains remain outside this lane\'s finite cases.',
        'ENG1:0c940':'VC5: six finite cases pass. Modern loader refuses the compiler-generated private _walk_x_blocked contribution; no original-row identity exists for selecting that helper. This is a fixture-loader limitation, not measured gameplay disagreement.',
        'ENG1:15090':'No full setup fixture: original setup requires descriptor/program inputs, multiple pool roots and ordered initialization/service effects beyond the supplied finite domains.',
        'ENG1:15780':'No full per-frame simulation fixture: dynamic mode-handler domain, callback mutations and sequence/alpha indexed read domains remain unqualified.',
        'ENG1:15d00':'No continuation fixture: mode-dependent command/image read domains, collision/actor roots and nested call effects remain unqualified.',
        'ENG1:30790':'No fresh fixture for the current renderer TU; its bytes changed after be1d5d7. The earlier-context emitter view cannot qualify this current unit.',
        'ENG1:30a20':'No fresh fixture for the current renderer TU; its bytes changed after be1d5d7. Geometry/command-stream domains need a current-context fixture.',
        'ENG1:32bd0':'No full HUD rendering fixture: panel state, resource frame/palette data, geometry callbacks and output packet/link effects remain unqualified.'}
    rows=[]
    for row in inventory['rows']:
        rid=row['recovery_id'];status=row['status']
        if rid in qualified and status!='CODEGEN_SIMILAR':
            cls='VERIFIED_BEHAVIOURAL';evidence=qualified[rid]['path']
            blocker='Exact original allocation extents/grouping remain unproved. Finite fixture prefixes and recorded service responses do not recover those owners or their callees.'
        elif status=='CODEGEN_SIMILAR':
            cls='UNSUPPORTED';evidence='evidence/own4_eng1_extents/client_inventory.json'
            blocker='Explicitly outside this lane: masked CODEGEN_SIMILAR awaits GROUP_LINKED shared-blocker work; no qualification or matching credit claimed.'
        elif rid is None:
            cls='UNSUPPORTED';evidence='evidence/own4_eng1_extents/client_inventory.json'
            blocker='No exact current recovery.json ENG1 entry at this census RVA; existing differential.py requires an authoritative row. Nearby/overlapping rows are not substituted.'
        else:
            cls='PROVISIONAL';evidence=attempted.get(rid,{}).get('path','evidence/own4_eng1_extents/findings.md')
            blocker=missing.get(row['id'],'No complete dual-compiler observable-effect fixture for this current canonical source/context.')
        rows.append(dict(id=rid or row['id'],rva=row['rva'],**{'class':cls},evidence_path=evidence,blocker=blocker,
                         census_id=row['id'],owner_edges=row['owner_edges'],in_244facf=row['in_244facf'],in_6292df7=row['in_6292df7']))
    counts=dict(collections.Counter(r['class'] for r in rows))
    current_counts=dict(collections.Counter(r['class'] for r in rows if r['in_244facf']))
    dump(OUT/'classes.json',dict(schema=1,scope='One row per union of direct clients in the two requested censuses. CODEGEN_SIMILAR rows are explicitly excluded. Current 244facf membership retained per row; finite behavioural evidence never changes recovery.json.',rows=rows))
    base=git('rev-parse','HEAD').decode().strip()
    recovery=(ROOT/'recovery.json').read_bytes()
    assert recovery==git('show','HEAD:recovery.json')
    controlled=git('diff','--name-only','HEAD','--','src','config','scripts','recovery.json').decode().splitlines()
    assert not controlled,controlled
    protected=[r for r in ledger if r['status'] in ['FUNCTION_MATCH','FUNCTION_MATCH_RELOCATED','LINKED_MATCH']]
    dump(OUT/'protection.json',dict(schema=1,base=base,recovery_sha256=sha(recovery),
          recovery_exact_git_blob_equal=True,protected_row_count=len(protected),affected_accepted_rows=[],
          production_changes=[],fixture_context_sha256=contexts,
          consistency=dict(result='Production and ledger byte identity to base; no introduced changes to compare.',
                           full_consistency_check='Not rerun: worker contract excludes full regression; no source/registry/build inputs changed.',
                           fresh_storage_checks='12 exact source COMMON sizes and native zero witnesses pass; initialized 81-row resource payload passes. These are not exact native extents.'),
          matching_credit=0))
    dump(OUT/'compiler_accounting.json',dict(schema=1,total_calls=55,final_pinned_calls=final_calls,
          corrected_fixture_attempt_calls=20,
          accounting='Retrospective invocation accounting from this session tool outputs; final receipts independently retain their compiler commands. Zero compiler calls for rejected original-root/bootstrap attempts.',
          corrected_attempts=[dict(reason='Backdrop: unused responses, then incorrect pool prefix; two dual runs',calls=4),
                              dict(reason='Effects: fixture domains, then inlined modeled helper; two dual runs',calls=4),
                              dict(reason='Scene: owner-macro binding missing',calls=2),
                              dict(reason='Effects: refresh after correcting an unused select_frame hook address',calls=2),
                              dict(reason='Panel: native switch table lies after ledger extent',calls=2),
                              dict(reason='Control: inlined callee uses canonical aggregate symbol',calls=2),
                              dict(reason='Boss context: pipeline macro owner binding missing',calls=2),
                              dict(reason='Control: regenerate with deterministic fixture binding-key order',calls=2)]))
    assert final_calls==35,final_calls
    dump(OUT/'handoff.json',dict(schema=1,lane='own4',status='partial',base=dict(head=base,recovery_sha256=sha(recovery)),
          owners_recovered=0,member_bindings_added=0,classes_counts=counts,current_244facf_classes_counts=current_counts,
          dual_compiler_passing_comparisons=fixture_cases,vc5_only_passing_comparisons=single_cases,compiler_calls=55,
          first_blocker='No independent original allocation/contribution endpoint certificate for any assigned root. Complete direct fixup coverage cannot establish those endpoints or exclude computed aliases.',
          consistency='No production/ledger changes; byte identity check passes. Full consistency not rerun under worker contract.',
          rehearsal=dict(attempted=True,clone_exit_code=1,reason='Git sh CreateFileMapping failed, Win32 error 5. No scratch clone remained; batch --dry-run --rebase skipped.'),
          package='work/own4/package/package.json'))
    # Every package target is new evidence under a tracked tree. No canonical input is overwritten.
    inputs={};copies=[];pins={}
    for path in sorted(OUT.iterdir()):
        if not path.is_file():continue
        assert b'\r' not in path.read_bytes(),path
        rel=path.relative_to(ROOT).as_posix();name='inputs/'+path.name
        target=PACKAGE/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(path.read_bytes())
        inputs[name]=sha(target.read_bytes());pins[rel]=None
        copies.append(dict(**{'from':name},to=rel,phase='before_repin'))
    selected={rid:{k:byid[rid][k] for k in ['status','rva','size','source','symbol','flags']} for rid in sorted(attempted)}
    for name in ['scripts/differential.py','scripts/fixture_scaffolding.py','scripts/legacy_replay.py','scripts/member_storage.py',
                 'scripts/member_compare.py','scripts/binding_rename.py','scripts/repin.py','scripts/file_data_owner.py',
                 'docs/title_link_goal.md','docs/context_refresh_2026_10_25.md']:
        pins[name]=sha((ROOT/name).read_bytes())
    for name,h in contexts.items():pins[name]=h
    external={'assets/pc/HERCULES/ENG1.DLL':sha((ROOT/'assets/pc/HERCULES/ENG1.DLL').read_bytes())}
    for name in ['blockers_244facf.json','blockers_6292df7.json','packets_6292df7.json']:
        path=Path('D:/Prog/hercules_recon/work/campaign_s/wave_v')/name
        external[path.as_posix()]=sha(path.read_bytes())
    path=Path('D:/Prog/hercules_recon/work/campaign_s/bss1/delivered/proposal.md')
    external[path.as_posix()]=sha(path.read_bytes())
    manifest=dict(name='own4_eng1_extents_244facf',base=dict(head=base,recovery_sha256=sha(recovery)),
                  scope='Evidence-only exact-extent investigation and finite dual-compiler qualification; zero owner acceptance or production changes.',
                  preimages=pins,external=external,inputs=inputs,copies=copies,base_inputs={},selected_rows=selected,expected_rows=selected,stages=[])
    dump(PACKAGE/'package.json',manifest)
    print(json.dumps(dict(classes=counts,current=current_counts,comparisons=fixture_cases,compiler_calls=55,package=str(PACKAGE/'package.json'))))


if __name__=='__main__':run()
