/* Reconstruction-only instrumentation switch (owner ruling 2026-12-24; AGENTS.md,
 * docs/port_instrumentation.md). HERC_PORT_DIAGNOSTICS is 0 under the pinned
 * historical MSVC 5.0 compiler (_MSC_VER 1100): the original game contains none
 * of these checks. Every other compiler keeps them. A fixture that tests the
 * checks with the historical compiler defines it as 1 on the command line.
 *
 * The gameplay access itself is written once, outside the switch:
 *   HERC_PORT_INDEX(check, index)  the index of that access. The port passes it
 *                                  through check(index), which returns it
 *                                  unchanged or reports; VC5 sees the index.
 *   HERC_PORT_ONLY(statement)      a check that computes nothing the game uses.
 * This header declares nothing. */
#ifndef HERC_PORT_DIAGNOSTICS_H
#define HERC_PORT_DIAGNOSTICS_H

#ifndef HERC_PORT_DIAGNOSTICS
#if defined(_MSC_VER) && _MSC_VER == 1100
#define HERC_PORT_DIAGNOSTICS 0
#else
#define HERC_PORT_DIAGNOSTICS 1
#endif
#endif

#if HERC_PORT_DIAGNOSTICS
#define HERC_PORT_INDEX(check, index) (check(index))
#define HERC_PORT_ONLY(statement) statement
#else
#define HERC_PORT_INDEX(check, index) (index)
#define HERC_PORT_ONLY(statement)
#endif

#endif
