# Function difference classifier

Planning diagnostic only; these comparisons grant no matching acceptance.

Rows: 10  |  source/flag groups: 3  |  compiler calls: 3

## Counts by family

| Family | Rows |
|---|---:|
| reference-only | 0 |
| allocator-only | 0 |
| scheduling | 1 |
| real logic | 7 |
| extent | 2 |

## Most promising rows

Ordered by fewest real instruction differences. 1 rows qualify as allocator-only or scheduling; the table is completed with the closest remaining rows when fewer than 30 qualify.

| ID | Family | Real differences | Source |
|---|---|---:|---|
| `eng1.native_code_target_0019480` | scheduling | 4 | `src/eng1/player_modes_remaining.c` |
| `eng1.19cf0` | real logic | 2 | `src/eng1/player_modes_remaining.c` |
| `eng1.native_code_target_0019260` | real logic | 2 | `src/eng1/player_modes_remaining.c` |
| `eng1.native_code_target_00193f0` | real logic | 3 | `src/eng1/player_modes_remaining.c` |
| `eng1.eng1_405e0` | real logic | 5 | `src/eng1/player_scene_3a040.c` |
| `eng1.196f0` | real logic | 12 | `src/eng1/player_modes_remaining.c` |
| `eng1.18900` | real logic | 18 | `src/eng1/player_modes_remaining.c` |
| `eng1.native_code_target_0019290` | real logic | 26 | `src/eng1/player_modes_remaining.c` |
| `eng1.18c50` | extent | 118 | `src/eng1/player_modes_remaining.c` |
| `eng1.dispatch_local_15d00` | extent | 272 | `src/eng1/player_setup_continuation.c` |
