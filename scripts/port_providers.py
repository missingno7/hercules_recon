"""Read-only actual port provider/source-body provenance gate.

This checks configured MSVC COFF providers and source projections, not original
bytes, semantics, or recovery acceptance. No compiler or oracle is executed.
"""
from __future__ import annotations

import ast
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import time
import xml.etree.ElementTree as ET

from coff import COFF

PROJECTS = {'eng1': ('hercules_eng1_objects',), 'eng3': ('hercules_eng3_sweep_objects',),
            'title': ('hercules_title', 'hercules_smoke_title'),
            'exe': ('hercules_title_host_services', 'hercules_game_smoke')}
MAPS = {'eng1': ('{configuration}/hercules_eng1_diagnostic.map',),
        'eng3': ('{configuration}/hercules_eng3_diagnostic.map',),
        'title': ('smoke/{configuration}/title.map',),
        'exe': ('smoke/{configuration}/hercules_game_smoke.map',)}
LEX = re.compile(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|'
                 r'[A-Za-z_]\w*|0[xX][\da-fA-F]+[uUlL]*|\d+[uUlL]*|##|<<=|>>=|->|\+\+|--|'
                 r'==|!=|<=|>=|&&|\|\||<<|>>|\+=|-=|\*=|/=|&=|\|=|\^=|\S')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tokens(text):
    return [m[0] for m in LEX.finditer(text) if not m[0].startswith(('//', '/*'))]


def token_hash(value):
    return hashlib.sha256(json.dumps(value, separators=(',', ':')).encode()).hexdigest()


def rule_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def relative(path, root):
    try:
        return Path(path).resolve().relative_to(root).as_posix()
    except ValueError:
        return str(Path(path).resolve())


def number(value):
    return int(value, 0) if isinstance(value, str) else value


def resolve(symbol, aliases):
    prefix = '_' if symbol.startswith('_') else ''
    name = symbol[1:] if prefix else symbol
    chain = [name]
    while name in aliases:
        if aliases[name] == name:
            break
        name = aliases[name]
        if name in chain:
            raise ValueError('macro alias cycle: ' + ' -> '.join(chain + [name]))
        chain.append(name)
    return prefix + name, chain


def origin(path, text, root):
    match = re.search(r'^\s*#line\s+\d+\s+"([^"\n]+)"', text, re.M)
    return relative(match[1] if match else path, root)


def condition(text, macros):
    """Narrow C integer conditional evaluator; unsupported syntax fails closed."""
    def defined(match):
        return '1' if (match[1] or match[2]) in macros else '0'
    text = re.sub(r'defined\s*(?:\(\s*(\w+)\s*\)|(\w+))', defined, text)
    for _ in range(12):
        replaced = re.sub(r'\b[A-Za-z_]\w*\b', lambda m:
            '(' + macros[m[0]][1] + ')' if m[0] in macros and macros[m[0]][0] is None
            and re.fullmatch(r'[\s\dxa-fA-FuUlL()+*/%<>=!&|^~.\-]+', macros[m[0]][1]) else '0', text)
        if replaced == text:
            break
        text = replaced
    text = re.sub(r'(?<=\d)[uUlL]+\b', '', text)
    text = text.replace('&&', ' and ').replace('||', ' or ')
    text = re.sub(r'!(?!=)', ' not ', text).strip()
    tree = ast.parse(text, mode='eval')
    allowed = (ast.Expression, ast.Constant, ast.UnaryOp, ast.BinOp, ast.BoolOp,
               ast.Compare, ast.And, ast.Or, ast.Not, ast.Invert, ast.USub, ast.UAdd,
               ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.LShift,
               ast.RShift, ast.BitAnd, ast.BitOr, ast.BitXor, ast.Eq, ast.NotEq,
               ast.Lt, ast.LtE, ast.Gt, ast.GtE)
    if any(not isinstance(node, allowed) for node in ast.walk(tree)):
        raise ValueError('unsupported conditional: ' + text)
    return bool(eval(compile(tree, '<port conditional>', 'eval'), {'__builtins__': {}}, {}))


