/* Original-backed C reconstruction of ENG1.DLL RVA 0x2cc50.
 * The callback table uses cdecl actor-pointer entries; this body has one
 * measured stack argument and its caller-facing return contract is void. */
#include "interpreters.h"
#include "actor_pipeline_storage.h"
#include "initial_motion_roots.h"
#include "actor_control_state.h"

extern Eng1InitialMotion2 g_eng1_initial_motion_05c3a0[6];
extern void __cdecl eng1_native_code_target_002a290(Actor *actor);

void __cdecl eng1_native_code_target_02cc50(Actor *actor)
{
    Actor *view;

    view = actor;
    g_eng1_control_actor_70eec = 0;
    g_eng1_control_70eea = 0U;
    g_eng1_control_70efe = 0U;
    g_eng1_control_70efc = 0U;
    g_eng1_control_70f0a = 0U;
    *(unsigned short *)(void *)
        &g_actor_pipeline_storage_71440.word_cells[6] = 0U; /* WORD 0x7144c */
    g_eng1_control_70ef0 = 0U;
    g_eng1_control_70f04 = 0U;
    g_eng1_control_70f0e = 0U;
    g_eng1_control_70eda = 10U;
    g_eng1_control_70ed8 = 10U;
    g_eng1_control_70ee4 = 10U;
    g_eng1_control_70ee0 = 0U;
    g_eng1_control_70ee2 = 0U;
    g_eng1_control_70edc = 0U;
    g_eng1_control_70f08 = 0U;
    g_eng1_control_70ef4 = 0x66U;
    g_eng1_control_70f00 = 0x83U;

    view->direction_x = 0U;            /* BYTE actor+0x94 */
    advance_frame(actor);              /* Native direct call: accepted eng1.advance_frame, RVA 0x29270. */
    view->steps = g_eng1_initial_motion_05c3a0; /* pointer actor+0xf0 */
    view->step_index = 1L;             /* DWORD actor+0xf4 */
    view->active_step = (short)-1;     /* WORD actor+0x11e */
    view->action_callback_index = 0;    /* WORD actor+0x124 */
    eng1_native_code_target_002a290(actor);
    view->render_flags |= 8UL;         /* DWORD read/modify/write actor+0x54 */
}
