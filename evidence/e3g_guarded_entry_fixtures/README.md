# Bounded ENG3 entry fixtures

The fifteen JSON fixtures contain synthetic memory and explicit service responses
for scripts/differential.py. Extents define test domains, not production capacities.
The comparison uses ordered game-service calls/arguments, complete region contents
at external boundaries (SHA-256), final memory, ABI and declared returns. Every
region has trace_writes=false: raw intra-function store order is not compared.
Upload stack inputs are checked by bytes; output scratch is filled by service
responses. Actual same-unit helpers are composed when modern MSVC inlines them.

Use a disposable private checkout, save exact recovery.json bytes, append the
RECONSTRUCTED selectors from diagnostic_rows.json to its functions list, and
restore the bytes in a finally block. These selectors are not matching acceptance
and the package does not install them into recovery.json. Create a JSON list of
those IDs for funcdiff. Use pinned original inputs and Windows Python 3.11:

```
python scripts/funcdiff.py --ids-file work/e3g/ids.json --output work/e3g/funcdiff.json --frame
python scripts/differential.py e3g evidence/e3g_guarded_entry_fixtures/8340.json --original-root D:/Prog/hercules_recon --output work/e3g/8340-vc5.json
python scripts/differential.py e3g evidence/e3g_guarded_entry_fixtures/8340.json --compiler modern-msvc --original-root D:/Prog/hercules_recon --output work/e3g/8340-msvc.json
```

Other fixture families are e3g followed by their RVA. Case counts in runtime
priority are 9,16,10,12,18,21,13,5 (original eight), then 68,19,64 and four sets
of 80: 575 per compiler. The 9da0 modern fixture permits compiler-generated
memset only through the hash-pinned installed i386 CRT contract; no native game
call is replaced by it. The original 22070 read-only scan uses PE bytes including
its 0xffff sentinel, not a guessed table. Fixtures deliberately retain original
unchecked accesses, zero byte-count wrap and signed arithmetic edge inputs.
