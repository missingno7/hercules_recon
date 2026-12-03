/* ENG3 kind-info accessed prefix: the existing name stays an exact eight-byte
 * COMMON owner for strict accepted bindings. Native indexed accesses use
 * rows 1..10 in the immediately adjacent 80-byte tail, when retail map layer
 * counts are 11/4/5. This models the accessed prefix, not total capacity. */
typedef struct KindInfo KindInfo;
struct KindInfo {
    unsigned long sidecar_offset;
    unsigned long unknown;
};

KindInfo g_kind_info[1];
#if defined(_MSC_VER)
/* VC5 separates COMMONs from ordinary BSS. Put the tail in the next ordered
 * BSS subsection so it follows the exact eight-byte owner without aliasing it. */
#pragma bss_seg(".bss$gkind_info_tail")
#endif
KindInfo g_kind_info_tail[10];
#if defined(_MSC_VER)
#pragma bss_seg()
#endif
