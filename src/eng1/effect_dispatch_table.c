/* Data companion of effect_handlers.c: native ENG1 0x562d0..0x562d7.
 * 0x1c200 dispatches NAStatus using a four-byte stride and passes the actor.
 * The distinct position records start at 0x562d8. No sentinel is appended.
 */
typedef struct NStype NStype;
typedef void (__cdecl *Eng1EffectDispatch)(NStype *);
typedef char eng1_effect_dispatch_pointer32[sizeof(Eng1EffectDispatch)==4?1:-1];
extern void __cdecl eng1_native_code_target_001bce0(NStype *);
extern void __cdecl eng1_native_code_target_001bf40(NStype *);
Eng1EffectDispatch g_562d0[2] = {
    eng1_native_code_target_001bce0,
    eng1_native_code_target_001bf40
};
