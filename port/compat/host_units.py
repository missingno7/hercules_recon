"""Use reviewed canonical host functions whose sibling services are still open."""

import argparse
import re
from pathlib import Path

# Preserve declarations and bodies. Discarded definitions require platform
# services that are outside the current slice.
SELECTIONS = {
    "host_psx_shim_01bd0.c": ("host_01bd0", ("host_01bd0", "host_01d00", "host_01d30", "host_01d80",
                                            "host_01dd0", "host_01e90", "host_01ee0", "host_01f40", "host_01f50")),
    "host_setup.c": ("host_input_packets_initialize_4180",
                     ("host_input_packets_initialize_4180", "host_resource_reset_10760", "host_frame_notify_zero")),
    "host_gpu_0a3a0.c": ("host_0ac60", ()),
    "host_movie_05350.cpp": ("host_05350", ("host_05760",)),
    "host_graphics_06440.cpp": ("host_06440", ("host_068c0", "host_070c0")),
    "host_sound_015d0.cpp": ("host_015d0", ("host_015d0", "host_01610", "host_016b0", "host_01b40", "host_017d0",
                                           "host_018f0", "host_01a00", "host_01b90")),
    "host_music.c": ("host_music_apply_1000",
                     ("host_music_apply_1000", "host_music_signal_1090",
                      "host_music_set_bases_10b0", "host_music_initialize_10e0",
                      "host_music_bank_register_c040", "host_music_bank_preload_c090",
                      "host_music_load_1110")),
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
    "host_input.c": ("host_input_initialize_7bb0", ("host_input_joystick_7e90", "host_input_set_last_state_7f10",
                                                   "host_input_keyboard_7f30", "host_input_collect_8040")),
    "audio_small_helpers.c": ("audio_native_10010", ("audio_native_fdd0",)),
    "audio_cleanup_dependencies.c": ("cleanup_native_9e10", ("cleanup_native_9e10", "cleanup_native_ff40")),
    "host_timing_dispatch_5f20.c": ("host_timing_dispatch_5f20", ("host_timing_dispatch_5f20",)),
    "host_cd_timer.c": ("host_timing_service_409cd0", ("host_timing_service_409cd0",)),
    "host_cd_play.c": ("host_cd_play_9e60", ("host_cd_play_9e60",)),
    "mci_pause.c": ("cleanup_native_9d60", ("cleanup_native_9d60",)),
    "host_cd_resume.c": ("host_cd_unpause_9db0", ("host_cd_unpause_9db0", "host_cd_resume_9f60")),
    "host_config_readers.c": ("host_registry_read_path", ("host_registry_read_config",)),
    "cleanup_registry.c": ("cleanup_native_1fe0", ("cleanup_native_1fe0", "cleanup_native_4b00",
                                                    "cleanup_native_4cc0", "cleanup_native_4da0")),
}

# The unmodified DirectSound bodies and the deterministic PCM fixture
# coexist. Rename only these definitions so shared calls go through the
# native host's explicit backend selection.
DIRECT_SOUND_ROUTES = {
    "host_sound_bank_initialize_f3d0", "host_0f7c0", "host_0f940", "host_0fbf0",
    "host_audio_poll_f820", "audio_native_fa10", "cleanup_native_f710",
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = args.source.read_bytes().replace(b"\r\n", b"\n")
    boundary, names = SELECTIONS[args.source.name]
    split, _ = definition(source, boundary)
    path = args.source.resolve().as_posix()
    prefix = source[:split]
    if args.source.name == "cleanup_registry.c":
        # Replace only the Win32 declarations/types. The canonical profile
        # serialization, checksum and context field remain unchanged.
        prefix = prefix[:prefix.index(b"typedef unsigned char BYTE;")] + prefix[prefix.index(b"extern BYTE g_registry_config") :]
        prefix = b"#include <windows.h>\n" + prefix
    selected = [f'#line 1 "{path}"\n'.encode("utf-8"), prefix]
    if args.source.name in {"host_config_readers.c", "cleanup_registry.c"}:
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
    if args.source.name in {"host_cd_play.c", "mci_pause.c", "host_cd_resume.c", "audio_cleanup_dependencies.c"}:
        selected.append(b"\nextern MCIERROR __cdecl native_mci_cd_command(LPCSTR, LPSTR, UINT, HWND);\n"
                        b"#define mciSendStringA native_mci_cd_command\n")
    if args.source.name == "host_timing_dispatch_5f20.c":
        selected.append(b"extern void __cdecl native_scheduled_dispatch(void);\n"
                        b"#define host_engine_dispatch_5ec0 native_scheduled_dispatch\n")
    if args.source.name == "host_psx_shim_01bd0.c":
        selected.append(b"\nextern int __cdecl host_crt_rand(void);\n#define rand host_crt_rand\n")
    if args.source.name == "host_input.c":
        selected.append(b"\nextern SHORT __cdecl window_virtual_key(int);\n"
                        b"extern DWORD host_input_sample_7c50(int);\n"
                        b"#define GetAsyncKeyState window_virtual_key\n"
                        b"#define host_input_collect_8040 native_input_collect\n")
    for name in names:
        begin, end = definition(source, name)
        line = source.count(b"\n", 0, begin) + 1
        body = source[begin:end]
        if name in DIRECT_SOUND_ROUTES:
            body = body.replace(name.encode("ascii") + b"(", b"directsound_" + name.encode("ascii") + b"(", 1)
        if name == "host_cd_play_9e60":
            body = body.replace(b"host_cd_play_9e60(", b"canonical_cd_play_9e60(", 1)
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
    if args.source.suffix == ".cpp" and args.source.name not in {"host_movie_05350.cpp", "host_graphics_06440.cpp"}:
        selected.append(b"\n} /* extern C */\n")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(b"".join(selected))


if __name__ == "__main__":
    main()
