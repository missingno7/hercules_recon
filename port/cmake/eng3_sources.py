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
    sources.update(row["source"] for row in config["functions"])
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
void __cdecl title_0c390(void *, unsigned long);
void title_0ca00(void);
#define title_0c1f0 PC_DLLEngineMain
#define title_05fb0 eng3_1abb0
"""
    build_entry = output / "eng3_entry.c"
    output.mkdir(parents=True, exist_ok=True)
    entry_body = source[begin:end]
    old_save = "title_0c390((int)g_engine_interface.arena_008, (int)g_engine_interface.arena_bytes_00c);"
    if entry_body.count(old_save) != 1:
        raise ValueError("review the changed shared save-arena call")
    body = header + entry_body.replace(old_save,
        "title_0c390(g_engine_interface.arena_008, g_engine_interface.arena_bytes_00c);")
    write_changed(build_entry, body)
    # These four providers are accepted in handlers_121c0.c. The older
    # copies in actor_handlers.c have no separate native entry.
    sys.path.insert(0, str(root / "scripts"))
    from refinery_forms import replace_function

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
    include = ["set(eng3_sources"] + [f'    "{path.as_posix()}"' for path in paths] + [")"]
    for path, (optimization, engine3_define, source_dir) in shared.items():
        definitions = " COMPILE_DEFINITIONS ENGINE3" if engine3_define else ""
        include.append(f'set_source_files_properties("{path.as_posix()}" PROPERTIES '
                       f'COMPILE_OPTIONS "{optimization}"{definitions} '
                       f'INCLUDE_DIRECTORIES "{source_dir.as_posix()}")')
    if probe_overlay:
        dependencies.add(probe_overlay)
    for path in sorted(dependencies):
        include.append(f'set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "{path.as_posix()}")')
    include.extend(["set(eng3_overlay_includes",
                    *(f'    "{path.as_posix()}"' for path in sorted({p.parent for p in headers.values()})),
                    ")", ""])
    write_changed(output / "sources.cmake", "\n".join(include))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--probe-overlay", type=Path)
    args = parser.parse_args()
    main(args.root.resolve(), args.output.resolve(),
         args.probe_overlay.resolve() if args.probe_overlay else None)
