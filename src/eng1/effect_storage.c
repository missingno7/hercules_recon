/* Effect state: field widths and the seven-record scan follow the native code.
 * The separately checked extent is a minimum; no runtime index bound is claimed. */
typedef struct NStype NStype;
typedef struct Slot {
 NStype *actor,*effect,*extra;
 long program,old_x,target_x,bend,shift,state,fall,timer,delay,tracking,sound,unknown_38,override,aim,sequence;
} Slot;
typedef char slot_size[(sizeof(Slot)==72)?1:-1];
Slot g_6f188[7];
NStype *g_6f3f4;
long g_6f3ec,g_6f460,g_6f3e8,g_6f440,g_6f464;
long g_scene_cell_6f44c,g_scene_cell_6f454,g_scene_cell_6efb8;
long g_scene_cell_6f3f8,g_scene_cell_6f444,g_scene_cell_6f448,g_scene_cell_6f3e4;

/* Native1ac10 selects/reloads independent program pointer cells;
 *1b761..1b7e2 advance and restore the cursor. Four bytes each, loader-zero. */
long *g_scene_current_palette_6f3c8, *g_scene_palette_6f3cc;
