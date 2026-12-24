"""Regenerate the progress table in README.md (between the progress:begin/end markers).

    python scripts/readme_progress.py           # rewrite README.md
    python scripts/readme_progress.py --check   # exit 1 when the table is out of date
    python scripts/readme_progress.py --print   # print the table only

Inputs:
  recovery.json                                     per-function status, authoritative
  evidence/library_attribution_2026_10_20.json      .text size and C runtime/MFC block of each module

The denominator of every bar is the first-party code of the module: all of .text except the attributed library
block, whether or not the ledger has a row for it. This tool only reports; it accepts nothing.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / 'README.md'
LIBRARY = ROOT / 'evidence/library_attribution_2026_10_20.json'
BEGIN, END = '<!-- progress:begin -->', '<!-- progress:end -->'
STRICT = {'FUNCTION_MATCH', 'FUNCTION_MATCH_RELOCATED', 'LINKED_MATCH'}
MODULES = [('Host program (HERCULES.EXE)', 'HERCULES.EXE'), ('Title and menus (TITLE.DLL)', 'TITLE.DLL'),
           ('Level engine 1 (ENG1.DLL)', 'ENG1.DLL'), ('Level engine 3 (ENG3.DLL)', 'ENG3.DLL')]
TEXT_RVA = 0x1000


def percent(done, total):
    """One decimal, rounded down, so that nothing unfinished is ever shown as 100%."""
    return (done * 1000 // total) / 10 if total else 0.0


def bar(done, total, width=30):
    filled = done * width // total if total else 0
    return f"`{'█' * filled}{'░' * (width - filled)}` {percent(done, total):.1f}%"


def first_party_bytes(module):
    """Code bytes of .text outside the attributed library block."""
    start, end = (int(value, 16) for value in module['library_block'])
    return module['text_bytes'] - (min(end, TEXT_RVA + module['text_bytes']) - start)


def measure(rows, library):
    result = []
    for label, name in MODULES:
        start = int(library[name]['library_block'][0], 16)
        own = [row for row in rows if row['target'].rsplit('/', 1)[-1] == name]
        spans = sorted((int(row['rva'], 16), row['size']) for row in own)
        if any(a + n > b for (a, n), (b, _) in zip(spans, spans[1:])):
            raise ValueError(f'{name}: ledger extents overlap')
        if spans and spans[-1][0] + spans[-1][1] > start:
            raise ValueError(f'{name}: a ledger row lies in the library block')
        strict = [row for row in own if row['status'] in STRICT]
        equal = [row for row in own if row['status'] == 'CODEGEN_SIMILAR']
        result.append(dict(label=label, functions=len(own), strict=len(strict),
                           strict_bytes=sum(row['size'] for row in strict),
                           equal_bytes=sum(row['size'] for row in equal),
                           recorded_bytes=sum(row['size'] for row in own),
                           total_bytes=first_party_bytes(library[name])))
    return result


def render(modules):
    total = {key: sum(m[key] for m in modules) for key in modules[0] if key != 'label'}
    lines = ['| Part | Strict match | Functions | Bytes | Same instructions, strict or not |', '|---|---|---:|---:|---|']
    for m, mark in [(m, '') for m in modules] + [(dict(total, label='All four modules'), '**')]:
        lines.append(f"| {mark}{m['label']}{mark} | {bar(m['strict_bytes'], m['total_bytes'])} | "
                     f"{m['strict']:,} / {m['functions']:,} | {m['strict_bytes']:,} / {m['total_bytes']:,} | "
                     f"{bar(m['strict_bytes'] + m['equal_bytes'], m['total_bytes'], 15)} |")
    lines += ['', '| Bytes of game code | Strict | Equal, awaiting reference proof | Reconstructed, code differs | Not recorded |',
              '|---|---:|---:|---:|---:|']
    for m, mark in [(m, '') for m in modules] + [(dict(total, label='All four modules'), '**')]:
        differs, missing = m['recorded_bytes'] - m['strict_bytes'] - m['equal_bytes'], m['total_bytes'] - m['recorded_bytes']
        lines.append(f"| {mark}{m['label']}{mark} | {m['strict_bytes']:,} | {m['equal_bytes']:,} | {differs:,} | {missing:,} |")
    lines += ['',
              '- **Strict match**: the original compiler (Visual C++ 5.0) produces exactly the original bytes from our '
              'source, and every address in them is proven to point to the right place.',
              '- **Same instructions**: also counts functions whose code is already equal, but for which at least one '
              'address is not proven yet.',
              '- Bars show code bytes of the game itself. The C runtime, MFC and CTL3D libraries inside the modules are '
              'excluded.',
              '- The function column counts functions in `recovery.json`. Bytes without an entry there (including padding '
              'and jump tables between functions) are listed as not recorded; the bars include them as open.']
    return '\n'.join(lines)


def section():
    rows = json.loads((ROOT / 'recovery.json').read_text(encoding='utf-8'))['functions']
    return render(measure(rows, json.loads(LIBRARY.read_text(encoding='utf-8'))['modules']))


def replace(text, table):
    head, rest = text.split(BEGIN)
    return f'{head}{BEGIN}\n\n{table}\n\n{END}{rest.split(END, 1)[1]}'


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--print', action='store_true', dest='show')
    args = parser.parse_args()
    table = section()
    if args.show:
        sys.stdout.reconfigure(encoding='utf-8')
        print(table)
        return 0
    old = README.read_text(encoding='utf-8')
    new = replace(old, table)
    if args.check:
        print('README.md progress table is ' + ('current' if new == old else 'out of date'))
        return int(new != old)
    README.write_text(new, encoding='utf-8', newline='\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
