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
    "cleanup_services.c": ("cleanup_native_74c0", ("cleanup_native_74c0", "cleanup_native_a120", "cleanup_native_ff70")),
    "host_palette_entries.cpp": ("graphics_native_06780", ("graphics_native_06780", "host_palette_get_rgb_6810")),
    "graphics_palette.cpp": ("graphics_native_069a0", ("graphics_native_069a0",)),
    "graphics_palette_helpers.cpp": ("graphics_native_06700", ("graphics_native_06700",)),
    "host_color_fill.cpp": ("graphics_native_06850", ("graphics_native_06850", "graphics_native_06ee0")),
    "graphics_lock.cpp": ("graphics_native_06ff0", ("graphics_native_06ff0",)),
    "graphics_unlock.cpp": ("graphics_native_07140", ("graphics_native_07140",)),
    "graphics_update.cpp": ("graphics_native_06620", ("graphics_native_06620",)),
    "display_mode_setter.c": ("cleanup_native_6ec0", ("cleanup_native_6ec0",)),
    "host_engine_select.c": ("host_engine_select", ("host_engine_select",)),
    "host_engine_dispatch.c": ("host_engine_dispatch_5ec0", ("host_engine_dispatch_5ec0",)),
    "host_setup.c": ("host_setup_slots_reset_a1a0", ("host_frame_notify_zero",)),
    "host_gpu_0a3a0.c": ("host_0ac60", ()),
    "host_movie_05350.cpp": ("host_05350", ("host_05760",)),
    "host_graphics_06440.cpp": ("host_06440", ("host_068c0", "host_070c0")),
    "host_libsnd_0bf20.c": ("host_sfx_program_attributes_be60",
                           ("host_0bf20", "host_0bfe0", "host_0c0e0", "host_0c0f0", "host_0c100",
                            "host_0c140", "host_0c160", "host_0c1c0",
                            "host_0c200", "host_0c220", "host_0c250",
                            "host_0c280", "host_0c2b0", "host_0c2d0")),
    "host_sound_voice_0f7c0.cpp": ("host_0f7c0", ("host_0f7c0", "host_0f8d0", "host_0f900", "host_0f940",
                                                "host_0fb10", "host_0fbf0")),
    "host_warm_delivery.cpp": ("host_audio_poll_f820", ("host_notify_secondary_be40",
                                "host_audio_poll_f820", "host_warm_delivery_bcf0", "host_register_input_packet_bd30")),
    "host_sound_bank.cpp": ("host_sound_bank_initialize_f3d0", ("host_sound_bank_initialize_f3d0",)),
    "host_sound_channels.cpp": ("host_sound_bank_restore_f760", ("host_sound_bank_restore_f760", "audio_native_fa10",
                                "host_sound_pause_ffb0", "host_sound_resume_10030")),
    "audio_bank_release.cpp": ("cleanup_native_f710", ("cleanup_native_f710",)),
    "audio_small_helpers.c": ("audio_native_10010", ("audio_native_fdd0",)),
    "audio_cleanup_dependencies.c": ("cleanup_native_9e10", ("cleanup_native_9e10", "cleanup_native_ff40")),
    "host_timing_dispatch_5f20.c": ("host_timing_dispatch_5f20", ("host_timing_dispatch_5f20",)),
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
}

# Platform calls of those units: the redirection stands before the first function that needs it.
REDIRECTS = {
    "u01000_sound.c": ("host_01bd0", b"extern int __cdecl host_crt_rand(void);\n#define rand host_crt_rand\n"),
    "u04e10_archive.c": ("archive_initialize", b"extern FILE *__cdecl native_archive_fopen(const char *, const char *);\n"
                                               b"#define fopen native_archive_fopen\n"),
}

