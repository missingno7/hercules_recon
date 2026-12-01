#ifndef HERCULES_PORT_ASSET_ARCHIVE_H
#define HERCULES_PORT_ASSET_ARCHIVE_H

#include <stdbool.h>
#include <stddef.h>

/* The boot slice owns one read-only HERCULES.FS stream. */
enum { legacy_path_limit = 127 }; /* Shared filename owner in host_source_backing_storage.c. */

bool asset_archive_open(const char *root);
void asset_archive_close(void);
bool asset_archive_read(const char *prefix, const char *suffix, void *destination,
                        size_t requested, size_t *transferred);

#endif
