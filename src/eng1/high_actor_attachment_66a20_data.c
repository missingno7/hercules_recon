/* ENG1 66a20: eighteen writable attachment records and the full sentinel record.
 * Native 26700 advances 16 bytes and tests the WORD at +14; 40b40 writes only the
 * first eighteen records. The next independent root is 66b50. Positions are 16.16. */
#include "high_actor_initialized_data.h"

Eng1AttachmentRecord g_eng1_attachments_66a20[19] = {
    { 16 * 65536, 0, 0, 0, 0 },
    { 0, 16 * 65536, 0, 0, 0 },
    { 0, 0, 16 * 65536, 0, 0 },
    { -16 * 65536, 0, 0, 0, 0 },
    { 0, -16 * 65536, 0, 0, 0 },
    { 0, 0, -16 * 65536, 0, 0 },
    { 16 * 65536, 16 * 65536, 0, 0, 0 },
    { 0, 16 * 65536, 16 * 65536, 0, 0 },
    { 16 * 65536, 0, 16 * 65536, 0, 0 },
    { -32 * 65536, 0, 0, 0, 0 },
    { 0, -32 * 65536, 0, 0, 0 },
    { 0, 0, -32 * 65536, 0, 0 },
    { 32 * 65536, 0, 0, 0, 0 },
    { 0, 32 * 65536, 0, 0, 0 },
    { 0, 0, 32 * 65536, 0, 0 },
    { -32 * 65536, -32 * 65536, 0, 0, 0 },
    { 0, -32 * 65536, -32 * 65536, 0, 0 },
    { -32 * 65536, 0, -32 * 65536, 0, 0 },
    { -1, -1, -1, 0xffff, 0xffff }
};
