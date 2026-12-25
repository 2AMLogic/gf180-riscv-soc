# Roadmap

`gf180-riscv-soc` ports the `sky130-riscv-soc` microcontroller SoC to the
gf180mcu open PDK and earns its T1 evidence with `klt`; this file says where
the project is headed.

Status lives elsewhere. T1 item status is in the verdict of record,
[`manifests/gf180-riscv-soc.signoff.json`](../manifests/gf180-riscv-soc.signoff.json),
summarized under "T1 evidence" in the [README](../README.md#t1-evidence). The
live backlog is the tracker (open issues and PRs), with a generated digest in
[`WORK_PLAN.md`](../WORK_PLAN.md).

## Later

- **DRC, LVS, power delivery** (#24). Question first: what deck coverage does
  `klt drc` disclose for this PDK variant?
- **Five-corner STA at 25 MHz** (#27). Question first: do the macro Liberty
  views cover what corner signoff needs through the SRAMs? Until STA reads an
  adopted view, any figure is "logic only, macro paths unconstrained" and not a
  signoff Fmax (`spec/macro-layout-views-decision.md`).
- **Post-layout verification and characterization** (#29, #30). Question first:
  do the item 9 suites pass on the post-route netlist with SDF?

## Blocked and waiting

- **Full-chip DRC** (#24) waits on
  [`klayout-tools#9783`](https://github.com/2AMLogic/klayout-tools/issues/9783):
  no full-deck run on the routed layout has completed under the batch job's
  time cap.
- **Macro timing from `gf180-sram`.** Signoff STA (#27) waits on upstream work
  on the macro Liberty views: re-measurement at the layout-derived bit-line load
  ([`gf180-sram#1013`](https://github.com/2AMLogic/gf180-sram/issues/1013)),
  input pin capacitance
  ([`gf180-sram#1014`](https://github.com/2AMLogic/gf180-sram/issues/1014)) and
  the missing `CEN`/`WEN` setup and hold polarities
  ([`gf180-sram#1015`](https://github.com/2AMLogic/gf180-sram/issues/1015)).
  #27 lists everything the views must cover.

## Not planned

- A local SRAM, bitcell, or behavioural or timing model of the macro
  (`CLAUDE.md`; the macro belongs to `gf180-sram`).
- Edits to stamped files; fixes go to `sky130-riscv-soc` or into a decision
  record.
- A PLL, a pad ring, or level shifters inside the block.
- Relaxing a ratified row to make a result pass, or calling any simulated or
  STA figure "measured".
