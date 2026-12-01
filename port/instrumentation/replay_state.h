#ifndef HERCULES_REPLAY_STATE_H
#define HERCULES_REPLAY_STATE_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

enum replay_type {
    REPLAY_U8 = 1, REPLAY_U16, REPLAY_U32, REPLAY_I16, REPLAY_I32,
    REPLAY_BOOL, REPLAY_ID
};

struct replay_field {
    const char *name;
    enum replay_type type;
    int64_t number;
    const char *identifier;
};

/* The sink returns nonzero on success. A zero result invalidates the snapshot. */
typedef int (*replay_write)(void *context, const void *bytes, size_t length);

/* Caller supplies the reviewed projection in bytewise name order. */
int replay_write_state(const struct replay_field *fields, size_t count,
                       replay_write write, void *context);

#ifdef __cplusplus
}
#endif

#endif
