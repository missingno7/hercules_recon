extern short g_eng1_angle_frames_056690[8][11];
extern short g_eng1_angle_frames_0567a8[8][11];
extern short g_eng1_angle_frames_0568c0[8][11];
extern short g_eng1_angle_frames_0569d8[8][11];
extern short g_eng1_angle_frames_056af0[8][11];
extern short g_eng1_angle_frames_056c08[8][11];
extern short g_eng1_angle_frames_056d20[8][11];
extern short g_eng1_angle_frames_056e38[8][11];
extern short g_eng1_angle_frames_056f50[4][11];
extern short g_eng1_angle_frames_056ff0[4][11];
extern short g_eng1_angle_frames_057090[4][11];
extern short g_eng1_angle_frames_057130[4][11];
extern short g_eng1_angle_frames_0571d0[4][11];
extern short g_eng1_angle_frames_057270[4][11];
extern short g_eng1_angle_frames_057310[4][11];
extern short g_eng1_angle_frames_0573b0[4][11];
short *g_57498[16] = {
    &g_eng1_angle_frames_056690[0][0],
    &g_eng1_angle_frames_0567a8[0][0],
    &g_eng1_angle_frames_0568c0[0][0],
    &g_eng1_angle_frames_0569d8[0][0],
    &g_eng1_angle_frames_056af0[0][0],
    &g_eng1_angle_frames_056c08[0][0],
    &g_eng1_angle_frames_056d20[0][0],
    &g_eng1_angle_frames_056e38[0][0],
    &g_eng1_angle_frames_056f50[0][0],
    &g_eng1_angle_frames_056ff0[0][0],
    &g_eng1_angle_frames_057090[0][0],
    &g_eng1_angle_frames_057130[0][0],
    &g_eng1_angle_frames_0571d0[0][0],
    &g_eng1_angle_frames_057270[0][0],
    &g_eng1_angle_frames_057310[0][0],
    &g_eng1_angle_frames_0573b0[0][0],
};

/* ENG1 0x574d8: native 0x1c3f0 supplies indices 0..7 to 0x1c4d0; effect readers use 84-byte stride and the observed DWORD field offsets, with no fabricated fields beyond that row stride.
 * Minimum native-backed typed storage; no historical TU/capacity claim. */
typedef struct Placement { long x,y,z,ax,ay,az,ox,oy,oz,bend,unused0,unused1,unused2,follow,unused3,unused4,min_x,max_x,ex,ey,ez; } Placement;
typedef char placement_size84[sizeof(Placement)==84?1:-1];
Placement g_574d8[8] = {
    { 70909952, 53936128, 37158912, 997, 0, 0, -15, -56, -125, 10, 0, 0, 0, 29, 0, 0, 1040, 1120, 0, 0, 2097152 },
    { 97648640, 48431104, 34406400, 934, 0, 0, 79, 8, -5, 8, 0, 0, 0, 29, 0, 0, 1144, 1760, 0, 0, 2097152 },
    { 119668736, 50331648, 47251456, 899, 0, 0, 68, 8, -5, 21, 0, 0, 0, 29, 0, 0, 1722, 2032, 0, 0, 2097152 },
    { 141950976, 48431104, 35586048, 934, 0, 0, -31, 8, -5, 10, 0, 0, 0, 29, 0, 0, 1920, 2512, 0, 0, 2097152 },
    { 161284096, 50331648, 47251456, 899, 0, 0, -98, 8, -5, 21, 0, 0, 0, 29, 0, 0, 2464, 2720, 0, 0, 2097152 },
    { 186646528, 49217536, 34799616, 934, 0, 0, -125, 8, -5, 9, 0, 0, 0, 29, 0, 0, 2560, 3168, 0, 0, 2097152 },
    { 220659712, 53936128, 37158912, 1002, 0, 0, -15, -56, -125, 10, 0, 0, 0, 29, 0, 0, 3336, 3440, 0, 0, 2097152 },
    { 141950976, 49152000, 43057152, 934, 0, 0, -31, 8, -5, 17, 0, 0, 0, 29, 0, 0, 1776, 2560, 0, 0, 2097152 },
};
