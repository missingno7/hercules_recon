/* ENG3 HUD target table: 0x17210 clamps positive selection values to 9.
 * Eight image slots are read by the 0x16f30 loop i=0..7. The pointed-to
 * signed-pair owners are separately placed by the dC follower package. */
typedef struct Eng3CommandPair { short opcode; short operand; } Eng3CommandPair;
extern Eng3CommandPair g_eng3_script_377f8[];
extern Eng3CommandPair g_eng3_script_37860[];
extern Eng3CommandPair g_eng3_script_378c8[];
extern Eng3CommandPair g_eng3_script_37930[];
extern Eng3CommandPair g_eng3_script_37998[];
extern Eng3CommandPair g_eng3_script_37a00[];
extern Eng3CommandPair g_eng3_script_37a68[];
short g_eng3_targets_38068[10] = { 5, 17, 29, 41, 53, 65, 77, 89, 101, 113 };
Eng3CommandPair *g_eng3_images_38080[8] = {
    g_eng3_script_377f8, g_eng3_script_37860, g_eng3_script_378c8, g_eng3_script_37930, g_eng3_script_37998, g_eng3_script_37a00, g_eng3_script_37860, g_eng3_script_37a68
};
