#include "initial_read_guards.h"
/*
 * Private ordinary-C reconstruction of the ENG1 frame token setup chain.
 *
 * The target call/data contract is recorded in
 * evidence/frame_configuration_contract.json and
 * evidence/resource_writer_layout.json.  Address labels are evidence labels;
 * this source does not claim original names, TU ownership, or module layout.
 */
typedef short Eng1TokenReference[2];

extern Eng1TokenReference g_actor_token_references[32]; /* 0x727e0, 32 x 4 */
extern void *g_frame_owner_7348c;                       /* owner slot 0x7348c */
extern unsigned char g_frame_global_73498;              /* byte cell 0x73498 */

/* 0x734ec is written as one byte by the 0x5710 initializer.  Its wider
 * aggregate or source ownership is not inferred here. */
extern unsigned char g_frame_setup_result_734ec;
extern unsigned short g_frame_seed_words_4d818[32];
