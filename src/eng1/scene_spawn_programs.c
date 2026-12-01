/* ENG1 0x64ae8..0x64d80 scene spawner command/delay programs.
 * Native 0x3ba00 reads one opcode and, except for opcode zero, one delay.
 * Keep each full zero-command terminal and symbolic selector pointers.
 * The table's 22 observed cells do not prove an arbitrary index domain. */
long g_scene_spawn_program_64ae8[5] = {
    1, 240,
    1, 240,
    0
};

long g_scene_spawn_program_64b00[7] = {
    1, 240,
    1, 240,
    1, 240,
    0
};

long g_scene_spawn_program_64b20[9] = {
    1, 240,
    1, 240,
    1, 240,
    1, 240,
    0
};

long g_scene_spawn_program_64b48[5] = {
    3, 180,
    3, 180,
    0
};

long g_scene_spawn_program_64b60[7] = {
    3, 180,
    3, 180,
    3, 180,
    0
};

long g_scene_spawn_program_64b80[9] = {
    3, 180,
    3, 180,
    3, 180,
    3, 180,
    0
};

long g_scene_spawn_program_64ba8[5] = {
    2, 180,
    2, 180,
    0
};

long g_scene_spawn_program_64bc0[7] = {
    2, 180,
    2, 180,
    2, 180,
    0
};

long g_scene_spawn_program_64be0[9] = {
    2, 180,
    2, 180,
    2, 180,
    2, 180,
    0
};

long g_scene_spawn_program_64c08[5] = {
    4, 180,
    4, 180,
    0
};

long g_scene_spawn_program_64c20[7] = {
    4, 180,
    4, 180,
    4, 180,
    0
};

long g_scene_spawn_program_64c40[9] = {
    4, 180,
    4, 180,
    4, 180,
    4, 180,
    0
};

long g_scene_spawn_program_64c68[5] = {
    5, 180,
    5, 180,
    0
};

long g_scene_spawn_program_64c80[7] = {
    5, 180,
    5, 180,
    5, 180,
    0
};

long g_scene_spawn_program_64ca0[9] = {
    5, 180,
    5, 180,
    5, 180,
    5, 180,
    0
};

long g_scene_spawn_program_64cc8[3] = {
    2, 600,
    0
};

long g_scene_spawn_program_64cd8[9] = {
    3, 1,
    3, 240,
    3, 1,
    3, 240,
    0
};

long g_scene_spawn_program_64d00[9] = {
    4, 240,
    3, 1,
    3, 180,
    4, 180,
    0
};

long *g_script_table_64d28[22] = {
    g_scene_spawn_program_64ae8,
    g_scene_spawn_program_64cd8,
    g_scene_spawn_program_64c68,
    g_scene_spawn_program_64ba8,
    g_scene_spawn_program_64ae8,
    g_scene_spawn_program_64d00,
    g_scene_spawn_program_64c08,
    g_scene_spawn_program_64c68,
    g_scene_spawn_program_64ae8,
    g_scene_spawn_program_64ae8,
    g_scene_spawn_program_64d00,
    g_scene_spawn_program_64cc8,
    g_scene_spawn_program_64cc8,
    g_scene_spawn_program_64cc8,
    g_scene_spawn_program_64cc8,
    g_scene_spawn_program_64cc8,
    g_scene_spawn_program_64cc8,
    g_scene_spawn_program_64cc8,
    g_scene_spawn_program_64cc8,
    g_scene_spawn_program_64cc8,
    g_scene_spawn_program_64cc8,
    g_scene_spawn_program_64cc8,
};
