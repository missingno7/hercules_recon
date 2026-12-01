/* ENG3 address-taken frame programs. Signed (opcode, operand) words.
 * Each initializer ends at its observed {-1,0} restart record.
 * Reconstructed readable prefix; no original allocation/capacity claim.
 * Native roots, all incoming fields, interpreter and extent receipts:
 * evidence/campaign_s_dC_early_2026_12_01.json. */
typedef struct Eng3CommandPair { short opcode; short operand; } Eng3CommandPair;

/* RVA 0x33770: 13 observed pairs. */
Eng3CommandPair g_eng3_script_33770[13] = {
    { 243, 2 },
    { 244, 2 },
    { 245, 2 },
    { 246, 2 },
    { 247, 2 },
    { 248, 2 },
    { -40, 25120 },
    { 249, 2 },
    { 250, 2 },
    { 251, 2 },
    { 252, 2 },
    { 253, 2 },
    { -1, 0 },
};
