/* TITLE engine unit 0xc1f0..0xcc8f: PC_DLLEngineMain (0xc1f0, the export; not reconstructed yet) and the
   engine-interface slot wrappers. 0xc140 of the previous unit ends exactly at 0xc1f0 and the next unit
   (private .bss) starts at 0xcc90. Its link position matches the tail group of g_engine_interface,
   so the interface record is tentatively defined here (a C communal, 1000 bytes).
   The unit is shared: ENG3 0x1f830..0x20190 is the same sequence of wrappers in the same order.
   Each module's link keeps the wrappers it calls (/OPT:REF), so the 21 wrappers marked "no TITLE
   caller" exist only in ENG3 and 34 others only in TITLE. */
#include "title_engine.h"
#include "title_screen.h"

TitleEngineInterface g_engine_interface;  /* copied in by PC_DLLEngineMain */

void RemoveFxLinksKeep_7cde(TitleObject *p);
void release_actor(TitleObject *p);
void unlink_12c(TitleObject *p);
void title_0ca30(void);
void title_1d770(void);
void title_0c9c0(int a, int b);
int title_0c9e0(int a, int b);
unsigned int random_limit(unsigned int a);
void title_09a40(void);
void title_09c90(void);
void title_0a020(void);
void title_01de0(int a, int b, int c, int d, int e);
void title_02090(int a, int b, int c, int d, int e, int f, int g, int h);
void *title_17ad0(int a, int b, int c, int d, int e);
int random_limit(int a);

/* 0xc1f0 is the DLL export PC_DLLEngineMain (ordinal 1); named title_0c1f0 here. Masked equal also
   against its byte twins ENG1 0x2c180 and ENG3 0x1f830. The second test of the gate is what VC5
   leaves as the unfolded zero test on the first-use path (lane tC). */
extern int g_257e8;  /* first-use gate, initialized 1 (.data 0x257e8) */
void title_0ca00(void);
void title_05fb0(void);
int title_0c390(int a, int b);

/*@BEGIN_FUNC 0xc1f0 _title_0c1f0*/
void title_0c1f0(TitleEngineInterface *source, unsigned long flags)
{
    unsigned long i;

    if (g_257e8 != 0) {
        if (source == 0)
            return;
        g_engine_interface = *source;
        if (g_engine_interface.signature_000 != 0x5ac00cac)
            return;
        for (i = 0; i < 250; i++)
            if (source->signature_000 == 0)
                return;
        title_0c390((int)g_engine_interface.arena_008, (int)g_engine_interface.arena_bytes_00c);
        g_257e8 = 0;
    }
    if (g_257e8 == 0) {
        title_0ca00();
        g_engine_interface.context_004->unknown_040 = flags & 1;
        title_05fb0();
    }
}
/*@END_FUNC*/

void title_0c270(void)
{
    g_engine_interface.slot_018();
}

int title_0c280(int a, int b)
{
    return g_engine_interface.slot_01c(a, b);
}

int title_0c2a0(int a, int b, int c, int d, int e)
{
    return g_engine_interface.slot_020(a, b, c, d, e);
}

void title_0c2d0(void)
{
    g_engine_interface.slot_024();
}

void title_0c2e0(void)
{
    g_engine_interface.slot_028();
}

void title_0c2f0(void)
{
    g_engine_interface.slot_02c();
}

void title_0c300(void)
{
    g_engine_interface.slot_030();
}

int title_0c310(int a) { return g_engine_interface.slot_034(a); }

void title_0c320(void) { g_engine_interface.slot_03c(); }

int title_0c330(int a) { return g_engine_interface.slot_040(a); }

int title_0c340(int a) { return g_engine_interface.slot_044(a); }

int title_0c350(int a, int b) { return g_engine_interface.slot_048(a, b); }

int title_0c370(int a, int b) { return g_engine_interface.slot_04c(a, b); }

int title_0c390(int a, int b) { return g_engine_interface.slot_050(a, b); }

void title_0c3b0(void) { g_engine_interface.slot_05c(); }

void title_0c3c0(void) { g_engine_interface.slot_060(); }

int title_0c3d0(int a, int b) { return g_engine_interface.slot_064(a, b); }

