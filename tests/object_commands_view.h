/* The object views of the fixtures, and the functions of actor_pools.cpp with them. */
#ifndef OBJECT_COMMANDS_VIEW_H
#define OBJECT_COMMANDS_VIEW_H
typedef struct CommandOwner {
    unsigned char unknown_000[0x50];
    unsigned long flags_050;
    unsigned char unknown_054[0xd4];
    unsigned short **command_128;
} CommandOwner;

void clear_command_high_bit(CommandOwner *p);
#endif