class Context:
    """Local include/conditional inventory, intentionally not a C compiler."""
    def __init__(self, root, definitions=None, includes=()):
        self.root = root
        self.macros = {k: (None, v) for k, v in (definitions or {}).items()}
        self.includes = list(includes)
        self.files = []
        self.dependencies = {}
        self.errors = []
        self.visiting = set()

    def include(self, name, parent):
        name = name.strip()
        if name in self.macros and self.macros[name][0] is None:
            name = self.macros[name][1]
        if not (name.startswith('"') and name.endswith('"')):
            return None  # external system declarations supply no game body
        name = name[1:-1].replace('\\', '/')
        for directory in (parent, *self.includes):
            path = (directory / name).resolve()
            if path.is_file() and path.is_relative_to(self.root):
                return path
        return None

    def read(self, path):
        path = Path(path).resolve()
        if path in self.visiting:
            return
        self.visiting.add(path)
        raw = path.read_text(encoding='utf-8-sig', errors='strict')
        self.dependencies[path] = sha(path)
        text = re.sub(r'\\\r?\n', '', raw)
        # A comment containing a directive cannot create a preprocessor branch.
        text = re.sub(r'/\*[\s\S]*?\*/|//[^\n]*', lambda m:
                      ''.join('\n' if c == '\n' else ' ' for c in m[0]), text)
        stack, active, body, scopes = [], True, [], []
        for line in text.splitlines(keepends=True):
            directive = re.match(r'^\s*#\s*(\w+)\b(.*)', line)
            if not directive:
                if active:
                    line_tokens = tokens(line)
                    body.extend(line_tokens)
                    scopes.extend([self.macros] * len(line_tokens))
                continue
            op, rest = directive[1], directive[2].strip()
            try:
                if op in ('if', 'ifdef', 'ifndef'):
                    value = (rest in self.macros if op == 'ifdef' else rest not in self.macros
                             if op == 'ifndef' else condition(rest, self.macros)) if active else False
                    stack.append((active, value))
                    active = active and value
                elif op == 'elif':
                    parent, taken = stack[-1]
                    value = condition(rest, self.macros) if parent and not taken else False
                    active = parent and not taken and value
                    stack[-1] = parent, taken or value
                elif op == 'else':
                    parent, taken = stack[-1]
                    active = parent and not taken
                    stack[-1] = parent, True
                elif op == 'endif':
                    active = stack.pop()[0]
                elif active and op == 'define':
                    match = re.match(r'(\w+)(\(([^)]*)\))?(?:\s+(.*))?$', rest)
                    if match:
                        params = [x.strip() for x in match[3].split(',')] if match[2] else None
                        if params == ['']:
                            params = []
                        self.macros = {**self.macros, match[1]: (params, match[4] or '')}
                elif active and op == 'undef':
                    self.macros = {k:v for k,v in self.macros.items() if k != rest}
                elif active and op == 'include':
                    included = self.include(rest, path.parent)
                    if included:
                        self.read(included)
                elif active and op == 'error':
                    self.errors.append(f'{path}: #error {rest}')
            except (ValueError, SyntaxError, IndexError, ZeroDivisionError) as error:
                self.errors.append(f'{path}: {op} {rest}: {error}')
        if stack:
            self.errors.append(f'{path}: unterminated conditional')
        self.files.append(dict(path=path, origin=origin(path, raw, self.root), tokens=body, scopes=scopes))
        self.visiting.remove(path)


def expand_objects(body, macros, disabled=frozenset()):
    out = []
    for value in body:
        macro = macros.get(value)
        if macro and macro[0] is None and value not in disabled:
            out.extend(expand_objects(tokens(macro[1]), macros, disabled | {value}))
        else:
            out.append(value)
    return out


def function_span(values, name):
    for i, value in enumerate(values[:-1]):
        if value != name or values[i + 1] != '(':
            continue
        end, depth = i + 2, 1
        while end < len(values) and depth:
            depth += (values[end] == '(') - (values[end] == ')')
            end += 1
        if end >= len(values) or values[end] != '{':
            continue
        opening, depth = end, 1
        end += 1
        while end < len(values) and depth:
            depth += (values[end] == '{') - (values[end] == '}')
            end += 1
        if depth:
            raise ValueError('unbalanced body: ' + name)
        return opening, end
    return None


def function_body(values, name):
    span = function_span(values, name)
    return values[span[0]:span[1]] if span else None


def factory_bodies(values, macros):
    """Expand bounded function-definition factories, retaining core body tokens."""
    for i, value in enumerate(values[:-1]):
        macro = macros.get(value)
        if not macro or macro[0] is None or '{' not in tokens(macro[1]) or values[i + 1] != '(':
            continue
        arguments, current, depth, end = [], [], 1, i + 2
        while end < len(values) and depth:
            item = values[end]
            if item == ',' and depth == 1:
                arguments.append(current); current = []
            elif item == ')' and depth == 1:
                arguments.append(current); depth = 0
            else:
                depth += (item == '(') - (item == ')')
                current.append(item)
            end += 1
        if len(arguments) != len(macro[0]):
            continue
        mapping = dict(zip(macro[0], arguments))
        result = [part for item in tokens(macro[1]) for part in mapping.get(item, [item])]
        while '##' in result:
            pos = result.index('##')
            if pos == 0 or pos + 1 == len(result):
                break
            result[pos - 1:pos + 2] = [''.join(result[pos - 1:pos + 2:2])]
        yield result


