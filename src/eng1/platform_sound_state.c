/* ENG1 platform sound latch, native RVA 0x70004. All 21 native accesses
 * in the five player-scene platform handlers are WORD operations. The native
 * .data virtual tail supplies initial zero; starting SFX increments the latch,
 * stopping SFX clears it. No explicit initializer or neighbor storage.
 * See evidence/F1_init_35_platform_sound.json. This grouping claims no
 * original translation-unit identity. */
short g_platform_sound_70004;
