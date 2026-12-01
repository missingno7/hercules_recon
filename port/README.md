# Native TITLE startup

The Windows x86 host links the canonical 36-unit TITLE static library and calls
`title_0c1f0`, the historical `PC_DLLEngineMain` implementation. It publishes
the 250-DWORD cdecl host table and owns the shared context, arena, indexed
surface and SDL3 services. `HERCULES.FS` and any loose movie probes use read-only
file handles rooted at the supplied installation directory. The native process
loads SDL3 and uses the source-built TITLE library.

Use CMake 3.24 or newer. From `port/`, configure and build either preset.

```powershell
cmake --preset msvc-x86 -DHERCULES_BUILD_BOOT_PROBE=ON
cmake --build --preset msvc-x86
cmake --preset mingw32 -DHERCULES_BUILD_BOOT_PROBE=ON
cmake --build --preset mingw32
```

The presets name the installed SDL3 x86 packages. The `mingw32` preset uses GCC
for TITLE and for the host, plus the installed x86 MSVC compiler for the
canonical rasterizer's Microsoft-style inline assembly. Override
`HERCULES_MSVC_RASTER_COMPILER` and `HERCULES_MSVC_RASTER_SDK` for a different
MSVC installation.
Generated compatibility views and build artifacts stay under ignored `work/`.

Run the optional probe from the repository root. The plan drives TITLE with
unflagged calls, uses the observed pad actions for scripted Exit, and records
the first published frame whose main-menu process has accepted direction input.

```powershell
$probe = 'work/campaign_s/n1/build-msvc-x86/RelWithDebInfo/hercules_title_probe.exe'
python -B port/instrumentation/capture_title.py $probe --assets assets/pc/HERCULES --steps 170 --script-exit --output work/campaign_s/n1/capture-msvc
```

Use `work/campaign_s/n1/build-mingw32/hercules_title_probe.exe` for the MinGW
probe. The recorder starts two processes, verifies the n4 state hashes with the
Python encoder, compares the completed startup boundary, and retains the
observed state and input tape. Frame captures use 320×240 indexed PNGs and
768-byte RGB palettes with 256 triples in index order. `--renderer-fixture`
in place of `--assets ...` runs a synthetic packet and export check.

`hercules_title_host.exe --headless --assets <HERCULES directory>` makes one
startup call. The regular target uses the same service code. The optional
probe owns state hashing, script input, frame export, and repeated calls.
Unbound callbacks print the table index and byte offset and exit with status 2.
Card I/O and present-but-undecoded ETV media also use status 2. Invalid assets
or invalid arguments use status 1. The lane receipt lists observed runtime
coverage and the remaining slot inventory. [Lane report](../work/campaign_s/n1/host_gaps.md)

## Window and keyboard

`hercules_title_host.exe --windowed --assets <HERCULES directory>` opens an
integer-scaled SDL window and routes its keyboard events through the canonical
pad collector. Use Up and Down to select a menu entry, Enter to activate it,
and Escape to leave the Passwords screen. The native engine resolver reports
an unavailable engine at the TITLE handoff.

The host mixes the reconstructed ESF playback lanes into 48 kHz stereo
PCM and sends it through one SDL stream to the default playback device. Pass
`--cd-cue <disc.cue>` to play the original CD audio from the single-image
Hercules BIN/CUE layout. The disc image is opened read-only and streamed
directly. The probe's deterministic scripts use the software audio clock.

Run the probe from the repository root to drive the same route through SDL
keyboard events and capture the menu and Passwords window images. The script
returns to the main menu, selects Start Game, and records the ordered host
slot calls, request strings and resolution path at the ENG1 boundary.

```powershell
python -B port/instrumentation/capture_title.py $probe --assets assets/pc/HERCULES --windowed --script-walk --steps 350 --output work/campaign_s/n1/walk-windowed
```

## ENG1 build and link audit

The optional static-library target compiles the active ENG1 sources using
the n2 C and C++ compatibility headers. Its separate link probe includes all
objects so the linker reports missing definitions and duplicate providers.
Run the following from `port/` using either x86 preset.

```powershell
cmake --build --preset msvc-x86 --target hercules_eng1
cmake --build --preset msvc-x86 --target hercules_eng1_link_probe
```

## ENG1 initialisation diagnostic

The opt-in MSVC x86 `hercules_eng1_probe` target follows the SDL Start Game
walk into the canonical host dispatcher and a separate source-built ENG1
diagnostic image. The regular host and TITLE probe do not link the trap
object. The probe records engine host calls in order and stops at the first
missing function call or protected data access. These failures have distinct
Windows process statuses. After a provider lands, refresh the link audit and
rerun the diagnostic to measure the next boundary.

From `port/`, configure the diagnostic and capture its all-object
audit with English diagnostics. A failed link ending in `LNK1120` is expected.
The L1 option applies its four provider decisions to the diagnostic archive.

