#include <string.h>

/* One shared-scratch view; these external bounds are intentionally unknown. */
extern char g_archive_scratch[];
extern char g_archive_prefix_maps[15];
extern char g_archive_prefix_chop[15];
extern char g_archive_prefix_sonix[18];

char * __cdecl archive_normalize_name(const char *input)
{
    unsigned char value;
    int start;
    int i;

    start = 100;
    if (input != NULL && *input != '\0') {
    for (i = 0; input[i] != '\0'; ++i) {
        value = input[i];
        g_archive_scratch[100 + i] = (char)(value >= 'a' && value <= 'z' ?
                                            value - 0x20 : value);
    }
    g_archive_scratch[100 + i] = '\0';

    if (g_archive_scratch[101] != ':') {
        if (g_archive_scratch[100] != '\\') {
            start = 99;
            g_archive_scratch[99] = '\\';
        }
        --start;
        g_archive_scratch[start] = ':';
        --start;
        g_archive_scratch[start] = 'M';
    }

    switch ((signed char)g_archive_scratch[start]) {
    case 'O':
        start -= 12;
        memcpy(&g_archive_scratch[start], g_archive_prefix_maps, 15);
        g_archive_scratch[start + 14] = '\\';
        return &g_archive_scratch[start];
    case 'P':
        start -= 12;
        memcpy(&g_archive_scratch[start], g_archive_prefix_chop, 15);
        g_archive_scratch[start + 14] = '\\';
        return &g_archive_scratch[start];
    case 'Q':
    case 'R':
        start -= 15;
        memcpy(&g_archive_scratch[start], g_archive_prefix_sonix, 18);
        g_archive_scratch[start + 17] = '\\';
        return &g_archive_scratch[start];
    case 'N':
    default:
        start += 3;
        while (g_archive_scratch[start] != '\\' &&
               g_archive_scratch[start] != '\0')
            ++start;
        --start;
        g_archive_scratch[start] = ':';
        g_archive_scratch[start - 1] = 'M';
        return &g_archive_scratch[start - 1];
    case 'M':
        return &g_archive_scratch[start];
    }
    }
    return NULL;
}
