#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "../src/shared/engine_interface.h"
#include "../src/eng1/resource_runtime_data.h"

typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef short s16;
typedef unsigned long u32;


extern void resource_rebuild_blob(void);
extern void resource_select_group(int);
extern void resource_rebuild_group_rows(void);

EngineInterface g_engine_interface;
u8 g_packed_byte_70cf0;
u8 g_packed_byte_70cf1;
u8 g_packed_byte_70cf2;
signed char g_active_category_70cfe;
u8 g_mode_table_value_70d00;
signed char g_active_row_70d01;
short g_selected_width_70d12;
s16 g_element_width_70d14;
u8 *g_header_pointer_70d28;
u8 *g_header_pointer_70d2c;
u8 *g_header_pointer_70d30;
u8 *g_header_pointer_70d34;
u8 *g_header_pointer_70d38;
u8 *g_header_pointer_70d3c;
u8 *g_header_pointer_70d40;
u8 *g_header_pointer_70d44;
u8 *g_header_pointer_70d4c;
u8 *g_header_pointer_70d50;
u8 *g_header_pointer_70d54;
u8 *g_header_pointer_70d58;
u8 *g_header_pointer_70d48;
u8 *g_allocated_row_slots_71e40[32];
ResourceRebindState g_resource_rebind_state_70d5c;

void __cdecl eng1_incomplete_behavior(unsigned long rva, const char *reason)
{
    printf("unexpected incomplete behavior 0x%lx: %s\n", rva, reason);
    exit(0xe1);
}

u8 g_mode_lookup_5df0b[256];

static ResourceCallbackContext context;
static u8 blob[0x400];
static u8 row_block[128];
static unsigned long checks;
static unsigned long failures;

static void check(const char *label, int passed)
{
    ++checks;    if (!passed) {
        ++failures;
        printf("FAIL: %s\n", label);
    }
}

static void relative_field(u8 *field, u8 *target)
{
    *(u32 *)field = (u32)(target - field);
}

static void make_root_row(u8 *row, u8 groups, u8 flag,
                          u16 selected_width, s16 element_width,
                          s16 data_bytes, u32 a, u32 b, u32 c)
{
    row[0] = groups;
    row[2] = flag;
    *(u16 *)(row + 4) = selected_width;
    *(u16 *)(row + 6) = (u16)element_width;
    *(s16 *)(row + 0x0a) = data_bytes;
    *(u32 *)(row + 0x0c) = a;
    *(u32 *)(row + 0x10) = b;
    *(u32 *)(row + 0x14) = c;
}

