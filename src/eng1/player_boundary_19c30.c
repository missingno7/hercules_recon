/* Independent PC boundary-entry reconstruction. This reference unit is not a
 * production provider: root-header and row-table ownership/capacity must still
 * be reviewed before integration. Views and function names are provisional.
 * Preserve the original X upper-bound comparison/store asymmetry. */
typedef unsigned long BoundaryDword;
typedef struct BoundaryActor { long x, y, z; } BoundaryActor;
typedef struct BoundaryHeader {
    unsigned char prefix[4];
    unsigned short width, height;
} BoundaryHeader;
extern void *g_title_frame_main_pool;
extern short g_camera_flags_70d10;
extern signed char g_special_frame_index_value;
extern unsigned char *g_root_group_rows_70d5c[];
extern short g_rebuilt_row_offsets_70e0c[];
#define BOUNDARY_ACTOR() ((BoundaryActor *)g_title_frame_main_pool)
#define BOUNDARY_HEADER() ((BoundaryHeader *)(void *)g_root_group_rows_70d5c[(int)g_special_frame_index_value])

void eng1_19c30(void)
{
    BoundaryDword width;
    long bound;
    if (g_camera_flags_70d10 & 1)
        return;
    if (BOUNDARY_ACTOR()->x < 0x400000)
        BOUNDARY_ACTOR()->x = 0x400000;
    width = (BoundaryDword)BOUNDARY_HEADER()->width << 22;
    bound = (long)(width - 0x400000UL);
    if (BOUNDARY_ACTOR()->x > bound)
        BOUNDARY_ACTOR()->x = (long)(width - 0x40UL);
    if (BOUNDARY_ACTOR()->x > 0xc00000) {
        width = ((BoundaryDword)BOUNDARY_HEADER()->width - 3UL) << 22;
        if (BOUNDARY_ACTOR()->x < (long)width) {
            bound = (long)((BoundaryDword)((long)g_rebuilt_row_offsets_70e0c[16] + 3L) << 22);
            if (BOUNDARY_ACTOR()->x < bound)
                BOUNDARY_ACTOR()->x = bound;
            bound = (long)((BoundaryDword)((long)g_rebuilt_row_offsets_70e0c[0] +
                (long)g_rebuilt_row_offsets_70e0c[16] - 3L) << 22);
            if (BOUNDARY_ACTOR()->x > bound)
                BOUNDARY_ACTOR()->x = bound;
        }
    }
}

void eng1_19d30(void)
{
    long bound;
    if (BOUNDARY_ACTOR()->y < 0x400000)
        BOUNDARY_ACTOR()->y = 0x400000;
    bound = (long)((BoundaryDword)BOUNDARY_HEADER()->height << 22);
    if (BOUNDARY_ACTOR()->y > bound)
        BOUNDARY_ACTOR()->y = bound;
}
