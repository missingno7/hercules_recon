"""own8: fresh MSVC 5 verification of a schema-1 ENG1 measured-owner manifest with member views.

Plain fields go through the unchanged per-provider measurement of scripts/eng1_data_evidence.py
(only the public contracts that this manifest references are validated). Two documented additions:
* provider `unmeasured_definitions`: current public definitions not claimed; the stock run must report
  exactly these as unmanifested and nothing else; string content is compared with the oracle;
* field `owner_storage: complete-owner-member-v1`: an address-identified view inside one plain owner
  field of the same provider. Checked: owner field/extent, view inside owner, loader-zero oracle bytes,
  one original instruction identity (bytes sha256, decoded operand = view address, one HIGHLOW cell), and
  the declared member offset/size, measured from one fresh VC5 object whose initialized table holds
  each path's address-constant offset and sizeof (read back from COFF .data).
Writes only under work/. Usage: python -B verify_manifest.py <manifest> <output.json> [--original-root D]
"""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
import capstone, pefile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import eng1_data_evidence as ede  # noqa: E402


def contracts(manifest, tracked_before, oracle_sha256):
    by = {p['source']: {f['symbol']: f for f in p['fields']} for p in manifest['providers']}
    checked = []
    for p in manifest['providers']:
        if 'evidence/eng1_camera.json' in p['evidence']:
            camera = json.loads(tracked_before[str((ROOT / 'evidence/eng1_camera.json').resolve())])
            for f in camera['fields']:
                m = by['src/eng1/camera_storage.c'].get('_' + f['symbol'])
                if m is None or ede.parse_rva(m['rva']) != ede.parse_rva(f['rva']) or int(m['size']) != int(f['bytes']):
                    raise ede.CheckError('camera contract differs: ' + f['symbol'])
            checked.append('evidence/eng1_camera.json camera contract')
    return {'validated': checked}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('manifest', type=Path); ap.add_argument('output', type=Path); ap.add_argument('--original-root', type=Path)
    a = ap.parse_args()
    man = json.loads(a.manifest.read_bytes())
    out = a.output.resolve(); work = out.parent; work.mkdir(parents=True, exist_ok=True)
    assert ede.in_work(out), 'output must be under work/'
    # 1. stock measurement of plain fields
    plain = json.loads(json.dumps(man))
    members = []
    for p in plain['providers']:
        members += [dict(f, provider=p['source']) for f in p['fields'] if f.get('owner_storage') == 'complete-owner-member-v1']
        p['fields'] = [f for f in p['fields'] if 'owner_storage' not in f]
        p.pop('unmeasured_definitions', None); p.pop('include_sha256', None)
    for k in ('verifier',):
        plain.pop(k, None)
    derived = work / 'plain_manifest.json'
    derived.write_text(json.dumps(plain, indent=1) + '\n', encoding='utf-8', newline='\n')
    ede.validate_public_contracts = contracts
    stock = ede.run(derived, work / 'stock_report.json', a.original_root)
    excluded = {p['source']: sorted(x['symbol'] for x in man['providers'][i].get('unmeasured_definitions', []))
                for i, p in enumerate(man['providers'])}
    problems = []
    for m in stock['mismatches']:
        if m.get('kind') == 'public definition manifest mismatch' and not m['missing'] and m['unmanifested'] == excluded.get(m['provider']):
            continue
        problems.append(m)
    for src, ex in excluded.items():
        if ex and not any(m.get('provider') == src and m.get('unmanifested') == ex for m in stock['mismatches']):
            problems.append({'provider': src, 'kind': 'declared unmeasured definitions are not exactly the unmanifested set'})
    problems += stock['unsupported']
    oracle = ((a.original_root or ROOT) / man['oracle']['path']).read_bytes()
    assert hashlib.sha256(oracle).hexdigest() == man['oracle']['sha256']
    pe = pefile.PE(data=oracle); base = pe.OPTIONAL_HEADER.ImageBase
    cells = {e.rva: pe.get_dword_at_rva(e.rva) - base for b in pe.DIRECTORY_ENTRY_BASERELOC for e in b.entries if e.type == 3}
    data = next(s for s in pe.sections if s.Name.rstrip(b'\0') == b'.data')
    raw_end = data.VirtualAddress + data.SizeOfRawData
    # 2. excluded string contents
    content = []
    for p in man['providers']:
        for x in p.get('unmeasured_definitions', []):
            obj = work / 'objects' / p['source'].replace('/', '_').replace('.', '_') / (Path(p['source']).stem + '.obj')
            coff = ede.COFF(obj); sym = ede.defined_public_data(coff)[x['symbol']]
            sec = coff.sections[sym['section'] - 1]
            nxt = sorted(s['value'] for s in coff.symbols.values() if s['section'] == sym['section'] and s['value'] > sym['value'])
            body = sec['data'][sym['value']:(nxt[0] if nxt else sec['size'])].rstrip(b'\0') + b'\0'
            native = pe.get_data(int(x['rva'], 16), len(body))
            content.append(dict(symbol=x['symbol'], rva=x['rva'], coff_section=sec['name'], bytes=len(body), equal=native == body,
                                native_section='.data (writable, file-backed)'))
            if native != body:
                problems.append({'symbol': x['symbol'], 'kind': 'unmeasured string content differs'})
    # 3. member views
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32); md.detail = True
    asserts, wrong, member_reports = [], None, []
    for f in members:
        mb = f['member']; rva = int(f['rva'], 16); size = f['size']
        owner = next((g for p in man['providers'] if p['source'] == f['provider'] for g in p['fields']
                      if g['symbol'] == f['symbol'] and 'owner_storage' not in g), None)
        ok = owner is not None and int(owner['rva'], 16) == mb['owner_rva'] and owner['size'] == mb['owner_size']
        ok &= rva - mb['owner_rva'] == mb['offset'] and 0 <= mb['offset'] and mb['offset'] + size <= mb['owner_size']
        ok &= raw_end <= rva and not any(pe.get_data(rva, size))
        ident = mb['identity']; ins_bytes = pe.get_data(ident['rva'], ident['size'])
        ins = next(md.disasm(ins_bytes, ident['rva']))
        op = ins.operands[ident['operand']]
        value = (op.mem.disp if op.type == capstone.x86.X86_OP_MEM else op.imm) & 0xffffffff
        inside = [c for c in cells if ident['rva'] <= c < ident['rva'] + ident['size']]
        id_ok = (hashlib.sha256(ins_bytes).hexdigest() == ident['sha256'] and ins.size == ident['size'] and value == base + rva
                 and len(inside) == 1 and cells[inside[0]] == rva)
        t = mb['type']; path = mb['path']
        asserts.append((f, f"(unsigned long)&((({t} *)0)->{path}), (unsigned long)sizeof(((({t} *)0)->{path}))"))
        member_reports.append(dict(rva=f['rva'], path=path, size=size, owner_ok=ok, identity_ok=id_ok,
                                   identity_instruction=f'{ins.mnemonic} {ins.op_str}'))
        if not (ok and id_ok):
            problems.append({'rva': f['rva'], 'kind': 'member view check failed', 'owner_ok': ok, 'identity_ok': id_ok})
    compiles = {}
    if members:
        headers = sorted({f['member']['header'] for f in members})
        inc = ''.join(f'#include "{(ROOT / h).as_posix()}"\n' for h in headers)
        d = work / 'member_probe'; d.mkdir(exist_ok=True); src = d / 'member_probe.c'; obj = d / 'member_probe.obj'
        body = 'unsigned long own8_member_probe[] = {\n' + ',\n'.join(x for _, x in asserts) + '\n};\n'
        src.write_text(inc + body, encoding='utf-8', newline='\n')
        cmd = [str(ede.DEFAULT_TOOLCHAIN / 'bin' / 'cl.exe'), '/nologo', '/c', '/O2', '/Fo' + str(obj), str(src)]
        r = subprocess.run(cmd, cwd=d, env=ede.make_compile_env(ede.DEFAULT_TOOLCHAIN), capture_output=True, text=True)
        compiles['member_probe'] = dict(returncode=r.returncode, log=(r.stdout + r.stderr)[-600:])
        if r.returncode:
            problems.append({'kind': 'member probe failed to compile'})
        else:
            coff = ede.COFF(obj); sym = ede.defined_public_data(coff)['_own8_member_probe']
            sec = coff.sections[sym['section'] - 1]
            if sec['relocations']:
                problems.append({'kind': 'member probe table is not relocation-free constants'})
            values = [int.from_bytes(sec['data'][sym['value'] + 4 * i:sym['value'] + 4 * i + 4], 'little') for i in range(2 * len(asserts))]
            for i, (f, _) in enumerate(asserts):
                off, sz = values[2 * i], values[2 * i + 1]
                want = f['size'] // (f['member'].get('elements') or 1)
                good = off == f['member']['offset'] and sz == want
                rep = next(x for x in member_reports if x['rva'] == f['rva'])
                rep.update(compiled_offset=off, compiled_sizeof=sz, layout_ok=good)
                if not good:
                    problems.append({'rva': f['rva'], 'kind': 'member offset/size differs from compiled layout', 'offset': off, 'sizeof': sz})
            compiles['member_probe']['object_sha256'] = hashlib.sha256(obj.read_bytes()).hexdigest()
    # 4. every plain field address is referenced by at least one original operand (address identity)
    ops = json.loads((ROOT / 'evidence/own8_owner/operands.json').read_bytes())
    targets = {int(t, 16) for t in ops['targets']}
    unreferenced = [f['symbol'] for p in man['providers'] for f in p['fields'] if int(f['rva'], 16) not in targets
                    and 'owner_storage' not in f]
    report = dict(schema=1, result='PASS' if not problems else 'MISMATCH',
                  manifest=dict(path=str(a.manifest), sha256=hashlib.sha256(a.manifest.read_bytes()).hexdigest()),
                  verifier=dict(path='evidence/own8_owner/verify_manifest.py', sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),
                  stock=dict(result=stock['result'], report=str(work / 'stock_report.json'), toolchain=stock['toolchain']['id'],
                             providers=[dict(source=p['source'], source_sha256=p['source_sha256'], object_sha256=p['object_sha256'],
                                             fields={x['status'] for x in p['fields']} and sorted({x['status'] for x in p['fields']}),
                                             field_count=len(p['fields'])) for p in stock['providers']],
                             mismatches_accepted_as_declared_exclusions=[m for m in stock['mismatches'] if m not in problems]),
                  excluded_content=content, member_views=member_reports, member_compiles=compiles,
                  plain_fields_without_original_operand=unreferenced, problems=problems,
                  compiler_calls=len(stock['providers']) + len(compiles),
                  scope='Data-provider measurement and address identity only; no function, TU, allocation-extent, grouping or acceptance claim.')
    out.write_text(json.dumps(report, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(dict(result=report['result'], problems=len(problems), members=len(member_reports), unreferenced=unreferenced,
                          compiler_calls=report['compiler_calls'])))
    return 0 if not problems else 1


if __name__ == '__main__':
    raise SystemExit(main())