static int reference_setup(void)
{
    int i;

    memset(blob, 0, sizeof(blob));
    memset(row_block, 0, sizeof(row_block));
    memset(&context, 0, sizeof(context));
    context.unknown_000[0] = 1;
    g_engine_interface.context_004 = &context;
    g_resource_root = blob;
    g_active_category_70cfe = 0;
    g_active_row_70d01 = 0;
    g_mode_lookup_5df0b[28] = 0xa5;

    *(u16 *)(blob + 8) = 2;
    *(u16 *)(blob + 0x0a) = 1;
    *(u16 *)(blob + 0x0c) = 2;
    *(u16 *)(blob + 0x0e) = 3;
    *(u16 *)(blob + 0x10) = 4;
    *(u16 *)(blob + 0x12) = 5;
    relative_field(blob + 0x24, blob + 0x124);
    relative_field(blob + 0x28, blob + 0x0a8);
    *(u32 *)(blob + 0x2c) = 0x00776655UL;
    relative_field(blob + 0x30, blob + 0x100);
    relative_field(blob + 0x34, blob + 0x180);
    relative_field(blob + 0x38, blob + 0x078);
    relative_field(blob + 0x3c, blob + 0x080);
    relative_field(blob + 0x40, blob + 0x088);
    relative_field(blob + 0x44, blob + 0x090);
    make_root_row(blob + 0x100, 3, 0x44, 0x1234, 6, 12, 5, 7, 9);
    make_root_row(blob + 0x180, 2, 0x55, 0x2345, 4, 8, 3, 6, 0);
    make_root_row(blob + 0x1c0, 1, 0x66, 0x3456, 2, 4, 11, 0, 0);

    for (i = 0; i < 15; ++i) {
        g_reset_dwords_70d70[i] = 0x12345678UL;
        g_reset_words_70dae[i] = 0x5678;
    }

    resource_rebuild_blob();
    check("root parser stores measured low-byte header fields",
          g_root_count_70ed0 == 2 && g_root_count_70ed1 == 4 &&
          g_root_count_70ed2 == 5 && g_root_count_70ed3 == 1 &&
          g_header_byte_70ecd == 3 && g_clear_byte_70ecc == 0);
    check("root-relative fields resolve from each encoded field",
          g_header_pointer_70d28 == blob + 0x124 &&
          g_header_pointer_70d30 == blob + 0x0a8 &&
          g_header_pointer_70d58 == blob + 0x078 &&
          g_header_pointer_70d54 == blob + 0x080 &&
          g_header_pointer_70d50 == blob + 0x088 &&
          g_header_pointer_70d44 == blob + 0x090);
    check("root cursor and descriptor bytes use their distinct offsets",
          g_header_pointer_70d34 == blob + 0x048 &&
          g_header_pointer_70d2c == blob + 0x04c &&
          g_header_pointer_70d38 == blob + 0x05c &&
          g_header_pointer_70d3c == blob + 0x06c &&
          g_header_pointer_70d4c == blob + 0x080 &&
          g_header_pointer_70d40 == blob + 0x084 &&
          g_packed_byte_70cf0 == 0x55 && g_packed_byte_70cf1 == 0x66 &&
          g_packed_byte_70cf2 == 0x77 && g_mode_table_value_70d00 == 0xa5);
    check("root entry table points into the movable blob and row setup runs",
          g_root_group_rows_70d5c[0] == blob + 0x100 &&
          g_root_group_rows_70d5c[1] == blob + 0x180 &&
          g_group_count_70ece == 3 && g_group_flag_70ecf == 0x44 &&
          g_selected_width_70d12 == 0x1234 && g_element_width_70d14 == 6);
    check("selected row establishes cumulative lengths and exact reset prefix",
          g_group_reset_count_70dac == 0 &&
          g_resource_group_state_70e4c.cumulative_by_row[0] == 5 &&
          g_resource_group_state_70e4c.cumulative_by_row[1] == 12 &&
          g_resource_group_state_70e4c.cumulative_by_row[2] == 21 &&
          g_header_pointer_70d6c == blob + 0x116 &&
          g_header_pointer_70d48 == blob + 0x118);
    for (i = 0; i < 15; ++i) {
        if (g_reset_dwords_70d70[i] != 0 || g_reset_words_70dae[i] != 0)
            failures++;
    }

    *(u16 *)(row_block + 0) = 10;
    *(s16 *)(row_block + 2) = 1;
    *(s16 *)(row_block + 4) = 3;
    *(s16 *)(row_block + 6) = 4;
    g_active_category_70cfe = 1;
    g_active_row_70d01 = 2;
    g_allocated_row_slots_71e40[10] = row_block;
    g_resource_root = 0;
    resource_rebuild_group_rows();
    check("row rebuild loads separate allocated owner slot after root moves",
          g_rebuilt_row_offsets_70e0c[0] == 1 &&
          g_rebuilt_row_offsets_70e0c[1] == 3 &&
          g_rebuilt_row_offsets_70e0c[2] == 4 &&
          g_rebuilt_row_offsets_70e0c[16] == 10 &&
          g_rebuilt_row_offsets_70e0c[17] == 10 &&
          g_rebuilt_row_offsets_70e0c[18] == 10 &&
          g_rebuilt_row_pointers_70dcc[0] == row_block + 8 &&
          g_rebuilt_row_pointers_70dcc[1] == row_block + 32 &&
          g_rebuilt_row_pointers_70dcc[2] == row_block + 104);

    g_root_group_rows_70d5c[2] = blob + 0x1c0;
    resource_select_group(2);
    check("selector accepts the signed upper boundary row table slot",
          g_group_count_70ece == 1 && g_group_flag_70ecf == 0x66 &&
          g_selected_width_70d12 == 0x3456 &&
          g_resource_group_state_70e4c.cumulative_by_row[0] == 11);
    resource_select_group(3);
    check("selector above signed upper boundary leaves current row state",
          g_group_count_70ece == 1 && g_group_flag_70ecf == 0x66 &&
          g_selected_width_70d12 == 0x3456);

    return failures ? 1 : 0;
}

