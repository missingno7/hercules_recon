"""Use reviewed canonical host functions whose sibling services are still open."""

import argparse
import re
from pathlib import Path

# Preserve declarations and bodies. Discarded definitions require platform
# services that are outside the current slice.
SELECTIONS = {
    "u10460_system.c": ("archive_fatal", ("archive_fatal", "host_normal_exit_104d0")),
    "u10690_setup.c": ("host_service_10690", ("host_resource_reset_10760",)),
    "u04a30_registry.c": ("host_registry_read_path",
                          ("cleanup_native_4ac0", "cleanup_native_4b00", "host_04b10", "cleanup_native_4b50",
                           "host_packed_code_04bc0", "cleanup_native_4be0", "cleanup_native_4cc0",
                           "host_registry_read_config", "cleanup_native_4da0")),
    "u07aa0_input.c": ("cleanup_native_7aa0", ("cleanup_native_7aa0", "cleanup_native_7b70",
                                               "host_input_initialize_7bb0", "host_input_sample_7c50",
                                               "host_input_joystick_7e90", "host_input_set_last_state_7f10",
                                               "host_input_keyboard_7f30", "host_input_collect_8040")),
    "mci_readiness.cpp": ("cleanup_native_9c30", ("cleanup_native_9c30",)),
    "cleanup_services.c": ("cleanup_native_a120", ("cleanup_native_a120",)),
    "host_setup.c": ("host_setup_slots_reset_a1a0", ("host_frame_notify_zero",)),
    "host_gpu_0a3a0.c": ("host_0ac60", ()),
    "host_libsnd_0bf20.c": ("host_sfx_program_attributes_be60",
                           ("host_0bf20", "host_0bfe0", "host_0c0e0", "host_0c0f0", "host_0c100",
                            "host_0c140", "host_0c160", "host_0c1c0",
                            "host_0c200", "host_0c220", "host_0c250",
                            "host_0c280", "host_0c2b0", "host_0c2d0")),
    "host_warm_delivery.cpp": ("host_notify_secondary_be40", ("host_notify_secondary_be40", "host_warm_delivery_bcf0",
                                "host_register_input_packet_bd30")),
    "audio_cleanup_dependencies.c": ("cleanup_native_9e10", ("cleanup_native_9e10",)),
    "host_cd_timer.c": ("host_timing_service_409cd0", ("host_timing_service_409cd0",)),
    "host_cd_play.c": ("host_cd_play_9e60", ("host_cd_play_9e60",)),
    "mci_pause.c": ("cleanup_native_9d60", ("cleanup_native_9d60",)),
    "host_cd_resume.c": ("host_cd_unpause_9db0", ("host_cd_unpause_9db0", "host_cd_resume_9f60")),
}

# Reconstructed units that the port takes whole, except for these functions of services outside the current slice.
WHOLE = {
    "u01000_sound.c": ("host_01f60",),
    "u01fb0_context.c": ("host_service_1ff0",),
    "u04e10_archive.c": (),
    "u05350_platform.cpp": ("host_05350", "host_05450", "host_05740", "graphics_native_05a50", "host_engine_resolve", "host_startup_5e10"),
    "u06440_graphics.cpp": ("host_06440", "graphics_native_06530", "graphics_native_06a60", "cleanup_native_6bb0",
                            "host_graphics_mode_callback_7170", "host_service_72a0"),
}

# Platform calls of those units: a redirection stands before the first function that needs it.
REDIRECTS = {
    "u01000_sound.c": (("host_01bd0", b"extern int __cdecl host_crt_rand(void);\n#define rand host_crt_rand\n"),),
    "u04e10_archive.c": (("archive_initialize", b"extern FILE *__cdecl native_archive_fopen(const char *, const char *);\n"
                                                b"#define fopen native_archive_fopen\n"),),
    "u05350_platform.cpp": (
        ("host_engine_select", b"extern void __cdecl native_engine_resolve(void);\n#define host_engine_resolve native_engine_resolve\n"),
        ("host_timing_dispatch_5f20", b"extern DWORD __cdecl native_clock_milliseconds(void);\n"
                                      b"#define timeGetTime native_clock_milliseconds\n"
                                      b"extern void __cdecl native_scheduled_dispatch(void);\n"
                                      b"#define host_engine_dispatch_5ec0 native_scheduled_dispatch\n")),
    "u06440_graphics.cpp": (
        ("graphics_native_06620", b'#include "compat/native_graphics.h"\n'
                                  b"#define StretchDIBits native_video_stretch_dibits\n#define GdiFlush native_video_gdi_flush\n"),
        ("graphics_native_06700", b"#define RealizePalette native_video_realize_palette\n"),
        ("graphics_native_069a0", b"#define SetPaletteEntries native_video_set_palette_entries\n"),
        ("graphics_native_06ff0", b"#define cleanup_native_6bb0 native_video_return_windowed\n"),
        ("cleanup_native_74c0", b"#define ReleaseDC native_video_release_dc\n#define InvalidateRect native_video_invalidate_rect\n")),
}

# The last comparison of 0x68c0 deliberately reads through the bytes after the 31-row remap member. Address those bytes
# via their full owner.
_REMAP = b"g_host_graphics_tables_52c490.remap[%s][i]"
_OWNER = b"((const unsigned char *)&g_host_graphics_tables_52c490)[(%s) * 256 + i]"
BODIES = {"u06440_graphics.cpp": {"host_068c0": [(_REMAP % row, _OWNER % row) for row in (b"row", b"row - 1")]}}


