typedef struct HostMatrix {
    short m[3][3];
    long t[3];
} HostMatrix;

typedef struct HostVector { long vx, vy, vz, pad; } HostVector;
typedef struct HostSVector { short vx, vy, vz, pad; } HostSVector;

/* 0xa8e708: vertex registers, MAC results, screen XY, offsets, projection, rotation */
typedef struct HostGte {
    short v[3][3];      /* 0x708: [axis][vertex] */
    long mac[3][3];     /* 0x71c: [axis][vertex] */
    short sxy[2][3];    /* 0x740: [axis][vertex] */
    long ofx;           /* 0x74c */
    long ofy;           /* 0x750 */
    long h;             /* 0x754 */
    long mac0;          /* 0x758 */
    short rot[3][3];    /* 0x75c */
    HostVector trans;   /* 0x770; pad doubles as a mode flag (0xbd60/0xbd70) */
} HostGte;

HostGte g_host_gte;
typedef char host_gte_size[(sizeof(HostGte)==120)?1:-1];
