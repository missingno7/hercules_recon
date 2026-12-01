#include "eng1_probe_driver.h"

#include <SDL3/SDL.h>

typedef bool (__cdecl *ArmTraps)(void);
typedef void (__cdecl *LogSlot)(unsigned int, const void *);
typedef bool (__cdecl *ReadTrainingState)(Eng1TrainingState *);
static LogSlot log_slot;
static ReadTrainingState read_training_state;
extern bool register_packet_image(void *module);

FARPROC eng1_probe_load(void)
{
    /* Fixed name in the probe binary's build directory. Never resolve the
     * game's original ENG1.DLL or search the installed asset directory. */
    const char *base = SDL_GetBasePath();
    char *path;
    SDL_SharedObject *module;
    FARPROC entry;
    ArmTraps arm;
    HMODULE image;

    if (!base || SDL_asprintf(&path, "%shercules_eng1_diagnostic.dll", base) < 0)
        return NULL;
    module = SDL_LoadObject(path);
    SDL_free(path);
    if (!module)
        return NULL;
    entry = (FARPROC)SDL_LoadFunction(module, "PC_DLLEngineMain");
    arm = (ArmTraps)SDL_LoadFunction(module, "eng1_diag_arm");
    log_slot = (LogSlot)SDL_LoadFunction(module, "eng1_diag_log_slot");
    read_training_state = (ReadTrainingState)SDL_LoadFunction(module, "eng1_diag_training_state");
    if (!entry || !arm || !log_slot || !read_training_state ||
        !GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                            (const char *)entry, &image) || !register_packet_image(image) || !arm()) {
        log_slot = NULL;
        read_training_state = NULL;
        SDL_UnloadObject(module);
        SDL_SetError("source-built ENG1 diagnostic exports, packet ranges or trap setup unavailable");
        return NULL;
    }
    /* The probe owns this module for its entire process. Its exception
     * handler and the copied engine table live until that process stops. */
    return entry;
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
