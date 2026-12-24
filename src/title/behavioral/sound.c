/* New 0x54f0 state, private to this TU.  The neighboring statics already
   defined in r04d80.c (s_restore_volume, fx_was_muted and s_fx_tick_parity) remain shared in place. */
static int g_29da8;
static int fx_sound_bank;
static int sample_index;
static TitleRec64 fx_pending_voice;
static int voice_index;
