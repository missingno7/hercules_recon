# px22 lane findings

Base: b33d879779167cd3be7ae2d9073345bffc8ddcb9  
Recovery SHA-256: 08645cd9369c70e7d6b1eb2a262c81098e7140a3235599541fa68246d2bb7c90

## Classification

- VERIFIED_BEHAVIOURAL (7): eng1.eng1_call_26040, eng1.initialize_command_table, ENG1:2aea0, eng3.eng3_05b40, eng3.066c0, eng3.071a0, eng3.eng3_12820. Each has bounded observable-effect runs under VC5 and modern MSVC. Domains and retained limits are in classes.json.
- PROVISIONAL (2): eng3.06ca0, eng3.eng3_130e0. Fixture construction is blocked by unresolved original global/data and callee contracts; blocker reports list the exact contracts. No counterexample was established.
- UNSUPPORTED (6): ENG1:4ad20, ENG3:1c9f0, ENG3:1d050, ENG3:1d570, ENG3:1db50, ENG3:310b0. Four source bodies exist but exact recovery selectors are absent. The two zero-byte guard rows have no justified TU/body ownership. Existing guards remain.

No source or recovery changes were made. The evidence package includes a local .gitattributes rule to preserve receipt bytes under the host Git autocrlf setting. Four normalized instruction/CFG reports were generated first; they show differences and are diagnostic only. No strict-match or semantic-completeness claim is made. Original DLLs were not executed as processes; all target execution was bounded Unicorn replay or fixture-only differential execution.

## Fixture receipts

- ENG1:2aea0: 1,048 cases per compiler passed. VC5 aggregate originally contained a peer, so the packaged receipt contains only the target's 1,048 rows; modern was target-only.
- eng1.initialize_command_table: 49 cases per compiler passed.
- eng1.eng1_call_26040: one bounded placement case per compiler passed; multi-group/index paths stay guarded.
- eng3.066c0: 156 cases per compiler passed, with fixture-only table/global providers and ticks 0..3.
- eng3.071a0: 9 boundary cases per compiler passed, with the 0x72a0 call recorded.
- eng3.eng3_05b40 and eng3.eng3_12820: one bounded case per compiler passed for the stated null/state-zero paths.
- eng3.06ca0 and eng3.eng3_130e0: VC5 fixture-contract diagnostics were generated, but no observable-effect case was claimed as passed.

## Source decisions

work/cmp1_lane_22/source_unit_proposal.json keeps the 4ad20 and 310b0 guards and declines to guess a production TU. selector_blockers.json records that the four forest record source bodies cannot be selected by exact recovery ID under current tooling.

## Compiler calls

47 fresh compiler invocations: 4 funcdiff, 17 fixture-generation/build calls, 26 dual replay/differential calls. The count includes the failed first 26040 fixture iteration. See compiler_calls.json.
