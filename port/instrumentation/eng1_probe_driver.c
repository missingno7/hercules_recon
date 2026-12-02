#include "eng1_probe_driver.h"

#include <SDL3/SDL.h>

typedef bool (__cdecl *ArmTraps)(void);
typedef void (__cdecl *LogSlot)(unsigned int, const void *);
typedef bool (__cdecl *ReadTrainingState)(Eng1TrainingState *);
typedef void (__cdecl *TraceActors)(unsigned long);
typedef void (__cdecl *SetStopObserver)(Eng1StopObserver);
static LogSlot log_slot;
static ReadTrainingState read_training_state;
static TraceActors trace_actors;
static Eng1StopObserver report_terminal_slot;
extern bool register_packet_image(void *module);

FARPROC eng1_probe_load(bool eng3, Eng1StopObserver observer)
{
    /* Fixed name in the probe binary's build directory. Never resolve the
     * game's original ENG1.DLL or search the installed asset directory. */
    const char *base = SDL_GetBasePath();
    char *path;
    SDL_SharedObject *module;
    FARPROC entry;
    ArmTraps arm;
    SetStopObserver set_stop_observer;
    HMODULE image;

    if (!base || SDL_asprintf(&path, "%shercules_%s_diagnostic.dll", base, eng3 ? "eng3" : "eng1") < 0)
        return NULL;
    module = SDL_LoadObject(path);
    SDL_free(path);
    if (!module)
        return NULL;
    entry = (FARPROC)SDL_LoadFunction(module, "PC_DLLEngineMain");
    arm = (ArmTraps)SDL_LoadFunction(module, "eng1_diag_arm");
    log_slot = (LogSlot)SDL_LoadFunction(module, "eng1_diag_log_slot");
    read_training_state = eng3 ? NULL : (ReadTrainingState)SDL_LoadFunction(module, "eng1_diag_training_state");
    trace_actors = eng3 ? NULL : (TraceActors)SDL_LoadFunction(module, "eng1_diag_trace_actors");
    set_stop_observer = (SetStopObserver)SDL_LoadFunction(module, "eng1_diag_set_stop_observer");
    report_terminal_slot = (Eng1StopObserver)SDL_LoadFunction(module, "eng1_diag_report_terminal_slot");
    if (!entry || !arm || !log_slot || (!eng3 && (!read_training_state || !trace_actors)) || !set_stop_observer || !report_terminal_slot ||
        !GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                            (const char *)entry, &image) || !register_packet_image(image) || !arm()) {
        log_slot = NULL;
        read_training_state = NULL;
        trace_actors = NULL;
        report_terminal_slot = NULL;
        SDL_UnloadObject(module);
        SDL_SetError("source-built diagnostic exports, packet ranges or trap setup unavailable");
        return NULL;
    }
    set_stop_observer(observer);
    /* The probe owns this module for its entire process. Its exception
     * handler and the copied engine table live until that process stops. */
    return entry;
}

void eng1_probe_report_terminal_slot(void)
{
    if (report_terminal_slot)
        report_terminal_slot();
}

void eng1_probe_log_slot(unsigned int slot, const void *return_address)
{
    if (log_slot)
        log_slot(slot, return_address);
}

bool eng1_probe_training_state(Eng1TrainingState *state)
{
    return read_training_state && read_training_state(state);
}

void eng1_probe_trace_actors(unsigned long tick)
{
    if (trace_actors)
        trace_actors(tick);
}
