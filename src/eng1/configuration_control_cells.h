#ifndef HERCULES_ENG1_CONFIGURATION_CONTROL_CELLS_H
#define HERCULES_ENG1_CONFIGURATION_CONTROL_CELLS_H

/* Independent physical scalar views, not one inferred contiguous object.
 * 280f0 scatters the selected ConfigurationRow72 fields into these cells.
 * The DWORDs carry x86 address bits; Callback12/Callback8 and the other
 * typed pointees remain consumer views. A pointer's stride does not bound
 * its table. See evidence/own6_eng1_owners/ownership.json.
 */
extern unsigned long g_configuration_dword_71370;
extern unsigned long g_configuration_dword_7137c;
extern unsigned long g_configuration_dword_71384;
extern unsigned long g_configuration_dword_71388;
extern unsigned long g_configuration_dword_71390;
extern unsigned long g_configuration_dword_71398;
extern unsigned long g_configuration_dword_7139c;
extern unsigned long g_configuration_dword_713a4;
extern unsigned long g_configuration_dword_713b0;
extern unsigned long g_configuration_dword_713bc;
extern unsigned long g_configuration_dword_713c0;
extern unsigned short g_configuration_word_71374;
extern unsigned short g_configuration_word_71378;
extern unsigned short g_configuration_word_71380;
extern unsigned short g_configuration_word_7138c;
extern unsigned short g_configuration_word_71394;
extern unsigned short g_configuration_word_713a0;
extern unsigned short g_configuration_word_713a8;
extern unsigned short g_configuration_word_713aa;
extern unsigned short g_configuration_word_713ac;
extern unsigned short g_configuration_word_713b4;
extern unsigned short g_configuration_word_713b6;
extern unsigned short g_configuration_word_713b8;
extern unsigned short g_configuration_word_713ba;
extern unsigned short g_configuration_word_713c4;

typedef char eng1_configuration_word_is_two[sizeof(unsigned short) == 2 ? 1 : -1];
typedef char eng1_configuration_address_is_four[sizeof(unsigned long) == 4 ? 1 : -1];
#endif
