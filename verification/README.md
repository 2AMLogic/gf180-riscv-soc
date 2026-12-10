# verification

The origin's cocotb + Icarus testbenches, stamped unmodified from
`sky130-riscv-soc` @ `e0a4e18` and run on this repo's RTL through a local
runner layer (`GNUmakefile`); the record linter with its fixtures; the local
check scripts; and the run records. Stamped files must not be edited in this
repo: fix them at the origin, or record the divergence
([`../spec/testbench-stamping-decision.md`](../spec/testbench-stamping-decision.md)).
The stamped set and its hashes are pinned in
[`../reuse.lock.json`](../reuse.lock.json), which
`verification/tools/check_stamped.py` enforces.

| File | Origin |
| --- | --- |
| `Makefile`, `cocotb.mk` | stamped |
| `models/soc_sram_i_behavioural.sv` | stamped (origin `rtl/soc_sram_i.sv`, the behavioural SRAM wrapper) |
| `tests/xbar/` | stamped: `test_xbar.py` (fabric), `test_rst_sync.py` |
| `tests/periph/` | stamped: `periph_bus.py`, `test_uart.py`, `test_gpio.py`, `test_timer.py`, `test_decode.py` |
| `tests/soc/` | stamped: `soc_bench.py`, `test_banner.py`, `test_echo.py`, `test_gpio.py`, `test_timer.py` |
| `tests/boot/` | stamped: `test_boot.py` |
| `tests/lib/` | stamped: `obi_bench.py`, `soc_top_bench.py` |
| `tools/lint_records.py`, `tools/tests/test_lint_records.py`, the `tools/tests/{good,bad}` fixtures | stamped |
| `GNUmakefile` | local: the runner layer |
| `tools/check_soc_negative.py` | local: validates the UART negative control's cocotb result |
| `tools/check_stamped.py`, `tools/tests/test_check_stamped.py` | local |
| `tools/lint_rtl.sh`, `tools/tests/test_lint_rtl.py` | local, de-stamped ([`../spec/rtl-stamping-decision.md`](../spec/rtl-stamping-decision.md)) |
| `tools/tests/test_runner_layer.py`, `tools/tests/test_fetch_sram_model.py` | local |
| `records/` | local: run records |
| `README.md` | local |

## Runner

GNU make reads `GNUmakefile` before `Makefile`, so `make -C verification
<target>` runs through the local layer without editing the stamped file.
The layer

- points the source lists at this repo's layout: the stamped RTL is under
  `rtl/common/`, where the origin keeps it flat under `rtl/`;
- elaborates every `soc_fabric` and `soc_top` at the gf180 target
  configuration, `ISRAM_1RW=1` with `ISRAM_AW=DSRAM_AW=10` (1024 words per
  SRAM), the only configuration the single-port macro serves. The stamped
  default (two-port instruction SRAM, 2048 words) cannot be built here;
- selects the SRAM model with `SRAM_MODEL` (below);
- handles `soc-negative` locally, so a prerequisite or simulator failure
  cannot substitute for the banner test's expected assertion;
- deletes every compiled simulator under `sim_build/` before each target, so
  each run is compiled from the sources named on its own command line. Both
  models write to the same `sim_build/<suite>` directory, and cocotb would
  otherwise reuse a simulator compiled from the other model's sources.

`RTL=<dir>` overrides where the stamped RTL is read from. The tests of the
runner layer use it to run a deliberately broken copy; nothing else needs it.

### SRAM models

| `SRAM_MODEL` | What stands in for the two SRAMs | Benches |
| --- | --- | --- |
| `behavioural` (default) | `models/soc_sram_i_behavioural.sv`, the origin's behavioural wrapper | every stamped bench |
| `seam` | `rtl/soc_sram_i.sv` and `rtl/soc_sram_d.sv`, this repo's wrappers over the `gf180-sram` behavioural macro model | `xbar-1rw`, `periph-decode`, `soc-banner`, `soc-echo`, `soc-negative` |

The macro model is `views/sram_256x32.v` of `gf180-sram` at the commit pinned
in `reuse.lock.json`, functional only (no timing). `scripts/fetch-sram-model.sh`
downloads it into `build/sram-model/`, hash-checked; it is never committed.
`scripts/fetch-sram-model.sh --check` verifies a fetched copy without network,
and the `seam` targets run that check first.

