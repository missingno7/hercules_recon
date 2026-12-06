#ifndef ENG1_READ_POLICY_H
#define ENG1_READ_POLICY_H
/* Diagnostic policy for out-of-object reads (owner ruling 2026-12-06).
 * Non-historical guard helpers, defined in incomplete.c next to
 * eng1_incomplete_behavior. Not part of any original translation unit.
 *
 * Strict verification (the default, and every host that does not register a
 * policy) keeps each per-value guard: eng1_unproven_read reports the guard
 * through eng1_incomplete_behavior(guard_rva, reason) and never returns.
 * A playable diagnostic host may register the section-image interval check
 * and enable unproven reads. A call then returns only when the complete
 * accessed byte range lies inside valid original section-image storage and
 * the address arithmetic has no overflow; every distinct access is recorded
 * with its occurrence count. A permitted read is not evidence of
 * correctness. Writes, unresolved pointers and missing functions never use
 * this permission: a guard before a store passes a null base, which always
 * reports. Reviewed, evidence-backed reads stay admitted by their own source
 * guards and never reach this helper. */
typedef int (__cdecl *Eng1ImageRange)(unsigned long rva, unsigned long width);

void __cdecl eng1_set_read_policy(const unsigned char *image_begin,
                                  Eng1ImageRange in_image,
                                  int permit_unproven_reads);
void __cdecl eng1_unproven_read(unsigned long guard_rva,
                                unsigned long caller_rva,
                                unsigned long object_rva,
                                const void *base, long index,
                                unsigned long stride, unsigned long width,
                                const char *reason);
void __cdecl eng1_report_read_records(void);
#endif
