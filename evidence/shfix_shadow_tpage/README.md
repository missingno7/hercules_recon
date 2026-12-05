# ENG1 shadow texture-page correction

px14 changed `eng1_30790` and `eng1_30a20` to read `TitleCell.live_mask`. Native ENG1 instructions read row offset `+2` at `0x30985` and `0x30c49`; the 12-byte row base is RVA `0x72880`, so that word is the existing texture-page field `unknown_002`.

The apparent px14 behavioral match came from a two-byte-shifted fixture region at RVA `0x72882`. Those original fixture files remain unchanged and are listed in [correction.json](correction.json). The corrected-bound finite inputs and VC5/modern MSVC results are retained here; both compilers agree with the original for the tested domains (2 cases for `eng1_30790`, 4 combined tile-emission cases).

The correction record links the original instruction bytes and assembly, row owner/binding facts, sh1 replay and field-experiment hashes, fixture misbinding, and hashes for the corrected fixture artifacts. The [repin preservation receipt](repin_preservation.json) records 13 relocated peers, 246 direct pins, all 1,592 accepted rows freshly preserved under VC5, and four masked rows re-staged with identical masked identities. `recovery.json` statuses remain `RECONSTRUCTED`.
