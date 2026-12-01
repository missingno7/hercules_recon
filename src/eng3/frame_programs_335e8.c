/* ENG3 address-taken frame programs. Signed (opcode, operand) words.
 * Each initializer ends at its observed {-1,0} restart record.
 * Reconstructed readable prefix; no original allocation/capacity claim.
 * Native roots, all incoming fields, interpreter and extent receipts:
 * evidence/campaign_s_dC_early_2026_12_01.json. */
typedef struct Eng3CommandPair { short opcode; short operand; } Eng3CommandPair;

/* RVA 0x335e8: 9 observed pairs. */
Eng3CommandPair g_eng3_script_335e8[9] = {
    { 162, 2 },
    { 163, 2 },
    { 164, 2 },
    { 165, 2 },
    { 166, 2 },
    { 167, 2 },
    { 168, 2 },
    { 169, 2 },
    { -1, 0 },
};
