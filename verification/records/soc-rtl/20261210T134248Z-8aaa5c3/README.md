# soc-rtl: the origin's cocotb suites on this repo's RTL (simulation)

The first RTL-level run of the stamped `sky130-riscv-soc` benches on this
repo's RTL, for T1 item 9 (#22), at `8aaa5c3`. **Simulation evidence only: it
says nothing about timing, and nothing here is measured.**

Every bench is the stamped one, unmodified, at the gf180 target
configuration (`ISRAM_1RW=1`, `ISRAM_AW=DSRAM_AW=10`). The iverilog command
line near the top of each log names the sources compiled. Every `soc_*` log
carries `-Psoc_top.ISRAM_1RW=1 -Psoc_top.ISRAM_AW=10 -Psoc_top.DSRAM_AW=10`;
the fabric logs carry the same three for `soc_fabric`.

| Run | SRAM model | Result |
| --- | --- | --- |
| `make -C verification xbar-fabric` | behavioural | 13 tests: 12 PASS, 1 SKIP |
| `make -C verification xbar-1rw` | behavioural | 13 tests: 12 PASS, 1 SKIP |
| `make -C verification xbar-rst` | none (`rst_sync` alone) | 2 PASS |
| `make -C verification periph-uart` | none | 11 PASS |
| `make -C verification periph-gpio` | none | 7 PASS |
| `make -C verification periph-timer` | none | 8 PASS |
| `make -C verification periph-decode` | behavioural | 6 PASS |
| `make -C verification boot` | behavioural | 3 PASS |
| `make -C verification soc-banner` | behavioural | 1 PASS |
| `make -C verification soc-echo` | behavioural | 1 PASS |
| `make -C verification soc-gpio` | behavioural | 1 PASS |
| `make -C verification soc-timer` | behavioural | 1 PASS |
| `make -C verification soc-negative` | behavioural | the perturbed golden is rejected |
| `make -C verification SRAM_MODEL=seam xbar-1rw` | gf180 seam | 13 tests: 12 PASS, 1 SKIP |
| `make -C verification SRAM_MODEL=seam periph-decode` | gf180 seam | 6 PASS |
| `make -C verification SRAM_MODEL=seam soc-banner` | gf180 seam | 1 PASS |
| `make -C verification SRAM_MODEL=seam soc-echo` | gf180 seam | 1 PASS |
| `make -C verification SRAM_MODEL=seam soc-negative` | gf180 seam | the perturbed golden is rejected |

The one SKIP is `test_xbar.isram_write_and_fetch_in_same_cycle`, which the
stamped bench skips at `ISRAM_1RW=1`: a single-port instruction SRAM cannot
take a same-cycle store and fetch.

## SRAM models

- **behavioural**: `verification/models/soc_sram_i_behavioural.sv`, the
  origin's wrapper (`rtl/soc_sram_i.sv` at `e0a4e18`). These are the origin's
  RTL-level benches as the origin runs them, on `rtl/common/`.
- **gf180 seam**: `rtl/soc_sram_i.sv` and `rtl/soc_sram_d.sv` over the
  `gf180-sram` behavioural macro model, `views/sram_256x32.v` at `4f336bf`
  (functional only). The `seam-*.log.txt` files name those three sources on
  the iverilog command line. `boot`, `soc-gpio` and `soc-timer` cannot run on
  the seam: they read their results out of the behavioural D-SRAM.

## Controls

Each control is one run that must fail, and does.

| Control | How | Result |
| --- | --- | --- |
| Broken DUT | `RTL=<copy of rtl/common>` with the D-SRAM decode base moved to `0x2000_1000` and the GPIO page moved to page 5 (`control-broken-dut.diff.txt`) | `xbar-1rw`: 5 of 13 FAIL, exit 2. `periph-decode`: 3 of 6 FAIL, exit 2 |
| No macro behaviour | seam with `MACRO_MODEL=rtl/sram_256x32_blackbox.v`, the empty declaration, in place of the model | `xbar-1rw`: 8 of 13 FAIL, exit 2: every test that reads SRAM data |
| `WEN` polarity flipped | seam with a copy of the model whose write mask is active-high (`control-wen-flipped.diff.txt`) | `xbar-1rw`: 8 of 13 FAIL, exit 2. The seam assumes `WEN` active-low, as the model at the pin states |
| Perturbed golden | `soc-negative`, both models | `test_banner` FAILS on the transcript (`*-soc-negative-detail.log.txt`) |

## Limits of this record

- **The SoC-level runs on the seam do not exercise the SRAMs.** `banner.S` and
  `echo.S` keep their data in the ROM image and never access the SRAMs, so
  `soc-banner` passes with the empty blackbox in place of the macro model
  (`control-blackbox-soc-banner.log.txt`: 1 PASS). Those two runs show that
  `soc_top` elaborates and boots with the seam. The seam's memory path is
  checked through the crossbar by `xbar-1rw` only: no stamped bench reads the
  SRAMs back through the core on the seam, because the three that would
  (`boot`, `soc-gpio`, `soc-timer`) report through the behavioural D-SRAM.
- **Not run:** the `riscv-arch-test` suite (not in this repo yet), `soc-gate`,
  and the stamped default build (two-port instruction SRAM, 8 KB), which the
  macro cannot serve.
- The macro model is functional only. Nothing here bears on macro timing, and
  the wrapper's pin list, `WEN` polarity and read latency stay PROVISIONAL
  (`spec/macro-views-interim-decision.md`).

## Provenance

Icarus Verilog `13.0`, cocotb `2.0.1` and sv2v `v0.0.13`, per
`provenance.json`, which also records the sha256 of the converted core
(`f2a58b07…`, the bytes the origin's records carry) and of the macro model.
The four firmware images were rebuilt from their sources and compared
(`firmware-images-check.log.txt`): all match. That check used a RISC-V GCC
that is not pinned here (`riscv64-unknown-elf-gcc` 16.1.0); the images are
the stamped ones either way.
