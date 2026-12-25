/*
 * Bounded initialized-data prefixes for ENG1's frame callback dispatch and
 * scripted actor sequence. The callback prefix stores nine code addresses
 * and a null. Native 0x3b98 passes a node and 0x3f1d passes a sprite stream,
 * object and count through this same indexed table.
 */
struct TitleObject;
struct TitleObj;
typedef signed long Eng1ScriptDword;

extern void __cdecl eng1_native_code_target_003f60(unsigned char *, struct TitleObject *, unsigned char);
extern void __cdecl title_03100(unsigned char *, struct TitleObject *, unsigned char);
extern void __cdecl eng1_native_code_target_0303d0(void *);
extern void __cdecl title_17bf0(struct TitleObject *);
extern void __cdecl title_17cb0(struct TitleObj *);
extern void __cdecl title_181e0(unsigned char *, struct TitleObj *, unsigned char);
extern void __cdecl eng1_native_code_target_004c10(unsigned char *, struct TitleObject *, unsigned char);
extern void __cdecl eng1_empty_c720(void);
extern void __cdecl eng1_310e0(unsigned char *, struct TitleObj *, unsigned char);

typedef struct Eng1FrameDispatchPrefix {
    void (__cdecl *default_sprite)(unsigned char *, struct TitleObject *, unsigned char);
    void (__cdecl *unscaled_sprite)(unsigned char *, struct TitleObject *, unsigned char);
    void (__cdecl *node_group)(void *);
    void (__cdecl *object_node)(struct TitleObject *);
    void (__cdecl *render_node)(struct TitleObj *);
    void (__cdecl *sprite_parts)(unsigned char *, struct TitleObj *, unsigned char);
    void (__cdecl *sprite_variant)(unsigned char *, struct TitleObject *, unsigned char);
    void (__cdecl *empty)(void);
    void (__cdecl *sprite_dispatch)(unsigned char *, struct TitleObj *, unsigned char);
    void (__cdecl *end)(void);
} Eng1FrameDispatchPrefix;

typedef char eng1_frame_dispatch_prefix_is_40_bytes[
    (sizeof(Eng1FrameDispatchPrefix) == 40) ? 1 : -1];
typedef char eng1_script_prefix_dword_is_32bit[
    (sizeof(Eng1ScriptDword) == 4) ? 1 : -1];

Eng1FrameDispatchPrefix g_frame_callbacks_4d6f8_prefix = {
    eng1_native_code_target_003f60,
    title_03100,
    eng1_native_code_target_0303d0,
    title_17bf0,
    title_17cb0,
    title_181e0,
    eng1_native_code_target_004c10,
    eng1_empty_c720,
    eng1_310e0,
    0
};

/* The 0x21980 initializer (paired with tick_scripted_actor at 0x219e0 in
 * the initialized pair at 0x59f80) clears its phase word at +0x32. The tick
 * consumer reads this table at stride four and stops on the negative value at
 * index eight. Thus this nine-DWORD prefix covers that observed normal path;
 * it is not a claim about bytes or indices beyond the sentinel. */
Eng1ScriptDword g_frame_script_58d50_prefix[9] = {
    0L, 0L, 1L, 1L, 2L, 2L, 3L, 3L, -1L
};
