#ifndef HERCULES_DIAG_VRAM_VALIDITY_H
#define HERCULES_DIAG_VRAM_VALIDITY_H
#ifndef HERCULES_VRAM_DIAGNOSTIC
#error This header belongs only to the opt-in diagnostic executable
#endif
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>

/* A byte is covered only after a store in its CURRENT allocation lifetime.
 * This is write coverage, not general register/dataflow taint analysis. */
enum { VD_ARENA_BYTES = 0x300000, VD_VRAM_BYTES = 18 * 0x10000 };
typedef struct VdRegionValidity {
    uint32_t bytes, covered, first_uncovered, last_event;
} VdRegionValidity;
void vd_start(void *arena, size_t bytes);
void vd_stop(void);
void vd_tick(unsigned engine, uint32_t tick);
void vd_end_tick(unsigned engine, uint32_t completed_tick);
void vd_allocate(void *payload, size_t bytes, uintptr_t owner, uint32_t flags);
void vd_store(uintptr_t destination, size_t bytes, uintptr_t pc, uintptr_t source);
void vd_external_write(void *destination, size_t bytes);
bool vd_arena_byte(uintptr_t address);
bool vd_page_uncovered(uintptr_t page);
void vd_upload(const void *rect, const void *source, unsigned slot);
void vd_move(const void *rect, int x, int y);
void vd_draw_begin(const void *decoded_packet, uint32_t page_offset);
void vd_draw_end(void);
void vd_submit_end(void);
void vd_read(uintptr_t address, size_t bytes, uintptr_t pc);
VdRegionValidity vd_region(uint32_t offset, uint32_t bytes);
VdRegionValidity vd_upload_region(int x, int y, int width, int height);
const uint8_t *vd_coverage(void);

/* Page protection watches unmodified engine/host instructions. */
void vd_watch_start(void *arena, size_t bytes);
void vd_watch_stop(void);
void vd_watch_refresh(uintptr_t address, size_t bytes);
void vd_watch_draw(bool enable);
void vd_watch_io(void *destination, size_t bytes, bool begin);
struct SDL_IOStream;
size_t vd_read_io(struct SDL_IOStream *, void *, size_t);
unsigned long __cdecl vd_compact_pool(unsigned long, unsigned long);
unsigned long __cdecl vd_compact_all(unsigned long);
void __cdecl vd_bulk_free(unsigned long);
void *__cdecl vd_shrink_relocate(void *, unsigned long, unsigned long, unsigned long);
#endif
