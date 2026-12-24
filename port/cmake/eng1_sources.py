"""Materialize the canonical ENG1 source selection for the modern compilers."""

import argparse
import json
import re
from pathlib import Path
import sys


GNU_DECLARATIONS = {
    "src/eng1/actor_handlers_high.c": (
        ("extern int eng1_native_code_target_002a710(void *, void *);", "", 1),
        ("extern void remove_counted_value(ActorList *, Actor *);", "extern void remove_counted_value(long *, long);", 1),
        ("0x1e-0x0c", "0x1e - 0x0c", 2),
    ),
    "src/eng1/owned_spawn_callback_40e20.c": (
        ("extern void __cdecl spawn_actor_with_owner(void *owner, long x, long y,\n"
         "                                           long z, unsigned short kind);", "", 1),
    ),
    "src/eng1/sprite_unit_03cd0.c": (
        ("void eng1_03f60(unsigned char *stream, TitleObject *p, unsigned char count);",
         "void eng1_03f60(int a1, TitleObject *p, int a3);", 1),
        ("void dispatch_local_05780(int a, int v, int b);",
         "void dispatch_local_05780(unsigned short *src, int row, int n);", 1),
    ),
}

OWNER_DECLARATIONS = {
    "src/eng1/actor_handlers_high.c": (
        ("extern int remove_actor_preserving_resource(void *);", "", 1),
    ),
    "src/eng1/player_modes_remaining.c": (
        ("extern ModeActor *g_native_pointer_7217c;", "", 1),
        ("extern ModeActor *g_frame_owner_72860;", "", 1),
    ),
    "src/eng1/actor_pair_animation.c": (
        ("extern PairActor *g_native_pointer_7217c;", "", 1),
        ("extern int remove_actor_variant(PairActor *actor);", "", 1),
    ),
    "src/eng1/boss_unit_24090.c": (
        ('#include "cluster_view.h"', '#include "cluster_view_native.h"', 1),
    ),
    "src/eng1/cluster_storage.c": (
        ('#include "cluster_view.h"', "typedef struct ClusterActor ClusterActor;", 1),
    ),
    "src/eng1/train_effect_data.c": (
        ('#include "train_effect_data.h"', '#include "train_effect_data_native.h"', 1),
        ("Eng1TrainSpawnPair g_spawn_offsets_644f8[6] = {",
         "_Alignas(8) Eng1TrainSpawnPair g_spawn_offsets_644f8[6] = {", 1),
    ),
}


def write_changed(path, text):
    data = text.encode("utf-8")
    if not path.is_file() or path.read_bytes() != data:
        path.write_bytes(data)


