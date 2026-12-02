#ifndef HERCULES_PORT_SCENE_FRAME_H
#define HERCULES_PORT_SCENE_FRAME_H
#include <stdint.h>

/* SceneFrame v1 wire structures: little endian, packed, process-local tokens.
 * See scene_frame.md for validity flags and the deliberately unresolved fields. */
#pragma pack(push, 1)
typedef struct SceneHeader {
    char magic[4];
    uint32_t version, bytes, dispatch, engine, level, tick_pre_tail;
    uint32_t configs, vertices, faces, calls, submissions, emitted, full;
    uint32_t checked_vertices, projection_mismatches, packet_mismatches;
    uint32_t overflow, flags, tick_completed, reserved[2];
} SceneHeader;
typedef struct SceneTransform {
    int16_t rotation[9]; uint16_t reserved;
    int32_t translation[3], center[2]; uint32_t focal;
} SceneTransform;
typedef struct SceneVertex {
    uint32_t sequence, source_token, transform, projection_slot;
    int16_t model[3], screen[2]; uint16_t valid;
    int32_t camera[3];
} SceneVertex;
typedef struct SceneFace {
    uint32_t packet_token, ot_slot, order, vertex[4];
    uint32_t page_selector, blend_mode, effective_clut, effective_red;
    uint16_t wire_bytes; uint8_t corners, full;
    uint8_t wire[52];
} SceneFace;
typedef struct SceneCall {
    uint32_t sequence, slot, args[3];
    uint8_t before[32], after[32];
} SceneCall;
#pragma pack(pop)

typedef char scene_header_is_88[sizeof(SceneHeader)==88?1:-1];
typedef char scene_transform_is_44[sizeof(SceneTransform)==44?1:-1];
typedef char scene_vertex_is_40[sizeof(SceneVertex)==40?1:-1];
typedef char scene_face_is_100[sizeof(SceneFace)==100?1:-1];
typedef char scene_call_is_84[sizeof(SceneCall)==84?1:-1];
#endif
