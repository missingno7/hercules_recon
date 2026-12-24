#ifndef ENG1_ACTOR_CONTROL_STATE_H
#define ENG1_ACTOR_CONTROL_STATE_H

/* Actor control cells, ENG1 0x70ed8..0x70f10: 24 WORD variables and two actor pointers, named by RVA.
 * They are separate variables, not one object: every original access uses the absolute address of
 * one cell, each cell at one width (WORD, or DWORD for the two pointers), and no instruction holds
 * a base address of the block. VC5 widens a WORD load from a union member to 32 bits where the
 * original loads 16 bits (0x70efc in 0x3cb90, 0x3cf90, 0x3d440, 0x3d930, 0x3dcd0), and 0x2cd30
 * needs independent scalars. 0x70ef6 is never referenced: it aligns the pointer at 0x70ef8.
 * The three 50-tick timers come first (0x2cd30 ORs them in an order that depends on it, measured). */
extern unsigned short g_eng1_control_70f0e, g_eng1_control_70ef0, g_eng1_control_70f04;
extern unsigned short g_eng1_control_70ed8;
extern unsigned short g_eng1_control_70eda;
extern unsigned short g_eng1_control_70edc;
extern unsigned short g_eng1_control_70ede;
extern unsigned short g_eng1_control_70ee0;
extern unsigned short g_eng1_control_70ee2;
extern unsigned short g_eng1_control_70ee4;
extern unsigned short g_eng1_control_70ee6;
extern unsigned short g_eng1_control_70ee8;
extern unsigned short g_eng1_control_70eea;
extern struct Actor *g_eng1_control_actor_70eec;
extern unsigned short g_eng1_control_70ef2;
extern unsigned short g_eng1_control_70ef4;
extern struct Actor *g_eng1_control_actor_70ef8;
extern unsigned short g_eng1_control_70efc;
extern unsigned short g_eng1_control_70efe;
extern unsigned short g_eng1_control_70f00;
extern unsigned short g_eng1_control_70f02;
extern unsigned short g_eng1_control_70f06;
extern unsigned short g_eng1_control_70f08;
extern unsigned short g_eng1_control_70f0a;
extern unsigned short g_eng1_control_70f0c;

#endif
