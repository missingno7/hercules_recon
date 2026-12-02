/* The one VC5 compiler-compatibility switch (owner ruling 2026-12-02; AGENTS.md,
 * docs/compiler_exceptions.md). HERC_VC5 is 1 only under the pinned historical
 * MSVC 5.0 compiler (_MSC_VER 1100). Use it solely for minimal regions where
 * a compiler-dependent behaviour is proven from the original binary and both
 * arms keep identical arithmetic, types, side effects and call order. This
 * header declares nothing, so it does not alter a unit's declaration counts. */
#ifndef HERC_VC5_COMPAT_H
#define HERC_VC5_COMPAT_H

#if defined(_MSC_VER) && _MSC_VER == 1100
#define HERC_VC5 1
#else
#define HERC_VC5 0
#endif

#endif