int title_0c3f0(int a, int b, int c, int d) { return g_engine_interface.slot_068(a, b, c, d); }

/* Engine slot 0x06c: no TITLE caller (ENG3 0x1fa40). */
void dispatch_engine_2c3b0(unsigned long value) { g_engine_interface.slot_06c(value); }

int title_0c410(int a, int b) { return g_engine_interface.slot_070(a, b); }

int title_0c430(int a, int b) { return g_engine_interface.slot_074(a, b); }

int title_0c450(int a, int b, int c) { return g_engine_interface.slot_078(a, b, c); }

void title_0c470(void) { g_engine_interface.slot_084(); }

void title_0c480(void) { g_engine_interface.slot_088(); }

void title_0c490(void) { g_engine_interface.slot_08c(); }

/* Engine slot 0x090: no TITLE caller (ENG3 0x1faa0). */
void dispatch_engine_2c450(void) { g_engine_interface.slot_090(); }

int random_limit(int a) { return g_engine_interface.slot_094(a); }

/* Engine slot 0x098: no TITLE caller (ENG3 0x1fac0). */
void dispatch_engine_2c470(void) { g_engine_interface.slot_098(); }

/* Engine slot 0x0a0: no TITLE caller (ENG3 0x1fad0). */
int eng1_target_02c4a0(int a, int b, int c, int d) { return g_engine_interface.slot_0a0(a, b, c, d); }

int title_0c4b0(int a) { return g_engine_interface.slot_0a4(a); }

void title_0c4c0(void) { g_engine_interface.slot_0ac(); }

int title_0c4d0(int a) { return g_engine_interface.slot_0b0(a); }

void title_0c4e0(void) { g_engine_interface.slot_0b4(); }

int title_0c4f0(int a) { return g_engine_interface.slot_0b8(a); }

int title_0c500(int a, int b) { return g_engine_interface.slot_0c4(a, b); }

int title_0c520(int a, int b) { return g_engine_interface.slot_0c8(a, b); }

int title_0c540(int a) { return g_engine_interface.slot_0cc(a); }

int title_0c550(int a) { return g_engine_interface.slot_0d0(a); }

int title_0c560(int a, int b) { return g_engine_interface.slot_0d4(a, b); }

int title_0c580(int a, int b) { return g_engine_interface.slot_0d8(a, b); }

void title_0c5a0(void) { g_engine_interface.slot_0dc(); }

int title_0c5b0(int a) { return g_engine_interface.slot_0e0(a); }

void title_0c5c0(void) { g_engine_interface.slot_0e4(); }

/* Engine slot 0x0e8: no TITLE caller (ENG3 0x1fba0). */
void dispatch_engine_2c590(void) { g_engine_interface.slot_0e8(); }

int title_0c5d0(int a) { return g_engine_interface.slot_0ec(a); }

void title_0c5e0(void) { g_engine_interface.slot_0f0(); }

void title_0c5f0(void) { g_engine_interface.slot_0f4(); }

int title_0c600(int a) { return g_engine_interface.slot_0f8(a); }

int title_0c610(int a) { return g_engine_interface.slot_0fc(a); }

int title_0c620(int a) { return g_engine_interface.slot_100(a); }

int title_0c630(int a, int b, int c) { return g_engine_interface.slot_104(a, b, c); }

int title_0c650(int a, int b) { return g_engine_interface.slot_108(a, b); }

int title_0c670(int a, int b, int c, int d) { return g_engine_interface.slot_140(a, b, c, d); }

int title_0c690(int a, int b) { return g_engine_interface.slot_144(a, b); }

int title_0c6b0(int a) { return g_engine_interface.slot_164(a); }

int title_0c6c0(int a) { return g_engine_interface.slot_168(a); }

int title_0c6d0(int a) { return g_engine_interface.slot_16c(a); }

int title_0c6e0(int a) { return g_engine_interface.slot_170(a); }

int title_0c6f0(void) { return g_engine_interface.slot_178(); }

int title_0c700(void) { return g_engine_interface.slot_180(); }

int title_0c710(int a, int b) { return g_engine_interface.slot_184(a, b); }

int title_0c730(int a) { return g_engine_interface.slot_18c(a); }

