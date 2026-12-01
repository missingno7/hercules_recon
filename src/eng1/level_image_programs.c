/* ENG1 initialized storage. See the dB extent/consumer receipt.
 * Typed observed footprint only; original C identity/capacity is unproved. */
#include "flags_word_programs.h"

/* RVA 0x5e600; Duration-headed WORD grammar in eng1_interpret_word_stream: header followed by scalar commands, through first restart/end terminal. Native source consumer assigns this root then calls that interpreter. */
Eng1ProgramWord g_level_image_program_5e600[17] = {
    1U, 46U, 47U, 48U, 49U, 50U, 51U, 52U, 53U, 50U,
    51U, 52U, 53U, 54U, 55U, 56U, 65530U,
};

/* RVA 0x5e628; Duration-headed WORD grammar in eng1_interpret_word_stream: header followed by scalar commands, through first restart/end terminal. Native source consumer assigns this root then calls that interpreter. */
Eng1ProgramWord g_level_image_program_5e628[20] = {
    1U, 46U, 47U, 48U, 49U, 50U, 51U, 52U, 53U, 50U,
    51U, 52U, 53U, 54U, 55U, 56U, 57U, 58U, 59U, 65530U,
};

/* RVA 0x5e650; Duration-headed WORD grammar in eng1_interpret_word_stream: header followed by scalar commands, through first restart/end terminal. Native source consumer assigns this root then calls that interpreter. */
Eng1ProgramWord g_level_image_program_5e650[17] = {
    1U, 46U, 47U, 48U, 49U, 50U, 51U, 52U, 53U, 50U,
    51U, 52U, 53U, 54U, 55U, 58U, 65530U,
};

/* RVA 0x5e678; Native 0x33d8e uses random_limit(3), scale four. Three relocated roots point at the preceding duration-headed WORD programs; complete bounded three-cell table. */
void * g_level_images_5e678[3] = {
    (void *)g_level_image_program_5e600,
    (void *)g_level_image_program_5e628,
    (void *)g_level_image_program_5e650,
};

