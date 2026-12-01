"""Materialize the reviewed shared entry and the canonical ENG3 code selection."""

import argparse
import json
from pathlib import Path
import sys


def main(root, output):
    ledger = json.loads((root / "recovery.json").read_bytes())["functions"]
    config = json.loads((root / "config/eng3/sources.json").read_bytes())
    sources = {row["source"] for row in ledger if row["id"].startswith("eng3.")
               and row["source"].startswith("src/eng3/")}
    sources.update(row["source"] for row in config["functions"])

    entry = next(row for row in ledger if row["id"] == "eng3.shared_1f830")
    expected = {"_g_257e8": "0x39488", "_g_engine_interface": "0x407a0",
                "_title_05fb0": "0x1abb0", "_title_0c390": "0x1f9c0", "_title_0ca00": "0x1fec0"}
    if entry["link_symbols"] != expected:
        raise ValueError("review the changed shared ENG3 entry bindings")
    owner = root / entry["source"]
    source = owner.read_text(encoding="utf-8")
    begin = source.index("/*@BEGIN_FUNC 0xc1f0 _title_0c1f0*/")
    end = source.index("/*@END_FUNC*/", begin)
    if any(not (root / path).is_file() or not path.startswith("src/eng3/") for path in sources):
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
    data = body.encode("utf-8")
    if not build_entry.is_file() or build_entry.read_bytes() != data:
        build_entry.write_bytes(data)
    # These four providers are accepted in handlers_121c0.c. The older
    # copies in actor_handlers.c have no separate native entry.
    sys.path.insert(0, str(root / "scripts"))
    from refinery_forms import replace_function

    actor_unit = root / "src/eng3/actor_handlers.c"
    actor_source = actor_unit.read_text(encoding="utf-8")
    for symbol in ("init_defaults_13840", "init_flags_12190", "set_field34_121b0", "set_field34_121f0"):
        if not any(row["symbol"] == f"_{symbol}" and row["source"] == "src/eng3/handlers_121c0.c"
                   and row["status"] == "FUNCTION_MATCH" for row in ledger):
            raise ValueError(f"review the selected provider for {symbol}")
        actor_source = replace_function(actor_source, symbol, f"void {symbol}(Actor *o);")
    actor_view = output / actor_unit.name
    data = (f'#line 1 "{actor_unit.as_posix()}"\n' + actor_source).encode("utf-8")
    if not actor_view.is_file() or actor_view.read_bytes() != data:
        actor_view.write_bytes(data)
    sources.remove("src/eng3/actor_handlers.c")
    paths = [build_entry, actor_view, *(root / path for path in sorted(sources))]
    include = "set(eng3_sources\n" + "".join(f'    "{path.as_posix()}"\n' for path in paths) + ")\n"
    (output / "sources.cmake").write_bytes(include.encode("utf-8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    main(args.root.resolve(), args.output.resolve())
