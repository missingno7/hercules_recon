#ifndef HERCULES_PORT_SCENE_CAPTURE_H
#define HERCULES_PORT_SCENE_CAPTURE_H
#ifdef HERCULES_SCENE_CAPTURE
#include "hercules_packets.h"
#include "hercules_staging.h"
void scene_capture_install(void *table);
void scene_capture_begin(unsigned long dispatch, unsigned long engine, unsigned long level, unsigned long tick);
void scene_capture_engine(unsigned long engine, unsigned long level);
void scene_capture_end(unsigned long completed_tick);
void scene_capture_submit(renderer_raw32 table, renderer_u32 slots, int suppress);
void scene_capture_resolved(renderer_raw32 address, renderer_u32 bytes);
void scene_capture_packet(renderer_raw32 address, const renderer_u8 *wire, renderer_u16 length,
                          const RendererDecodedPacket *packet, const RendererAc60StateView *state);
#endif
#endif
