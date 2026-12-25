"""Materialize the shared entry and the diagnostic ENG3 source selection."""

import argparse
import json
from pathlib import Path
import sys


def write_changed(path, content):
    data = content.encode("utf-8")
    if not path.is_file() or path.read_bytes() != data:
        path.write_bytes(data)


def overlay_paths(manifest, entries, suffixes):
    selected = {}
    for source, file in entries.items():
        key = Path(source)
        if not key.is_relative_to("src/eng3"):
            continue
        candidate = (manifest.parent / file).resolve()
        if (".." in key.parts or key.suffix not in suffixes or
                candidate != manifest.parent / key or not candidate.is_file()):
            raise ValueError(f"invalid ENG3 overlay entry: {source}")
        selected[source] = candidate
    return selected


def main(root, output, probe_overlay=None):
    ledger = json.loads((root / "recovery.json").read_bytes())["functions"]
    config = json.loads((root / "config/eng3/sources.json").read_bytes())
    sources = {row["source"] for row in ledger if row["id"].startswith("eng3.")
               and row["source"].startswith("src/eng3/")}
    # Units that ENG3 shares with the other modules are compiled in ENG3's form.
    shared_units = {row["source"]: row["flags"] for row in ledger if row["id"].startswith("eng3.")
                    and row["source"].startswith("src/shared/") and "/DHERCULES_ENGINE3" in row["flags"]}
    sources.update(row["source"] for row in config["functions"] if row["source"] not in shared_units)
    replacements = {}
    headers = {}
    shared = {}
    if probe_overlay:
        projection = json.loads(probe_overlay.read_bytes())
        replacements = overlay_paths(probe_overlay, projection["files"], {".c", ".cpp"})
        headers = overlay_paths(probe_overlay, projection["headers"], {".h"})
        sources.update(replacements)
        eng3_ledger_sources = {row["source"] for row in ledger if row["id"].startswith("eng3.")}
        for source, unit in projection.get("eng3_shared_units", {}).items():
            path = (probe_overlay.parent / unit["file"]).resolve()
            optimization = unit["optimization"]
            if (source not in eng3_ledger_sources or (root / source).parent == root / "src/eng3" or
                    optimization not in ("/Od", "/O2") or
                    path != probe_overlay.parent / "eng3-shared" / source or not path.is_file()):
                raise ValueError(f"invalid reviewed ENG3 view of shared source {source}")
            shared[path] = (optimization, unit.get("engine3_define", True), (root / source).parent)

    entry = next(row for row in ledger if row["id"] == "eng3.shared_1f830")
    expected = {"_g_257e8": "0x39488", "_g_engine_interface": "0x407a0",
                "_title_05fb0": "0x1abb0", "_title_0c390": "0x1f9c0", "_title_0ca00": "0x1fec0"}
    if entry["link_symbols"] != expected:
        raise ValueError("review the changed shared ENG3 entry bindings")
    owner = root / entry["source"]
    source = owner.read_text(encoding="utf-8")
    begin = source.index("/*@BEGIN_FUNC 0xc1f0 _title_0c1f0*/")
    end = source.index("/*@END_FUNC*/", begin)
    if any(not replacements.get(path, root / path).is_file() or
           not path.startswith("src/eng3/") for path in sources):
        raise ValueError("invalid ENG3 source selection")
    header = """#include "title_engine.h"

/* Original ENG3 0x39488 is the initialized first-use DWORD (value 1).
 * The body and slot wrappers are the shared rows in recovery.json. */
int g_257e8 = 1;
TitleEngineInterface g_engine_interface;
void eng3_1abb0(void);
int title_0c390(int a, int b);
void title_0ca00(void);
#define title_0c1f0 PC_DLLEngineMain
#define title_05fb0 eng3_1abb0
"""
    build_entry = output / "eng3_entry.c"
    output.mkdir(parents=True, exist_ok=True)
    body = header + source[begin:end]
    # The slot wrappers of the same shared unit that ENG3 contains; its other functions belong to TITLE.
    sys.path.insert(0, str(root / "scripts"))
    from refinery_forms import function_text, replace_function

    for row in sorted(ledger, key=lambda row: int(row["rva"], 16)):
        if row["target"] == entry["target"] and row["source"] == entry["source"] and row is not entry:
            body += "\n" + function_text(source, row["symbol"].lstrip("_")) + "\n"
    write_changed(build_entry, body)
    # These four providers are accepted in handlers_121c0.c. The older
    # copies in actor_handlers.c have no separate native entry.
    actor_path = "src/eng3/actor_handlers.c"
    actor_unit = replacements.get(actor_path, root / actor_path)
    actor_source = actor_unit.read_text(encoding="utf-8")
    for symbol in ("init_defaults_13840", "init_flags_12190", "set_field34_121b0", "set_field34_121f0"):
        if not any(row["symbol"] == f"_{symbol}" and row["source"] == "src/eng3/handlers_121c0.c"
                   and row["status"] == "FUNCTION_MATCH" for row in ledger):
            raise ValueError(f"review the selected provider for {symbol}")
        actor_source = replace_function(actor_source, symbol, f"void {symbol}(Actor *o);")
    actor_view = output / actor_unit.name
    write_changed(actor_view, f'#line 1 "{actor_unit.as_posix()}"\n' + actor_source)
    sources.remove(actor_path)
    paths = [build_entry, actor_view]
    dependencies = set(replacements.values()) | set(headers.values())
    replaces_canonical_headers = any((root / source).is_file() for source in headers)
    for source in sorted(sources):
        path = replacements.get(source, root / source)
        if source in replacements or replaces_canonical_headers:
            dependencies.add(path)
            view = output / source.replace("/", "__")
            write_changed(view, f'#line 1 "{path.as_posix()}"\n' + path.read_text(encoding="utf-8"))
            path = view
        paths.append(path)
    paths.extend(shared)
    dependencies.update(shared)
    from eng3_behavioral import project

    views = {}
    for source in sorted(shared_units):
        path = root / source
        dependencies.add(path)
        view = output / source.replace("/", "__")
        write_changed(view, f'#line 1 "{path.as_posix()}"\n' + project(path.read_text(encoding="utf-8"), source, config))
        views[view] = path.parent
        paths.append(view)
    include = ["set(eng3_sources"] + [f'    "{path.as_posix()}"' for path in paths] + [")"]
    for path, (optimization, engine3_define, source_dir) in shared.items():
        definitions = " COMPILE_DEFINITIONS ENGINE3" if engine3_define else ""
        include.append(f'set_source_files_properties("{path.as_posix()}" PROPERTIES '
                       f'COMPILE_OPTIONS "{optimization}"{definitions} '
                       f'INCLUDE_DIRECTORIES "{source_dir.as_posix()}")')
    for view, source_dir in views.items():
        include.append(f'set_source_files_properties("{view.as_posix()}" PROPERTIES '
                       f'COMPILE_DEFINITIONS HERCULES_ENGINE3 INCLUDE_DIRECTORIES "{source_dir.as_posix()}")')
    if probe_overlay:
        dependencies.add(probe_overlay)
    for path in sorted(dependencies):
        include.append(f'set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "{path.as_posix()}")')
    include.extend(["set(eng3_overlay_includes",
                    *(f'    "{path.as_posix()}"' for path in sorted({p.parent for p in headers.values()})),
                    ")", ""])
    write_changed(output / "sources.cmake", "\n".join(include))


