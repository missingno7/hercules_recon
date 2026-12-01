"""ENG3 per-module source selection and dependency link; no matching acceptance."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from env import ROOT
from coff import COFF
import match
from refinery_forms import function_text, replace_function
from title_behavioral import context_files


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(value, indent=2) + '\n').encode())


def project(text, source, selection):
    for entry in selection.get('omit_functions', {}).get(source, []):
        name = entry['function']
        body = function_text(text, name)
        text = replace_function(text, name, body[:body.index('{')].rstrip() + ';')
    for change in selection.get('source_adaptations', {}).get(source, []):
        if text.count(change['before']) != change.get('count', 1):
            raise ValueError('Stale source adaptation: ' + source)
        text = text.replace(change['before'], change['after'])
    aliases = selection.get('symbol_aliases', {})
    text = re.sub(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\b[A-Za-z_]\w*\b',
                  lambda m: aliases.get(m[0], {}).get('provider',m[0]), text)
    return text


def scan(compiled, directory):
    definitions, references = defaultdict(list), defaultdict(list)
    for unit in compiled:
        coff = COFF(directory / unit['object'])
        public = {s['name']: s for s in coff.symbols.values() if s['storage'] in (2,105)}
        for name, sym in public.items():
            if sym['section'] > 0 or (sym['section'] == 0 and sym['value']):
                definitions[name].append(dict(unit=unit['source'],
                    kind='function' if sym['type'] & 0x20 else 'data'))
        uses = defaultdict(Counter)
        for sec in coff.sections:
            for rel in sec['relocations']:
                if rel['symbol'] not in public:
                    continue
                offset = rel['offset']
                branch = bool(rel['type'] == 20 and offset > 0 and sec['flags'] & 0x20
                              and sec['data'][offset-1] in (0xe8,0xe9))
                uses[rel['symbol']][(sec['name'],branch)] += 1
        for name, groups in uses.items():
            references[name].append(dict(unit=unit['source'],
                kind='function' if public[name]['type'] & 0x20 else 'untyped_external',
                relocations=[dict(section=s,direct_branch=b,count=c) for (s,b),c in sorted(groups.items())]))
    return definitions, references


def build(output, config, plan_file, original_root):
    output = output.resolve()
    if not output.is_relative_to(ROOT / 'work'):
        raise ValueError('Build receipts belong under work/')
    selection_raw, plan_raw = config.read_bytes(), plan_file.read_bytes()
    selection, plan = json.loads(selection_raw), json.loads(plan_raw)
    if selection['objects'] != plan['objects'] or plan['module'] != 'ENG3.DLL':
        raise ValueError('Selection/link plan disagreement')
    target = original_root / plan['target']
    if match.digest(target.read_bytes()) != plan['target_sha256']:
        raise ValueError('Native image identity changed')
    toolchain = match.DEFAULT_TOOLCHAIN
    if match.verify_toolchain(toolchain) != plan['toolchain']:
        raise ValueError('Toolchain identity changed')
    libraries = []
    for lib in plan['libraries']:
        path = toolchain / lib['path']
        if match.digest(path.read_bytes()) != lib['sha256']:
            raise ValueError('Library identity changed')
        libraries.append(str(path))
    inputs = {p: p.read_bytes() for unit in selection['objects']
              for p in context_files(ROOT / unit['source'])}
    state_raw = (ROOT / 'recovery.json').read_bytes()
    rows = [r for r in json.loads(state_raw)['functions'] if r['target'].endswith('ENG3.DLL')]
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='eng3-source-', dir=output) as temp:
        scratch = Path(temp)
        (scratch / 'sources').mkdir()
        (scratch / 'objects').mkdir()
        (scratch / 'tmp').mkdir()
        (scratch / 'toolchains').mkdir()
        shutil.copyfile(ROOT / 'toolchains/manifest.json', scratch / 'toolchains/manifest.json')
        match.ROOT = scratch
        os.environ.update(TEMP=str(scratch / 'tmp'), TMP=str(scratch / 'tmp'))
        os.environ.setdefault('HERCULES_COMPILE_METRICS_DIR', str(ROOT / 'work/campaign_s/compiler_events'))
        compiled = []
        for i, unit in enumerate(selection['objects']):
            source = unit['source']
            original = ROOT / source
            text = original.read_text()
            projected = project(text, source, selection)
            flags = list(unit['flags'])
            compiler_input = original
            if projected != text:
                compiler_input = scratch / 'sources' / source.replace('/', '__')
                compiler_input.write_bytes(projected.encode())
                flags.append('/I' + str(original.parent))
            try:
                obj, command = match.compile_source(compiler_input, flags)
            except RuntimeError as error:
                log = Path(str(error).split('; see ',1)[1])
                dump(output/'compile_failure.json',dict(source=source,flags=flags,
                    log=log.read_text(errors='replace')))
                raise RuntimeError('Compile failed: '+source+'; see '+str(output/'compile_failure.json')) from error
            name = f'{i:03d}_{original.stem}.obj'
            destination = scratch / 'objects' / name
            shutil.copyfile(obj, destination)
            compiled.append(dict(source=source, flags=unit['flags'], object=name,
                source_sha256=match.digest(inputs[original.resolve()]),
                compiler_input_sha256=match.digest(compiler_input.read_bytes()),
                object_sha256=match.digest(destination.read_bytes())))
            if (i+1) % 25 == 0:
                print(f'Compiled {i+1}/{len(selection["objects"])}', flush=True)
        definitions, references = scan(compiled, scratch / 'objects')
        # A ledger contribution cannot disappear through a stale omission.
        for row in rows:
            providers = [p['unit'] for p in definitions[row['symbol']]]
            if providers != [row['source']]:
                raise ValueError('Ledger provider selection defect: ' + row['id'] + ': ' + str(providers))
        env = {k:v for k,v in os.environ.items() if k.upper() not in ('CL','_CL_','LINK','_LINK_','LIB','INCLUDE')}
        env.update(PATH=str(toolchain / 'bin') + os.pathsep + env.get('PATH',''), LIB=str(toolchain / 'lib'))
        args = ['/nologo', *plan['link_flags'], '/OUT:ENG3.DLL', '/MAP:ENG3.map',
                *['objects\\'+u['object'] for u in compiled], *libraries]
        (scratch / 'link.rsp').write_text('\n'.join('"'+a+'"' if ' ' in a else a for a in args)+'\n')
        p = subprocess.run([str(toolchain/'bin/link.exe'),'@link.rsp'],cwd=scratch,env=env,
                           capture_output=True,text=True,timeout=60)
        log = p.stdout + p.stderr
        missing = sorted(set(re.findall(r'unresolved external symbol (\S+)',log)))
        duplicates = sorted(set(re.findall(r'LNK2005: (\S+) already defined',log)))
        unresolved = []
        for name in missing:
            refs = references[name]
            kind = ('function' if any(r['kind']=='function' or any(x['direct_branch'] for x in r['relocations'])
                                      for r in refs) else 'data')
            unresolved.append(dict(symbol=name,kind=kind,referencing_units=refs))
        report = dict(scope='Source selection and dependency diagnostic only; no matching or runtime claim.',
            target=plan['target'],target_sha256=plan['target_sha256'],toolchain=plan['toolchain'],
            recovery_sha256=match.digest(state_raw),selection_sha256=match.digest(selection_raw),
            link_plan_sha256=match.digest(plan_raw), compiled_units=compiled, compile_calls=len(compiled),
            source_and_header_sha256={p.relative_to(ROOT).as_posix():match.digest(v) for p,v in inputs.items()},
            link_exit_code=p.returncode,image_created=(scratch/'ENG3.DLL').exists(),link_attempts=1,
            link_arguments=args,link_log=log,unresolved=unresolved,unresolved_count=len(missing),
            duplicate_count=len(duplicates),duplicates=duplicates,definitions=definitions)
        # A caller may retain this run's objects briefly for peer comparison.
        # The default build keeps only its compact receipt.
        if os.environ.get('HERCULES_ENG3_PEER_OBJECTS'):
            peer = Path(os.environ['HERCULES_ENG3_PEER_OBJECTS']).resolve()
            if not peer.is_relative_to(output):
                raise ValueError('Peer objects must remain under this build output')
            peer.mkdir(parents=True,exist_ok=True)
            for u in compiled:
                shutil.copyfile(scratch/'objects'/u['object'],peer/u['object'])
        for path, data in inputs.items():
            if path.read_bytes() != data:
                raise ValueError('Input changed during build: ' + str(path))
        if config.read_bytes()!=selection_raw or plan_file.read_bytes()!=plan_raw or (ROOT/'recovery.json').read_bytes()!=state_raw:
            raise ValueError('Build metadata changed during build')
        dump(output / 'report.json',report)
        match.ROOT = ROOT
        print(f'LINK {p.returncode}: {len(missing)} unresolved; {len(duplicates)} duplicate functions')
        return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'work/eng3_source')
    parser.add_argument('--config',type=Path,default=ROOT/'config/eng3/sources.json')
    parser.add_argument('--plan',type=Path,default=ROOT/'config/eng3/link_plan.json')
    parser.add_argument('--original-root',type=Path,default=ROOT)
    a = parser.parse_args()
    build(a.output,a.config,a.plan,a.original_root)