def find_body(context, names):
    found = []
    for file in context.files:
        alternatives = [(file['tokens'], None)]
        # Factories contain definitions only; expansion is tied to the macro
        # environment at its invocation, not later preprocessor declarations.
        for i, value in enumerate(file['tokens']):
            if (value in file['scopes'][i] and file['scopes'][i][value][0] is not None
                    and '{' in tokens(file['scopes'][i][value][1])):
                alternatives.extend((value_, file['scopes'][i]) for value_ in
                                    factory_bodies(file['tokens'][i:], {value:file['scopes'][i][value]}))
        for values, factory_scope in alternatives:
            for name in names:
                span = function_span(values, name)
                if span is not None:
                    first, end = span
                    scope = dict(factory_scope or file['scopes'][first])
                    if not factory_scope:
                        # A local #define/#undef is supported when every use of
                        # that identifier sees one definition. Rebindings across
                        # uses fail closed instead of applying the final macro.
                        used = defaultdict(list)
                        for item, environment in zip(values[first:end], file['scopes'][first:end]):
                            used[item].append(environment.get(item))
                        for item, variants in used.items():
                            if any(value != variants[0] for value in variants):
                                raise ValueError('macro binding changes across body uses: ' + item)
                            if variants[0] is not None:
                                scope[item] = variants[0]
                    found.append((file, name, values[first:end], scope))
    # A macro factory can yield the same selected body through duplicate names.
    unique = {(str(file['path']), name, tuple(body)): (file, name, body, scope)
              for file, name, body, scope in found}
    if len(unique) != 1:
        raise ValueError(f'expected one source body for {sorted(names)}, found {len(unique)}')
    return next(iter(unique.values()))


def project_settings(path, configuration):
    tree = ET.parse(path)
    sources, common = [], defaultdict(list)
    def enabled(entry):
        condition_ = entry.attrib.get('Condition', '')
        return not condition_ or configuration + '|' in condition_
    for group in tree.getroot():
        tag = group.tag.rsplit('}', 1)[-1]
        if tag == 'ItemDefinitionGroup' and enabled(group):
            for compile_ in group:
                if compile_.tag.endswith('}ClCompile'):
                    for child in compile_:
                        if child.text:
                            common[child.tag.rsplit('}', 1)[-1]].append(child.text)
        if tag == 'ItemGroup':
            for entry in group:
                if entry.tag.endswith('}ClCompile') and 'Include' in entry.attrib and enabled(entry):
                    local = {k:list(v) for k,v in common.items()}
                    for child in entry:
                        if enabled(child) and child.text:
                            local.setdefault(child.tag.rsplit('}', 1)[-1], []).append(child.text)
                    if any(value.lower() == 'true' for value in local.get('ExcludedFromBuild', [])):
                        continue
                    sources.append((Path(entry.attrib['Include']), local))
    return sources


def settings_values(settings, key):
    return [x.strip() for value in settings.get(key, []) for x in value.split(';')
            if x.strip() and not x.strip().startswith('%(')]


def project_context(root, source, settings, canonical=False, canonical_flags=(), documented_aliases=None):
    compiler_version = settings.get('_compiler_version', ['1944'])[0]
    definitions = {'_MSC_VER': compiler_version, '_WIN32': '1', '_M_IX86': '600', '__STDC__': '1'}
    if source.suffix == '.cpp':
        definitions['__cplusplus'] = '199711L'
    for definition in settings_values(settings, 'PreprocessorDefinitions'):
        key, _, value = definition.partition('=')
        if key in ('_MSC_VER', 'HERC_VC5'):
            raise ValueError('unreviewed compiler compatibility switch: ' + definition)
        if canonical and (key.startswith('HERC') or key == 'ENGINE3'):
            continue
        definitions[key] = value.replace('\\"', '"') or '1'
    if canonical:
        for flag in canonical_flags:
            if flag.startswith('/D'):
                key, _, value = flag[2:].partition('=')
                definitions[key] = value or '1'
        definitions.update(documented_aliases or {})
    includes = [Path(p.replace('\\', '/')) for p in settings_values(settings, 'AdditionalIncludeDirectories')
                if '$(' not in p]
    context = Context(root, definitions, includes)
    if not canonical:
        for path in settings_values(settings, 'ForcedIncludeFiles'):
            file = Path(path.replace('\\', '/'))
            if file.is_file() and file.resolve().is_relative_to(root):
                context.read(file)
            else:
                context.errors.append('unavailable/unreviewed forced include: ' + str(file))
    context.read(source)
    if context.macros.get('_MSC_VER') != (None, compiler_version) or context.macros.get('HERC_VC5', (None, '0'))[1] not in ('0', ''):
        context.errors.append('unreviewed modern compiler/HERC_VC5 macro override')
    return context


