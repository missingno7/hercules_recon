#ifndef ENG1_WORD_FRAMES_52778_H
#define ENG1_WORD_FRAMES_52778_H
/* Native 10c30 reads unsigned WORDs at 52790 with a cursor masked by 31.
 * Frame consumers use the eight pointer slots at 52778. Both views share
 * the final two null pointer slots; the WORD extent ends at 527d0. */
typedef union Eng1WordFrames52778 {
    struct { void *prefix[6]; unsigned short words[32]; } shared;
    void *frames[8];
} Eng1WordFrames52778;
typedef char eng1_word_frames_size[sizeof(Eng1WordFrames52778)==88?1:-1];
extern Eng1WordFrames52778 g_eng1_row3_actor_frames_052778;
#endif
