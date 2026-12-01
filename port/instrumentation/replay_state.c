#include "replay_state.h"

#include <string.h>

static int lower(char ch)
{
    return ch >= 'a' && ch <= 'z';
}

static int identifier_char(char ch)
{
    return lower(ch) || (ch >= '0' && ch <= '9') || ch == '_' || ch == '-';
}

static int valid_identifier(const char *text)
{
    size_t i;
    if (text == NULL || !lower(text[0]))
        return 0;
    for (i = 1; text[i] != '\0'; ++i) {
        char ch = text[i];
        if (i == 255)
            return 0;
        if (identifier_char(ch))
            continue;
        if ((ch != '.' && ch != '/' && ch != ':') || !identifier_char(text[i + 1]))
            return 0;
    }
    return 1;
}

static size_t payload_size(const struct replay_field *field)
{
    int64_t n = field->number;
    switch (field->type) {
    case REPLAY_U8:   return n >= 0 && n <= UINT8_MAX ? 1 : 0;
    case REPLAY_U16:  return n >= 0 && n <= UINT16_MAX ? 2 : 0;
    case REPLAY_U32:  return n >= 0 && n <= UINT32_MAX ? 4 : 0;
    case REPLAY_I16:  return n >= INT16_MIN && n <= INT16_MAX ? 2 : 0;
    case REPLAY_I32:  return n >= INT32_MIN && n <= INT32_MAX ? 4 : 0;
    case REPLAY_BOOL: return n == 0 || n == 1 ? 1 : 0;
    case REPLAY_ID:   return valid_identifier(field->identifier) ? strlen(field->identifier) : 0;
    default:          return 0;
    }
}

int replay_write_state(const struct replay_field *fields, size_t count,
                       replay_write write, void *context)
{
    static const char magic[] = "HERCULES-STATE\0\x01";
    size_t i;
    if (fields == NULL || count == 0 || write == NULL)
        return 0;
    for (i = 0; i < count; ++i) {
        if (!valid_identifier(fields[i].name) || !payload_size(fields + i)
            || (i != 0 && strcmp(fields[i - 1].name, fields[i].name) >= 0))
            return 0;
    }
    if (!write(context, magic, sizeof magic - 1))
        return 0;
    for (i = 0; i < count; ++i) {
        const struct replay_field *field = fields + i;
        size_t size = payload_size(field);
        unsigned char length = (unsigned char)strlen(field->name);
        unsigned char tag = (unsigned char)field->type;
        unsigned char data[4];
        if (!write(context, &length, 1) || !write(context, field->name, length)
            || !write(context, &tag, 1))
            return 0;
        if (field->type == REPLAY_ID) {
            length = (unsigned char)size;
            if (!write(context, &length, 1) || !write(context, field->identifier, size))
                return 0;
        } else {
            uint32_t bits = (uint32_t)field->number;
            size_t byte;
            for (byte = 0; byte < size; ++byte)
                data[byte] = (unsigned char)(bits >> (8 * byte));
            if (!write(context, data, size))
                return 0;
        }
    }
    return 1;
}
