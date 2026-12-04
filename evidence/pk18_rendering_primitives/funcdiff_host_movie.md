# Function difference classifier

Planning diagnostic only; these comparisons grant no matching acceptance.

Rows: 3  |  source/flag groups: 1  |  compiler calls: 1

## Counts by family

| Family | Rows |
|---|---:|
| reference-only | 1 |
| allocator-only | 0 |
| scheduling | 0 |
| real logic | 2 |
| extent | 0 |

## Most promising rows

Ordered by fewest real instruction differences. 0 rows qualify as allocator-only or scheduling; the table is completed with the closest remaining rows when fewer than 30 qualify.

| ID | Family | Real differences | Source |
|---|---|---:|---|
| `exe.host_05350` | reference-only | 0 | `src/pc/host_movie_05350.cpp` |
| `exe.host_05450` | real logic | 6 | `src/pc/host_movie_05350.cpp` |
| `exe.host_05760` | real logic | 58 | `src/pc/host_movie_05350.cpp` |
| (none) | — | — | — |