def map_publics(build, module, configuration, root, host_profile='game-smoke'):
    files, public = [], defaultdict(list)
    patterns = MAPS[module]
    if host_profile == 'title-host' and module in ('exe', 'title'):
        patterns = ('{configuration}/hercules_title_host.map',)
    for pattern in patterns:
        for path in build.glob(pattern.format(configuration=configuration)):
            files.append(dict(path=relative(path, root), sha256=sha(path)))
            for line in path.read_text(errors='replace').splitlines():
                match = re.match(r'\s*[\dA-Fa-f]{4}:[\dA-Fa-f]{8}\s+(\S+)\s+[\dA-Fa-f]{8}\s+(?:f\s+)?(?:i\s+)?(\S+)', line)
                if match:
                    public[match[1]].append(match[2])
    return files, public


def map_select(candidates, public, maps_present):
    if not maps_present:
        return candidates
    selected = []
    for item in candidates:
        for linked in public.get(item['symbol'], []):
            archive, _, object_name = linked.rpartition(':')
            if Path(object_name).name.lower() != Path(item.get('linked_object', item['object'])).name.lower():
                continue
            if archive and Path(archive).stem.lower() != item.get('linked_archive', item['project']).lower():
                continue
            selected.append(item); break
    return selected


def identity_names(row, rows, selection, aliases):
    """Use every documented identity, so distinct same-entry providers cannot hide."""
    rva = number(row['rva'])
    names = {r['symbol'] for r in rows if number(r['rva']) == rva}
    names.update(entry['symbol'] for entry in selection.get('functions', [])
                 if entry.get('rva') is not None and number(entry['rva']) == rva)
    for old, binding in selection.get('symbol_aliases', {}).items():
        value = binding.get('original_rva', binding.get('native_rva'))
        if value is not None and number(value) == rva:
            names.add('_' + old)
    for source, unit in selection.get('shared_function_projections', {}).items():
        for entry in unit.get('functions', []):
            if entry['id'] == row['id']:
                if source != row['source']:
                    raise ValueError('shared projection donor differs from ledger: ' + row['id'])
                names.add('_' + entry['provider'])
    return {resolve(name, aliases)[0] for name in names}


