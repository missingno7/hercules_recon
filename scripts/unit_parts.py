"""Fixture views of reconstructed units: the functions and cells that a former source fragment held.

A differential fixture compiles one function beside modelled neighbours. When a unit reconstruction merges the
fragment that the function lived in, the fixture still names the fragment and gets a generated source with exactly
those definitions, cut out of the canonical units; nothing is retyped here. config/pc/fixture_parts.json maps

    fragment path -> [{"file": canonical source, "functions": [names], "cells": [names]}, ...]

An entry without functions and cells takes the whole file (what is left of a fragment). A path that the table does not
name is an ordinary canonical source. "renamed" in the table maps the name a unit gives a cell to the name that fixtures
know; a generated source keeps the fixture's name with a #define. "literals" maps a string variable that several units
share to the text that the fragments wrote in its place; a generated source that does not define it keeps that text. A part has the language of the unit that holds its
functions, so host_x.cpp becomes a generated host_x.c when a C unit took it over; C code beside C++ code stands in
an extern "C" block. Generated files go to build/unit_parts/; they are inputs of tests, never of
matching, of the port or of a link.
"""
import hashlib
import json
from pathlib import Path
import re

from env import ROOT

TABLE = 'config/pc/fixture_parts.json'
TOKEN = re.compile(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|^[ \t]*#(?:\\\n|[^\n])*|[{};]', re.S | re.M)
LINKAGE = re.compile(r'extern\s*"C"\s*$')
INCLUDE = re.compile(r'^([ \t]*#[ \t]*include[ \t]*)"([^"]+)"', re.M)


def statements(text):
    """[(start, end, head)] of the top-level declarations and definitions; head is the code before a body, if any.

    extern "C" { } is transparent. Comments and preprocessor lines belong to no statement.
    """
    out, start, depth, body = [], None, 0, None

    def begin(position, limit):
        found = re.compile(r'\S').search(text, position, limit)
        return found.start() if found else None

    position = 0
    for token in TOKEN.finditer(text):
        word = token[0]
        if depth == 0 and start is None:
            start = begin(position, token.start())
        if word[0] in '/"\'' or word.lstrip().startswith('#'):
            if depth == 0 and start is None and word[0] in '"\'':
                start = token.start()
            position = token.end()
            continue
        position = token.end()
        if word == '{':
            if depth == 0:
                head = text[start if start is not None else token.start():token.start()]
                if LINKAGE.search(head):
                    start = None
                    continue
                body = head
            depth += 1
        elif word == '}':
            if depth == 0:          # the end of extern "C"
                start = None
                continue
            depth -= 1
            if depth == 0 and body.rstrip().endswith(')') and '=' not in body.split('(')[0]:
                out.append((start, token.end(), body))
                start = body = None
        elif depth == 0:
            if start is not None:
                out.append((start, token.end(), None))
            start = body = None
    if depth:
        raise ValueError('Unbalanced braces')
    return out


def function_name(head):
    """The name of a function definition from the code before its body."""
    return re.search(r'(\w+)\s*\($', head[:_open(head) + 1])[1]


def _open(head):
    """Offset of the parenthesis that opens the parameter list: the partner of the last one."""
    depth = 0
    for index in range(len(head) - 1, -1, -1):
        depth += (head[index] == ')') - (head[index] == '(')
        if head[index] == '(' and depth == 0:
            return index
    raise ValueError('No parameter list: ' + head)


def cell_name(statement):
    """The name of a file-scope variable definition, or None for any other declaration."""
    code = re.sub(r'/\*.*?\*/', ' ', statement, flags=re.S)
    if re.match(r'\s*(?:extern|typedef|static|template)\b', code):
        return None
    left = code.split('=')[0].rstrip(' ;\n')
    if '(' in left or re.match(r'\s*(?:struct|union|class|enum)\b[^{]*(?:\{|$)', left) and not re.search(r'\w\s+\*?\s*\w+\s+\*?\s*\w+(?:\s*\[[^]]*\])*$', left):
        return None
    found = re.search(r'(\w+)\s*(?:\[[^]]*\]\s*)*$', left)
    return found[1] if found and re.search(r'\w[\s*]+' + found[1] + r'\s*(?:\[[^]]*\]\s*)*$', left) else None


def definitions(text):
    """({function: (start, end, head)}, {cell: (start, end)}) of one source text."""
    functions, cells = {}, {}
    for start, end, head in statements(text):
        if head is not None:
            functions[function_name(head)] = start, end, head
        elif cell_name(text[start:end]):
            cells[cell_name(text[start:end])] = start, end
    return functions, cells


def cut(text, functions, cells):
    """The text with only these definitions; other functions become prototypes. Other cells disappear, but one
    that stands above a function was its declaration too, so that one stays declared."""
    have, data = definitions(text)
    missing = (set(functions) - set(have)) | (set(cells) - set(data))
    if missing:
        raise ValueError('The unit does not define ' + ', '.join(sorted(missing)))
    edits = [(start, end, head.rstrip() + ';') for name, (start, end, head) in have.items() if name not in functions]
    last = max((start for start, _, _ in have.values()), default=0)
    edits += [(start, end, 'extern ' + text[start:end].split('=')[0].rstrip(' ;') + ';' if start < last else '')
              for name, (start, end) in data.items() if name not in cells]
    for start, end, new in sorted(edits, reverse=True):
        text = text[:start] + new + text[end:]
    return text


def c_linkage(text):
    """[(start, end)] of the extern "C" { } blocks."""
    out, stack = [], []
    for token in TOKEN.finditer(text):
        if token[0] == '{':
            stack.append(token.end() if LINKAGE.search(text[:token.start()]) else None)
        elif token[0] == '}' and stack:
            start = stack.pop()
            if start is not None:
                out.append((start, token.start()))
    return out


def cells_only(text, cells, wrap):
    """The includes, these variable definitions of a unit, the types they name and the cells their values name."""
    _, data = definitions(text)
    missing = set(cells) - set(data)
    if missing:
        raise ValueError('The unit does not define ' + ', '.join(sorted(missing)))
    lines = re.findall(r'^[ \t]*#[ \t]*include[^\n]*\n', text, re.M)
    body = ''.join(text[start:end] + '\n' for name, (start, end) in data.items() if name in cells)
    types = [text[start:end] + '\n' for start, end, head in statements(text)
             if head is None and re.match(r'typedef\b|(?:struct|union|enum)\s+\w+\s*\{', text[start:end])]
    for declared in reversed(types):        # the types of these cells, and the types those need
        names = set(re.findall(r'(\w+)\s*(?:\[[^]]*\])?\s*;\s*$', declared) + re.findall(r'(?:struct|union|enum)\s+(\w+)\s*\{', declared))
        if names & set(re.findall(r'\w+', body)):
            body = declared + body
    used = set(re.findall(r'\w+', body)) - set(cells)
    body = ''.join(text[start:end] + '\n' for start, end, head in statements(text) if head is None and text[start:end].startswith('extern ')
                   and '(' not in text[start:end] and used & set(re.findall(r'(\w+)\s*(?:\[[^]]*\])?\s*;$', text[start:end]))) + body
    return ''.join(lines) + (wrap % body)


def language(name, items):
    """The suffix of a part: that of the units its code comes from, C++ if one of them is C++; cells only keep the part's own."""
    code = {Path(i['file']).suffix for i in items if 'functions' in i or 'cells' not in i}
    return '.cpp' if '.cpp' in code else '.c' if code else Path(name).suffix


def spell(text, literals):
    """The text with these shared string variables written as literals, unless it defines them."""
    for name, literal in literals.items():
        if re.search(r'\b%s\b' % name, text) and name not in definitions(text)[1]:
            text = re.sub(r'^[ \t]*extern[^;\n]*\b%s\b[^;\n]*;[^\n]*\n' % name, '', text, flags=re.M)
            text = re.sub(r'\b%s\b' % name, lambda _: literal, text)
    return text


def compose(name, items, root, renamed={}, literals={}):
    """The text of one part."""
    cpp, out = language(name, items) == '.cpp', ['/* Generated by scripts/unit_parts.py for a fixture: the definitions of the former %s. */\n' % name]
    for item in items:
        path = root / item['file']
        text = path.read_bytes().decode('utf-8').replace('\r\n', '\n')
        text = INCLUDE.sub(lambda m: m[1] + '"%s"' % (path.parent / m[2]).resolve().as_posix()
                           if (path.parent / m[2]).is_file() else m[0], text)
        foreign = cpp and path.suffix == '.c'
        if 'functions' in item or 'cells' in item:
            functions, cells = item.get('functions', []), item.get('cells', [])
            blocks = c_linkage(text) if cpp and not functions else []
            named = any(a < start < b for a, b in blocks for name, (start, _) in definitions(text)[1].items() if name in cells)
            text = cut(text, functions, cells) if functions else cells_only(text, cells, 'extern "C" {\n%s}\n' if foreign or named else '%s')
        if foreign and ('functions' in item or 'cells' not in item):
            text = 'extern "C" {\n' + text + '}\n'
        out.append(text)
    text = spell(''.join(out), literals)
    used = set(re.findall(r'\w+', text))
    names = ''.join(f'#define {new} {old}\n' for new, old in sorted(renamed.items()) if new in used)
    return text.replace('\n', '\n' + names, 1)


def table(root=ROOT, key='parts'):
    path = root / TABLE
    return json.loads(path.read_text(encoding='utf-8')).get(key, {}) if path.is_file() else {}


def part(name, root=ROOT):
    """The source a fixture compiles for a repository path: the canonical file, or a generated view of the units."""
    items = table(root).get(name)
    if items is None:
        return root / name
    data = compose(name, items, root, table(root, 'renamed'), table(root, 'literals')).encode('utf-8')
    path = root / 'build/unit_parts' / hashlib.sha256(data).hexdigest()[:12] / (Path(name).stem + language(name, items))
    if not path.is_file() or path.read_bytes() != data:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return path
