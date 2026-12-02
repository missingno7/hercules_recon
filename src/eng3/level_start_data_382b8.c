/* ENG3 resource-ID lists, host LevelSonix records and typed start records.
 * 0xff terminates each byte ID list. The host 0x16b0 reader treats leading
 * 0xff as a three-byte volume header, optional 0xfe as a two-byte override,
 * then reads music/SFX IDs to the final 0xff. No raw structured byte dumps. */
/* PsyQ LDBASE member widths, with the PC HIGHLOW sprite-list field typed as a pointer. */
typedef struct LevelStart {
    unsigned short Xpos, Ypos;
    unsigned char layer, map, dir;
    void *SprDbase;
    unsigned short MapX, MapY, CamXpos, CamYpos, CamZpos, CamType;
} LevelStart;
typedef struct LevelSound {
    unsigned char volume_tag, music_volume, sfx_volume, music;
    unsigned char sfx[2], end;
} LevelSound;
typedef struct ExtendedLevelSound {
    unsigned char volume_tag, music_volume, sfx_volume, override_tag, override_value, music;
    unsigned char sfx[2], end;
} ExtendedLevelSound;
typedef char level_start_size[sizeof(LevelStart)==24?1:-1];
unsigned char g_eng3_resource_ids_382b8[2] = { 1, 255 };
unsigned char g_eng3_resource_ids_382bc[4] = { 3, 2, 8, 255 };
LevelSound g_eng3_level_sound_382c0 = { 255, 70, 110, 2, { 15, 27 }, 255 };
LevelStart g_eng3_starts_382c8[8] = {
    { 32, 448, 0, 0, 0, g_eng3_resource_ids_382bc, 0, 0, 0, 448, 0, 0 },
    { 512, 448, 0, 0, 0, g_eng3_resource_ids_382bc, 0, 0, 0, 192, 0, 0 },
    { 512, 448, 0, 1, 0, g_eng3_resource_ids_382bc, 0, 0, 0, 192, 0, 0 },
    { 512, 448, 0, 2, 0, g_eng3_resource_ids_382bc, 0, 0, 0, 192, 0, 0 },
    { 512, 448, 0, 3, 0, g_eng3_resource_ids_382bc, 0, 0, 0, 192, 0, 0 },
    { 512, 448, 0, 4, 0, g_eng3_resource_ids_382bc, 0, 0, 0, 192, 0, 0 },
    { 512, 448, 0, 5, 0, g_eng3_resource_ids_382bc, 0, 0, 0, 192, 0, 0 },
    { 512, 448, 0, 6, 0, g_eng3_resource_ids_382bc, 0, 0, 0, 192, 0, 0 },
};
unsigned char g_eng3_resource_ids_38388[2] = { 1, 255 };
unsigned char g_eng3_resource_ids_38390[6] = { 6, 5, 7, 2, 8, 255 };
LevelSound g_eng3_level_sound_38398 = { 255, 75, 110, 8, { 21, 33 }, 255 };
LevelStart g_eng3_starts_383a0[6] = {
    { 0, 448, 0, 0, 0, g_eng3_resource_ids_38390, 0, 0, 256, 0, 0, 0 },
    { 0, 448, 0, 0, 0, g_eng3_resource_ids_38390, 0, 0, 256, 0, 0, 0 },
    { 0, 448, 0, 1, 0, g_eng3_resource_ids_38390, 0, 0, 256, 0, 0, 0 },
    { 0, 448, 0, 2, 0, g_eng3_resource_ids_38390, 0, 0, 256, 0, 0, 0 },
    { 1920, 448, 0, 0, 0, g_eng3_resource_ids_38390, 0, 0, 256, 0, 0, 0 },
    { 1920, 448, 0, 0, 0, g_eng3_resource_ids_38390, 0, 0, 256, 0, 0, 0 },
};
unsigned char g_eng3_resource_ids_38430[2] = { 1, 255 };
unsigned char g_eng3_resource_ids_38438[5] = { 4, 2, 8, 9, 255 };
ExtendedLevelSound g_eng3_level_sound_38440 = { 255, 70, 110, 254, 40, 10, { 35, 23 }, 255 };
LevelStart g_eng3_starts_38450[6] = {
    { 0, 0, 0, 0, 0, g_eng3_resource_ids_38438, 0, 0, 256, 0, 0, 0 },
    { 1024, 0, 0, 0, 0, g_eng3_resource_ids_38438, 0, 0, 256, 0, 0, 0 },
    { 1024, 0, 0, 1, 0, g_eng3_resource_ids_38438, 0, 0, 256, 0, 0, 0 },
    { 1024, 0, 0, 2, 0, g_eng3_resource_ids_38438, 0, 0, 256, 0, 0, 0 },
    { 1024, 0, 0, 3, 0, g_eng3_resource_ids_38438, 0, 0, 256, 0, 0, 0 },
    { 1024, 0, 0, 4, 0, g_eng3_resource_ids_38438, 0, 0, 256, 0, 0, 0 },
};
