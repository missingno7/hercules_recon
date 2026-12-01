/* ENG3 address-taken frame programs. Signed (opcode, operand) words.
 * Each initializer ends at its observed {-1,0} restart record.
 * Reconstructed readable prefix; no original allocation/capacity claim.
 * Native roots, all incoming fields, interpreter and extent receipts:
 * evidence/campaign_s_dC_middle_2026_12_01.json. */
typedef struct Eng3CommandPair { short opcode; short operand; } Eng3CommandPair;

/* RVA 0x355b0: 7 observed pairs. */
Eng3CommandPair g_eng3_script_355b0[7] = {
    { 378, 2 },
    { 377, 2 },
    { 376, 2 },
    { 375, 2 },
    { 374, 2 },
    { 373, 2 },
    { -1, 0 },
};
