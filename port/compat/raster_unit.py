"""Bind the canonical x86 rasterizer to the native host's shared LUT storage."""

import sys
from pathlib import Path


source, output = map(Path, sys.argv[1:])
text = source.read_bytes().replace(b"\r\n", b"\n")
uses_canonical_tables = text.count(b'#include "host_graphics_table_storage.h"') == 1
for before, after in (
    (b"extern unsigned char g_host_graphics_remap[31][256];",
     b"extern unsigned char (*const g_host_graphics_remap)[256];"),
    (b"extern unsigned char g_host_graphics_blend[4][256][256];",
     b"extern unsigned char (*const g_host_graphics_blend[4])[256];"),
    (b"extern unsigned char g_host_graphics_shade[256][256];",
     b"extern unsigned char g_host_graphics_shade_51c488[256][256];\n"
     b"#define g_host_graphics_shade g_host_graphics_shade_51c488"),
):
    if uses_canonical_tables and before not in text:
        continue
    if text.count(before) != 1:
        raise ValueError(f"review changed raster LUT declaration: {before!r}")
    text = text.replace(before, after)
output.parent.mkdir(parents=True, exist_ok=True)
output.write_bytes(f'#line 1 "{source.resolve().as_posix()}"\n'.encode() + text)