/* All production callees are separate TUs. The signed selector adapter is a
 * test-only ABI boundary: current provisional engine/host signedness differs,
 * while the real reclaim caller always supplies physical zero. */
typedef union PoolWord PoolWord;
union PoolWord {u32 descriptor;void **owner_slot;};
typedef struct HostPoolState {
    PoolWord *starts[4],*ends[4];
    u8 *saved_arena;u32 saved_bytes;
    PoolWord *bulk_first_header;u32 bulk_first_words;
} HostPoolState;
HostPoolState g_host_pool;
const char g_fmt_init_pool[]="init",g_fmt_alloc_failed[]="old";
const char g_fmt_alloc[]="alloc",g_fmt_free[]="free",g_fmt_compact[]="compact";
extern void initialize_pool(u8 *,u32,u32);
extern void *host_allocate(void **,u32,u32);
extern void host_free(void *);
extern u32 compact_all_wrapper(u32);
extern void resource_reclaim(int);
static PoolWord arena[2048];
static unsigned long compact_calls;
static u32 __cdecl compact_zero(int selector) {
    check("real reclaim supplies pool selector zero",selector==0);
    ++compact_calls;return compact_all_wrapper((u32)selector);
}
int main(void) {
    void *filler=0;
    u8 *old_root,*old_row;
    if(reference_setup())return 2;
    memset(&g_host_pool,0,sizeof(g_host_pool));
    initialize_pool((u8 *)arena,sizeof(arena),0);
    check("allocate trailing block to create movable gap",host_allocate(&filler,128,0)!=0);
    g_resource_root=0;
    check("allocate movable blob through its real owner slot",
          host_allocate((void **)&g_resource_root,sizeof(blob),0)==g_resource_root && g_resource_root!=0);
    memcpy(g_resource_root,blob,sizeof(blob));
    g_allocated_row_slots_71e40[10]=0;
    check("allocate row block through a distinct real owner slot",
          host_allocate((void **)&g_allocated_row_slots_71e40[10],sizeof(row_block),0)==g_allocated_row_slots_71e40[10] && g_allocated_row_slots_71e40[10]!=0);
    memcpy(g_allocated_row_slots_71e40[10],row_block,sizeof(row_block));
    old_root=g_resource_root;old_row=g_allocated_row_slots_71e40[10];
    host_free(filler);
    check("free clears actual trailing owner",filler==0);
    g_engine_interface.compact_pool_034=compact_zero;
    resource_reclaim(0);
    check("real host compaction relocates both independent owners",
          compact_calls==1 && g_resource_root!=old_root && g_allocated_row_slots_71e40[10]!=old_row);
    check("blob rebuild consumes compacted root",g_header_pointer_70d28==g_resource_root+0x124 && g_root_group_rows_70d5c[1]==g_resource_root+0x180);
    check("selected root metadata feeds independent row rebuild",
          g_group_count_70ece==2 && g_element_width_70d14==4 &&
          g_rebuilt_row_pointers_70dcc[0]==g_allocated_row_slots_71e40[10]+8 &&
          g_rebuilt_row_pointers_70dcc[1]==g_allocated_row_slots_71e40[10]+24);
    check("relative row data survives relocation",g_rebuilt_row_offsets_70e0c[0]==1 && g_rebuilt_row_offsets_70e0c[1]==3 && g_rebuilt_row_offsets_70e0c[16]==10);
    old_root=g_resource_root;old_row=g_allocated_row_slots_71e40[10];
    resource_reclaim(1);
    check("wait-mode completes against real compact result",
          compact_calls==2 && g_resource_root==old_root && g_allocated_row_slots_71e40[10]==old_row);
    printf("resource pool pipeline: %lu checks, %lu failures\n",checks,failures);
    return failures?1:0;
}
