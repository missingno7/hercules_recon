#ifndef HERCULES_MODERN_H
#define HERCULES_MODERN_H
#include <SDL3/SDL.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Optional diagnostic backend. No engine callbacks, packets or asset readers. */
int modern_option(int argc, char **argv, int *index);
bool modern_enabled(void);
bool modern_motion_capture(void); /* Sparse visual probe checkpoints only; state hashes stay per tick. */
void modern_install(void);
bool modern_open(SDL_Window *window); /* NULL = finite offscreen diagnostic */
void modern_close(void);
bool modern_indexed(const unsigned char *, const unsigned char *);
bool modern_draw(void);
SDL_Surface *modern_readback(void);
void modern_engine(unsigned int engine);
#ifdef __cplusplus
}
#endif
#endif