def shared_views(root, output, config, ledger):
    """Project only ledger-owned shared functions, retaining their donor views."""
    from refinery_forms import function_text
    rows = {row["id"]: row for row in ledger["functions"]}
    paths = []
    omissions = {}
    for source, unit in config.get("shared_function_projections", {}).items():
        path = root / source
        text = path.read_text(encoding="utf-8")
        prefix = ""
        if unit.get("context_before_function"):
            first = function_text(text, unit["context_before_function"])
            prefix = text[:text.index(first)]
            # Retain declarations and type context, never the donor's storage.
            for name in unit.get("extern_storage", []):
                pattern = re.compile(r"^(?!extern\b)(?:static\s+)?[A-Za-z_][\w \t*]*\b" + re.escape(name)
                                     + r"\b[^;]*;", re.M)
                found = list(pattern.finditer(prefix))
                if len(found) != 1:
                    raise ValueError(f"review shared storage declaration {source}: {name}")
                old = found[0].group()
                declaration = old.split("=", 1)[0].strip().removeprefix("static ").rstrip(";")
                prefix = prefix[:found[0].start()] + "extern " + declaration + ";" + prefix[found[0].end():]
        for include in unit.get("includes", []):
            prefix += f'#include "{include}"\n'
        if path.suffix == ".cpp" and 'extern "C" {' not in prefix:
            prefix += '\nextern "C" {\n'
        for name in unit.get("types", []):
            start = text.index("typedef struct " + name + " {")
            end = text.index("} " + name + ";", start) + len("} " + name + ";")
            prefix += "\n" + text[start:end] + "\n"
        prefix += "\n" + unit.get("declarations", "")
        for edit in unit.get("context_edits", []):
            if prefix.count(edit["before"]) != 1:
                raise ValueError(f"review shared context in {source}")
            prefix = prefix.replace(edit["before"], edit["after"])
        bindings = unit.get("code_bindings", {})
        mapping = {old: value["provider"] for old, value in bindings.items()}
        functions = []
        recorded = {}
        for entry in unit["functions"]:
            row = rows[entry["id"]]
            if row["source"] != source or not row["id"].startswith("eng1.shared_"):
                raise ValueError(f"review shared source selection {entry['id']}")
            recorded.update({old.lstrip("_"): int(rva, 0) for old, rva in row["link_symbols"].items()})
            name = row["symbol"].removeprefix("_")
            mapping[name] = entry["provider"]
            functions.append(function_text(text, name))
            omit_source = entry.get("omit_source")
            omit_function = entry.get("omit_function")
            if omit_source and omit_function:
                omissions.setdefault(omit_source, []).append(omit_function)
        for old, binding in bindings.items():
            if recorded.get(old) != int(binding["rva"], 0):
                raise ValueError(f"review shared code binding {source}: {old}")
        projected = prefix + "\n\n" + "\n\n".join(functions)
        if path.suffix == ".cpp":
            projected += '\n\n} /* extern "C" */\n'
        # Replace identifiers, preserving strings, comments and function logic.
        projected = re.sub(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\b[A-Za-z_]\w*\b',
                           lambda match: mapping.get(match[0], match[0]), projected)
        view = output / ("shared__" + source.replace("/", "__"))
        write_changed(view, f'#line 1 "{path.as_posix()}"\n' + projected)
        paths.append((view, path))
    # Select only the original shared pointer cells, never the full TITLE BSS.
    for source, unit in config.get("shared_storage_projections", {}).items():
        path = root / source
        text = path.read_text(encoding="utf-8")
        declarations = []
        for name in unit.get("types", []):
            pattern = r"typedef struct " + re.escape(name) + r"\s*\{[^}]*\}\s*" + re.escape(name) + r";"
            matches = re.findall(pattern, text)
            if len(matches) != 1:
                raise ValueError(f"review shared storage type {source}: {name}")
            declarations.append(matches[0])
        for name in unit["storage"]:
            pattern = r"^(?!extern\b)(?:static\s+)?[A-Za-z_][\w \t*]*\b" + re.escape(name) + r"\b[^;]*;"
            matches = re.findall(pattern, text, re.M)
            if len(matches) != 1:
                raise ValueError(f"review shared storage owner {source}: {name}")
            declarations.append(matches[0])
        view = output / ("storage__" + source.replace("/", "__"))
        write_changed(view, f'#line 1 "{path.as_posix()}"\n' + "\n".join(declarations) + "\n")
        paths.append((view, path))
    return paths, omissions


