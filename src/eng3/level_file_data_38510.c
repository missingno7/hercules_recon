/* ENG3 level descriptors. Version tags retain their original text initializers
 * and expose the existing first-DWORD view. No address integers stand in for pointers. */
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
typedef struct LevelFiles { char *map; unsigned long file_bytes, extra_bytes; LevelStart *starts; void *resources, *sonix; } LevelFiles;
typedef union PackedVersion { char text[5]; unsigned long packed; } PackedVersion;
extern unsigned char g_eng3_resource_ids_382b8[2];
extern unsigned char g_eng3_resource_ids_38388[2];
extern unsigned char g_eng3_resource_ids_38430[2];
extern LevelStart g_eng3_starts_382c8[8];
extern LevelStart g_eng3_starts_383a0[6];
extern LevelStart g_eng3_starts_38450[6];
extern LevelSound g_eng3_level_sound_382c0;
extern LevelSound g_eng3_level_sound_38398;
extern ExtendedLevelSound g_eng3_level_sound_38440;
PackedVersion g_eng3_version_38510 = { "i1.4" };
PackedVersion g_eng3_version_38518 = { "i1.a" };
long g_eng3_unknown_38520 = 320;
LevelFiles eng1_descriptor_rows_5a690[12] = {
    { 0, 0, 0, 0, 0, 0 },
    { 0, 0, 0, 0, 0, 0 },
    { "O:\\GAUNTLET\\", 1220136, 0, g_eng3_starts_382c8, g_eng3_resource_ids_382b8, &g_eng3_level_sound_382c0 },
    { 0, 0, 0, 0, 0, 0 },
    { 0, 0, 0, 0, 0, 0 },
    { 0, 0, 0, 0, 0, 0 },
    { 0, 0, 0, 0, 0, 0 },
    { 0, 0, 0, 0, 0, 0 },
    { "O:\\CYCLOPS\\", 1200516, 0, g_eng3_starts_383a0, g_eng3_resource_ids_38388, &g_eng3_level_sound_38398 },
    { 0, 0, 0, 0, 0, 0 },
    { "O:\\TORMENT\\", 1085500, 0, g_eng3_starts_38450, g_eng3_resource_ids_38430, &g_eng3_level_sound_38440 },
    { 0, 0, 0, 0, 0, 0 },
};
