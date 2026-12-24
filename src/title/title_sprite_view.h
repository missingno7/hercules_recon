/* TITLE's view of the loaded sprite set, one 36-byte object at 2cbe0..2cc04. The extent follows from the original link:
   - LINK 5 places a communal at the next multiple of the power of two that holds its size, at most 32. The events before it
     end at 2cbd0, so an object that starts at 2cbe0 is larger than 16 bytes.
   - A separate signed char at 2cc02 would have followed the last pointer at 2cbf8 directly, and an object long enough to
     reach it could not start there. The next communal is 2cc04, and 2cc03 is read.
   - With this object every operand of the equal functions links to its original address.
   The engines keep similar cells (ENG1 70cdc.., ENG3 4061c..) in another layout; they are no evidence for this extent.
   TITLE only reads +0c..+23 and never uses +18..+21. Member names are descriptive. */
#ifndef TITLE_SPRITE_VIEW_H
#define TITLE_SPRITE_VIEW_H

struct TitleSpriteView {
    int center_x_00;                  /* screen centre */
    int center_y_04;
    int focal_08;                     /* projection distance */
    unsigned int *table_0c;           /* ENG3 40650 */
    char *shape_table_10;             /* ENG3 40654: self-relative shape offsets */
    unsigned char *uvs_14;            /* ENG3 40658 */
    unsigned char unknown_18[10];
    signed char shape_count_22;       /* ENG3 40788 */
    signed char layer_23;             /* ENG3 40638 */
};

#ifdef __cplusplus
extern "C" struct TitleSpriteView g_sprite_view;
#else
extern struct TitleSpriteView g_sprite_view;
#endif

#endif
