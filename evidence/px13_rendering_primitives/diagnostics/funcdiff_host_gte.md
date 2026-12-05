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
| `exe.host_0b320` | real logic | 31 | `src/pc/host_gte_0b2f0.c` |
| `exe.host_0b9e0` | extent | 15 | `src/pc/host_gte_0b2f0.c` |
| (none) | — | — | — |
