#ifndef ENG1_CLUSTER_RENDER_PROGRAM_H
#define ENG1_CLUSTER_RENDER_PROGRAM_H
#include <stddef.h>
typedef struct Eng1ClusterIndexPair { unsigned char source, destination; } Eng1ClusterIndexPair;
typedef struct Eng1ClusterIndexPrefix {
    unsigned char count;
    Eng1ClusterIndexPair complete_pairs[7];
    unsigned char final_source;
} Eng1ClusterIndexPrefix;
typedef char cluster_index_prefix_is16[sizeof(Eng1ClusterIndexPrefix)==16?1:-1];
typedef struct Eng1ClusterRenderProgram {
    Eng1ClusterIndexPrefix indices;
    long following_program[3];
} Eng1ClusterRenderProgram;
typedef char cluster_program_layout[(sizeof(Eng1ClusterRenderProgram)==28 && offsetof(Eng1ClusterRenderProgram,following_program)==16)?1:-1];
#endif
