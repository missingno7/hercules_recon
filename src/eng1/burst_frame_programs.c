/* ENG1 initialized storage. See the dB extent/consumer receipt.
 * Typed observed footprint only; original C identity/capacity is unproved. */
#include "flags_word_programs.h"

/* RVA 0x67050; Duration-headed WORD grammar in eng1_interpret_word_stream: header followed by scalar commands, through first restart/end terminal. Native source consumer assigns this root then calls that interpreter. */
Eng1ProgramWord g_burst_frame_program_67050[6] = {
    2U, 145U, 146U, 147U, 148U, 65535U,
};

/* RVA 0x67060; Duration-headed WORD grammar in eng1_interpret_word_stream: header followed by scalar commands, through first restart/end terminal. Native source consumer assigns this root then calls that interpreter. */
Eng1ProgramWord g_burst_frame_program_67060[6] = {
    2U, 149U, 150U, 151U, 152U, 65535U,
};

/* RVA 0x67070; Native 0x42411 indexes this table using burst-row program field at +8. The twelve independently walked rows contain only 0 and 1; both HIGHLOW cells target the preceding complete WORD programs. */
void * g_eng1_programs_67070[2] = {
    (void *)g_burst_frame_program_67050,
    (void *)g_burst_frame_program_67060,
};

