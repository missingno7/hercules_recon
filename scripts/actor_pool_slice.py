"""Bounded test projections of the shared actor pool unit, src/shared/actor_pools.cpp (its ENG1 form)."""
import re

from env import ROOT
from refinery_forms import function_text, replace_function

SOURCE = ROOT / 'src/shared/actor_pools.cpp'


def write(output, keep):
    """Write output/actor_pools_fixture.cpp: only the definitions in keep, prototypes for the others.

    The fixture supplies the other functions and every cell, the trigger table included: some fixtures
    try map numbers outside its twenty rows.
    """
    text = SOURCE.read_text(encoding='utf-8')
    names = re.findall(r'(?m)^[A-Za-z][\w ]*[ *](\w+)\([^;{}()]*\)\n\{', text)
    if set(keep) - set(names):
        raise ValueError('The actor pool unit does not define ' + ', '.join(sorted(set(keep) - set(names))))
    for name in names:
        if name not in keep:
            body = function_text(text, name)
            text = replace_function(text, name, body[:body.index('{')].rstrip() + ';')
    text = re.sub(r'(?m)^(#include ")([^"]+)"',
                  lambda m: m[1] + (SOURCE.parent / m[2]).resolve().as_posix() + '"', text)
    output.mkdir(parents=True, exist_ok=True)
    projected = output / 'actor_pools_fixture.cpp'
    projected.write_text('#define HERCULES_ENGINE1\n' + text, encoding='utf-8', newline='\n')
    return projected
