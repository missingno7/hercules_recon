# Compiler compatibility exceptions

Owner ruling 2026-12-02 (see AGENTS.md). A `#if HERC_VC5` region
(`src/shared/vc5_compat.h`) is allowed only when no single portable form keeps
an accepted VC5 match *and* the original runtime behaviour, and the
compiler-dependent behaviour is proven from the original binary. Both arms must
keep identical arithmetic, types, side effects, RNG call order and resulting
state. Each entry needs fresh strict verification and an original-backed
behavioural regression test. Revisit an entry when a single form is found.

`tests/test_compiler_exceptions.py` fails when a `HERC_VC5` use in `src/` is
missing from this table, or when a row names a file without one.

| Source | Function | Original evidence | Reason | Behavioural test | Single-form attempts |
|---|---|---|---|---|---|