GRAPHICS_LEAVES = {
    "graphics_palette.cpp": {"SetPaletteEntries": "native_video_set_palette_entries"},
    "graphics_palette_helpers.cpp": {"RealizePalette": "native_video_realize_palette"},
    "graphics_update.cpp": {"StretchDIBits": "native_video_stretch_dibits", "GdiFlush": "native_video_gdi_flush"},
    "cleanup_services.c": {"ReleaseDC": "native_video_release_dc", "InvalidateRect": "native_video_invalidate_rect",
                           "cleanup_native_6bb0": "native_video_return_windowed"},
    "graphics_lock.cpp": {"cleanup_native_6bb0": "native_video_return_windowed"},
}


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
    if name in REDIRECTS:
        begin, _ = definition(text, REDIRECTS[name][0])
        line = text.count(b"\n", 0, begin) + 1
        edits.append((begin, begin, REDIRECTS[name][1] + f'#line {line} "{path}"\n'.encode("utf-8")))
    for begin, end, new in sorted(edits, reverse=True):
        text = text[:begin] + new + text[end:]
    return f'#line 1 "{path}"\n'.encode("utf-8") + text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--only", help="project just this function, which needs no declaration")
    args = parser.parse_args()
    source = args.source.read_bytes().replace(b"\r\n", b"\n")
    path = args.source.resolve().as_posix()
    if args.only:
        begin, end = definition(source, args.only)
        line = source.count(b"\n", 0, begin) + 1
        text = f'#line {line} "{path}"\n'.encode("utf-8") + source[begin:end]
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
    if args.source.name in GRAPHICS_LEAVES:
        header = (Path(__file__).resolve().parent / "native_graphics.h").as_posix()
        selected.append(f'\n#include "{header}"\n'.encode("utf-8"))
        for before, after in GRAPHICS_LEAVES[args.source.name].items():
            selected.append(f"#define {before} {after}\n".encode("ascii"))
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
    if args.source.name in {"host_timing_dispatch_5f20.c", "host_cd_timer.c", "host_cd_play.c",
                            "mci_pause.c", "host_cd_resume.c"}:
        selected.append(b"\nextern DWORD __cdecl native_clock_milliseconds(void);\n"
                        b"#define timeGetTime native_clock_milliseconds\n")
    if args.source.name in {"host_cd_play.c", "mci_pause.c", "host_cd_resume.c", "audio_cleanup_dependencies.c",
                            "mci_readiness.cpp", "cleanup_services.c"}:
        selected.append(b"\nextern MCIERROR __cdecl native_mci_cd_command(LPCSTR, LPSTR, UINT, HWND);\n"
                        b"#define mciSendStringA native_mci_cd_command\n")
    if args.source.name == "host_timing_dispatch_5f20.c":
        selected.append(b"extern void __cdecl native_scheduled_dispatch(void);\n"
                        b"#define host_engine_dispatch_5ec0 native_scheduled_dispatch\n")
    if args.source.name in {"host_engine_select.c", "host_engine_dispatch.c"}:
        selected.append(b"\nextern void __cdecl native_engine_resolve(void);\n"
                        b"#define host_engine_resolve native_engine_resolve\n")
    if args.source.name == "host_warm_delivery.cpp":
        selected.append(b"\nextern DWORD __cdecl native_input_poll(void);\n"
                        b"#define host_input_collect_8040 native_input_poll\n")
    if args.source.name == "u07aa0_input.c":
        selected.append(b"\nextern SHORT __cdecl window_virtual_key(int);\n"
                        b"#define GetAsyncKeyState window_virtual_key\n")
    for name in names:
        begin, end = definition(source, name)
        line = source.count(b"\n", 0, begin) + 1
        body = source[begin:end]
        if name == "host_068c0":
            # The last comparison deliberately reads through the bytes after
            # the 31-row remap member. Address those bytes via their full owner.
            remap = b"g_host_graphics_tables_52c490.remap"
            for row in (b"row", b"row - 1"):
                before = remap + b"[" + row + b"][i]"
                if body.count(before) != 1:
                    raise ValueError(f"{name}: review the changed graphics remap comparison")
                body = body.replace(before, b"((const unsigned char *)&g_host_graphics_tables_52c490)[(" +
                                    row + b") * 256 + i]")
        selected.extend((f'\n#line {line} "{path}"\n'.encode("utf-8"), body))
    tail = storage(source)
    if tail < len(source):
        line = source.count(b"\n", 0, tail) + 1
        selected.extend((f'\n#line {line} "{path}"\n'.encode("utf-8"), source[tail:]))
    if args.source.suffix == ".cpp" and args.source.name not in {"host_movie_05350.cpp", "host_graphics_06440.cpp",
                                                              "graphics_palette.cpp"}:
        selected.append(b"\n} /* extern C */\n")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(b"".join(selected))


if __name__ == "__main__":
    main()
