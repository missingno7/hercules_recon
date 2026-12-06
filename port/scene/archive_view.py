"""Observe the canonical archive_read CRT edge in the extraction probe only.
The function body and member-owner view are unchanged; fread is called exactly
once by a port leaf that certifies only its actual returned byte count.
"""
from pathlib import Path
import sys
source,output=map(Path,sys.argv[1:])
t=source.read_text(encoding='utf-8')
if t.count('items_read = fread(destination, item_size, item_count, g_archive_stream);')!=1:
    raise ValueError('review changed canonical archive fread edge')
prefix='#include <stdio.h>\nsize_t __cdecl scene_archive_fread(void *,size_t,size_t,FILE *);\n#define fread scene_archive_fread\n'
output.parent.mkdir(parents=True,exist_ok=True)
output.write_bytes((prefix+t).encode('utf-8'))