def body_check(root, row, provider, selection, aliases, exceptions, cache):
    source = root / row['source']
    actual = provider['_context']
    key = (str(source), tuple(row.get('flags', [])), json.dumps(provider['_settings'], sort_keys=True),
           json.dumps(aliases, sort_keys=True))
    if key not in cache:
        cache[key] = project_context(root, source, provider['_settings'], canonical=True,
                                     canonical_flags=row.get('flags', []), documented_aliases=aliases)
    canonical = cache[key]
    name = row['symbol'].removeprefix('_')
    _, _, expected, canonical_macros = find_body(canonical, {name})
    original_body = list(expected)
    actual_names = {symbol.removeprefix('_') for symbol in provider.get('symbols', [provider['symbol']])} | {name}
    actual_names.update(k for k in actual.macros if resolve('_' + k, aliases)[0] == provider['symbol'])
    file, actual_name, observed, actual_macros = find_body(actual, actual_names)
    if file['origin'] != row['source']:
        return dict(result='source_mismatch', actual_source=file['origin'], body_file=relative(file['path'], root))
    permitted = dict(aliases)
    shared = selection.get('shared_function_projections', {}).get(row['source'], {})
    for old, binding in shared.get('code_bindings', {}).items():
        if old in expected and number(row.get('link_symbols', {}).get('_' + old, -1)) != number(binding['rva']):
            raise ValueError('shared call binding differs from row: ' + old)
        permitted[old] = binding['provider']
    for entry in shared.get('functions', []):
        donor = next((r for r in exceptions['_ledger'] if r['id'] == entry['id']), None)
        if not donor or donor['source'] != row['source']:
            raise ValueError('shared function projection has no exact ledger donor')
        permitted[donor['symbol'].removeprefix('_')] = entry['provider']
    identities = exceptions.get('_code_identities', {})
    calls = {value for i,value in enumerate(original_body[:-1]) if original_body[i + 1] == '('}
    for old in calls & permitted.keys():
        target = resolve(old, permitted)[0]
        before = set(identities.get(old, ()))
        recorded = row.get('link_symbols', {}).get('_' + old)
        if recorded is not None and row['status'] != 'RECONSTRUCTED' and number(recorded) in exceptions.get('_code_rvas', set()):
            before.add(number(recorded))
        after = set(identities.get(target, ()))
        if before and after and not before & after:
            raise ValueError(f'code alias changes recorded entry: {old} -> {target}')
    expected_macros = dict(canonical_macros)
    applied = []
    for rule in exceptions.get('rules', []):
        if row['id'] not in rule.get('ids', []):
            continue
        if rule.get('host_profiles') and provider.get('_host_profile') not in rule['host_profiles']:
            continue
        if rule.get('when_macro'):
            condition = rule['when_macro']
            if actual_macros.get(condition['name']) != (None, condition['replacement']):
                continue
        if not rule.get('reason'):
            raise ValueError('exception has no reviewed reason')
        for pinned, digest in rule.get('pins', {}).items():
            if sha(root / pinned) != digest:
                raise ValueError('reviewed rule context hash drift: ' + pinned)
        kind = rule['kind']
        if kind == 'adaptation':
            adaptation = next((a for a in selection.get('source_adaptations', {}).get(row['source'], [])
                               if rule_hash(a) == rule['rule_sha256']), None)
            if adaptation is None:
                raise ValueError('reviewed adaptation hash drift')
            before, after = tokens(adaptation['before']), tokens(adaptation['after'])
        elif kind == 'body_transform':
            before, after = tokens(rule['before']), tokens(rule['after'])
        elif kind == 'macro':
            header = root / rule['header']
            if sha(header) != rule['header_sha256']:
                raise ValueError('reviewed macro header hash drift')
            macro = actual_macros.get(rule['name'])
            if not macro or token_hash(tokens(macro[1])) != rule['replacement_sha256']:
                raise ValueError('reviewed macro replacement drift: ' + rule['name'])
            expected_macros[rule['name']] = macro
            applied.append(rule.get('name')); continue
        elif kind == 'adapter_alias':
            if rule.get('generator') and sha(root / rule['generator']) != rule['generator_sha256']:
                raise ValueError('reviewed edge adapter generator hash drift')
            old, new = rule['before'], rule['after']
            if old not in actual_macros:
                # The adapter is not active in this build profile (e.g. the
                # probe-only scene archive certificate in an ordinary build):
                # the provider is then checked against the unadapted body.
                continue
            if actual_macros.get(old) != (None, new):
                raise ValueError('reviewed edge adapter binding drift: ' + old)
            expected_macros[old] = (None, new)
            applied.append(old + ' -> ' + new); continue
        else:
            raise ValueError('unknown exception kind: ' + kind)
        hits = 0
        for i in range(len(expected) - len(before), -1, -1):
            if expected[i:i + len(before)] == before:
                expected[i:i + len(before)] = after; hits += 1
        if not hits:
            raise ValueError('reviewed body rule no longer applies')
        applied.append(rule.get('rule_sha256', rule.get('before')))
    def bound(values):
        return [resolve(value, permitted)[0] if re.fullmatch(r'[A-Za-z_]\w*', value) else value for value in values]
    # Documented aliases apply on both sides; a changed arbitrary actual macro
    # remains visible through actual-only expansion, rather than #line trust.
    expected = bound(expand_objects(expected, expected_macros))
    observed = bound(expand_objects(observed, actual_macros))
    macro_differences = []
    used, pending = set(), list(set(expected) | set(observed))
    while pending:
        token = pending.pop()
        if token in used:
            continue
        used.add(token)
        left, right = expected_macros.get(token), actual_macros.get(token)
        if (left and left[0] is not None or right and right[0] is not None) and left != right:
            macro_differences.append(token)
        # A forced macro hidden inside an otherwise unchanged function macro
        # must remain observable too; no full C macro evaluator is required.
        for macro in (left, right):
            if macro:
                pending.extend(value for value in tokens(macro[1]) if value not in (macro[0] or []) and
                               (value in expected_macros or value in actual_macros))
    errors = canonical.errors + actual.errors
    return dict(result='body_equal' if expected == observed and not macro_differences and not errors else 'body_mismatch',
        body_file=relative(file['path'], root), actual_source=file['origin'], actual_function=actual_name,
        canonical_body_tokens_sha256=token_hash(expected), actual_body_tokens_sha256=token_hash(observed),
        documented_rules=applied, changed_function_macros=macro_differences, context_errors=errors,
        canonical_tokens=len(expected), actual_tokens=len(observed))


