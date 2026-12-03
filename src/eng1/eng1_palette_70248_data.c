/* F1 high palette owner. Native 0x446d6 fills exactly 32 WORDs ending at 0x70288; 0x4481e reads all 32. Loader-zero only. */
typedef char high_palette_word_is_two[(sizeof(unsigned short) == 2) ? 1 : -1];
unsigned short g_eng1_palette_70248[32];
