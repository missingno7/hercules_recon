/* ENG3 measured initialized prefix. Signed opcode/operand pairs through the first restart/return command, as read by the signed-pair interpreter.
 * Complete compiler storage is compared with a unique native file payload.
 * No native allocation end, capacity or source-type identity is claimed. */
typedef struct Eng3CommandPair { short opcode; short operand; } Eng3CommandPair;
Eng3CommandPair g_eng3_script_33710[13] = {
    { 101, 1 },
    { 104, 1 },
    { 106, 1 },
    { 108, 1 },
    { 110, 1 },
    { 112, 1 },
    { 114, 1 },
    { 116, 1 },
    { 118, 1 },
    { 120, 1 },
    { 122, 1 },
    { 124, 1 },
    { -1, 0 }
};

/* Separately addressed restart command, rooted by native HIGHLOW cell 0x3387c. */
Eng3CommandPair g_eng3_script_33744 = { -1, 0 };
