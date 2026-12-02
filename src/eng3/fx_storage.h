/* Exact existing 64-byte PC FX record from sound_od.c; its owner pointer is opaque here. */
#ifndef ENG3_FX_STORAGE_H
#define ENG3_FX_STORAGE_H
typedef struct FxOwner FxOwner;
typedef struct FxRow {
    unsigned long unknown_00;
    unsigned long unknown_04;
    short id_08;
    short count_0a;
    short bank_0c;
    short sample_0e;
    long pan_l_10;
    long pan_r_14;
    long vol_l_18;
    long vol_r_1c;
    long base_l_20;
    long base_r_24;
    unsigned char unknown_28[8];
    FxOwner *owner_30;
    unsigned long flags_34;
    long scale_38;
    unsigned long active_3c;
} FxRow;
#endif
