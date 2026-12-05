# Function difference classifier

Planning diagnostic only; these comparisons grant no matching acceptance.

Rows: 4  |  source/flag groups: 1  |  compiler calls: 1

## Counts by family

| Family | Rows |
|---|---:|
| reference-only | 0 |
| allocator-only | 0 |
| scheduling | 0 |
| real logic | 3 |
| extent | 1 |

## Most promising rows

Ordered by fewest real instruction differences. 0 rows qualify as allocator-only or scheduling; the table is completed with the closest remaining rows when fewer than 30 qualify.

| ID | Family | Real differences | Source |
|---|---|---:|---|
| `eng1.eng1_04010` | real logic | 34 | `src/eng1/sprite_unit_03cd0.c` |
| `eng1.eng1_04330` | real logic | 69 | `src/eng1/sprite_unit_03cd0.c` |
| `eng1.eng1_048b0` | real logic | 82 | `src/eng1/sprite_unit_03cd0.c` |
| `eng1.eng1_04650` | extent | 51 | `src/eng1/sprite_unit_03cd0.c` |
| (none) | — | — | — |