def bridge_main(root, output, mingw=False):
    """Use the already reviewed per-module selection, without changing source units."""
    sys.path.insert(0, str(root / "scripts"))
    from eng3_behavioral import project
    from refinery_forms import function_text, replace_function
    sys.path.insert(0, str(root / "port/cmake"))
    from eng1_sources import GNU_DECLARATIONS
    sys.path.insert(0, str(root / "port/compat"))
    from title_unit import DECLARATIONS
    selection = json.loads((root / "config/eng3/sources.json").read_bytes())
    bridge = json.loads((root / "config/eng3/section_image_projection.json").read_bytes())
    ledger = json.loads((root / "recovery.json").read_bytes())["functions"]
    units = {u["source"]: u for u in selection["objects"]}
    for row in ledger + selection["functions"]:
        if row.get("target", "assets/pc/HERCULES/ENG3.DLL").endswith("ENG3.DLL"):
            units.setdefault(row["source"], dict(source=row["source"], flags=row.get("flags", [])))
    output.mkdir(parents=True, exist_ok=True)
    aliases = {**selection["symbol_aliases"], **bridge["code_aliases"]}
    # The existing 0x8050 alias points from the guard spelling to the borrowed
    # spelling. Redirect that chain to the selected guard rather than creating
    # a preprocessor cycle when the bridge adds the reverse identity.
    for old, binding in bridge["code_aliases"].items():
        for alias, value in list(aliases.items()):
            if value["provider"] == old:
                aliases[alias] = {**value, "provider": binding["provider"]}
    write_changed(output / "aliases.h", "".join(f'#define {old} {value["provider"]}\n'
        for old, value in aliases.items() if old != value["provider"]) + '#define title_0c1f0 PC_DLLEngineMain\n')
    lines = ["set(eng3_sources)", "set(eng3_overlay_includes)"]
    for source, unit in sorted(units.items()):
        path = root / source
        text = path.read_text(encoding="utf-8")
        if mingw:
            for before, after, count in GNU_DECLARATIONS.get(source, ()):
                if text.count(before) != count:
                    raise ValueError(f"review GNU ENG3 declaration in {source}: {before}")
                text = text.replace(before, after)
        if mingw and source.startswith("src/title/"):
            for before, after in DECLARATIONS.get(path.name, ()):
                if text.count(before) != 1:
                    raise ValueError(f"review GNU title declaration in {source}: {before}")
                text = text.replace(before, after)
        text = project(text, source, selection)
        for name in bridge["omit_borrowed_functions"].get(source, []):
            body = function_text(text, name)
            text = replace_function(text, name, body[:body.index("{")].rstrip() + ";")
        view = output / source.replace("/", "__")
        write_changed(view, f'#line 1 "{path.as_posix()}"\n' + text)
        definitions = [f[2:] for f in unit["flags"] if f.startswith("/D")]
        props = f'INCLUDE_DIRECTORIES "{path.parent.as_posix()}"'
        if definitions:
            props += ' COMPILE_DEFINITIONS "' + ';'.join(definitions) + '"'
        lines += [f'list(APPEND eng3_sources "{view.as_posix()}")',
                  f'set_source_files_properties("{view.as_posix()}" PROPERTIES {props})',
                  f'set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "{path.as_posix()}")']
    write_changed(output / "sources.cmake", "\n".join(lines) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--probe-overlay", type=Path)
    parser.add_argument("--section-image", action="store_true")
    parser.add_argument("--mingw", action="store_true")
    args = parser.parse_args()
    if args.section_image:
        if args.probe_overlay:
            parser.error("The verified ENG3 projection requires the canonical per-module selection")
        bridge_main(args.root.resolve(), args.output.resolve(), args.mingw)
    else:
        main(args.root.resolve(), args.output.resolve(),
             args.probe_overlay.resolve() if args.probe_overlay else None)
