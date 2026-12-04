# Reproduce the pkau finite checks

From the integrated checkout, use the function ID in each spec:

    python evidence/pkau_audio/replay.py title.title_054f0 evidence/pkau_audio/spec_t054f0.json vc5 evidence/pkau_audio/t054f0_vc5.json
    python evidence/pkau_audio/replay.py title.title_054f0 evidence/pkau_audio/spec_t054f0.json modern-msvc evidence/pkau_audio/t054f0_ms.json
    python evidence/pkau_audio/highword_regression.py

The other generic specs use the same syntax. Run suites sequentially: the
adapter generates one bounded runtime under ignored work/pkau/replay/.
The pinned base_differential.py is the declared main's runner. Its private
adapter adds explicit C-string/scratch/math observations and permits only an
unexecuted _title_fx_pan identity with execution forbidden, never a body/stub.
No production source is replaced or annotated by the fixture.

For decoder and extended VC5 CD checks, use decode_vc5.py, decode_ms.py decoder,
cdplay_vc5.py and cdresume_vc5.py. The explicit --report path must remain under
evidence/pkau_audio; --output belongs under ignored work/. Their default report
names are the evidence names used by classes.json. Existing shared dependencies
are checked against main in provenance.json. All replay is Unicorn CPU
interpretation; no original host process is launched.
