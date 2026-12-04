# pkvar variadic recording evidence

Qualification head: `0e27bb150a4662ea59419d936c0e82860dce2a4f`; recovery SHA-256: `a8f7744fa414a8c1a9da3c4fc9519c9212e8a8622b2a82114d392aab93b180ab`. The source branch started at the current-main snapshot `0e27bb150a4662ea59419d936c0e82860dce2a4f`; main advanced during this lane, but all 15 selected recovery rows and the touched tooling/source inputs were unchanged in the later main snapshot checked before packaging.

The shared `cdecl_variadic` hook stores the fixed format argument as its NUL-terminated bytes, derives promoted argument widths and order from the format, and records the pointed-to NUL-terminated bytes for `%s`. The formats exercised by these fixtures use `%d`, `%x`, and `%s`. Candidate read-only COFF sections now retain unique section-index names so modern MSVC literal strings are all mapped into fixture memory.

All 15 prior `PROVISIONAL` rows (7 ENG1, 8 ENG3) passed their finite differential cases under both VC5 and modern MSVC and are classified `VERIFIED_BEHAVIOURAL` in `classes.json`. Each compiler passed 30 cases; the combined total is 60. No source or recovery state changed.

The unchanged pk06 fixture declarations replayed against the stored case records with exact equality in 18 compiler replays covering 60 compiler-case results; see `compatibility_replay.json`. The focused recorder suite has 5 passing tests, including wrong-order and wrong-`%s`-bytes negative controls.

First blocker: none.
