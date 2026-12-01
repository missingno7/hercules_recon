"""Use reviewed canonical host functions whose sibling services are still open."""

import argparse
import re
from pathlib import Path

# Preserve declarations and bodies. Discarded definitions require platform
# services that are outside the current slice.
SELECTIONS = {
    "host_psx_shim_01bd0.c": ("host_01bd0", ("host_01bd0", "host_01d00", "host_01d80",
                                            "host_01ee0", "host_01f50")),
    "host_setup.c": ("host_input_packets_initialize_4180",
                     ("host_input_packets_initialize_4180", "host_resource_reset_10760", "host_frame_notify_zero")),
    "host_gpu_0a3a0.c": ("host_0ac60", ()),
    "host_sound_015d0.cpp": ("host_015d0", ("host_015d0", "host_01b40", "host_017d0",
                                           "host_01a00", "host_01b90")),
    "host_music.c": ("host_music_apply_1000",
                     ("host_music_apply_1000", "host_music_signal_1090",
                      "host_music_set_bases_10b0", "host_music_initialize_10e0",
                      "host_music_bank_register_c040", "host_music_bank_preload_c090",
                      "host_music_load_1110")),
    "host_libsnd_0bf20.c": ("host_sfx_program_attributes_be60",
                           ("host_0bf20", "host_0c0e0", "host_0c0f0", "host_0c100", "host_0c160", "host_0c1c0",
                            "host_0c200", "host_0c220", "host_0c250",
                            "host_0c280", "host_0c2b0", "host_0c2d0")),
    "host_sound_voice_0f7c0.cpp": ("host_0f7c0", ("host_0f8d0", "host_0f900", "host_0fb10")),
    "host_warm_delivery.cpp": ("host_audio_poll_f820", ("host_notify_secondary_be40",
                                "host_warm_delivery_bcf0", "host_register_input_packet_bd30")),
    "host_input.c": ("host_input_initialize_7bb0", ("host_input_set_last_state_7f10",)),
    "audio_small_helpers.c": ("audio_native_10010", ("audio_native_fdd0",)),
    "audio_cleanup_dependencies.c": ("cleanup_native_9e10", ("cleanup_native_ff40",)),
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
    selected = [f'#line 1 "{path}"\n'.encode("utf-8"), source[:split]]
    for name in names:
        begin, end = definition(source, name)
        line = source.count(b"\n", 0, begin) + 1
        selected.extend((f'\n#line {line} "{path}"\n'.encode("utf-8"), source[begin:end]))
    if args.source.suffix == ".cpp":
        selected.append(b"\n} /* extern C */\n")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(b"".join(selected))


if __name__ == "__main__":
    main()