def main(root, output, mingw, l1_selection=None, probe_overlay=None, alternate_panel=False, section_image=False):
    sys.path.insert(0, str(root / "scripts"))
    from refinery_forms import function_text, replace_function
    from eng1_section_image import IMAGE_GUARDS, project_guards

    config = json.loads((root / "config/eng1/sources.json").read_bytes())
    ledger = json.loads((root / "recovery.json").read_bytes())
    sources = dict.fromkeys(row["source"] for row in ledger["functions"]
                           if Path(row["target"]).name.upper() == "ENG1.DLL" and ".shared_" not in row["id"])
    sources.update(dict.fromkeys(row["source"] for row in config["additional_sources"]))
    if l1_selection:
        # During integration keep newer canonical sources and apply only the
        # four duplicate-provider decisions from L1's source plan.
        l1 = json.loads(l1_selection.read_bytes())
        l1_sources = {row["source"] for key in ("functions", "additional_sources") for row in l1[key]}
        obsolete = "src/eng1/grid_query_20d30.c"
        if obsolete in l1_sources or "src/eng1/actor_handlers_mid.c" not in l1_sources:
            raise ValueError("review L1's grid_query_20d30 source selection")
        sources.pop(obsolete, None)
        for unit, names in {
            "src/eng1/spatial_query_family_1a9b0.c": {"eng1_26de0"},
            "src/eng1/worklist_factories.c": {"eng1_call_270c0", "eng1_call_27c40"},
        }.items():
            choices = {entry["function"]: entry for entry in l1["omit_functions"][unit]}
            omissions = config["omit_functions"].setdefault(unit, [])
            implemented = {entry["function"] for entry in omissions}
            omissions.extend(choices[name] for name in sorted(names - implemented))
    config_sources = set(sources)
    if any(not (root / s).is_file() or "incomplete_bodies" in s for s in config_sources):
        raise ValueError("unexpected ENG1 provider in the active selection")
    output.mkdir(parents=True, exist_ok=True)
    lines = ["set(eng1_sources)"]
    overlay = {}
    overlay_headers = set()
    canonical_edits = config.get("source_adaptations", {})
    overlay_edits = canonical_edits
    if probe_overlay:
        projection = json.loads(probe_overlay.read_bytes())
        overlay_edits = projection.get("eng1_source_adaptations", canonical_edits)
        overlay = {source: file for source, file in projection["files"].items()
                   if not Path(source).is_relative_to("src/eng3")}
        lines.append(f'set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "{probe_overlay.as_posix()}")')
        for source, file in projection.get("headers", {}).items():
            key = Path(source)
            if key.is_relative_to("src/eng3"):
                continue
            candidate = (probe_overlay.parent / file).resolve()
            if (not key.is_relative_to("src/eng1") or ".." in key.parts or key.suffix != ".h" or
                    candidate != probe_overlay.parent / key or not candidate.is_file()):
                raise ValueError(f"invalid ENG1 probe header entry: {source}")
            overlay_headers.add(candidate.parent)
            lines.append(f'set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "{candidate.as_posix()}")')
        for source, file in overlay.items():
            key = Path(source)
            candidate = (probe_overlay.parent / file).resolve()
            if ((not key.is_relative_to("src/eng1") and source not in config_sources) or ".." in key.parts
                    or key.suffix not in {".c", ".cpp"}
                    or not candidate.is_relative_to(probe_overlay.parent) or not candidate.is_file()):
                raise ValueError(f"invalid ENG1 probe overlay entry: {source}")
            overlay[source] = candidate
            sources.setdefault(source, None)
    if alternate_panel:
        # A separate runtime probe for the previously measured 0x32b10
        # state and callback fixture, while the preferred provider's
        # file-prefix owner is unresolved. See evidence/eng1_cold_start_32b10.json.
        fixture = "src/eng1/cold_start_32b10.c"
        preferred = "src/eng1/status_panel_32b10.c"
        function = "dispatch_local_32b10"
        omissions = config["omit_functions"]
        if fixture not in sources or preferred not in sources or not any(
                entry["function"] == function and entry["provider"] == preferred for entry in omissions[fixture]):
            raise ValueError("review the active status panel source selection before using its parallel probe")
        omissions[fixture] = [entry for entry in omissions[fixture] if entry["function"] != function]
        omissions.setdefault(preferred, []).append({"function": function})
    cluster = root / "src/eng1/cluster_view.h"
    text = cluster.read_text(encoding="utf-8")
    declaration = "extern ClusterActor *g_frame_owner_72860;"
    if text.count(declaration) != 1:
        raise ValueError("review changed cluster pool alias declaration")
    write_changed(output / "cluster_view_native.h", text.replace(
        declaration, "#undef g_frame_owner_72860\n#define g_frame_owner_72860 ((ClusterActor *)g_normal_actor_pool)"))
    lines.append(f'set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "{cluster.as_posix()}")')
    if "src/eng1/train_effect_data.c" in sources:
        train_header = root / "src/eng1/train_effect_data.h"
        text = train_header.read_text(encoding="utf-8")
        declaration = "extern Eng1TrainSpawnPair g_spawn_offsets_644f8[6];"
        if text.count(declaration) != 1:
            raise ValueError("review changed train-effect spawn offset declaration")
        # The original palette copy crosses the descriptor and its successor.
        # Native g_spawn_offsets is 0x60 bytes into the contribution, after
        # four bytes of alignment. Match that alignment on its declaration.
        write_changed(output / "train_effect_data_native.h",
                      text.replace(declaration, "_Alignas(8) " + declaration))
        lines.append(f'set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "{train_header.as_posix()}")')
    shared, shared_omissions = shared_views(root, output, config, ledger)
    for source in sources:
        path = root / source
        candidate = overlay.get(source)
        edits = (overlay_edits if candidate else canonical_edits).get(source, ())
        omissions = config.get("omit_functions", {}).get(source, ())
        extensions = config.get("unit_extensions", {}).get(source, ())
        declarations = OWNER_DECLARATIONS.get(source, ())
        if source == "src/eng1/boss_unit_24090.c" and any(
                edit["before"] == '#include "cluster_view.h"' and
                edit["after"] == '#include "boss_cluster_data_view.h"' for edit in edits):
            declarations = ()  # L1's source selection already opens the compatible owner view.
        if mingw:
            declarations += GNU_DECLARATIONS.get(source, ())
        borrowed = shared_omissions.get(source, ())
        if edits or omissions or extensions or declarations or candidate or borrowed or (section_image and source in IMAGE_GUARDS):
            input_path = candidate or path
            text = input_path.read_text(encoding="utf-8")
            for entry in omissions:
                function = entry["function"]
                old = function_text(text, function)
                text = replace_function(text, function, old[:old.index("{")].rstrip() + ";")
            for entry in edits:
                before = entry["before"]
                # bf8f822 renamed the canonical storage reference after this
                # manifest edit was recorded. Preserve the same prefix guard.
                if source == "src/eng1/actor_continuation.c" and before == "g_frame_script[p->phase++].value":
                    before = "g_frame_script_58d50_prefix[p->phase++].value"
                after = entry["after"]
                count = entry.get("count", 1)
                present = text.count(before)
                if source == "src/eng1/actor_unit_282e0.cpp" and before == "g_actor_worklist_71b20":
                    # The canonical spatial query now addresses the same
                    # owner directly at dword offset 0x1b8 (byte 0x6e0).
                    direct = "((long *)g_actor_pipeline_storage_71440.dword_cells + 0x1b8)"
                    if present + text.count(direct) == count:
                        text = text.replace(before, after)
                        continue
                if not present and after and text.count(after) == count:
                    continue
                if present != count:
                    raise ValueError(f"stale ENG1 adaptation in {source}")
                text = text.replace(before, after)
            for before, after, count in declarations:
                present = text.count(before)
                if not present and (not after or text.count(after) == count):
                    continue
                if present != count:
                    raise ValueError(f"review changed native declaration in {source}: {before}")
                text = text.replace(before, after)
            # Shared cuts replace the fully adapted native duplicate. Applying
            # this after adaptations preserves their existing snapshot inputs.
            for function in borrowed:
                if any(entry["function"] == function for entry in omissions):
                    continue
                old = function_text(text, function)
                text = replace_function(text, function, old[:old.index("{")].rstrip() + ";")
            for fragment in extensions:
                text += f'\n#include "{(root / fragment).as_posix()}"\n'
                lines.append(f'set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "{(root / fragment).as_posix()}")')
            if section_image:
                text = project_guards(text, source, output / 'section-image/section_image.h')
            native = output / source.replace("/", "__")
            write_changed(native, f'#line 1 "{input_path.as_posix()}"\n' + text)
            include_paths = path.parent.as_posix()
            if candidate and candidate.parent in overlay_headers:
                include_paths = f"{candidate.parent.as_posix()};{include_paths}"
            lines.append(f'set_source_files_properties("{native.as_posix()}" PROPERTIES INCLUDE_DIRECTORIES "{include_paths}")')
            lines.append(f'set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "{input_path.as_posix()}")')
            path = native
        lines.append(f'list(APPEND eng1_sources "{path.as_posix()}")')
    for view, donor in shared:
        lines.append(f'list(APPEND eng1_sources "{view.as_posix()}")')
        lines.append(f'set_source_files_properties("{view.as_posix()}" PROPERTIES INCLUDE_DIRECTORIES "{donor.parent.as_posix()}")')
        lines.append(f'set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "{donor.as_posix()}")')
    write_changed(output / "sources.cmake", "\n".join(lines) + "\n")
    aliases = config.get("symbol_aliases", {})
    write_changed(output / "aliases.h", "".join(f'#define {old} {value["provider"]}\n'
                                                for old, value in aliases.items()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mingw", action="store_true")
    parser.add_argument("--l1-selection", type=Path)
    parser.add_argument("--probe-overlay", type=Path)
    parser.add_argument("--alternate-panel", action="store_true")
    parser.add_argument("--section-image", action="store_true")
    args = parser.parse_args()
    main(args.root.resolve(), args.output.resolve(), args.mingw, args.l1_selection,
         args.probe_overlay.resolve() if args.probe_overlay else None, args.alternate_panel, args.section_image)
