# Function difference classifier

Planning diagnostic only; these comparisons grant no matching acceptance.

Rows: 10  |  source/flag groups: 1  |  compiler calls: 1

## Counts by family

| Family | Rows |
|---|---:|
| reference-only | 6 |
| allocator-only | 0 |
| scheduling | 0 |
| real logic | 3 |
| extent | 1 |

## Most promising rows

Ordered by fewest real instruction differences. 0 rows qualify as allocator-only or scheduling; the table is completed with the closest remaining rows when fewer than 30 qualify.

| ID | Family | Real differences | Source |
|---|---|---:|---|
| `eng1.native_code_target_0103c0` | reference-only | 0 | `src/eng1/level_unit_10120.c` |
| `eng1.native_code_target_011690` | reference-only | 0 | `src/eng1/level_unit_10120.c` |
| `eng1.native_code_target_011810` | reference-only | 0 | `src/eng1/level_unit_10120.c` |
| `eng1.native_code_target_0119a0` | reference-only | 0 | `src/eng1/level_unit_10120.c` |
| `eng1.native_code_target_011a80` | reference-only | 0 | `src/eng1/level_unit_10120.c` |
| `eng1.native_code_target_011ac0` | reference-only | 0 | `src/eng1/level_unit_10120.c` |
| `eng1.native_code_target_0105a0` | real logic | 6 | `src/eng1/level_unit_10120.c` |
| `eng1.eng1_10cc0` | real logic | 14 | `src/eng1/level_unit_10120.c` |
| `eng1.eng1_10a40` | real logic | 16 | `src/eng1/level_unit_10120.c` |
| `eng1.12040` | extent | 20 | `src/eng1/level_unit_10120.c` |
| (none) | — | — | — |
