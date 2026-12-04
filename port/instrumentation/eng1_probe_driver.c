#include "eng1_probe_driver.h"

#include <SDL3/SDL.h>

typedef bool (__cdecl *ArmTraps)(void);
typedef void (__cdecl *DisarmTraps)(void);
static DisarmTraps disarm;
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
    HMODULE image;

    if (!base || SDL_asprintf(&path, "%shercules_%s_diagnostic.dll", base, eng3 ? "eng3" : "eng1") < 0)
        return NULL;
    module = SDL_LoadObject(path);
    SDL_free(path);
    if (!module)
        return NULL;
    entry = (FARPROC)SDL_LoadFunction(module, "PC_DLLEngineMain");
    if (!entry || !GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS |
            GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (const char *)entry, &image)) {
        SDL_UnloadObject(module);
        return NULL;
    }
    if (!register_packet_image(image)) {
        SDL_UnloadObject(module);
        return NULL;
    }
    entry = eng1_probe_attach(image, eng3, observer);
    if (!entry) SDL_UnloadObject(module);
    return entry;
}

FARPROC eng1_probe_attach(HMODULE image, bool eng3, Eng1StopObserver observer)
{
    FARPROC entry;
    ArmTraps arm;
    SetStopObserver set_stop_observer;
    entry = (FARPROC)GetProcAddress(image, "PC_DLLEngineMain");
    arm = (ArmTraps)GetProcAddress(image, "eng1_diag_arm");
    log_slot = (LogSlot)GetProcAddress(image, "eng1_diag_log_slot");
    read_training_state = eng3 ? NULL : (ReadTrainingState)GetProcAddress(image, "eng1_diag_training_state");
    trace_actors = eng3 ? NULL : (TraceActors)GetProcAddress(image, "eng1_diag_trace_actors");
    set_stop_observer = (SetStopObserver)GetProcAddress(image, "eng1_diag_set_stop_observer");
    report_terminal_slot = (Eng1StopObserver)GetProcAddress(image, "eng1_diag_report_terminal_slot");
    disarm = (DisarmTraps)GetProcAddress(image, "eng1_diag_disarm");
    if (!entry || !arm || !log_slot || (!eng3 && (!read_training_state || !trace_actors)) || !set_stop_observer || !report_terminal_slot ||
        !disarm || !arm()) {
        eng1_probe_detach();
        SDL_SetError("source-built diagnostic exports, packet ranges or trap setup unavailable");
        return NULL;
    }
    set_stop_observer(observer);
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

void eng1_probe_detach(void)
{
    if (disarm) disarm();
    disarm = NULL;
    log_slot = NULL;
    read_training_state = NULL;
    trace_actors = NULL;
    report_terminal_slot = NULL;
}
