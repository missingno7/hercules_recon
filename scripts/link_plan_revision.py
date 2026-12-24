"""Replace a module's reviewed link plan (and data-unit order) without losing the evidence accepted rows cite.

    python scripts/link_plan_revision.py MODULE NEW_LINK_PLAN [NEW_DATA_UNITS] [--original-root ROOT]

Accepted rows of other functions may pin the old configuration as historical evidence. Their pin keeps its hash;
the old bytes are preserved at evidence/repin_snapshots/<sha256>.txt and each such row reads them there, exactly as
a re-pin does for a changed source. No such row changes its status, bindings or references. Every LINKED_MATCH row
of the module is proved again: the natural link with the new plan must reproduce its complete original bytes at the
original address, or nothing is written. Linked rows are never added here; scripts/linked.py promote does that.
"""
import argparse
import copy
from pathlib import Path

import linked
from evidence_keys import canonical_keys, load_json
from match import RELOCATED, digest
from promote import JOURNAL, STATE

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ('FUNCTION_MATCH', RELOCATED, linked.STATUS)


def redirect(state, revised, document):
    """{row id: {pin key: snapshot}} for accepted rows that pin a revised file; each must pin exactly the replaced bytes."""
    changes = {}
    for row in state['functions']:
        path = row.get('proof', {}).get('bindings_path')
        if row['status'] not in EVIDENCE or not path:
            continue
        pins = document(path).get('evidence_files') or {}
        known = row['proof'].get('reference_snapshots', {})
        for key, name in canonical_keys(pins).items():
            if name not in revised or key in known:
                continue        # an earlier revision's redirect keeps its own content address
            if pins[key] != revised[name]:
                raise ValueError('%s pins other bytes of %s than the ones replaced' % (row['id'], name))
            changes.setdefault(row['id'], {})[key] = 'evidence/repin_snapshots/' + pins[key] + '.txt'
    return changes


def apply(module, plan_path, units_path=None, original_root=None):
    if JOURNAL.exists():
        raise ValueError('Interrupted promotion: run scripts/promote.py --recover first')
    from repin import snapshot
    plan_file = linked.plan_path(module)
    files = {plan_file: Path(plan_path).read_bytes()}
    if units_path:
        files[plan_file.with_name('data_units.json')] = Path(units_path).read_bytes()
    before = {p: p.read_bytes() for p in files}
    files = {p: data for p, data in files.items() if data != before[p]}
    if not files:
        raise ValueError('The configuration does not change')
    for data in files.values():
        load_json(data)
    old, new = load_json(before[plan_file]), load_json(files.get(plan_file, before[plan_file]))
    fixed = ('module', 'target', 'target_sha256', 'toolchain')
    if any(old.get(k) != new.get(k) for k in fixed):
        raise ValueError('A revision keeps module, target and toolchain')
    raw = STATE.read_bytes()
    state = load_json(raw)
    documents = {}

    def document(path):
        if path not in documents:
            documents[path] = load_json((ROOT / path).read_bytes())
        return documents[path]

    revised = {p.relative_to(ROOT).as_posix(): digest(before[p]) for p in files}
    changes = redirect(state, revised, document)
    linked_ids = [r['id'] for r in linked.module_rows(state, module) if r['status'] == linked.STATUS]
    written = []
    try:
        for path, data in files.items():
            snapshot(path.relative_to(ROOT).as_posix(), before[path])
            written.append(path)
            path.write_bytes(data)
        report = linked.build(module, quiet=True, original_root=original_root)
        if report['state_sha256'] != digest(raw):
            raise ValueError('recovery.json changed before the build')
        results = {r['id']: r for r in report['rows']}
        lost = [i for i in linked_ids if not results[i]['equal'] or results[i]['function_bytes_sha256'] !=
                next(r for r in state['functions'] if r['id'] == i)['proof']['function_bytes_sha256']]
        if lost:
            raise ValueError('The new plan loses linked matches: ' + ', '.join(lost))
        after = copy.deepcopy(state)
        for row in after['functions']:
            if row['id'] in changes:
                row['proof']['reference_snapshots'] = {**row['proof'].get('reference_snapshots', {}), **changes[row['id']]}
            if row['id'] in linked_ids:
                row['proof'] = linked.proof(results[row['id']], report)
        if STATE.read_bytes() != raw:
            raise ValueError('recovery.json changed during the revision')
        linked.write_state(after)
    except BaseException:
        for path in written:
            path.write_bytes(before[path])
        raise
    return dict(files=sorted(revised), redirected=sorted(changes), linked=linked_ids,
                equal=sum(r['equal'] for r in report['rows']))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('module')
    parser.add_argument('link_plan', type=Path)
    parser.add_argument('data_units', type=Path, nargs='?')
    parser.add_argument('--original-root', type=Path)
    args = parser.parse_args()
    with linked.lock():
        result = apply(args.module, args.link_plan, args.data_units, args.original_root)
    print('%d rows read the replaced configuration from its snapshot; %d linked rows proved again; %d functions equal' %
          (len(result['redirected']), len(result['linked']), result['equal']))


if __name__ == '__main__':
    main()
