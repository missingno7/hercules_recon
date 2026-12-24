#ifndef HERCULES_HOST_FILE_CALLBACKS_H
#define HERCULES_HOST_FILE_CALLBACKS_H
/* Observed PC callback ABI views; original prototypes/TU remain unproved. */
#ifdef __cplusplus
extern "C" {
#endif
unsigned long __cdecl host_file_sync(const char *, const char *, void *, unsigned long);
int __cdecl host_file_async(const char *, const char *, int, void *, unsigned long);
int __cdecl host_cancel_load(void);
void __cdecl host_file_progress(void);
unsigned long __cdecl resource_file_length(const char *, const char *);
int __cdecl host_file_open_only(const char *, const char *);
int __cdecl host_frame_close_state(void);
void __cdecl host_file_prepare(void);

/* Distinct from the shared zero-text view at RVA3f74c. Capacity is unknown. */
extern char g_resource_filename[];
#ifdef __cplusplus
}
#endif
#endif
