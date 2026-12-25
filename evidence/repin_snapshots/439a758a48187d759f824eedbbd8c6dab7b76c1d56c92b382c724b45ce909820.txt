/* Data companion of render_unit_22f00.cpp. Native ENG3 0x39528..0x39547.
 * This is eight slots, including the holes at indices 4 and 7. A zero at
 * index 4 does not terminate the table: indices 5 and 6 are real handlers.
 * The following record table begins at 0x39548.
 */
typedef struct TitleObj TitleObj;
typedef struct TitleStream TitleStream;
typedef void (__cdecl *Eng3RenderDispatch)(void *, int *, int);
typedef char eng3_render_dispatch_pointer32[sizeof(Eng3RenderDispatch)==4?1:-1];
extern void __cdecl eng3_24280(int, int *, int);
extern int __cdecl eng3_25040(int, int, int);
extern void __cdecl eng3_24340(TitleStream *, int *, int);
extern void __cdecl eng3_24420(TitleObj *, int *, int);
extern void __cdecl eng3_243d0(TitleStream *);
extern void __cdecl eng3_24570(TitleObj *, int *, int);
Eng3RenderDispatch g_eng3_handlers_39528[8] = {
    (Eng3RenderDispatch)eng3_24280,
    (Eng3RenderDispatch)eng3_25040,
    (Eng3RenderDispatch)eng3_24340,
    (Eng3RenderDispatch)eng3_24420,
    0,
    (Eng3RenderDispatch)eng3_243d0,
    (Eng3RenderDispatch)eng3_24570,
    0
};
