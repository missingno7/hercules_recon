"""Summarize recovery byte progress and recorded package-run campaign cost.

Example from a checkout:

    python scripts/campaign_report.py --from 15204a2 --to HEAD

The ledger snapshots come from ``git show``.  Cost comes only from
``work/velocity_q/package_runs/*/run.json`` step fields; absent logs or metrics
are explicitly marked missing.  Regression cost is reported as a range because
``strict_after`` aggregates old accepted rows together with any new strict rows.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys

try:
    import readme_progress
except ImportError:  # Running as scripts/campaign_report.py in the project.
    from . import readme_progress

ROOT = Path(__file__).resolve().parents[1]
STRICT = readme_progress.STRICT
RANK = {'': 0, 'RECONSTRUCTED': 1, 'CODEGEN_SIMILAR': 2,
        'FUNCTION_MATCH': 3, 'FUNCTION_MATCH_RELOCATED': 3, 'LINKED_MATCH': 3}
CATEGORY = {'CODEGEN_SIMILAR': 'equal_bytes', 'RECONSTRUCTED': 'reconstructed_bytes'}
CLASS_KEYS = ('strict_bytes', 'equal_bytes', 'reconstructed_bytes')


def module_of(row):
    return row['target'].replace('\\', '/').rsplit('/', 1)[-1].upper()


def class_of(row):
    status = row.get('status', '')
    if status in STRICT:
        return 'strict_bytes'
    if status in CATEGORY:
        return CATEGORY[status]
    raise ValueError(f"unknown recovery status in {row.get('id', '<row>')}: {status!r}")


def totals(rows):
    result = {}
    for row in rows:
        module = module_of(row)
        if module not in result:
            result[module] = dict(strict_bytes=0, equal_bytes=0, reconstructed_bytes=0, functions=0)
        bucket = class_of(row)
        result[module][bucket] += int(row['size'])
        result[module]['functions'] += 1
    result['All modules'] = {key: sum(value[key] for module, value in result.items() if module != 'All modules')
                             for key in ('strict_bytes', 'equal_bytes', 'reconstructed_bytes', 'functions')}
    return result


def compare_ledgers(before_rows, after_rows):
    """Return class gains and quality losses by stable recovery row id.

    A CODEGEN_SIMILAR -> strict transition is a strict gain only.  If a row
    shrinks without changing class, only the byte difference is gained/lost.
    A moved row (target/RVA changed) is treated as a loss plus a new row.
    """
    before = {row['id']: row for row in before_rows}
    after = {row['id']: row for row in after_rows}
    if len(before) != len(before_rows) or len(after) != len(after_rows):
        raise ValueError('recovery row IDs must be unique within each ledger')
    modules = {name for _, name in readme_progress.MODULES}
    modules |= {module_of(row) for row in (*before_rows, *after_rows)}
    gains = {name: dict(strict_bytes=0, equal_bytes=0) for name in modules}
    losses = []
    transitions = []

    def apply(old, new, row_id):
        nonlocal gains, losses, transitions
        old_module = module_of(old) if old else None
        new_module = module_of(new) if new else None
        moved = old is not None and new is not None and (old_module != new_module or old.get('rva') != new.get('rva'))
        if moved:
            apply(old, None, row_id)
            apply(None, new, row_id)
            return
        row = new or old
        module = new_module or old_module
        if module not in gains:
            gains[module] = dict(strict_bytes=0, equal_bytes=0)
        old_status = old.get('status', '') if old else ''
        new_status = new.get('status', '') if new else ''
        old_class = class_of(old) if old else None
        new_class = class_of(new) if new else None
        old_size = int(old['size']) if old else 0
        new_size = int(new['size']) if new else 0
        if old_status != new_status or old_size != new_size:
            transitions.append(dict(id=row_id, module=module, from_status=old_status or 'UNRECORDED',
                                    to_status=new_status or 'REMOVED', from_bytes=old_size, to_bytes=new_size))

        # New status-class bytes.  Promotions to strict do not also count as
        # equal gains because the end row is strict, not CODEGEN_SIMILAR.
        for key in ('strict_bytes', 'equal_bytes'):
            if new_class == key:
                gains[module][key] += new_size if old_class != key else max(0, new_size - old_size)

        # Only downward status changes and same-class shrinkage are losses.
        old_rank = RANK.get(old_status, 0)
        new_rank = RANK.get(new_status, 0)
        lost_class, lost_bytes = None, 0
        if old and new_rank < old_rank:
            lost_class, lost_bytes = old_class, old_size
        elif old and new_rank == old_rank and old_class == new_class and new_size < old_size:
            lost_class, lost_bytes = old_class, old_size - new_size
        if lost_bytes:
            losses.append(dict(id=row_id, module=module, from_status=old_status,
                               to_status=new_status or 'REMOVED', lost_class=lost_class,
                               lost_bytes=lost_bytes))

    for row_id in sorted(before.keys() | after.keys()):
        apply(before.get(row_id), after.get(row_id), row_id)

    aggregate = dict(strict_bytes=sum(row['strict_bytes'] for row in gains.values()),
                     equal_bytes=sum(row['equal_bytes'] for row in gains.values()))
    return dict(gains={**gains, 'All modules': aggregate}, losses=losses,
                transitions=transitions, from_totals=totals(before_rows), to_totals=totals(after_rows))


def _numeric(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and value >= 0)


def aggregate_runs(runs):
    """Sum explicit step metrics and retain missing measurements as missing."""
    all_steps = []
    missing = {'seconds': [], 'compiler_calls': []}
    per_name = {}
    for entry in runs:
        document = entry['document']
        steps = document.get('steps')
        if not isinstance(steps, list):
            steps = []
            missing['seconds'].append(f"{entry['path']}:steps")
            missing['compiler_calls'].append(f"{entry['path']}:steps")
        for index, step in enumerate(steps):
            if not isinstance(step, dict):
                continue
            name = str(step.get('name', f'step_{index}'))
            record = {'run': entry['path'], 'name': name,
                      'seconds': step.get('seconds'), 'compiler_calls': step.get('compiler_calls')}
            all_steps.append(record)
            bucket = per_name.setdefault(name, {'seconds': [], 'compiler_calls': []})
            for metric in ('seconds', 'compiler_calls'):
                value = step.get(metric)
                if _numeric(value):
                    bucket[metric].append(value)
                else:
                    missing[metric].append(f"{entry['path']}:{name}")
    totals_by_metric = {}
    for metric in ('seconds', 'compiler_calls'):
        observed = [step[metric] for step in all_steps if _numeric(step.get(metric))]
        totals_by_metric[metric] = sum(observed) if observed else None
    named_totals = {name: {metric: (sum(value[metric]) if value[metric] else None)
                           for metric in ('seconds', 'compiler_calls')}
                    for name, value in per_name.items()}
    return dict(totals=totals_by_metric, per_step=named_totals, missing=missing,
                step_count=len(all_steps),
                incomplete_runs=[entry['path'] for entry in runs
                                 if entry['document'].get('status') not in ('done', 'failed', 'complete', 'success')])


def _run_git(root, *args, check=True):
    result = subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=True, encoding='utf-8')
    if check and result.returncode:
        raise ValueError(result.stderr.strip() or f'git command failed: {args!r}')
    return result


def resolve_commit(root, ref):
    result = _run_git(root, 'rev-parse', '--verify', '--end-of-options', f'{ref}^{{commit}}')
    return result.stdout.strip()


def read_ledger(root, commit):
    result = _run_git(root, 'show', f'{commit}:recovery.json')
    return json.loads(result.stdout)['functions']


def commit_range(root, from_commit, to_commit):
    start = resolve_commit(root, from_commit)
    end = resolve_commit(root, to_commit)
    ancestry = _run_git(root, 'merge-base', '--is-ancestor', start, end, check=False)
    if ancestry.returncode:
        raise ValueError('--from must be an ancestor of --to')
    output = _run_git(root, 'rev-list', '--reverse', f'{start}..{end}').stdout
    members = set(output.split())
    members.add(end)  # Logs can start at --to and still be in-flight campaign work.
    updates = _run_git(root, 'log', '--format=%H', '--reverse', f'{start}..{end}', '--', 'recovery.json').stdout.split()
    return start, end, members, updates


def collect_runs(root, commits):
    selected = []
    base = root / 'work/velocity_q/package_runs'
    if not base.is_dir():
        return selected
    for path in sorted(base.glob('*/run.json')):
        try:
            document = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError):
            continue
        refs = set()
        for field in ('start_head', 'end_head'):
            ref = document.get(field)
            if not ref:
                continue
            resolved = _run_git(root, 'rev-parse', '--verify', '--end-of-options', f'{ref}^{{commit}}', check=False)
            if resolved.returncode == 0:
                refs.add(resolved.stdout.strip())
        if refs & commits:
            selected.append(dict(path=path.relative_to(root).as_posix(), document=document, commits=sorted(refs & commits)))
    return selected


def recovery_update_coverage(updates, runs):
    by_commit = {commit: [] for commit in updates}
    for run in runs:
        document = run['document']
        for commit in run['commits']:
            if commit in by_commit:
                by_commit[commit].append(document)
    result = []
    for commit in updates:
        docs = by_commit[commit]
        completed_landing = [doc for doc in docs if doc.get('status') in ('done', 'success', 'complete') and doc.get('landed')]
        if completed_landing:
            state = 'completed landing log present'
        elif docs:
            state = 'observed attempts only; completed landing log missing'
        else:
            state = 'landing logs missing'
        result.append(dict(commit=commit, state=state, runs=len(docs)))
    return result


def _fmt_metric(value, metric, missing_count=0):
    if value is None:
        return 'MISSING'
    shown = f'{value:,.1f} s' if metric == 'seconds' else f'{int(value):,} calls'
    if missing_count:
        shown += f' (partial; {missing_count} step metric(s) missing)'
    return shown


def _share(numerator, denominator):
    return None if numerator is None or denominator in (None, 0) else numerator * 100.0 / denominator


def campaign(root, from_ref, to_ref):
    start, end, commits, updates = commit_range(root, from_ref, to_ref)
    before, after = read_ledger(root, start), read_ledger(root, end)
    delta = compare_ledgers(before, after)
    runs = collect_runs(root, commits)
    cost = aggregate_runs(runs)
    prior = cost['per_step'].get('strict_before', {})
    post = cost['per_step'].get('strict_after', {})
    if prior and post:
        upper = {metric: (prior[metric] + post[metric]
                          if prior.get(metric) is not None and post.get(metric) is not None else None)
                 for metric in ('seconds', 'compiler_calls')}
    else:
        upper = {metric: None for metric in ('seconds', 'compiler_calls')}
    regression = dict(
        prior_acceptance_recheck=prior or {metric: None for metric in ('seconds', 'compiler_calls')},
        strict_gate_upper_bound=upper,
        shares={metric: dict(lower=_share((prior or {}).get(metric), cost['totals'][metric]),
                             upper=_share(upper.get(metric), cost['totals'][metric]))
                for metric in ('seconds', 'compiler_calls')},
        explanation=('strict_before rechecks the full pre-existing accepted set. strict_after checks that set plus any newly strict rows; '
                     'the run logs aggregate each step, so the exact old/new split inside strict_after is unavailable.'))
    return dict(from_commit=start, to_commit=end, commits=sorted(commits), recovery_updates=updates,
                delta=delta, runs=runs, cost=cost, regression=regression,
                update_log_coverage=recovery_update_coverage(updates, runs))


def render(report):
    delta, cost, regression = report['delta'], report['cost'], report['regression']
    strict = delta['gains']['All modules']['strict_bytes']
    equal = delta['gains']['All modules']['equal_bytes']
    lines = [f"Campaign {report['from_commit'][:12]}..{report['to_commit'][:12]}",
             f'New strict accepted bytes: {strict:,}',
             f'New instruction-equal bytes: {equal:,}',
             'Class gains by module:']
    for _, module in readme_progress.MODULES:
        row = delta['gains'].get(module, {'strict_bytes': 0, 'equal_bytes': 0})
        lines.append(f"  {module}: strict {row['strict_bytes']:,} B; equal {row['equal_bytes']:,} B")
    lines.append('Losses:')
    if delta['losses']:
        for loss in delta['losses']:
            lines.append(f"  {loss['id']}: {loss['from_status']} -> {loss['to_status']}, "
                         f"{loss['lost_bytes']:,} B from {loss['lost_class']}")
    else:
        lines.append('  none')
    lines.append(f"Landing log artifacts in range: {len(report['runs'])}")
    cost_label = 'Recorded step cost'
    if cost['incomplete_runs']:
        cost_label += f" (partial: includes {len(cost['incomplete_runs'])} incomplete run artifact(s))"
    lines.append(cost_label + ': '
                 + _fmt_metric(cost['totals']['compiler_calls'], 'compiler_calls', len(cost['missing']['compiler_calls']))
                 + '; '
                 + _fmt_metric(cost['totals']['seconds'], 'seconds', len(cost['missing']['seconds'])))
    if report['runs']:
        for run in report['runs']:
            doc = run['document']
            lines.append(f"  {run['path']}: status {doc.get('status', 'MISSING')}; "
                         f"heads {', '.join(run['commits']) or 'unknown'}")
    lines.append('Regression recheck share (of recorded campaign cost):')
    for metric, label in (('compiler_calls', 'compiler calls'), ('seconds', 'elapsed time')):
        share = regression['shares'][metric]
        lo = 'MISSING' if share['lower'] is None else f"{share['lower']:.1f}%"
        hi = 'MISSING' if share['upper'] is None else f"{share['upper']:.1f}%"
        lines.append(f'  {label}: {lo} lower bound; {hi} upper bound')
    lines.append('  ' + regression['explanation'])
    lines.append('Recovery-changing commit log coverage:')
    if report['update_log_coverage']:
        for item in report['update_log_coverage']:
            lines.append(f"  {item['commit'][:12]}: {item['state']} ({item['runs']} run artifact(s))")
    else:
        lines.append('  no recovery.json changes in this range')
    missing_calls = cost['missing']['compiler_calls']
    missing_seconds = cost['missing']['seconds']
    if missing_calls or missing_seconds:
        lines.append(f"Missing metrics: {len(missing_calls)} compiler-call field(s); {len(missing_seconds)} seconds field(s).")
    if cost['incomplete_runs']:
        lines.append('Incomplete run artifacts: ' + ', '.join(cost['incomplete_runs']))
    if not report['runs']:
        lines.append('Campaign logs: MISSING (no run.json matched this commit range); costs are not zero.')
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--root', type=Path, default=ROOT, help='checkout root (defaults to the parent of scripts/)')
    parser.add_argument('--from', dest='from_ref', required=True, help='starting commit (exclusive)')
    parser.add_argument('--to', dest='to_ref', required=True, help='ending commit (inclusive)')
    args = parser.parse_args(argv)
    try:
        result = campaign(args.root.resolve(), args.from_ref, args.to_ref)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        parser.error(str(error))
    print(render(result))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