int title_0c740(int a, int b, int c) { return g_engine_interface.slot_190(a, b, c); }

int title_0c760(int a) { return g_engine_interface.slot_194(a); }

int title_0c770(int a, int b, int c) { return g_engine_interface.slot_198(a, b, c); }

int title_0c790(void) { return g_engine_interface.slot_19c(); }

int title_0c7a0(void) { return g_engine_interface.slot_1a0(); }

/* Engine slot 0x1a4: no TITLE caller (ENG3 0x1fcf0). */
void eng3_1fcf0(void) { g_engine_interface.slot_1a4(); }

int title_0c7b0(void) { return g_engine_interface.slot_1a8(); }

int title_0c7c0(void) { return g_engine_interface.slot_1ac(); }

int title_0c7d0(int a) { return g_engine_interface.slot_1b0(a); }

/* Engine slot 0x1b4: no TITLE caller (ENG3 0x1fd30). */
int dispatch_engine_2c710(int a) { return g_engine_interface.slot_1b4(a); }

int title_0c7e0(int a) { return g_engine_interface.slot_1b8(a); }

int title_0c7f0(int a) { return g_engine_interface.slot_1bc(a); }

int title_0c800(int a) { return g_engine_interface.slot_1c0(a); }

/* Engine slot 0x1c4: no TITLE caller (ENG3 0x1fd70). */
int dispatch_engine_2c750(int a) { return g_engine_interface.slot_1c4(a); }

int title_0c810(int a) { return g_engine_interface.slot_1c8(a); }

int title_0c820(int a) { return g_engine_interface.slot_1d4(a); }

int title_0c830(int a) { return g_engine_interface.slot_1d8(a); }

/* Engine slot 0x1dc: no TITLE caller (ENG3 0x1fdb0). */
int dispatch_engine_2c790(int a) { return g_engine_interface.slot_1dc(a); }

int title_0c840(int a) { return g_engine_interface.slot_1e0(a); }

int title_0c850(int a) { return g_engine_interface.slot_1e4(a); }

/* Engine slot 0x1e8: no TITLE caller (ENG3 0x1fde0). */
int dispatch_engine_2c7c0(int a, int b) { return g_engine_interface.slot_1e8(a, b); }

int title_0c860(int a, int b, int c, int d) { return g_engine_interface.slot_1f4(a, b, c, d); }

int title_0c880(void) { return g_engine_interface.slot_1f8(); }

int title_0c890(int a, int b) { return g_engine_interface.slot_204(a, b); }

int title_0c8b0(int a, int b, int c, int d, int e, int f, int g) { return g_engine_interface.slot_208(a, b, c, d, e, f, g); }

int title_0c8e0(int a, int b, int c) { return g_engine_interface.slot_20c(a, b, c); }

int title_0c900(int a) { return g_engine_interface.slot_210(a); }

int title_0c910(int a) { return g_engine_interface.slot_224(a); }

int title_0c920(int a) { return g_engine_interface.slot_22c(a); }

int title_0c930(int a) { return g_engine_interface.slot_230(a); }

int title_0c940(int a) { return g_engine_interface.slot_234(a); }

int title_0c950(void) { return g_engine_interface.slot_238(); }

int title_0c960(int a) { return g_engine_interface.slot_23c(a); }

int title_0c970(int a, int b) { return g_engine_interface.slot_240(a, b); }

int title_0c990(int a, int b) { return g_engine_interface.slot_244(a, b); }

void title_0c9b0(int a) { g_engine_interface.slot_248(a); }

void title_0c9c0(int a, int b) { g_engine_interface.slot_24c(a, b); }

int title_0c9e0(int a, int b) { return g_engine_interface.slot_250(a, b); }

void title_0ca00(void) { g_engine_interface.slot_258(); }

/* Engine slot 0x260: no TITLE caller (ENG3 0x1fed0). */
int eng1_2c890(int a) { return g_engine_interface.slot_260(a); }

/* Engine slot 0x270: no TITLE caller (ENG3 0x1fee0). */
int eng1_2c8a0(int a, int b, int c) { return g_engine_interface.slot_270(a, b, c); }

