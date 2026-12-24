/* The probe uses the canonical password unit with a read-only observation
 * of its private animation state. The production library builds it directly. */
#include "../compat/title_context.h"
#ifdef HERCULES_SMOKE_TITLE_UNIT
/* Use exactly the canonical library's native compatibility view, including
 * its module-owned TITLE CRT RNG binding. The legacy static probe stays as is. */
#include HERCULES_SMOKE_TITLE_UNIT
#else
#include "../../src/title/u0cc90.c"
#endif
#include <SDL3/SDL.h>

SDL_Scancode probe_title_password_key(int level)
{
    const TitleObject *icons[] = {pass_dial_1, pass_dial_2, pass_dial_3, s_fourth_dial};
    static const int sprite_base[] = {0x1e3, 0x121, 0x182, 0xc0};
    const int *password = NULL;
    unsigned int column;
    size_t i;

    /* TITLE D4B0 handles keys in these four idle/talk phases. The four
     * wheels keep their own animation until they settle on an icon. */
    if (pw_stage != 1 || s_password_state < 4 || s_password_state > 7 || !s_pw_actor)
        return SDL_SCANCODE_UNKNOWN;
    for (i = 0; i < 36; ++i) {
        if (g_25a30[i * 6 + 4] == level) {
            password = &g_25a30[i * 6];
            break;
        }
    }
    if (!password)
        return SDL_SCANCODE_UNKNOWN;
    for (column = 0; column < 4; ++column) {
        if (!icons[column])
            return SDL_SCANCODE_UNKNOWN;
        if (icons[column]->unknown_034 - sprite_base[column] == password[column])
            continue;
        if (g_25a28 > column)
            return SDL_SCANCODE_LEFT;
        if (g_25a28 < column)
            return SDL_SCANCODE_RIGHT;
        /* D910 cases 8 and 9 reverse wheel direction with the actor. */
        return (s_pw_actor->unknown_054 & 0x10) ? SDL_SCANCODE_DOWN : SDL_SCANCODE_UP;
    }
    return SDL_SCANCODE_RETURN;
}
