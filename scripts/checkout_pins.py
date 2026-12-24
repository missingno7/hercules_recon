"""Clean-checkout reproducibility of accepted-proof pins (compiler-free).

Clones a commit into a temporary directory with a fresh checkout under each
core.autocrlf setting and checks, in those checked-out bytes only, that every
RAW/RELOCATED proof's canonical source hash, every evidence_files pin of its
binding document (through any reference_snapshots redirect), and every
evidence/repin_snapshots content address still hold. The developer worktree's
own bytes are never read. Hash-pinned originals (assets/, work/discs) are not
committed and are checked by the fresh verifier with --original-root instead.

    python scripts/checkout_pins.py [--commit HEAD]
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

from env import ROOT
from evidence_keys import canonical_keys, checked_path, external_parts, load_json
import match
from profile_history import history_inputs
from reviewed_evidence import snapshot_path

ACCEPTED = ('FUNCTION_MATCH', 'FUNCTION_MATCH_RELOCATED')
SNAPSHOTS = 'evidence/repin_snapshots'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_tree(tree):
    """Return (counts, problems) for one checked-out tree."""
    rows = load_json((tree / 'recovery.json').read_bytes())['functions']
    problems, counts = [], dict(rows=0, sources=0, pins=0, snapshots=0)
    verified = set()  # components already confined during this one read-only pass
    documents, hashes = {}, {}  # one read per path: thousands of rows pin the same few hundred files

    def digest_once(path):
        if path not in hashes:
            hashes[path] = digest(path)
        return hashes[path]

    outcomes = {}  # the tree is read-only here, so (name, hash, redirect) decides a pin; every row still reports it

    def pin_problem(relative, name, expected, redirects):
        try:
            # Provenance confinement first, then the exact content address of any redirect.
            item = checked_path(tree, relative.split('/'), verified)
            item = snapshot_path(tree, name, expected, redirects) or item
        except ValueError as error:
            return 'invalid pin path', str(error)
        if not item.exists():
            return ('missing pin',)
        return ('pin hash',) if digest_once(item) != expected else None

    for snapshot in sorted((tree / SNAPSHOTS).glob('*.txt')):
        counts['snapshots'] += 1
        if digest(snapshot) != snapshot.stem:
            problems.append(('snapshot address', snapshot.name))
    for row in rows:
        try:
            counts['pins'] += len(history_inputs(row, tree))
        except (ValueError, OSError, UnicodeError) as error:
            problems.append(('compiler profile review', row['id'], str(error)))
        if row['status'] not in ACCEPTED:
            continue
        counts['rows'] += 1
        proof = row['proof']
        counts['sources'] += 1
        if digest_once(tree / row['source']) != proof['source_sha256']:
            problems.append(('source', row['id'], row['source']))
        path = proof.get('bindings_path')
        if not path:
            continue
        if path not in documents:
            documents[path] = load_json((tree / path).read_text(encoding='utf-8'))
        document = documents[path]
        redirects = proof.get('reference_snapshots', {})
        files = document.get('evidence_files') or {}
        try:
            keys = canonical_keys(files)  # the verifier's one shared spelling; ambiguous aliases refused
        except ValueError as error:
            problems.append(('invalid pin key', row['id'], str(error)))
            continue
        for name, expected in files.items():
            relative = keys[name]
            if relative is None:
                # Not a repository key: only pinned SDK inputs (exact prefix), verified by match.py.
                if name in redirects:
                    problems.append(('invalid snapshot redirect', row['id'], name))
                elif external_parts(name, match.DEFAULT_TOOLCHAIN) is None:
                    problems.append(('invalid absolute pin', row['id'], name))
                continue
            if relative.startswith(('assets/', 'work/discs/')):
                if name in redirects:
                    problems.append(('invalid snapshot redirect', row['id'], name))
                continue  # uncommitted originals: verified by match.py --original-root
            counts['pins'] += 1
            key = name, expected, redirects.get(name, False)
            if key not in outcomes:
                outcomes[key] = pin_problem(relative, name, expected, redirects)
            if outcomes[key]:
                kind, *detail = outcomes[key]
                problems.append((kind, row['id'], name, *detail))
    return counts, problems


def clean_checkout(job):
    """Clone and check one fresh tree; the two settings share nothing but the object store."""
    scratch, commit, autocrlf = job
    tree = Path(scratch) / f'autocrlf_{autocrlf}'
    subprocess.run(['git', '-c', f'core.autocrlf={autocrlf}', 'clone', '-q', '--shared', '--no-checkout',
                    str(ROOT), str(tree)], check=True)
    subprocess.run(['git', '-C', str(tree), 'config', 'core.autocrlf', autocrlf], check=True)
    subprocess.run(['git', '-C', str(tree), '-c', 'advice.detachedHead=false', 'checkout', '-q', commit], check=True)
    return check_tree(tree)


def clean_checkouts(commit='HEAD', settings=('true', 'false')):
    with tempfile.TemporaryDirectory(prefix='checkout_pins_') as scratch, ProcessPoolExecutor(len(settings)) as pool:
        return dict(zip(settings, pool.map(clean_checkout, [(scratch, commit, s) for s in settings])))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--commit', default='HEAD')
    args = parser.parse_args()
    failed = False
    for autocrlf, (counts, problems) in clean_checkouts(args.commit).items():
        print(f'autocrlf={autocrlf}: {counts}; problems: {len(problems)}')
        for problem in problems[:20]:
            print('  ', *problem)
        failed |= bool(problems)
    raise SystemExit(1 if failed else 0)


if __name__ == '__main__':
    main()
