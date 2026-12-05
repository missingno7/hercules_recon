# Function difference classifier

Planning diagnostic only; these comparisons grant no matching acceptance.

Rows: 7  |  source/flag groups: 1  |  compiler calls: 1

## Counts by family

| Family | Rows |
|---|---:|
| reference-only | 0 |
| allocator-only | 0 |
| scheduling | 2 |
| real logic | 4 |
| extent | 1 |

## Most promising rows

Ordered by fewest real instruction differences. 2 rows qualify as allocator-only or scheduling; the table is completed with the closest remaining rows when fewer than 30 qualify.

| ID | Family | Real differences | Source |
|---|---|---:|---|
| `eng1.native_code_target_0461f0` | scheduling | 1 | `src/eng1/actor_handlers_high.c` |
| `eng1.native_code_target_040b00` | scheduling | 4 | `src/eng1/actor_handlers_high.c` |
| `eng1.native_code_target_046230` | real logic | 5 | `src/eng1/actor_handlers_high.c` |
| `eng1.446d0` | real logic | 8 | `src/eng1/actor_handlers_high.c` |
| `eng1.native_code_target_040c10` | real logic | 11 | `src/eng1/actor_handlers_high.c` |
| `eng1.native_code_target_046320` | real logic | 11 | `src/eng1/actor_handlers_high.c` |
| `eng1.native_code_target_040e50` | extent | 61 | `src/eng1/actor_handlers_high.c` |
