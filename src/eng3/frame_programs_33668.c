/* ENG3 address-taken frame programs. Signed (opcode, operand) words.
 * Each initializer ends at its observed {-1,0} restart record.
 * Reconstructed readable prefix; no original allocation/capacity claim.
 * Native roots, all incoming fields, interpreter and extent receipts:
 * evidence/campaign_s_dC_early_2026_12_01.json. */
typedef struct Eng3CommandPair { short opcode; short operand; } Eng3CommandPair;

/* RVA 0x33668: 17 observed pairs. */
Eng3CommandPair g_eng3_script_33668[17] = {
    { 224, 2 },
    { 225, 2 },
    { 226, 2 },
    { 227, 2 },
    { 228, 2 },
    { 229, 2 },
    { 230, 2 },
    { 231, 2 },
    { 232, 2 },
    { 233, 2 },
    { 234, 2 },
    { 235, 2 },
    { 236, 2 },
    { 237, 2 },
    { 238, 2 },
    { 239, 2 },
    { -1, 0 },
};

/* RVA 0x336b0: 10 observed pairs. */
Eng3CommandPair g_eng3_script_336b0[10] = {
    { 190, 2 },
    { 191, 2 },
    { 192, 2 },
    { 193, 2 },
    { 194, 2 },
    { 195, 2 },
    { 196, 2 },
    { 197, 2 },
    { 198, 2 },
    { -1, 0 },
};
