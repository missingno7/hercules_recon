/* Typed loader-zero cells used by the high actor handlers. */
typedef struct Entry16 { long x,y,z,time; } Entry16;
typedef struct Cursor {
 Entry16 *base;
 long index,count,remaining,last,extra;
 long step,step2,step3;
 long ax,bx,cx,dx,ay,by,cy,dy,az,bz,cz,dz;
 long x,vx,ddx,dddx,y,vy,ddy,dddy,z,vz,ddz,dddz;
} Cursor;
typedef char cursor_size[(sizeof(Cursor)==132)?1:-1];
Cursor g_eng1_cursor_701b8;
/* ENG1 0x70194: Native4416f initializes the DWORD;44be3 and following decrement/signed branch implement the countdown. Signed long follows the arithmetic reader; the initializer writer has an unsigned declaration but only stores zero.
 * Exact 4-byte loader-zero cell; no adjacent capacity claimed. */
long g_eng1_native_dword_70194;

long g_eng1_native_dword_7019c,g_eng1_native_state_7028c;

/* Native446b7/448d9/44a68/44aff/44e47: signed path-state DWORD. */
long g_eng1_native_state_70244;

/* Native 0x441ef/0x44208/0x44221 select a program through 0x70198,
 * then reload it into 0x7018c (0x441f9..0x44232). 0x44f80..0x45001
 * advances/restores the cursor. Two independent four-byte loader-zero
 * pointer cells; no pointee capacity or source-unit identity is inferred. */
long *g_eng1_native_dword_70198;
long *g_eng1_native_dword_7018c;

/* Native44b2c DWORD copy and44b3e DWORD test, bounded by independent
 *7029c and702a4 cells. Exactly four loader-zero state bytes. */
long g_eng1_native_state_702a0;

/* Native447c0 writes the selected spawn X through DWORD70188.
 * Independent program cursor7018c bounds the following address. Loader-zero. */
long g_eng1_native_dword_70188;
