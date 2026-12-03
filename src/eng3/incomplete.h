#ifndef ENG3_INCOMPLETE_H
#define ENG3_INCOMPLETE_H
#if defined(_MSC_VER) && _MSC_VER >= 1200
#define ENG3_NORETURN __declspec(noreturn)
#else
#define ENG3_NORETURN
#endif
ENG3_NORETURN void __cdecl eng3_incomplete_behavior(
    unsigned long original_rva, const char *reason);
#endif
