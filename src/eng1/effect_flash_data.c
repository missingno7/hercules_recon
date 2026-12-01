/* ENG1 0x57b18: native 0x1d780 and 0x1d910 walk three 40-byte Flash records, ending at 0x57b90. NULL pointer initializers have no loader relocations.
 * Minimum native-backed typed storage; no historical TU/capacity claim. */
typedef struct NStype NStype;
typedef struct Flash { NStype *actor; long x,y,z,ax,ay,az,index,state,timer; } Flash;
typedef char flash_size40[sizeof(Flash)==40?1:-1];
Flash g_57b18[3] = {
    { 0, 88014848, 52756480, 40697856, 960, 993, 0, 1, 0, 0 },
    { 0, 141950976, 49479680, 39649280, 928, 0, 0, 3, 0, 0 },
    { 0, 203096064, 52428800, 40304640, 960, 49, 0, 5, 0, 0 },
};
