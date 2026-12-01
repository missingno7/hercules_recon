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
`HERCULES_MSVC_RASTER_COMPILER` if that compiler has a different location.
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
