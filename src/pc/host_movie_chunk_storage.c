#include <windows.h>
/* Two observed contiguous 0xaf000-byte movie chunks. */
typedef struct HostMovieChunkPair {
    BYTE first[0xaf000];
    BYTE second[0xaf000];
} HostMovieChunkPair;
HostMovieChunkPair g_exe_4a3b80 = {0};
typedef char movie_chunks_size[(sizeof(HostMovieChunkPair)==0x15e000)?1:-1];
