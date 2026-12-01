"""Explicit read-only original evidence routing for isolated worktrees."""
from pathlib import Path

from evidence_keys import confined_path, repository_key


def inventory_with_original_paths(coff, root, original_root):
    """Relocate only COFF FILE provenance, then require the OLD inventory hash.

    No object is written. Sections already identify relocation targets by
    symbol name. Recompute the position of each primary symbol after changing
    FILE slot counts, retaining every section and every other symbol/aux field.
    """
    import copy
    symbols = {}
    shift = 0
    local = Path(root).resolve()
    canonical = Path(original_root).resolve()
    for index, record in sorted(coff.symbols.items()):
        symbol = copy.deepcopy(record)
        symbols[index + shift] = symbol
        if symbol['storage'] != 103:
            continue
        aux = symbol['aux']
        payload = b''.join(aux)
        name, terminator, padding = payload.partition(b'\0')
        if (not terminator or any(padding) or any(len(slot) != 18 for slot in aux)
                or len(aux) != (len(name) + 18) // 18):
            raise ValueError('Malformed COFF FILE path payload')
        path = Path(name.decode('ascii'))
        if not path.is_absolute() or path != path.resolve() or not path.is_relative_to(local):
            raise ValueError('Unexpected COFF FILE provenance')
        replacement = str(canonical / path.relative_to(local)).encode('ascii') + b'\0'
        count = (len(replacement) + 17) // 18
        padded = replacement.ljust(count * 18, b'\0')
        symbol['aux'] = [padded[i:i+18] for i in range(0, len(padded), 18)]
        shift += count - len(aux)
    return dict(sections=coff.sections, symbols=symbols)


def original_evidence_path(root, name, original_root=None):
    """(path, is_original) of one evidence_files key; SDK keys are routed by match.py.

    Every repository key, including the two recorded absolute aliases, names its LOCAL file, except
    hash-pinned originals (assets/, work/discs/) which an explicit original_root supplies. Confinement
    below either base is OS identity of every component (evidence_keys.confined_path).
    """
    relative = repository_key(name)
    if relative is None:
        raise ValueError('Unsupported absolute repository evidence key: ' + name)
    parts = relative.split('/')
    if original_root is not None and (parts[:1] == ['assets'] or parts[:2] == ['work', 'discs']):
        base = Path(original_root).resolve()
        result = confined_path(base, parts)
        if not any(result.is_relative_to(base / p) for p in ('assets', 'work/discs')):
            raise ValueError('Original evidence escapes original assets root')
        return result, True
    return confined_path(root, parts), False
