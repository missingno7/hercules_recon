"""Bounded test projections of a source unit that several modules share."""
import re

from env import ROOT
from refinery_forms import function_text, replace_function

MODULE = ('HERCULES_ENGINE1', 'HERCULES_ENGINE3')
LINE = re.compile(r'\s*#\s*(ifdef|ifndef|if|else|endif|define)\b\s*(.*)')
TERM = re.compile(r'(!?)\s*defined\s*\(?\s*(\w+)\s*\)?')


def module_text(text, define):
    """The text of one module: conditions on the module macros are decided, every other line stays."""
    known, out, stack = {name: name == define for name in MODULE}, [], []
    # A macro without a value groups modules, such as ENGINE_MODULE.
    known.update((name, False) for name in re.findall(r'(?m)^#define (\w+)[ \t]*$', text))

    def value(kind, rest):
        if kind != 'if':
            word = rest.split()[0]
            return None if word not in known else known[word] == (kind == 'ifdef')
        join = '&&' if '&&' in rest else '||'
        terms = [TERM.fullmatch(part.strip()) for part in rest.split(join)]
        if not all(terms) or not {m[2] for m in terms} <= known.keys():
            return None
        return (all if join == '&&' else any)(known[m[2]] != bool(m[1]) for m in terms)

    for line in text.split('\n'):
        m = LINE.match(line)
        live = all(state is not False for state in stack)
        if m and m[1] in ('if', 'ifdef', 'ifndef'):
            stack.append(value(m[1], m[2]) if live else None)
            if live and stack[-1] is not None:
                continue
        elif m and m[1] == 'else' and stack[-1] is not None:
            stack[-1] = not stack[-1]
            continue
        elif m and m[1] == 'endif':
            if stack.pop() is not None:
                continue
        elif m and m[1] == 'define' and live and m[2].strip() in known:
            known[m[2].strip()] = True
        if live:
            out.append(line)
    if stack:
        raise ValueError('Unbalanced module conditions')
    return '\n'.join(out)


def write(source, output, keep, define='HERCULES_ENGINE1'):
    """Write output/<unit>_fixture: only the definitions in keep, prototypes for the other functions.

    The fixture supplies the other functions and every cell, defined tables included: some fixtures try
    values outside the rows of a table. define names the module whose variant is tested, '' is TITLE.
    """
    text = module_text(source.read_text(encoding='utf-8'), define)
    names = re.findall(r'(?m)^[A-Za-z][\w ]*[ *]+(\w+)\([^;{}()]*\)\n\{', text)
    if len(set(names)) != len(names) or set(keep) - set(names):
        raise ValueError('%s does not define %s once' % (source.name, ', '.join(sorted(set(keep) - set(names)) or 'its functions')))
    for name in names:
        if name not in keep:
            body = function_text(text, name)
            text = replace_function(text, name, body[:body.index('{')].rstrip() + ';')
    text = re.sub(r'(?m)^(#include ")([^"]+)"',
                  lambda m: m[1] + (source.parent / m[2]).resolve().as_posix() + '"', text)
    output.mkdir(parents=True, exist_ok=True)
    projected = output / (source.stem + '_fixture' + source.suffix)
    projected.write_text((f'#define {define}\n' if define else '') + text, encoding='utf-8', newline='\n')
    return projected
