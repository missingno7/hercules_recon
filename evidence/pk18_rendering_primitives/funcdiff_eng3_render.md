# Function difference classifier

Planning diagnostic only; these comparisons grant no matching acceptance.

Rows: 7  |  source/flag groups: 1  |  compiler calls: 1

## Counts by family

| Family | Rows |
|---|---:|
| reference-only | 3 |
| allocator-only | 0 |
| scheduling | 1 |
| real logic | 3 |
| extent | 0 |

## Most promising rows

Ordered by fewest real instruction differences. 1 rows qualify as allocator-only or scheduling; the table is completed with the closest remaining rows when fewer than 30 qualify.

| ID | Family | Real differences | Source |
|---|---|---:|---|
| `eng3.eng3_231a0` | scheduling | 5 | `src/eng3/render_unit_22f00.cpp` |
| `eng3.23d90` | reference-only | 0 | `src/eng3/render_unit_22f00.cpp` |
| `eng3.243d0` | reference-only | 0 | `src/eng3/render_unit_22f00.cpp` |
| `eng3.24570` | reference-only | 0 | `src/eng3/render_unit_22f00.cpp` |
| `eng3.eng3_23440` | real logic | 9 | `src/eng3/render_unit_22f00.cpp` |
| `eng3.eng3_23720` | real logic | 22 | `src/eng3/render_unit_22f00.cpp` |
| `eng3.eng3_23b00` | real logic | 57 | `src/eng3/render_unit_22f00.cpp` |
