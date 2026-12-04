# pk10 findings

Packet `cmp1-10` owns 62 functions (19,184 original code bytes) across nine source units. The owned source bytes and recovery ledger were not changed. The packet worktree sources match `main` at `a3569ba`.

## Classification

- `VERIFIED_BEHAVIOURAL`: 7 functions, on finite stated domains with original/source Unicorn replay under VC5 and modern MSVC. These are not strict matching claims.
- `PROVISIONAL`: 55 functions. No qualifying counterexample was established; each row records its missing fixture domain or observable boundary in `classes.json`.
- `STRICT`, `DISCREPANT`, `UNSUPPORTED`: 0.

The dual fixtures cover player boundary thresholds (18 cases), spatial queries (18), collision overlap/separation (27), decoder branches/interpolation/sequence aliases (15), and grid scan (725). The grid fixture includes real decoder composition but only a tag-zero decoder path. Its first dual-run adapter hash (60c09166?) refers to the earlier grid-only adapter revision; that byte-for-byte revision was not retained. The current retained adapter has unchanged grid execution logic and adds spatial-only handling. `collision_query` uses the same fixture-only bounds service on original and source. The spatial adapter filters internal function-entry trace events only because modern MSVC inlines a helper; modeled external service calls, arguments, memory effects and final state remain compared.

The partial decoder and grid functions retain their explicit fail-on-entry guards outside tested domains. The decoder still lacks complete coefficient-owner/program-capacity and full-extent proof. The grid scan still lacks original owner/capacity bounds. No guessed behavior, data owner, or helper semantics were introduced.

## Deterministic diagnostics

Fresh VC5 `funcdiff.py` reports are retained per source unit under `work/pk10/funcdiff_*.json`; they are instruction/CFG diagnostics, not semantic acceptance. The 200e0, 20990 and 20b50 fresh leaf reports were printed but `leaf.py --report` did not emit JSON receipts. No strict raw match was found. Large byte/instruction differences were not treated as counterexamples.

## First blocker

The remaining work is function-specific observable-effect fixtures: finite input and data-provider domains plus ordered external call/argument transcripts, memory at call boundaries, final state and return values. This is most substantial for ENG1 effect handlers, TITLE scheduler paths and ENG3 HUD handler. The 44240 and 250f0 reconstructed rows also need bounded caller-shaped fixtures around their external calls, state reloads and RNG. Masked rows remain byte-protected and receive no source change.

Compiler invocations before package rehearsal: 51 `cl.exe` calls, including failed/retried exploratory attempts (see `compiler_calls.json`).
