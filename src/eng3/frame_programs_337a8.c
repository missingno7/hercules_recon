/* ENG3 address-taken frame programs. Signed (opcode, operand) words.
 * Each initializer ends at its observed {-1,0} restart record.
 * Reconstructed readable prefix; no original allocation/capacity claim.
 * Native roots, all incoming fields, interpreter and extent receipts:
 * evidence/campaign_s_dC_early_2026_12_01.json. */
typedef struct Eng3CommandPair { short opcode; short operand; } Eng3CommandPair;

/* RVA 0x337a8: 9 observed pairs. */
Eng3CommandPair g_eng3_script_337a8[9] = {
    { 301, 2 },
    { 302, 2 },
    { 303, 2 },
    { 304, 2 },
    { 305, 2 },
    { 306, 2 },
    { 307, 2 },
    { 308, 2 },
    { -1, 0 },
};