```powershell
$env:VSLANG = '1033'
$lane = (Resolve-Path ../work/campaign_s/n1).Path
$kinds = (Resolve-Path ../work/campaign_s/L1/link_baseline.json).Path
$selection = (Resolve-Path ../work/campaign_s/L1/inputs/sources.json).Path
cmake --preset msvc-x86 -DHERCULES_BUILD_ENG1_INIT_PROBE=ON "-DHERCULES_ENG1_GAP_LINK_LOG=$lane/init-link-audit.log" "-DHERCULES_ENG1_GAP_KINDS=$kinds" "-DHERCULES_ENG1_L1_SELECTION=$selection"
cmd /d /c 'cmake --build --preset msvc-x86 --target hercules_eng1_probe_link_audit > ..\work\campaign_s\n1\init-link-audit.log 2>&1'
cmake --build --preset msvc-x86 --target hercules_eng1_probe
```

From the repository root, capture the same prefix twice and verify both
the ordered calls and the terminal symbol.

```powershell
python -B port/instrumentation/capture_eng1_init.py work/campaign_s/n1/build-msvc-x86/RelWithDebInfo/hercules_eng1_probe.exe --assets assets/pc/HERCULES --output work/campaign_s/n1/eng1_init_capture.json
```

A follow-on probe can use `HERCULES_ENG1_GAP_BINDINGS` to bind a missing
spelling to an existing compiled provider. Each JSON entry names the missing
symbol, its `provider`, and the original `evidence`. Data bindings also give
the measured `bytes` for a compiled common-storage provider. This affects
only the diagnostic DLL. Clear the option to restore the full trap inventory.

For F1 drops, run the bring-up command from the repository root. It copies the
hash-pinned candidate translation units into the n1 lane, audits and links
the isolated diagnostic projection, and appends the measured first stop to
`eng1_init_path.json`. Use `--force` after binding a newly reached host slot
to rerun the same drop. `--canonical-unit` selects an already reconstructed
ENG1 provider for the diagnostic if its source is awaiting selection.
`--verified-views` supplies original-backed references to existing providers
when the linker cannot represent a subobject as a separate symbol. Each
reference applies an exact source replacement to the frozen probe copy and
records its evidence in the projection. `--alternate-panel` exercises the
separately verified cold-panel provider. `--eng1-level 3` sets up the forest
descriptor as a parallel diagnostic after the same recorded TITLE handoff.
Each scenario keeps its own current stop in the reach report.
`--reviewed-providers` can add hash-pinned units and their headers from a
reviewed lane package. A replacement unit must match the reviewed canonical
preimage.

The first completed ENG1 dispatch that publishes a frame produces
`eng1_first_frame.png`, its 768-byte RGB palette, and the n4 hash of the
recorded host-boundary state. The capture runs twice and checks the frame,
palette, state and ordered events for equality.

```powershell
python -B port/instrumentation/bring_up_eng1.py
```

Pass repeated `--eng1-level` arguments to capture several level fixtures
from one frozen overlay and one diagnostic link. Add `--include-training`
to run the normal TITLE Start Game path first. Each path gets its own paired
capture and ordered stop receipt.

Add `--training-ticks 600 --compare-window` to the bring-up command for the
Training replay. It uses TITLE's level selection and sends Right, Z (Jump)
and X (Sword) as SDL key events through EXE `0xbcf0` warm delivery. The
diagnostic checks the ENG1 simulation counter after each dispatch and hashes
the n4 input, RNG, resource, player and camera fields. It captures the
indexed PNG and 768-byte palette at ticks 30, 60, 120, 300 and the final tick.
An earlier stop retains the verified prefix and updates `eng1_init_path.json`.
Windowed runs use Pillow to compare the SDL backbuffer captured before
presentation with the integer-scaled CPU pixels, and compare the indexed
frames and tick hashes with the headless pair.

`--training-ticks 600 --training-pcm` writes `training.wav` in the paired
capture directory. It records the same stereo mixer on the logical 33 ms
clock, from the first Training dispatch through the interval following tick
600. The capture checks both complete PCM streams before writing the WAV.

`--sweep-seed 0x48455243` runs each TITLE level twice with a 3,000-tick target.
The diagnostic uses Start Game for Training and enters later level passwords
through SDL keys. The observer reads the password wheel's canonical state
while TITLE handles the key presses and the resulting engine choice.
Playroom and Nessus have separate context fixtures for the retained table
entries. Repeat `--eng1-level` to rerun selected table indices.

The sweep generates key changes with a private xorshift32 stream. It starts
idle, then varies the cardinal direction and presses Jump, Sword, Punch,
Power Punch and Weapon. A complete run checks that all nine controls reached
the warm input packet. The ENG3 companion uses the reconstructed shared
export and the selected canonical ENG3 code units in a separate diagnostic
DLL. The sweep records the first boundary per level in `eng1_init_path.json`
and exports the last published frame after a completed simulation tick.
