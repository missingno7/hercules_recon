/* Data companion of render_unit_30010.cpp. Native ENG1 0x5cec0..0x5cedf.
 * Eight DWORD entries precede the distinct slot-record root at 0x5cee0.
 * Callers pass three physical cdecl words and discard the return register.
 * Individual targets keep their existing declarations and ledger names.
 */
typedef struct TitleObj TitleObj;
typedef struct TitleStream TitleStream;
typedef void (__cdecl *Eng1RenderDispatch)(void *, int *, int);
typedef char eng1_render_dispatch_pointer32[sizeof(Eng1RenderDispatch)==4?1:-1];
extern void __cdecl title_18f80(int, int *, int);
extern void __cdecl eng1_32920(TitleObj *, int *, int);
extern void __cdecl eng1_31990(TitleStream *, int *, int);
extern void __cdecl eng1_31a70(TitleObj *, int *, int);
extern void __cdecl eng1_32a30(TitleObj *, int *, int);
extern void __cdecl eng1_31a20(TitleStream *);
extern void __cdecl eng1_31bc0(TitleObj *, int *, int);
extern void __cdecl eng1_32aa0(TitleObj *, int *, int);
Eng1RenderDispatch g_5cec0[8] = {
    (Eng1RenderDispatch)title_18f80,
    (Eng1RenderDispatch)eng1_32920,
    (Eng1RenderDispatch)eng1_31990,
    (Eng1RenderDispatch)eng1_31a70,
    (Eng1RenderDispatch)eng1_32a30,
    (Eng1RenderDispatch)eng1_31a20,
    (Eng1RenderDispatch)eng1_31bc0,
    (Eng1RenderDispatch)eng1_32aa0
};