def audit(root, build, state, configuration='RelWithDebInfo', exceptions_path=None, host_profile=None):
    started = time.perf_counter()
    root, build = Path(root).resolve(), Path(build).resolve()
    exception_file = exceptions_path or root / 'config/port_provider_exceptions.json'
    exceptions = json.loads(exception_file.read_bytes()) if exception_file.is_file() else {'schema': 1, 'rules': []}
    exceptions['rules'] = (exceptions.get('rules', []) + exceptions.get('projection_rules', []) +
                           exceptions.get('platform_edges', []) + exceptions.get('body_exceptions', []))
    exceptions['_ledger'] = state['functions']
    report = dict(schema=1, scope='Actual configured MSVC COFF/link-map provider and source-body provenance only; no compilation, original execution, semantic equivalence, or matching acceptance.',
                  build=str(build), configuration=configuration, compiler_calls=0,
                  recovery_sha256=sha(root / 'recovery.json'), tool_sha256=sha(__file__),
                  rows=[], modules={}, inputs={}, errors=[])
    def remember(path, digest):
        key = relative(path, root)
        if key in report['inputs'] and report['inputs'][key] != digest:
            report['errors'].append(dict(reason='input changed during provider audit', path=key))
        report['inputs'].setdefault(key, digest)
    if exception_file.is_file():
        report['inputs'][relative(exception_file, root)] = sha(exception_file)
    cache = {}
    compiler_version = '1944'
    for metadata in sorted((build / 'CMakeFiles').glob('*/CMakeCCompiler.cmake')):
        match = re.search(r'set\(CMAKE_C_COMPILER_VERSION "(\d+)\.(\d+)[^"]*"\)', metadata.read_text())
        if match:
            compiler_version = match[1] + match[2].zfill(2)
            report['compiler_metadata'] = dict(path=relative(metadata, root), sha256=sha(metadata), msc_ver=compiler_version)
            break
    def built(project):
        return (build / (project + '.vcxproj')).is_file() and any((build / (project + '.dir') / configuration).glob('*.obj'))
    if host_profile is None:
        host_profile = ('game-smoke' if built('hercules_game_smoke') else
                        'title-host' if built('hercules_title_host') else 'unbuilt')
    report['host_profile'] = host_profile
    projects_by_module = dict(PROJECTS)
    # Enhanced scene probes compile a separate archive so the ordinary engine
    # stays notice-free. Follow the actual linked archive, not a CMake option
    # or the mere presence of stale enhanced objects. All subsequent member,
    # executable-byte, source-body and ambiguity checks remain identical.
    eng1_projection, eng1_archive = 'eng1-compat', 'hercules_eng1'
    _, eng1_public = map_publics(build, 'eng1', configuration, root, host_profile)
    eng1_archives = {Path(origin.rpartition(':')[0]).stem.lower()
                     for origins in eng1_public.values() for origin in origins if ':' in origin}
    if {'hercules_eng1', 'hercules_eng1_probe_archive'} <= eng1_archives:
        report['errors'].append(dict(module='eng1', reason='mixed ordinary/enhanced linked archives'))
    if 'hercules_eng1_probe_archive' in eng1_archives:
        projects_by_module['eng1'] = ('hercules_eng1_probe_archive_objects',)
        eng1_projection, eng1_archive = 'eng1-overlay', 'hercules_eng1_probe_archive'
    report['eng1_projection'] = eng1_projection
    projects_by_module['exe'] = ('hercules_title_host_services', 'hercules_game_smoke' if host_profile == 'game-smoke' else 'hercules_title_host')
    if host_profile == 'title-host':
        projects_by_module['title'] = ('hercules_title',)
    if any(r['id'].startswith('exe.') for r in state['functions']) and (host_profile == 'unbuilt' or not built(projects_by_module['exe'][-1])):
        report['errors'].append(dict(module='exe', reason='requested host profile has no built compiler objects', host_profile=host_profile))
    for module, projects in projects_by_module.items():
        rows = [r for r in state['functions'] if r['id'].startswith(module + '.')]
        selection_path = root / 'config' / ('pc' if module == 'exe' else module) / 'sources.json'
        selection = json.loads(selection_path.read_bytes()) if selection_path.is_file() else {}
        code_identities = defaultdict(set)
        for item in rows + selection.get('functions', []):
            if item.get('symbol') and item.get('rva') is not None:
                code_identities[item['symbol'].removeprefix('_')].add(number(item['rva']))
        for old, binding in selection.get('symbol_aliases', {}).items():
            address = binding.get('original_rva', binding.get('native_rva'))
            if address is not None and not old.startswith('g_'):
                code_identities[old].add(number(address))
        exceptions['_code_identities'] = code_identities
        exceptions['_code_rvas'] = {value for values in code_identities.values() for value in values}
        if selection_path.is_file():
            report['inputs'][relative(selection_path, root)] = sha(selection_path)
        aliases = {old: value['provider'] for old, value in selection.get('symbol_aliases', {}).items()}
        aliasfile = build / {'eng1': eng1_projection, 'eng3': 'eng3-sweep'}.get(module, '') / 'aliases.h'
        if aliasfile.is_file():
            actual_aliases = dict(re.findall(r'^\s*#define\s+(\w+)\s+(\w+)\s*$', aliasfile.read_text(), re.M))
            # ENG3 reviewed bridge aliases are separate canonical metadata.
            bridge_path = root / 'config' / module / 'section_image_projection.json'
            if bridge_path.is_file():
                bridge = json.loads(bridge_path.read_bytes())
                for old, binding in bridge.get('code_aliases', {}).items():
                    for alias, provider in list(aliases.items()):
                        if provider == old:
                            aliases[alias] = binding['provider']
                    aliases[old] = binding['provider']
                report['inputs'][relative(bridge_path, root)] = sha(bridge_path)
            aliases['title_0c1f0'] = 'PC_DLLEngineMain' if module == 'eng3' else aliases.get('title_0c1f0', 'title_0c1f0')
            aliases = {old:new for old,new in aliases.items() if old != new}
            drift = {old:new for old,new in actual_aliases.items() if aliases.get(old) != new}
            if drift:
                report['errors'].append(dict(module=module, reason='undocumented generated aliases', aliases=drift))
            report['inputs'][relative(aliasfile, root)] = sha(aliasfile)
        definitions = []
        bound_members = {}
        if module in ('eng1', 'eng3'):
            binding_path = build / (eng1_projection if module == 'eng1' else 'eng3-sweep') / 'section-image/section_binding.json'
            if binding_path.is_file():
                binding = json.loads(binding_path.read_bytes())
                report['inputs'][relative(binding_path, root)] = sha(binding_path)
                if not binding.get('bound') or binding.get('errors'):
                    report['errors'].append(dict(module=module, reason='section-image binding incomplete'))
                for i, record in enumerate(binding.get('objects', [])):
                    raw = Path(record['path']).resolve()
                    member = binding_path.parent / f'bound_{i:04d}.obj'
                    if not raw.is_file() or sha(raw) != record['sha256'] or not member.is_file():
                        report['errors'].append(dict(module=module, reason='stale section-image member inputs', object=str(raw)))
                        continue
                    raw_coff, bound_coff = COFF(raw), COFF(member)
                    remember(raw, record['sha256'])
                    remember(member, sha(member))
                    code = lambda coff: [section['data'] for section in coff.sections if section['flags'] & 0x20000000]
                    if code(raw_coff) != code(bound_coff):
                        report['errors'].append(dict(module=module, reason='linked member executable bytes differ from raw object', object=str(raw)))
                        continue
                    bound_members[raw] = dict(linked_object=relative(member, root), linked_object_sha256=sha(member),
                                               linked_archive=eng1_archive if module == 'eng1' else 'hercules_eng3_sweep_archive')
        for project in projects:
            project_file = build / (project + '.vcxproj')
            if not project_file.is_file():
                continue
            report['inputs'][relative(project_file, root)] = sha(project_file)
            for source, settings in project_settings(project_file, configuration):
                settings['_compiler_version'] = [compiler_version]
                obj = build / (project + '.dir') / configuration / (source.stem + '.obj')
                if not source.is_file() or not obj.is_file():
                    continue
                try:
                    context = project_context(root, source, settings)
                    coff = COFF(obj)
                    object_hash, input_hash = sha(obj), sha(source)
                    remember(obj, object_hash)
                    for dependency, hash_ in context.dependencies.items():
                        remember(dependency, hash_)
                    stale = [relative(p, root) for p in context.dependencies if p.stat().st_mtime_ns > obj.stat().st_mtime_ns]
                    for sym in coff.symbols.values():
                        if sym['section'] <= 0 or not sym['type'] & 0x20:
                            continue
                        if not coff.sections[sym['section'] - 1]['flags'] & 0x20000000:
                            continue
                        definitions.append(dict(symbol=sym['name'], section=sym['section'], offset=sym['value'],
                            object=relative(obj, root), object_sha256=object_hash,
                            compiled_input=relative(source, root), compiled_input_sha256=input_hash,
                            source=origin(source, source.read_text(encoding='utf-8-sig'), root), project=project,
                            stale_dependencies=stale, _context=context, _settings=settings,
                            _host_profile=host_profile, **bound_members.get(obj.resolve(), {})))
                except (ValueError, UnicodeError, OSError) as error:
                    report['errors'].append(dict(project=project, source=relative(source, root), reason=str(error)))
        index = defaultdict(list)
        for provider in definitions:
            index[provider['symbol']].append(provider)
            local = {k:v[1] for k,v in provider['_context'].macros.items()
                     if v[0] is None and re.fullmatch(r'[A-Za-z_]\w*', v[1]) and k != v[1]}
            for name in local:
                try:
                    if resolve('_' + name, local)[0] == provider['symbol']:
                        index['_' + name].append(provider)
                except ValueError:
                    pass  # A used cycle is still a body or identity failure.
        maps, publics = map_publics(build, module, configuration, root, host_profile)
        for map_ in maps:
            remember(root / map_['path'], map_['sha256'])
        for row in rows:
            out = {k:row[k] for k in ('id', 'status', 'source', 'symbol', 'rva')}
            out['source_sha256'] = sha(root / row['source'])
            remember(root / row['source'], out['source_sha256'])
            recorded_source = row.get('proof', {}).get('source_sha256')
            source_drift = recorded_source is not None and recorded_source != out['source_sha256']
            if source_drift:
                out['recorded_source_pin'] = dict(sha256=recorded_source,
                    classification='historical_reconstructed_diagnostic' if row['status'] == 'RECONSTRUCTED' else 'stale_ledger_source')
            context_drift = [path for path, digest in row.get('proof', {}).get('context_sha256', {}).items()
                             if not Path(path).is_absolute() and (root / path).is_file() and sha(root / path) != digest]
            if context_drift:
                out['recorded_context_drift'] = context_drift
            try:
                names = identity_names(row, rows, selection, aliases)
                # Literal local export/OS leaf aliases identify definitions, but
                # body equality and macro-context checks still guard provenance.
                candidates = list({(p['object'],p['symbol']):p for name in names for p in index[name]}.values())
                active = map_select(candidates, publics, bool(maps))
                physical = {}
                for item in active:
                    key = (item['object'], item['section'], item['offset'])
                    if key not in physical:
                        physical[key] = {**item, 'symbols': []}
                    physical[key]['symbols'].append(item['symbol'])
                active = list(physical.values())
                selected_identities = {(p['object'], symbol) for p in active for symbol in p['symbols']}
                out['providers'] = [{k:v for k,v in p.items() if not k.startswith('_')} for p in active]
                out['unselected_definitions'] = [dict(object=p['object'], symbol=p['symbol']) for p in candidates
                                                 if (p['object'],p['symbol']) not in selected_identities]
                if not active:
                    linked_names = sorted(names & publics.keys())
                    project_present = any((build / (project + '.vcxproj')).is_file() for project in projects)
                    out['result'] = 'unaccounted_linked_provider' if linked_names and project_present else 'absent_unselected'
                    if linked_names:
                        out['linked_identities_without_provider'] = linked_names
                elif len(active) > 1:
                    out['result'] = 'ambiguous_provider'
                elif active[0]['stale_dependencies']:
                    out['result'] = 'stale_object'
                elif (source_drift or context_drift) and row['status'] != 'RECONSTRUCTED':
                    out['result'] = 'stale_ledger_source'
                else:
                    check = body_check(root, row, active[0], selection, aliases, exceptions, cache)
                    out['body'] = check
                    out['result'] = 'provider_equal' if check['result'] == 'body_equal' else check['result']
            except (ValueError, OSError, UnicodeError, RecursionError) as error:
                out.update(result='unsupported_provenance', reason=str(error))
            report['rows'].append(out)
        report['modules'][module] = dict(rows=len(rows), definitions=len(definitions), maps=maps,
            status='observed' if definitions else 'module_unbuilt', projects=list(projects))
    for context in cache.values():
        for dependency, digest in context.dependencies.items():
            remember(dependency, digest)
    for path, digest in report['inputs'].items():
        if not (root / path).is_file() or sha(root / path) != digest:
            report['errors'].append(dict(reason='input hash guard failed after provider audit', path=path))
    if sha(root / 'recovery.json') != report['recovery_sha256']:
        report['errors'].append(dict(reason='recovery changed during provider audit'))
    report['counts'] = dict(Counter(r['result'] for r in report['rows']))
    report['failures'] = sum(r['result'] not in ('provider_equal', 'absent_unselected') for r in report['rows']) + len(report['errors'])
    report['passed'] = report['failures'] == 0
    report['runtime_seconds'] = round(time.perf_counter() - started, 3)
    return report
