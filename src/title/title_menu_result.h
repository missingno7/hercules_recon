#ifndef TITLE_MENU_RESULT_H
#define TITLE_MENU_RESULT_H

/* TITLE 2bb30..2bb3f. The menu clears the flags together, 0x164b0 consumes
   them in order and 0xd910 publishes the decoded level. A single 16-byte
   communal explains the alignment after the replay cursor at 2bb28.
   This grouping is inferred from those uses and LINK 5 alignment. */
typedef struct TitleMenuResult {
    int demo;
    int use_password;
    int level;
    int decoded;
} TitleMenuResult;

extern TitleMenuResult g_menu_result;

#endif
