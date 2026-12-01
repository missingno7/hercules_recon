/* ENG3 address-taken frame programs. Signed (opcode, operand) words.
 * Each initializer ends at its observed {-1,0} restart record.
 * Reconstructed readable prefix; no original allocation/capacity claim.
 * Native roots, all incoming fields, interpreter and extent receipts:
 * evidence/campaign_s_dC_early_2026_12_01.json. */
typedef struct Eng3CommandPair { short opcode; short operand; } Eng3CommandPair;

/* RVA 0x33748: 9 observed pairs. */
Eng3CommandPair g_eng3_script_33748[9] = {
    { 85, 2 },
    { 87, 2 },
    { 89, 2 },
    { 91, 2 },
    { 93, 2 },
    { 95, 2 },
    { 97, 2 },
    { 99, 2 },
    { -1, 0 },
};
