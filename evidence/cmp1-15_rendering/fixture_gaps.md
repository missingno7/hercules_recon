# px15 fixture gaps

## ENG1 unindexed mesh functions

`ENG1:2e3b0`, `ENG1:2ed10`, `ENG1:2f340`, `ENG1:2f840`, and `ENG1:2fb70` have packet extents and owned source, but no `recovery.json` rows. The current `funcdiff.py` and ordinary differential route cannot select them by ledger identity. The unit runner can map an explicit unindexed row, as demonstrated for ENG3 `09da0`, but these ENG1 bodies need per-function argument layouts and recorded renderer/visitor boundaries before a useful fixture can be authored. The prior pk18 mesh-unit review left them provisional; this lane did not invent their ABI or data ownership.

## Host movie and graphics boundaries

- `exe.host_05350` and `exe.host_05450`: a finite movie-open fixture still needs the file/CD probe results, path-buffer writes, and cleanup callbacks recorded at their original call boundaries.
- `exe.host_05760`: the archive/movie loader needs original-backed resource bytes, length limits, and allocation/read responses.
- `exe.host_platform_sync_5a50`: Win32 handle creation, wait, signal, and return sequences are not modeled by the bounded interpreter hooks.
- `exe.host_06440`: GDI text/font call arguments and the renderer/device boundary need recording hooks.
- `exe.host_068c0`: the graphics resource/table loader needs bounded source bytes, allocation responses, and renderer callback effects.
- `exe.graphics_native_06ff0`: the native graphics primitive depends on a device/lock buffer contract and ordered API effects not yet represented by a fixture.

## Bitmap copy tool gap

The VC5-only harness compares 26 original-backed scenarios successfully. The earlier pk17 blocker remains: modern MSVC lowers the conversion inline to x87 while the VC5 harness calls the identified CRT `__ftol`, so a dual-compiler comparison is not established. The row stays `UNSUPPORTED` for this tool boundary.

## Bounded fixtures that did pass

The lane fixtures qualify only the domains named in their specs. In particular, host `070c0` covers finite early/reject branches and not the full 320x240 remap path; host GPU helpers cover selected low-half byte-loop, wrapper, null/suppressed, and callback-return domains. ENG1 `2f120` covers one count-two visitor stream with a sparse synthetic sine table and recording helper stubs. ENG3 `09da0` covers one high-bit descriptor skip using the original global RVAs `0x3fa38` and `0x3fa3c`.
