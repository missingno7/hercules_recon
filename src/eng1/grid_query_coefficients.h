#ifndef ENG1_GRID_QUERY_COEFFICIENTS_H
#define ENG1_GRID_QUERY_COEFFICIENTS_H

/* Five native 16-byte records, ending at the independent BYTE mask object
 * 0x5e120. The legacy external name is retained for its existing owner. */
typedef struct Eng1GridCoefficient {
    long sample_step;
    long fraction_mask;
    long fraction_scale;
    long row_segments;
} Eng1GridCoefficient;
extern Eng1GridCoefficient g_eng1_grid_query_coefficient_prefix_5e0d0[5];

#endif
