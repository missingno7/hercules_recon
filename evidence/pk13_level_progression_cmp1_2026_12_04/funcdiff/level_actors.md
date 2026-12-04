# Function difference classifier

Planning diagnostic only; these comparisons grant no matching acceptance.

Rows: 9  |  source/flag groups: 1  |  compiler calls: 1

## Counts by family

| Family | Rows |
|---|---:|
| reference-only | 4 |
| allocator-only | 0 |
| scheduling | 0 |
| real logic | 5 |
| extent | 0 |

## Most promising rows

Ordered by fewest real instruction differences. 0 rows qualify as allocator-only or scheduling; the table is completed with the closest remaining rows when fewer than 30 qualify.

| ID | Family | Real differences | Source |
|---|---|---:|---|
| `eng1.0d0c0` | reference-only | 0 | `src/eng1/level_actors_0c730.c` |
| `eng1.0e720` | reference-only | 0 | `src/eng1/level_actors_0c730.c` |
| `eng1.native_code_target_00c7e0` | reference-only | 0 | `src/eng1/level_actors_0c730.c` |
| `eng1.native_code_target_00d460` | reference-only | 0 | `src/eng1/level_actors_0c730.c` |
| `eng1.eng1_native_code_target_00c940` | real logic | 4 | `src/eng1/level_actors_0c730.c` |
| `eng1.eng1_0e8d0` | real logic | 5 | `src/eng1/level_actors_0c730.c` |
| `eng1.eng1_native_code_target_00f4f0` | real logic | 13 | `src/eng1/level_actors_0c730.c` |
| `eng1.dispatch_local_0e670` | real logic | 15 | `src/eng1/level_actors_0c730.c` |
| `eng1.eng1_0ebd0` | real logic | 39 | `src/eng1/level_actors_0c730.c` |
| (none) | — | — | — |
