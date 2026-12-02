#ifndef HERCULES_PROBE_ENG3_EPOCH_H
#define HERCULES_PROBE_ENG3_EPOCH_H

#include <stdbool.h>
#include <stdint.h>

/* Diagnostic accounting only. PC1aeec increments context+38;1aeef/B059 can
 * return21 (B201), branch1aef6 to1acae, and1a560 clears+38 at1a5b0.
 * One neutral headless dispatch then publishes the old and new epoch frames.
 * Other counter/publication shapes stay errors; no game state is written. */
typedef struct ProbeEng3Epoch {
    uint32_t epoch, publications, dispatch;
    uint32_t prior_raw, prior_lives, prior_level, prior_mode, completed_counter;
    uint32_t before_counter, before_epoch, first_publication, count, resets;
    bool have_previous, active;
    const char *error;
} ProbeEng3Epoch;

static bool probe_eng3_epoch_error(ProbeEng3Epoch *e, const char *message)
{
    e->error = message;
    return false;
}

static bool probe_eng3_epoch_begin(ProbeEng3Epoch *e, uint32_t dispatch, uint32_t counter)
{
    if (e->active || dispatch != e->dispatch + 1)
        return probe_eng3_epoch_error(e, "unexpected ENG3 dispatch order");
    if (e->have_previous && counter != e->completed_counter)
        return probe_eng3_epoch_error(e, "ENG3 counter changed between dispatches");
    e->active = true;
    e->dispatch = dispatch;
    e->before_counter = counter;
    e->before_epoch = e->epoch;
    e->first_publication = e->publications + 1;
    e->count = e->resets = 0;
    return true;
}

static bool probe_eng3_epoch_publication(ProbeEng3Epoch *e, uint32_t raw,
                                         uint32_t level, uint32_t lives, uint32_t mode)
{
    if (!e->active || e->count >= 2)
        return probe_eng3_epoch_error(e, "unexpected ENG3 publication count");
    if (!e->have_previous) {
        if (raw != 0)
            return probe_eng3_epoch_error(e, "first ENG3 publication has a nonzero counter");
    } else if (raw == 0 && raw < e->prior_raw) {
        /* Life can already have been decremented during the death animation.
         * The original restart trigger is mode33, followed by init mode5. */
        if (e->count != 1 || e->resets || level != e->prior_level ||
            e->prior_mode != 33 || mode != 5 || lives > e->prior_lives ||
            e->prior_lives - lives > 1)
            return probe_eng3_epoch_error(e, "unexpected ENG3 counter decrease");
        ++e->epoch;
        ++e->resets;
    } else if (raw != e->prior_raw + 1 || level != e->prior_level) {
        return probe_eng3_epoch_error(e, "unexpected ENG3 publication counter");
    }
    e->prior_raw = raw;
    e->prior_lives = lives;
    e->prior_level = level;
    e->prior_mode = mode;
    e->have_previous = true;
    ++e->publications;
    ++e->count;
    return true;
}

static bool probe_eng3_epoch_end(ProbeEng3Epoch *e, uint32_t counter, uint32_t mode)
{
    if (!e->active || !e->count || counter != e->prior_raw + 1 ||
        (e->count == 2 ? e->resets != 1 || mode != 5 : e->resets != 0))
        return probe_eng3_epoch_error(e, "unexpected ENG3 dispatch completion/publication shape");
    e->completed_counter = counter;
    e->active = false;
    return true;
}

#endif