/* Engine slot 0x274: no TITLE caller (ENG3 0x1ff00). */
int eng1_2c8c0(int a, int b, int c) { return g_engine_interface.slot_274(a, b, c); }

void title_0ca10(int a) { g_engine_interface.slot_27c(a); }

void title_0ca20(int a) { g_engine_interface.slot_280(a); }

void title_0ca30(void) { g_engine_interface.slot_284(); }

int title_0ca40(int a, int b) { return g_engine_interface.slot_290(a, b); }

int title_0ca60(int a, int b) { return g_engine_interface.slot_294(a, b); }

/* Engine slot 0x2a4: no TITLE caller (ENG3 0x1ff80). */
int dispatch_engine_2c960(int a, int b) { return g_engine_interface.slot_2a4(a, b); }

/* Engine slot 0x2ac: no TITLE caller (ENG3 0x1ffa0). */
void dispatch_engine_2c980(void *first, unsigned long second, unsigned long third, unsigned long fourth, unsigned long fifth) { g_engine_interface.slot_2ac(first, second, third, fourth, fifth); }

/* Engine slot 0x2b0: no TITLE caller (ENG3 0x1ffd0). */
int dispatch_local_2c9b0(int a, int b, int c, int d) { return g_engine_interface.slot_2b0(a, b, c, d); }

int title_0ca80(int a, int b, int c, int d, int e) { return g_engine_interface.slot_298(a, b, c, d, e); }

int title_0cab0(int a, int b, int c, int d, int e) { return g_engine_interface.slot_29c(a, b, c, d, e); }

int title_0cae0(int a) { return g_engine_interface.slot_2a0(a); }

int title_0caf0(int a, int b, int c, int d) { return g_engine_interface.slot_2b4(a, b, c, d); }

int title_0cb10(int a, int b) { return g_engine_interface.slot_2b8(a, b); }

void title_0cb30(int a) { g_engine_interface.slot_2bc(a); }

/* Engine slot 0x2cc: no TITLE caller (ENG3 0x20020). */
void dispatch_engine_2ca00(void *a) { g_engine_interface.slot_2cc(a); }

void title_0cb40(int a) { g_engine_interface.slot_2c8(a); }

void title_0cb50(int a) { g_engine_interface.slot_2e0(a); }

void dispatch_engine_2ca40(int a) { g_engine_interface.slot_2ec(a); }

/* Engine slot 0x2f0: no TITLE caller (ENG3 0x20040). */
void eng1_2ca50(void *a) { g_engine_interface.slot_2f0(a); }

void dispatch_engine_2ca60(int a) { g_engine_interface.slot_300(a); }

int dispatch_engine_2ca70(int a, int b) { return g_engine_interface.slot_310(a, b); }

/* Engine slot 0x324: no TITLE caller (ENG3 0x20080). */
void dispatch_local_2ca90(void) { g_engine_interface.slot_324(); }

void dispatch_engine_2caa0(void) { g_engine_interface.slot_330(); }

int dispatch_engine_2cab0(int a, int b) { return g_engine_interface.slot_35c(a, b); }

/* Engine slot 0x368: no TITLE caller (ENG3 0x200c0). */
void dispatch_local_2cad0(void *a) { g_engine_interface.slot_368(a); }

/* Engine slot 0x36c: no TITLE caller (ENG3 0x200d0). */
void dispatch_local_2cae0(void) { g_engine_interface.slot_36c(); }

void dispatch_engine_2caf0(void) { g_engine_interface.slot_370(); }

int dispatch_engine_2cb00(int a, int b, int c) { return g_engine_interface.slot_374(a, b, c); }

int dispatch_engine_2cb70(int a) { return g_engine_interface.slot_384(a); }

int dispatch_engine_2cb80(int a, int b, int c, int d, int e, int f, int g) { return g_engine_interface.slot_388(a, b, c, d, e, f, g); }

int dispatch_engine_2cbb0(int a, int b, int c) { return g_engine_interface.slot_390(a, b, c); }

int title_0cc60(int a) { return g_engine_interface.slot_3d8(a); }

int dispatch_engine_2cc30(int a) { return g_engine_interface.slot_3e0(a); }

int dispatch_engine_2cc40(int a) { return g_engine_interface.slot_3e4(a); }
