"""Complete VC5 string literals of fresh objects, for differentials that model the PC data image by symbol name."""


def pooled_name(coffs, payload):
    """The one ??_C@ name whose complete contribution is ``payload`` in at least one of the objects."""
    assert payload.endswith(b'\0') and b'\0' not in payload[:-1], 'not one complete string'
    names = {name for name, data in pooled(coffs) if data == payload}
    assert len(names) == 1, (payload, names)
    return names.pop()


def pooled(coffs):
    for coff in coffs:
        for symbol in coff.symbols.values():
            if symbol['name'].startswith('??_C@') and symbol['storage'] == 2 and symbol['section'] > 0:
                section = coff.sections[symbol['section'] - 1]
                assert symbol['value'] == 0 and section['flags'] & 0x1000 and not section['relocations']
                yield symbol['name'], section['data']


def image_strings(coffs, native, cells):
    """[(symbol, rva, bytes)] of the original strings at ``cells`` [(rva, bytes)], named by the objects that spell them."""
    return [(pooled_name(coffs, native.read_rva(rva, size)), rva, size) for rva, size in cells]