`tests/lib/soc_top_bench.py` reads firmware results straight out of the
behavioural D-SRAM (`u_fabric.u_dsram.mem`). The macro array has no such
memory, so `boot` and `soc-gpio`/`soc-timer` run only with `behavioural`; on
the seam the layer stops them with a message instead of running them. On the
seam, `soc-banner` and `soc-echo` check the UART transcript only
(`SOC_GATE=1`, the stamped switch for a D-SRAM that cannot be peeked).

The banner and echo firmware never access the SRAMs, so on the seam those two
show only that `soc_top` elaborates and boots with the seam in it. `xbar-1rw`
is the bench that drives the seam's memory path: the fabric's OBI ports into
`soc_sram_i`, four macros per side, byte masks through `WEN`, and the 4 KB
boundary. No stamped bench reads the SRAMs back through the core on the seam.

### Targets

| Command | Runs |
| --- | --- |
| `make -C verification xbar` | `test_xbar` twice (`xbar-fabric`, then `xbar-1rw`) and `test_rst_sync` |
| `make -C verification periph` | `test_uart`, `test_gpio`, `test_timer`, `test_decode` |
| `make -C verification boot` | `test_boot` |
| `make -C verification soc` | `test_banner`, `test_echo`, `test_gpio`, `test_timer` |
| `make -C verification soc-negative` | `test_banner` with one expected byte perturbed; only a fresh failure with that exact mismatch passes the control |
| `make -C verification seam` | `xbar-1rw`, `periph-decode`, `soc-banner`, `soc-echo` and `soc-negative` with `SRAM_MODEL=seam` |
| `scripts/check.sh suites` | both groups: the five commands above with the default model, then `seam` |

`xbar` runs `test_xbar` twice because the stamped aggregate lists the
default-parameter run and the `-1rw` run, and the layer builds both at the
gf180 configuration. `soc-gate` is the origin's gate-level target (sky130
cell models, the origin's netlist path) and does not run here; the gate-level
run on gf180 is #27 and #29.

## Cold start

Needs `iverilog` 13.0, `cocotb` 2.0.1 and `sv2v` v0.0.13, the pins in
[`../scripts/setup-env.sh`](../scripts/setup-env.sh)
(`scripts/setup-env.sh --check` compares a host against them).

```
python3 -m venv .venv && .venv/bin/pip install cocotb==2.0.1
. .venv/bin/activate
scripts/fetch-cve2.sh && scripts/convert-cve2.sh
scripts/fetch-sram-model.sh
make -C verification xbar periph boot soc soc-negative
make -C verification seam
```

The two fetchers download the pinned CVE2 sources and the macro model and
verify every file against `reuse.lock.json`; `convert-cve2.sh` writes
`build/cve2/cve2_top.v`. Nothing they produce is committed. A missing tool,
core or model fails the target with the command that provides it. One test
skips: `test_xbar.isram_write_and_fetch_in_same_cycle`, which the stamped
bench skips at `ISRAM_1RW=1` because a single-port SRAM cannot take a
same-cycle store and fetch.

Every result is RTL-level simulation. Nothing here is measured, and nothing
here is timing. Run records: [`records/`](records/). The bench inventory that
`klt signoff --attest 9` checks is
[`../manifests/item9-inventory.json`](../manifests/item9-inventory.json).

## Check scripts

```
python3 -I verification/tools/lint_records.py
python3 -I verification/tools/tests/test_lint_records.py
python3 -I verification/tools/tests/test_lint_rtl.py
python3 -I verification/tools/tests/test_check_stamped.py
python3 -I verification/tools/tests/test_runner_layer.py
python3 -I verification/tools/tests/test_fetch_sram_model.py
verification/tools/lint_rtl.sh
```

`scripts/check.sh harness` runs the toolchain-free ones (plus the stamped-file
hashes) and is what the item 10 attestation executes.

## Not here yet

The `riscv-arch-test` suite of the spec's verification plan is not in this
repo. It does not exist at the RTL pin: it landed at the origin later
(`534a1a7`, 2026-11-26), runs against a testbench-only instruction SRAM
elaborated 512 KB deep, which the macro seam cannot provide (it allows 2 to
8 KB per side), and needs a toolchain that CI does not have: Sail, a RISC-V
GCC 15 or later, and Ruby with the `udb` gems. The origin also reads it at
`55b568d5`, where `spec/soc.md` names `9929db1c…`. Bringing it here needs
decision records for that pin, for the toolchain and for the testbench-only
memory. Until then, rows `a1-core` and `a7-firmware-verification-plan` are
exercised by the firmware benches only.