def definition(text, name):
    signature = re.compile(rb"^[^\n]*\b" + name.encode("ascii") + rb"\([^;{}]*\)\n\{\n",
                           re.MULTILINE)
    matches = list(signature.finditer(text))
    if len(matches) != 1:
        raise ValueError(f"{name}: expected one canonical definition")
    begin = matches[0].start()
    end = text.index(b"\n}\n", matches[0].end()) + 3
    return begin, end


def storage(text):
    """Offset of a unit's own initialized and zero storage, which follows its functions, or the end of the text."""
    found = [at for at in (text.find(b"/* @data begin"), text.find(b"/* @zero-storage begin")) if at >= 0]
    return min(found, default=len(text))


def whole(text, path, omitted):
    """The unit without the omitted functions, which stay declared; every other line keeps its number."""
    name = path.split("/")[-1]
    edits = []
    for function in omitted:
        begin, end = definition(text, function)
        body = text.index(b"\n{\n", begin)
        edits.append((body, end, b";" + b"\n" * text.count(b"\n", body, end)))
    for function, redirection in REDIRECTS.get(name, ()):
        begin, _ = definition(text, function)
        line = text.count(b"\n", 0, begin) + 1
        edits.append((begin, begin, redirection + f'#line {line} "{path}"\n'.encode("utf-8")))
    for function, pairs in BODIES.get(name, {}).items():
        begin, end = definition(text, function)
        for before, after in pairs:
            if text.count(before, begin, end) != 1:
                raise ValueError(f"{function}: review the changed body")
            at = text.index(before, begin)
            edits.append((at, at + len(before), after))
    for begin, end, new in sorted(edits, reverse=True):
        text = text[:begin] + new + text[end:]
    return f'#line 1 "{path}"\n'.encode("utf-8") + text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--only", help="project just this function with the one-line macros it uses; the user has its declarations")
    args = parser.parse_args()
    source = args.source.read_bytes().replace(b"\r\n", b"\n")
    path = args.source.resolve().as_posix()
    if args.only:
        begin, end = definition(source, args.only)
        line = source.count(b"\n", 0, begin) + 1
        macros = [m[0] for m in re.finditer(rb"^#define (\w+)[^\n]*[^\\\n]\n", source, re.MULTILINE)
                  if re.search(rb"\b" + m[1] + rb"\b", source[begin:end])]
        text = b"".join(macros) + f'#line {line} "{path}"\n'.encode("utf-8") + source[begin:end]
    elif args.source.name in WHOLE:
        text = whole(source, path, WHOLE[args.source.name])
    if args.only or args.source.name in WHOLE:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(text)
        return
    boundary, names = SELECTIONS[args.source.name]
    split, _ = definition(source, boundary)
    prefix = source[:split]
    selected = [f'#line 1 "{path}"\n'.encode("utf-8"), prefix]
    if args.source.name == "u10460_system.c":
        selected.append(b"\nextern int __cdecl native_archive_message(void *, const char *, const char *, unsigned int);\n"
                        b"#define MessageBoxA native_archive_message\n")
    if args.source.name == "u04a30_registry.c":
        selected.append(b'\n#include "native_profile.h"\n'
                        b"#define RegOpenKeyExA native_profile_open_key\n"
                        b"#define RegCreateKeyExA native_profile_create_key\n"
                        b"#define RegQueryValueExA native_profile_query_value\n"
                        b"#define RegSetValueExA native_profile_set_value\n"
                        b"#define RegCloseKey native_profile_close_key\n")
    if args.source.name in {"host_cd_timer.c", "host_cd_play.c", "mci_pause.c", "host_cd_resume.c"}:
        selected.append(b"\nextern DWORD __cdecl native_clock_milliseconds(void);\n"
                        b"#define timeGetTime native_clock_milliseconds\n")
    if args.source.name in {"host_cd_play.c", "mci_pause.c", "host_cd_resume.c", "audio_cleanup_dependencies.c",
                            "mci_readiness.cpp", "cleanup_services.c"}:
        selected.append(b"\nextern MCIERROR __cdecl native_mci_cd_command(LPCSTR, LPSTR, UINT, HWND);\n"
                        b"#define mciSendStringA native_mci_cd_command\n")
    if args.source.name == "host_warm_delivery.cpp":
        selected.append(b"\nextern DWORD __cdecl native_input_poll(void);\n"
                        b"#define host_input_collect_8040 native_input_poll\n")
    if args.source.name == "u07aa0_input.c":
        selected.append(b"\nextern SHORT __cdecl window_virtual_key(int);\n"
                        b"#define GetAsyncKeyState window_virtual_key\n")
    for name in names:
        begin, end = definition(source, name)
        line = source.count(b"\n", 0, begin) + 1
        selected.extend((f'\n#line {line} "{path}"\n'.encode("utf-8"), source[begin:end]))
    tail = storage(source)
    if tail < len(source):
        line = source.count(b"\n", 0, tail) + 1
        selected.extend((f'\n#line {line} "{path}"\n'.encode("utf-8"), source[tail:]))
    if args.source.suffix == ".cpp":
        selected.append(b"\n} /* extern C */\n")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(b"".join(selected))


if __name__ == "__main__":
    main()
