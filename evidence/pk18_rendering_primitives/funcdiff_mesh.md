# Function difference classifier

Planning diagnostic only; these comparisons grant no matching acceptance.

Rows: 4  |  source/flag groups: 1  |  compiler calls: 1

## Counts by family

| Family | Rows |
|---|---:|
| reference-only | 1 |
| allocator-only | 0 |
| scheduling | 0 |
| real logic | 3 |
| extent | 0 |

## Most promising rows

Ordered by fewest real instruction differences. 0 rows qualify as allocator-only or scheduling; the table is completed with the closest remaining rows when fewer than 30 qualify.

| ID | Family | Real differences | Source |
|---|---|---:|---|
| `eng1.2ff50` | reference-only | 0 | `src/eng1/mesh_unit_2e3b0.c` |
| `eng1.dispatch_local_2ea50` | real logic | 12 | `src/eng1/mesh_unit_2e3b0.c` |
| `eng1.dispatch_local_2ef60` | real logic | 47 | `src/eng1/mesh_unit_2e3b0.c` |
| `eng1.dispatch_local_2e7a0` | real logic | 50 | `src/eng1/mesh_unit_2e3b0.c` |
| (none) | — | — | — |
