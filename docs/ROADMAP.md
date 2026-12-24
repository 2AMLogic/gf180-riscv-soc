# Roadmap

`gf180-riscv-soc` ports the `sky130-riscv-soc` microcontroller SoC to the
gf180mcu open PDK and earns its T1 evidence with `klt`; this file says where
that stands and what comes next.

**Status as of 2026-12-10, `main` @ `32c911e`.** `## Now` and the dispatchable
list below are as of this anchor, not live: the tracker (open issues and PRs)
is the live set, and this file is refreshed on each pass. Whoever edits
anchor-governed text moves the anchor (date and `main` SHA) in the same PR.
Where this file and the verdict of record
(`manifests/gf180-riscv-soc.signoff.json`) disagree, the record wins.

## Where it stands

Position on the README's ladder: **spec ratified; integration RTL stamped and
synthesized to an interim gate-level netlist; nothing placed, routed or timed.**

T1 checklist, as graded by the committed record (1 met, 1 not applicable,
9 unmet, tier `null`), tracked in #4:

| Item | Record | Evidence today | Issue |
|---|---|---|---|
| 1 Design sources | unmet | parts a-c merged (#39, #41, #44); netlist in `synth/` is interim | #20, #34, #35, #43 |
| 2 Layout | unmet | `layout/` holds only a README | #23 |
| 3 DRC clean | unmet | none | #24 |
| 4 LVS clean | unmet | none | #25 |
| 5 Corner verification | unmet | corner set ratified in `spec/soc.md`; no STA report | #27 |
| 6 Statistical rows | not applicable | `spec/soc.item6-na-statement.json` (#31) | closed #28 |
| 7 Post-layout verification | unmet | none | #29 |
| 8 Characterization | unmet | none | #30 |
| 9 Testbenches shipped | unmet | stamped cocotb harness, smoke test only | #22 |
| 10 Repo hygiene | met | `manifests/item10.attest.json` (#36) | closed #21 |
| 11 Power delivery | unmet | none | #26 |

Done and in the tree:

- Ratified spec `spec/soc.md` with decision records for the PDK pin, cell
  library, supply plan, SRAM instance plan, rows 8 and 8a, RTL stamping and
  the stamped harness (#6, #15, #39).
- 22 stamped copies from the origin, pinned and hash-checked through
  `reuse.lock.json`, taken at two origin commits: 13 at `700b745` (integration
  RTL under `rtl/common/`, boot firmware, the CVE2 fetch/convert scripts) and 9
  at `0bd1c15` (the cocotb harness and the record linter, stamped via #14). The
  `ported_from` edge pin is `700b745` (#14, #41, #42).
- Local SRAM wrappers and a hand-written macro black box, marked INTERIM (#44).
- `synth/soc_top_synth.v`, an interim gate-level netlist (#44, #46). It is in
  the tree and its gate, `synth/regen.sh --check`, passes on the pinned `klt`
  `0.10.10` (#34, #215): it reproduces the committed netlist byte-for-byte
  there. The netlist also depends on the Yosys build, which this repo does
  not pin. The pin moved from `0.10.0` to `0.10.10` on 2026-12-24 (#215) and
  the netlist was regenerated: the tie cells that drove no load are gone, and
  the netlists before and after differ in nothing else
  (`synth/records/20261224T102600Z-bac8104`). `synth/README.md` states the
  limits: the macro is declared by its blackbox only and the request passes no
  LEF, so no pin-level claim comes from the netlist.
- The pre-part-c SRAM lint skip is gone: `LINT_REQUIRE_SRAM` is absent from
  both `verification/tools/lint_rtl.sh` and `verification.yml`, and
  `soc_fabric.sv` is now linted unconditionally (#51, merged as #52). Coverage
  is 9 of 9 tracked RTL sources (#65): the `LINT_REQUIRE_CORE` knob is deleted
  and `soc_top.sv` is linted on every CI run — the `lint` job fetches and
  converts the CVE2 core before the lint, and a missing core is a hard failure
  in `lint_rtl.sh` rather than a skip.
- `setup-env.sh --check` checks the pinned tool versions it declares, including
  the pinned sv2v version (#62).
- CI: `verification.yml` and `signoff.yml`; `klt` pinned at `0.10.10`
  (`.github/klt-version`; `0.10.0` until #215).
- The `0.9.1` probe record is in the tree: `synth/probes/klt-0.9.1.md` (#60)
  runs the committed interim synthesis request through `klt` 0.9.1 isolated via
  `uvx` and gets the known rejection — macro validation fails before synthesis
  starts, exit 1, byte-identical to the message #54 records — with the pin and
  the committed netlist unchanged. The record decides nothing; #54 is closed and
  the gate has since been restored, on `klt` `0.10.0` and then on `0.10.10`
  after #215 (see above).
- README status brought in line with the record: the status line, T1 paragraph
  and repo layout match the tree, with `manifests/item10.attest.json` and the
  verdict of record regenerated in the same PR (#58, merged as #69).
- Documentation indexes completed: `spec/README.md` lists
  `rtl-stamping-decision.md` and `stamped-harness-decision.md`, and
  `verification/README.md` no longer says "Empty until the first work lands
  here" (#59, merged as #66).

## Now

Nothing in the T1 chain is dispatchable at this anchor; the one dispatchable
item is #171 (`loom:issue`), a `regen.sh` cleanup outside the chain. Open items
in the T1 chain and their state: #4 (the T1 gap tracker) is curated but not
approved (`loom:issue` absent); #22 is `loom:operator`; #23 is `loom:building`;
#24-#27, #29 and #30 are `loom:blocked`.

## Next

Each is unblocked by the named item.

- **Map the clock-gate latch with `klt`, core unmodified** (#43; ruling recorded
  there: no ICG stand-in, no tie-open). Done when `synth/soc_top_synth.v` holds
  only `gf180mcu_fd_sc_mcu7t5v0` cells plus the macro, `.github/klt-version` is
  at a release that accepts the request (`0.10.10`; `0.10.0` at #34), and `spec/clock-gate-decision.md` exists. Needs
  [`gf180-sram#199`](https://github.com/2AMLogic/gf180-sram/issues/199) (LEF of
  the 1RW macro interface), or a decision on an interim macro view.
- **Close part c and attest item 1** (#34, #35): design-source inventory
  committed, `klt signoff --attest 1` passes, item 1 reads `met`. Follows #43;
  closes #20.
- **Item 9, testbenches shipped** (#22): the origin's architectural and
  firmware suites run from a fresh clone, inventory committed,
  `klt signoff --attest 9` passes. Follows #20.
- **Item 2, place and route** (#23): a committed `klt place-and-route` flow
  reproduces the routed GDS with 8 macros and `power.pdn: true`. Follows #20
  and needs the macro-level LEF pinned in `reuse.lock.json`.

## Later

- **DRC, LVS, power delivery** (#24, #25, #26). Question first: does the routed
  layout from #23 exist, and what deck coverage does `klt drc` disclose for
  this PDK variant?
- **Five-corner STA at 25 MHz** (#27). Question first: is a macro Liberty view
  available at a pinned `gf180-sram` commit
  ([`gf180-sram#200`](https://github.com/2AMLogic/gf180-sram/issues/200))?
  Until then any figure is "logic only, macro paths unconstrained" and not a
  signoff Fmax (`spec/macro-views-interim-decision.md`).
- **Post-layout verification and characterization** (#29, #30). Question first:
  do the item 9 suites pass on the post-route netlist with SDF?

## Blocked and waiting

- **Macro views from `gf180-sram`.** Every design issue here traces to #43, and
  #43 is parked on `gf180-sram#199`, itself open under
  [`gf180-sram#197`](https://github.com/2AMLogic/gf180-sram/issues/197). The
  Liberty view (`gf180-sram#200`) gates signoff STA. The pin in
  `reuse.lock.json` is still `d0bacc0`, which has neither view.
- **A decision on an interim macro view.** `CLAUDE.md` allows a labelled
  stand-in for a missing view only through a decision record; whether to take
  one for synthesis and floorplanning rather than wait is undecided (#43).
- **Tie cells in the netlist: resolved by the pin bump** (#215, 2026-12-24).
  `0.10.0` predates
  [`klayout-tools#9251`](https://github.com/2AMLogic/klayout-tools/pull/9251),
  which runs `clean` after `hilomap`, so the netlist it produced carried tie
  cells that drive no load. `.github/klt-version` is now `0.10.10`, which
  carries it, and the committed netlist was regenerated there
  (`synth/README.md`). The reproducibility gate still has no workflow:
  `regen.sh` appears nowhere under `.github/`, so the green `verification` and
  `klt signoff` runs are not evidence for it.
- **Tool gaps: all closed upstream.** `klayout-tools#4458`, `#4459` and
  `#5612` are closed, and so is #54 here. `#4459` was closed by *rejecting* the
  blackbox-name-vs-LEF-`MACRO`-name shape this repo ratified, which turned the
  gate red and opened `#5612` (no way to declare a macro by blackbox alone);
  that is now closed too, and the gate passes on the pinned `klt` `0.10.10`
  (the tie-cell caveat above is resolved). `synth/README.md` records the
  blackbox-only declaration as `#5612`.
- **Housekeeping.** PR #38 (generated `WORK_PLAN.md`/`WORK_LOG.md` update) was
  closed unmerged as superseded — its net content delta against `main` was
  zero — so neither file ever lagged pending a merge. Both have since been
  refreshed by merged PRs #78 and #83.

The **design chain** is no longer waiting on #43, #34, #35 or #20: all four are
closed. What remains open on it: #22 (`loom:operator`), #23 (`loom:building`)
and #24-#27, #29, #30 (`loom:blocked`). Everything else open falls into these
buckets at this anchor. Dispatchable: #171 (`loom:issue`; a `regen.sh` cleanup,
not part of the T1 chain). Awaiting human approval: #4, the T1 tracking issue,
which is curated but not `loom:issue`. Nobody's to dispatch: #50 is a Champion
digest. In flight: #174 is `loom:building` behind this refresh's own PR (#175).
The former "open but `loom:building` behind a PR" bucket (#65, #79, #80) is
empty: all three issues are closed and their PRs #76, #84 and #85 are merged.

## Not planned

- A local SRAM, bitcell, or behavioural or timing model of the macro
  (`CLAUDE.md`; the macro belongs to `gf180-sram`).
- Edits to stamped files; fixes go to `sky130-riscv-soc` or into a decision
  record.
- A PLL, a pad ring, or level shifters inside the block.
- Relaxing a ratified row to make a result pass, or calling any simulated or
  STA figure "measured".
