"""Materialize a MinGW declaration view without changing canonical sources."""

import argparse
from pathlib import Path

DECLARATIONS = {
    "u02b70.c": (
        ("void title_03050(unsigned char *stream, TitleObject *p, unsigned char count);",
         "void title_03050(int a1, TitleObject *p, int a3);"),
        ("void title_047d0(int a, int v, int b);",
         "void title_047d0(unsigned short *src, int row, int n);"),
        ("\nvoid title_03100();\n", "\n"),
    ),
    "u046b0.c": (
        ("void title_047d0(int a, int v, int b);",
         "void title_047d0(unsigned short *src, int row, int n);"),
    ),
    "u0c1f0.c": (("unsigned int random_limit(unsigned int a);\n", ""),),
    "r16110.c": (("extern unsigned short g_25f50[];", "extern short g_25f50[];"),),
}

# TITLE C370 pushes two arguments, while EXE 1BD0 reads five. The native
# adapter passes the three extra effective operands without reading past a
# modern call frame. Original return RVAs 16424, 17004 and 173AC contributed
# the low byte used at shared context +0x12a, and were all positive as int32.
DISPLAY_CALLS = (
    (b"", b"title_0c370(0x140, 0, 2, 2, 0);", b"",
     b"hercules_title_display_environment(0x140, 0, 0x24, 0x140, 0);"),
    (b"case 0xd2:\n        title_0c540(1);\n        ",
     b"title_0c370(0x140, 0x100, -4, -4, 0x100);", b"",
     b"hercules_title_display_environment(0x140, 0x100, 0x04, 0x140, 0x100);"),
    (b"", b"title_0c370(0x140, 0x100, -4, -4, 0x100);",
     b"\n        dispatch_engine_2cc40(title_0c320);\n        GS->unknown_128 = 0x14;\n        {\n            void *handle = 0;",
     b"hercules_title_display_environment(0x140, 0x100, 0xac, 0x140, 0x100);"),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mingw", action="store_true")
    args = parser.parse_args()
    source = args.source.read_bytes().replace(b"\r\n", b"\n")
    for before, after in DECLARATIONS.get(args.source.name, ()) if args.mingw else ():
        marker = before.encode("ascii")
        if source.count(marker) != 1:
            parser.error(f"{args.source.name}: review stale declaration {before.strip()}")
        source = source.replace(marker, after.encode("ascii"), 1)
    native_declarations = b""
    if args.source.name == "r16110.c":
        for prefix, before, suffix, after in DISPLAY_CALLS:
            marker = prefix + before + suffix
            if source.count(marker) != 1:
                parser.error(f"review changed TITLE display call: {marker!r}")
            source = source.replace(marker, prefix + after + suffix, 1)
        native_declarations = b"void hercules_title_display_environment(int, int, int, int, int);\n"
    if args.source.name in {"r16110.c", "u0cc90.c"}:
        call = b"rand(0xff)" if args.source.name == "r16110.c" else b"rand(0x400)"
        if source.count(b"int rand();") != 1 or source.count(call) != 1:
            parser.error(f"review changed TITLE CRT RNG call in {args.source.name}")
        source = source.replace(b"int rand();", b"int __cdecl title_crt_rand(void);")
        source = source.replace(call, b"title_crt_rand()")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    line = f'#line 1 "{args.source.resolve().as_posix()}"\n'
    args.output.write_bytes(native_declarations + line.encode("utf-8") + source)


if __name__ == "__main__":
    main()
