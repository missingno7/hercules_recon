# Function difference classifier

Planning diagnostic only; these comparisons grant no matching acceptance.

Rows: 7  |  source/flag groups: 1  |  compiler calls: 1

## Counts by family

| Family | Rows |
|---|---:|
| reference-only | 4 |
| allocator-only | 0 |
| scheduling | 0 |
| real logic | 3 |
| extent | 0 |

## Most promising rows

Ordered by fewest real instruction differences. 0 rows qualify as allocator-only or scheduling; the table is completed with the closest remaining rows when fewer than 30 qualify.

| ID | Family | Real differences | Source |
|---|---|---:|---|
| `eng1.02d80` | reference-only | 0 | `src/eng1/level_frame_01e50.c` |
| `eng1.call_01e50` | reference-only | 0 | `src/eng1/level_frame_01e50.c` |
| `eng3.shared_019b0` | reference-only | 0 | `src/eng1/level_frame_01e50.c` |
| `eng3.shared_07e00` | reference-only | 0 | `src/eng1/level_frame_01e50.c` |
| `eng1.u1_02cb0` | real logic | 3 | `src/eng1/level_frame_01e50.c` |
| `eng3.shared_07680` | real logic | 10 | `src/eng1/level_frame_01e50.c` |
| `eng1.u1_02500` | real logic | 78 | `src/eng1/level_frame_01e50.c` |
| (none) | — | — | — |
