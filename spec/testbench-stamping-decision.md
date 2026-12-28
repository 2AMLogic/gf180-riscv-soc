# Decision record: stamped testbenches, the runner layer and the SRAM models

**Status**: Decided, 2026-12-10
**Resolves**: the cocotb-suite part of T1 item 9 of #4 (via #22)

## Decision

The harness moves to the RTL pin: every file the suites need is stamped
unmodified from `sky130-riscv-soc` `e0a4e18`, the commit `rtl/common/` is
stamped at, so each bench runs against the RTL it was written with. New or
re-stamped entries in `reuse.lock.json` `stamped`:

- `verification/Makefile` and `verification/cocotb.mk`, re-stamped from
  `0bd1c151`. `cocotb.mk` at this commit puts `tests/lib` on `PYTHONPATH`. The
  record linter and its fixtures keep their bytes and take the new
  `origin_commit`.
- `verification/tests/{xbar,periph,boot,soc,lib}/`: the crossbar/fabric,
  reset-synchroniser, UART, GPIO, timer, peripheral-window, boot and firmware
  benches, with their shared bench modules.
- `verification/models/soc_sram_i_behavioural.sv`, the origin's
  `rtl/soc_sram_i.sv`: the behavioural SRAM wrapper the benches' D-SRAM peek
  (`u_fabric.u_dsram.mem`) is written against.
- `firmware/soc/`: four firmware images with their sources, two golden UART
  transcripts, and `build.sh`.

`verification/tests/smoke/` is removed: the origin retired the placeholder DUT
(`de8e11b`, 2026-10-25) and the re-stamped `Makefile` has no `smoke` target.
`scripts/check.sh smoke` is replaced by `scripts/check.sh suites`.

Every bench elaborates at the gf180 target configuration, `ISRAM_1RW=1` with
`ISRAM_AW=DSRAM_AW=10`: 4 KB per side
([`row-8-region-sizes-decision.md`](row-8-region-sizes-decision.md)) and a
single-port instruction SRAM
([`row-8a-instruction-sram-decision.md`](row-8a-instruction-sram-decision.md)).
The stamped defaults (two-port instruction SRAM, 8 KB) are the sky130 build
the macro cannot serve and are not simulated here. For that reason
`test_xbar.isram_write_and_fetch_in_same_cycle` is skipped by the stamped
bench in every run.

Two SRAM models stand in for the two SRAMs, both at that configuration:

1. **`behavioural`** (default): the origin's wrapper. Every stamped bench runs
   on it, unmodified.
2. **`seam`**: `rtl/soc_sram_i.sv` and `rtl/soc_sram_d.sv` over the
   behavioural macro model that `gf180-sram` ships at the pinned commit
   (`views/sram_256x32.v`, functional only). It is fetched by
   `scripts/fetch-sram-model.sh` and never committed; `reuse.lock.json`
   `imports` pins its sha256 under `2AMLogic/gf180-sram`, at the commit of the
   `gf180-sram` edge, and the fetcher refuses the two disagreeing. The benches
   that do not read the behavioural D-SRAM run on it: `xbar-1rw`,
   `periph-decode`, `soc-banner`, `soc-echo` and `soc-negative`.

The macro model is the provider's view, not a local stand-in.
[`macro-views-interim-decision.md`](macro-views-interim-decision.md) is
unchanged, and no timing statement is made from it.

## Divergence

`verification/GNUmakefile` is local and not stamped. The stamped `Makefile`
cannot run here as it stands: it reads the RTL from a flat `rtl/`, it takes
`rtl/soc_sram_i.sv` to be the behavioural wrapper where this repo keeps the
macro seam under that name, and it elaborates the stamped defaults. GNU make
reads `GNUmakefile` before `Makefile`, so `make -C verification <target>`
includes the stamped runner unmodified and then re-points it:

- `RTL` is `rtl/common/`, and `SRAM_MODEL` selects the SRAM sources.
- Every `soc_fabric` and `soc_top` elaboration gets the gf180 parameters
  through `COMPILE_ARGS`, and `xbar-fabric` is told the build through
  `FABRIC_ISRAM_1RW` and `FABRIC_SRAM_AW`, the stamped `xbar-1rw` target's own
  variables.
- On the seam, `soc-banner` and `soc-echo` get `SOC_GATE=1`.
- Every target that invokes `cocotb.mk` first deletes the compiled simulators
  under `sim_build/`. Both models write to the same `sim_build/<suite>`
  directory, and a run must never reuse a simulator compiled from the other
  model's sources.
- `seam` is the one target the layer adds.

The layer leaves three things unrunnable, by design:

- `boot`, `soc-gpio` and `soc-timer` on the seam: they read `u_dsram.mem`,
  which the macro array does not have.
- `soc-gate`: it needs the sky130 cell models and the origin's netlist path.
  Gate-level and post-route runs on gf180 are #27 and #29.
- The `riscv-arch-test` suite of the verification plan. It does not exist at
  the RTL pin, and at the origin it runs against a testbench-only instruction
  SRAM elaborated 512 KB deep and with a toolchain the origin keeps out of
  CI. Its pin (`9929db1c…` in [`soc.md`](soc.md)) and that toolchain are not
  decided here; until they are, the inventory covers the cocotb benches only.

**Superseded** (2026-12-10, #22): the third item no longer holds. The
`riscv-arch-test` suite is in this repo and runs, stamped from a later origin
commit (`92cc92e`) than the rest, on the behavioural wrapper and a
testbench-only instruction SRAM 512 KB deep.
[`archtest-decision.md`](archtest-decision.md) records the pin, the memory
boundary, the toolchain and the two local tools the layer adds for it.

**Superseded in part** (2026-12-22, #203): "Gate-level and post-route runs on
gf180 are #27 and #29". The zero-delay gate-level boot run on this repo's
netlist is the layer's own `soc-gate-gf180`, with its planted-fault control,
over a repo-owned bench (`verification/tests/soc_gate_gf180/`); its record is
`verification/records/soc-gate-gf180/`. The post-route runs stay with #27 and
#29. Besides `seam`, the layer now adds those two targets and the three
`archtest` ones.

**Superseded in part** (2026-12-28, #262): "`boot`, `soc-gpio` and `soc-timer`
on the seam". Their stamped targets still refuse the seam, but their tests now
run on it: the layer's `seam-fw` targets import the stamped tests unchanged and
point only the D-SRAM peek at the macro arrays
(`verification/tests/soc_seam_gf180/seam_mem.py`), over both SRAM models, and
compare the two result blocks. A repo-owned image, `firmware/seam/bytes.hex`,
adds byte and halfword stores, which no stamped firmware makes, with a
broken-write-mask negative control. `seam` runs these too. So the statement
under Evidence below that only `xbar-1rw` exercises the SRAMs on the seam held
for the record cited there, not for the benches as they stand now.

## Evidence

The run record is `verification/records/soc-rtl/`. It is RTL-level
simulation: nothing in it is measured, and nothing in it is timing. On the
seam, only `xbar-1rw` exercises the SRAMs: the firmware of the two benches
that can run there never accesses them, and the three that would read them
back through the core report through the behavioural D-SRAM. CI runs
the same benches (`scripts/check.sh suites`) on the distribution's Icarus
Verilog, which is not the pinned `13.0` ([`stamped-harness-decision.md`](stamped-harness-decision.md)).
