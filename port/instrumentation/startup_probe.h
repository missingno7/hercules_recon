#ifndef HERCULES_PORT_STARTUP_PROBE_H
#define HERCULES_PORT_STARTUP_PROBE_H

#include <stdbool.h>
#include "../../src/shared/resource_context.h"

/* The observation is synchronous and owns its copied scalars. No pointers
 * or allocation addresses are included in n4's state projection. */
void probe_report_state(const ResourceCallbackContext *context,
                        const unsigned char pad[4], const char *boundary);
#ifdef HERCULES_TRACE_ENG1
#include <SDL3/SDL_scancode.h>
void probe_report_eng1_frame_state(const ResourceCallbackContext *context, bool training);
void probe_report_eng3_tick_state(const ResourceCallbackContext *context);
/* Separate publication/epoch tape. Existing post-dispatch state hashes stay
 * unchanged; publication states use the actual pre-tail counter. */
bool probe_eng3_epoch_begin_dispatch(const ResourceCallbackContext *context, unsigned long dispatch);
bool probe_eng3_epoch_note_publication(const ResourceCallbackContext *context);
bool probe_eng3_epoch_complete_dispatch(const ResourceCallbackContext *context);
const char *probe_eng3_epoch_failure(void);
void probe_eng1_training_controls(unsigned long tick);
void probe_eng1_seeded_controls(unsigned long tick, unsigned long seed);
bool probe_stage_forest_completion(ResourceCallbackContext *context);
void probe_remember_eng1_frame(unsigned long tick);
void probe_report_last_eng1_frame(void);
void probe_report_audio(const void *pcm, size_t bytes);
void probe_report_presented(const char *boundary);
long probe_title_start_phase(void);
void probe_push_key(SDL_Scancode key, bool down);
#endif
void probe_report_frame(const char *boundary);
void probe_report_input(unsigned long mask);
void probe_report_sync(const char *prefix, const char *suffix, unsigned long requested, int result);
unsigned long probe_script_input(void);
bool probe_menu_interactive(void);
void probe_reset_title_walk(void);
void probe_walk_controls(int password_level);
bool probe_passwords_visible(void);
bool probe_game_input_tape_load(const char *path);
void probe_game_input_tape_tick(unsigned long tick);
bool probe_input_log_load(const char *path);
unsigned long probe_input_log_steps(void);
unsigned int probe_input_log_begin_step(unsigned long step);
bool probe_input_log_next(unsigned long *mask);
void probe_input_log_finish(void);
void probe_report_window(const char *boundary);
void probe_report_engine(const char *site, const char *path, const char *suffix);
int probe_renderer_fixture(void);

#endif
