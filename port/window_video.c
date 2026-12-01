#include "window_video.h"
#include "cpu_video.h"

static SDL_Window *window;
static SDL_Renderer *renderer;
static SDL_Texture *texture;
static bool keys[SDL_SCANCODE_COUNT];
static bool quit_requested;
#ifdef HERCULES_TRACE_ENG1
static bool observe_present;
static SDL_Surface *presented;
#endif

bool window_video_open(void)
{
    if (!SDL_CreateWindowAndRenderer("Hercules", 2 * cpu_video_width, 2 * cpu_video_height,
                                    SDL_WINDOW_RESIZABLE, &window, &renderer))
        return false;
    SDL_SetWindowMinimumSize(window, cpu_video_width, cpu_video_height);
    if (!SDL_SetRenderLogicalPresentation(renderer, cpu_video_width, cpu_video_height,
                                          SDL_LOGICAL_PRESENTATION_INTEGER_SCALE))
        return false;
    texture = SDL_CreateTexture(renderer, SDL_PIXELFORMAT_RGBA32, SDL_TEXTUREACCESS_STREAMING,
                                cpu_video_width, cpu_video_height);
    return texture && SDL_SetTextureBlendMode(texture, SDL_BLENDMODE_NONE) &&
           SDL_SetTextureScaleMode(texture, SDL_SCALEMODE_NEAREST);
}

void window_video_close(void)
{
#ifdef HERCULES_TRACE_ENG1
    SDL_DestroySurface(presented);
    presented = NULL;
#endif
    if (texture)
        SDL_DestroyTexture(texture);
    if (renderer)
        SDL_DestroyRenderer(renderer);
    if (window)
        SDL_DestroyWindow(window);
}

static bool draw_window(void)
{
    return SDL_SetRenderDrawColor(renderer, 0, 0, 0, 255) && SDL_RenderClear(renderer) &&
           SDL_RenderTexture(renderer, texture, NULL, NULL);
}

bool window_video_present(const unsigned char *indexed, const unsigned char *palette)
{
    void *pixels;
    int pitch, x, y;
    if (!SDL_LockTexture(texture, NULL, &pixels, &pitch))
        return false;
    for (y = 0; y < cpu_video_height; ++y) {
        unsigned char *row = (unsigned char *)pixels + y * pitch;
        for (x = 0; x < cpu_video_width; ++x) {
            unsigned int index = *indexed++;
            SDL_memcpy(row + x * 4, palette + index * 3, 3);
            row[x * 4 + 3] = 255;
        }
    }
    SDL_UnlockTexture(texture);
    if (!draw_window())
        return false;
#ifdef HERCULES_TRACE_ENG1
    if (observe_present) {
        SDL_DestroySurface(presented);
        presented = SDL_RenderReadPixels(renderer, NULL);
        if (!presented)
            return false;
    }
#endif
    return SDL_RenderPresent(renderer);
}

#ifdef HERCULES_TRACE_ENG1
void window_video_observe_present(void)
{
    observe_present = true;
}

SDL_Surface *window_video_take_presented(void)
{
    SDL_Surface *surface = presented;
    presented = NULL;
    observe_present = false;
    return surface;
}
#endif

SDL_Surface *window_video_readback(void)
{
    if (!draw_window())
        return NULL;
    return SDL_RenderReadPixels(renderer, NULL);
}

void window_video_events(void)
{
    SDL_Event event;
    while (SDL_PollEvent(&event)) {
        switch (event.type) {
        case SDL_EVENT_QUIT:
        case SDL_EVENT_WINDOW_CLOSE_REQUESTED:
            quit_requested = true;
            break;
        case SDL_EVENT_WINDOW_FOCUS_LOST:
            SDL_zeroa(keys);
            break;
        case SDL_EVENT_KEY_DOWN:
        case SDL_EVENT_KEY_UP:
            if ((unsigned int)event.key.scancode < SDL_SCANCODE_COUNT)
                keys[event.key.scancode] = event.key.down;
            break;
        default:
            break;
        }
    }
}

bool window_video_quit_requested(void)
{
    return quit_requested;
}

short __cdecl window_virtual_key(int key)
{
    bool down = false;
    /* EXE 0x7f30 uses Win32 virtual-key values from the profile and checks
     * the high bit for held keys. Translate SDL scancodes at this boundary. */
    switch (key) {
    case 0x0d: down = keys[SDL_SCANCODE_RETURN] || keys[SDL_SCANCODE_KP_ENTER]; break;
    case 0x12: down = keys[SDL_SCANCODE_LALT] || keys[SDL_SCANCODE_RALT]; break;
    case 0x1b: down = keys[SDL_SCANCODE_ESCAPE]; break;
    case 0x20: down = keys[SDL_SCANCODE_SPACE]; break;
    case 0x25: down = keys[SDL_SCANCODE_LEFT]; break;
    case 0x26: down = keys[SDL_SCANCODE_UP]; break;
    case 0x27: down = keys[SDL_SCANCODE_RIGHT]; break;
    case 0x28: down = keys[SDL_SCANCODE_DOWN]; break;
    default:
        if (key >= 'A' && key <= 'Z')
            down = keys[SDL_SCANCODE_A + key - 'A'];
        break;
    }
    return down ? (short)0x8000 : 0;
}
