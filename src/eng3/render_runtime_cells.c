/*
 * ENG3 loader-zero render cells in the zero tail of .data used by the 16240 handlers
 * (src/eng3/handlers_16240.cpp): one word and one byte-map pointer, both accessed whole.
 * This file is their single data-only definition; names keep the provisional labels.
 */
short g_engine_eng3_var;
unsigned char *g_map_cur;
