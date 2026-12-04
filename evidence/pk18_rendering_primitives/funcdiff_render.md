# Function difference classifier

Planning diagnostic only; these comparisons grant no matching acceptance.

Rows: 9  |  source/flag groups: 1  |  compiler calls: 1

## Counts by family

| Family | Rows |
|---|---:|
| reference-only | 4 |
| allocator-only | 0 |
| scheduling | 2 |
| real logic | 3 |
| extent | 0 |

## Most promising rows

Ordered by fewest real instruction differences. 2 rows qualify as allocator-only or scheduling; the table is completed with the closest remaining rows when fewer than 30 qualify.

| ID | Family | Real differences | Source |
|---|---|---:|---|
| `eng1.eng1_32810` | scheduling | 3 | `src/eng1/render_unit_30010.cpp` |
| `eng1.eng1_30790` | scheduling | 5 | `src/eng1/render_unit_30010.cpp` |
| `eng1.30290` | reference-only | 0 | `src/eng1/render_unit_30010.cpp` |
| `eng1.304f0` | reference-only | 0 | `src/eng1/render_unit_30010.cpp` |
| `eng1.313e0` | reference-only | 0 | `src/eng1/render_unit_30010.cpp` |
| `eng1.32920` | reference-only | 0 | `src/eng1/render_unit_30010.cpp` |
| `eng1.eng1_30a20` | real logic | 9 | `src/eng1/render_unit_30010.cpp` |
| `eng1.eng1_32130` | real logic | 14 | `src/eng1/render_unit_30010.cpp` |
| `eng1.eng1_311a0` | real logic | 16 | `src/eng1/render_unit_30010.cpp` |
