# Function difference classifier

Planning diagnostic only; these comparisons grant no matching acceptance.

Rows: 2  |  source/flag groups: 1  |  compiler calls: 1

## Counts by family

| Family | Rows |
|---|---:|
| reference-only | 0 |
| allocator-only | 0 |
| scheduling | 0 |
| real logic | 1 |
| extent | 1 |

## Most promising rows

Ordered by fewest real instruction differences. 0 rows qualify as allocator-only or scheduling; the table is completed with the closest remaining rows when fewer than 30 qualify.

| ID | Family | Real differences | Source |
|---|---|---:|---|
| `eng1.u1_02fa0` | real logic | 2 | `src/eng1/tile_draw_2ff0.c` |
| `eng1.u1_02ff0` | extent | 221 | `src/eng1/tile_draw_2ff0.c` |
| (none) | — | — | — |
