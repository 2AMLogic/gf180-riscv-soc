# verification

The origin's cocotb + Icarus testbenches, stamped unmodified from
`sky130-riscv-soc` (`e0a4e18` for the cocotb suites, `92cc92e` for the
architectural tests) and run on this repo's RTL through a local runner layer
(`GNUmakefile`); the record linter with its fixtures; the local check scripts;
and the run records. Stamped files must not be edited in this repo: fix them at
the origin, or record the divergence
([`../spec/testbench-stamping-decision.md`](../spec/testbench-stamping-decision.md),
[`../spec/archtest-decision.md`](../spec/archtest-decision.md)). The stamped set
and its hashes are pinned in [`../reuse.lock.json`](../reuse.lock.json), which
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
| `tests/archtest/` | stamped (`92cc92e`): `test_archtest.py`, `soc_top_archtest.sv`, `fv_request.json`, `selection.txt`, `dut/` |
| `tools/lint_records.py`, `tools/tests/test_lint_records.py`, the `tools/tests/{good,bad}` fixtures | stamped |
| `tools/archtest_manifest.py`, `tools/archtest_select.py`, `tools/klt_cocotb_version.py`, `tools/tests/test_archtest_manifest.py` | stamped (`92cc92e`) |
| `GNUmakefile` | local: the runner layer |
| `tools/check_soc_negative.py` | local: validates the UART negative control's cocotb result |
| `tools/check_gate_inputs.py`, `tools/check_gate_negative.py` | local: the pin check and the planted-fault negative control of the gate-level boot run |
| `tests/soc_gate_gf180/` | local: `test_boot_gate.py`, the boot bench for the synthesized netlist |
| `tests/soc_seam_gf180/` | local: the firmware that reads and writes D-SRAM, over either SRAM model ([below](#firmware-through-the-sram-seam-seam-fw)) |
| `tools/check_seam_negative.py` | local: the broken write-mask negative control of the seam firmware run |
| `tools/check_stamped.py`, `tools/tests/test_check_stamped.py` | local |
| `tools/lint_rtl.sh`, `tools/tests/test_lint_rtl.py` | local, de-stamped ([`../spec/rtl-stamping-decision.md`](../spec/rtl-stamping-decision.md)) |
| `tools/archtest_paths.py`, `tools/archtest_request.py`, `tools/check_archtest_negative.py` | local: validate ACT4 output paths, select the requested RTL, and check the negative control |
| `tools/tests/test_runner_layer.py`, `tools/tests/test_fetch_sram_model.py` | local |
| `tools/tests/test_gate_boot.py` | local |
| `tools/tests/test_archtest_layer.py`, `test_fetch_arch_test.py`, `test_fetch_import.py`, `test_setup_env_check.py` | local |
| `tools/tests/loopback_http.py` | local: the loopback HTTP upstream the two fetch tests use for the retry budget of `scripts/fetch-import.sh` (#254) |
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
- defines `soc-gate-gf180` and `soc-gate-gf180-negative`, the zero-delay
  gate-level boot run on this repo's netlist and its planted-fault control
  ([below](#gate-level-boot-run-soc-gate-gf180));
- defines `seam-fw` and `seam-fw-negative`, the firmware runs through the gf180
  SRAM seam ([below](#firmware-through-the-sram-seam-seam-fw));
- deletes every compiled simulator under `sim_build/` before each target, so
  each run is compiled from the sources named on its own command line. Both
  models write to the same `sim_build/<suite>` directory, and cocotb would
  otherwise reuse a simulator compiled from the other model's sources;
- defines the `archtest`, `archtest-build` and `archtest-negative` targets,
  which the stamped `Makefile` predates ([below](#architecture-tests-riscv-arch-test-act4)).

`RTL=<dir>` overrides where the stamped RTL is read from. The tests of the
runner layer use it to run a deliberately broken copy; nothing else needs it.

### SRAM models

| `SRAM_MODEL` | What stands in for the two SRAMs | Benches |
| --- | --- | --- |
| `behavioural` (default) | `models/soc_sram_i_behavioural.sv`, the origin's behavioural wrapper | every stamped bench |
| `seam` | `rtl/soc_sram_i.sv` and `rtl/soc_sram_d.sv`, this repo's wrappers over the `gf180-sram` behavioural macro model | `xbar-1rw`, `periph-decode`, `soc-banner`, `soc-echo`, `soc-negative`; `seam-fw` and `seam-fw-negative` name their own sources |

The macro model is `views/sram_256x32.v` of `gf180-sram` at the commit pinned
in `reuse.lock.json`, functional only (no timing). `scripts/fetch-sram-model.sh`
downloads it into `build/sram-model/`, hash-checked; it is never committed.
`scripts/fetch-sram-model.sh --check` verifies a fetched copy without network,
and the `seam` targets run that check first.

`tests/lib/soc_top_bench.py` reads firmware results straight out of the
behavioural D-SRAM (`u_fabric.u_dsram.mem`). The macro array has no such
memory, so the stamped `boot`, `soc-gpio` and `soc-timer` targets run only with
`behavioural`; with `SRAM_MODEL=seam` the layer stops them with a message. Their
tests do run on the seam, through `seam-fw`
([below](#firmware-through-the-sram-seam-seam-fw)). On the seam, `soc-banner`
and `soc-echo` check the UART transcript only (`SOC_GATE=1`, the stamped switch
for a D-SRAM that cannot be peeked).

The banner and echo firmware never access the SRAMs, so on the seam those two
show only that `soc_top` elaborates and boots with the seam in it. The seam's
memory path is driven by `xbar-1rw` (the fabric's OBI ports into `soc_sram_i`,
four macros per side, byte masks through `WEN`, the 4 KB boundary) and, through
the core, by `seam-fw`. The repo-owned gate-level bench reads the boot result
block out of the bank-0 macro on the synthesized netlist
([below](#gate-level-boot-run-soc-gate-gf180)).

### Firmware through the SRAM seam (`seam-fw`)

`seam-fw` runs four ROM images on the RTL `soc_top`, each once over the
behavioural wrapper and once over the gf180 seam with the macro model, and
fails unless the two runs' result blocks are equal:

| Target | Firmware | Checks | Words compared |
| --- | --- | --- | --- |
| `seam-fw-boot` | `firmware/boot/boot_rom.hex` | the stamped `tests/boot/test_boot.py` tests, unchanged | 0 to 7 |
| `seam-fw-gpio` | `firmware/soc/gpio.hex` | the stamped `tests/soc/test_gpio.py` test | 0 to 8 |
| `seam-fw-timer` | `firmware/soc/timer.hex` | the stamped `tests/soc/test_timer.py` test | 0 to 5 |
| `seam-fw-bytes` | `firmware/seam/bytes.hex` | `test_seam_bytes.py`: `sb` to each byte lane and `sh` to both halves, the whole word checked so a changed neighbouring lane shows, and `lbu`/`lhu` of what was stored | 0 to 12 |

`tests/soc_seam_gf180/seam_mem.py` replaces only the stamped benches' D-SRAM
peek: on the seam it reads and preloads the `mem` arrays of the four
`sram_256x32` instances of `u_fabric.u_dsram.u_array`. An X or Z in any word
read fails the run. The result blocks of these images are all in bank 0, so
these runs say nothing about the bank select; `xbar-1rw` covers it at the
fabric ports.

`seam-fw-negative` runs `seam-fw-bytes`, then again on a scratch copy of
`rtl/soc_sram_d.sv` with byte lane 2 write-enabled on every write. Only the
named assertion (the `sb` to lane 0 also changed lane 2) passes the control; a
compile error, missing tool or timeout does not.

Only `seam-fw-bytes` has a repo-owned image: the stamped firmware stores with
`sw` only. CI installs no RISC-V compiler, so `firmware/seam/bytes.hex` is
checked in, built by `RISCV_PREFIX=riscv64-unknown-elf firmware/seam/build.sh`
with `riscv64-unknown-elf-gcc` 16.1.0 (the ACT4 toolchain); `--check` with the
same prefix compares it. These are RTL simulation results, not measurements
and not timing.

### Targets

| Command | Runs |
| --- | --- |
| `make -C verification xbar` | `test_xbar` twice (`xbar-fabric`, then `xbar-1rw`) and `test_rst_sync` |
| `make -C verification periph` | `test_uart`, `test_gpio`, `test_timer`, `test_decode` |
| `make -C verification boot` | `test_boot` |
| `make -C verification soc` | `test_banner`, `test_echo`, `test_gpio`, `test_timer` |
| `make -C verification soc-negative` | `test_banner` with one expected byte perturbed; only a fresh failure with that exact mismatch passes the control |
| `make -C verification seam` | `xbar-1rw`, `periph-decode`, `soc-banner`, `soc-echo` and `soc-negative` with `SRAM_MODEL=seam`, then `seam-fw` and `seam-fw-negative` |
| `make -C verification seam-fw` | the boot, GPIO, timer and byte/halfword store firmware over both SRAM models, result blocks compared |
| `make -C verification seam-fw-negative` | `seam-fw-bytes`, then the same with one write-mask bit broken; only the named assertion passes the control |
| `scripts/check.sh suites` | both groups: the five commands above with the default model, then `seam` |
| `make -C verification soc-gate-gf180` | `test_boot_gate`: the boot firmware on `synth/soc_top_synth.v` with the pinned gf180mcu cell models and macro model, zero delay |
| `make -C verification soc-gate-gf180-negative` | the clean run, then the same bench on a scratch copy of the netlist with one cell changed; only the named assertion failures pass the control |
| `scripts/check.sh gate` | both gate-level targets, the clean run then its negative control; also needs the PDK |
| `make -C verification archtest` | `test_archtest`: 132 ACT4 images, one cocotb test each, through `klt functional-verification`; builds the images first |
| `make -C verification archtest-negative` | `rv32i/I/I-add-00` alone with one reference result corrupted; only ACT4's own failure passes the control |

`xbar` runs `test_xbar` twice because the stamped aggregate lists the
default-parameter run and the `-1rw` run, and the layer builds both at the
gf180 configuration. `soc-gate` is the origin's gate-level target (sky130
cell models, the origin's netlist path) and does not run here; the gate-level
run on this repo's netlist is `soc-gate-gf180`, and the post-route runs are
#27 and #29.

### Gate-level boot run (`soc-gate-gf180`)

Zero-delay gate-level simulation of the committed netlist: `synth/soc_top_synth.v`
compiled with the `gf180mcu_fd_sc_mcu7t5v0` Verilog cell models of the pinned
PDK (`primitives.v` and the library file, `FUNCTIONAL`: no specify blocks, no
delay, no SDF) and the pinned `sram_256x32` functional model. This is the
function of the mapped netlist, not its timing; nothing here is measured.

`tools/check_gate_inputs.py` runs before the simulator and refuses the run,
naming the reason, when an input is not the pinned one: the netlist against
its digest in `manifests/item1-inventory.json`, the cell models against the
open_pdks revision in `.github/open-pdks-revision` (read from
`$PDK_ROOT/gf180mcuD/SOURCES`, as `scripts/setup-env.sh --check` reads it)
and the sha256 of both files against `tools/gate_cell_model_pins.json` (a
revision bump needs new digests there), the macro model against
`reuse.lock.json`. It checks the exact paths the compile reads
(`GATE_CELL_MODELS` names the cell models for both), and writes their digests to
`inputs.json` in the selected build directory (default
`sim_build/soc_gate_gf180/`). Each invocation recompiles the checked sources.
Unset `COCOTB_TEST_FILTER`, `COCOTB_TESTCASE` and `TESTCASE` so all three
boot tests run. A missing PDK, model or tool fails the target.

The bench, `tests/soc_gate_gf180/test_boot_gate.py`, is this repo's own. The
netlist's boot ROM holds `firmware/boot/boot_rom.hex`, whose results go to
D-SRAM, so the bench reads and preloads the result block through the four
D-side macro instances of `u_fabric.u_dsram.u_array`, in bank 0
(`g_macro[0].u_macro.mem`): the upper two bits of the word address select the
macro, and the block at `0x2000_0000` is in the first 256 words. It checks
what `test_boot.py` checks on RTL -- the signature, two load-access faults
with `mcause` 5, the `mtvec` readback, the resume word and the boot count,
including a reset in the middle of a run, after the count is incremented and
before the resume word is written -- and fails on an X or Z in any word it
reads. The clock gate is watched at its pins: the core clock is the
`icgtp_2`'s `Q`, held off after every reset while `E` is 0 and released when
`E` is 1, and the bench asserts both. The firmware has no `wfi`, so the run
never sleeps the core: `core_sleep_o` stays 0 and the controller's sleep and
wake path through the gate is not exercised. `soc-gate-gf180-negative` plants
one change in a scratch copy of the netlist, the `icgtp_2`'s `E` wired to the
tied-low test enable, and requires every test to fail at its named assertion;
a refused input or a compile error does not pass it. The recorded run, with
the fault and its expected failures, is
[`records/soc-gate-gf180/`](records/soc-gate-gf180/).

`scripts/check.sh gate` runs the two targets as one group, and
`.github/workflows/gate-boot.yml` runs that group: nightly, on manual
dispatch, and on a pull request that changes the netlist, one of its pins or
the bench. It is the one workflow that installs the PDK (`gf180mcuD` fetched
with `ciel` and cached by the open_pdks revision) and the pinned `iverilog`
(built from the release source, since the hosted image's is not 13.0, and
cached), so a regenerated netlist cannot merge without having booted. It is
not a required check and runs no synthesis. The targets need the PDK and the
venv, not the converted core.

## Cold start

Needs `iverilog` 13.0, `cocotb` 2.0.1 and `sv2v` v0.0.13, the pins in
[`../scripts/setup-env.sh`](../scripts/setup-env.sh)
(`scripts/setup-env.sh --check` compares a host against them). The
architecture tests need more; see [below](#architecture-tests-riscv-arch-test-act4).

```
python3 -m venv .venv && .venv/bin/pip install cocotb==2.0.1
. .venv/bin/activate
scripts/fetch-cve2.sh && scripts/convert-cve2.sh
scripts/fetch-sram-model.sh
make -C verification xbar periph boot soc soc-negative
make -C verification seam
scripts/check.sh gate                                         # also needs the PDK
```

The two fetchers download the pinned CVE2 sources and the macro model and
verify every file against `reuse.lock.json`; `convert-cve2.sh` writes
`build/cve2/cve2_top.v`. Nothing they produce is committed. A missing tool,
core or model fails the target with the command that provides it. One test
skips: `test_xbar.isram_write_and_fetch_in_same_cycle`, which the stamped
bench skips at `ISRAM_1RW=1` because a single-port SRAM cannot take a
same-cycle store and fetch. `scripts/check.sh gate` is the two
`soc-gate-gf180` targets: it reads the PDK from `$PDK_ROOT` (default
`~/.ciel`), refuses a tree at another revision, and needs no converted core.
To fetch the PDK as the workflow does:
`ciel enable --pdk-family gf180mcu -l gf180mcu_fd_sc_mcu7t5v0 "$(cat .github/open-pdks-revision)"`.

Every result here is simulation: the cocotb suites at the RTL level, and the
boot bench on the synthesized netlist at zero delay. Nothing here is measured,
and nothing here is timing. Run records: [`records/`](records/). The bench
inventory that `klt signoff --attest 9` checks is
[`../manifests/item9-inventory.json`](../manifests/item9-inventory.json); the
gate-level bench is not in it.

## Architecture tests (`riscv-arch-test`, ACT4)

The ISA-conformance suite of the spec's verification plan
([`../spec/soc.md`](../spec/soc.md), Part A), at the commit the spec names
(`9929db1c…`). What is decided about it, and why, is in
[`../spec/archtest-decision.md`](../spec/archtest-decision.md).

```
python3 -m venv .venv && .venv/bin/pip install cocotb==2.0.1 "klayout-tools==$(cat .github/klt-version)"
. .venv/bin/activate
scripts/setup-env.sh --check-act4                 # Sail, GCC, Ruby/udb, uv, klt, Icarus, cocotb, sv2v
make -C verification archtest                     # fetch, generate and build the 132 images, then run them
make -C verification archtest ARCHTEST_REPORT=report.json   # the same run, klt's JSON report written to a file
make -C verification archtest-negative            # one corrupted reference result must fail its test
```

Both runs require `SRAM_MODEL=behavioural` and accept `RTL=<dir>`. The full
suite requires `COCOTB_TEST_FILTER`, `COCOTB_TESTCASE` and `ARCHTEST_MANIFEST`
to be unset or empty. The negative control selects its own test.
`CVE2_BUILD` selects where both runs build and read `cve2_top.v`. The
fetched sources default to `$CVE2_BUILD/upstream` and can be set with
`CVE2_OUT`. Preflight checks the converter selected by `SV2V` (default `sv2v`).
`ARCHTEST_SIM` defaults to `sim_build/archtest`. Its resolved path must be
three directories below the checkout so the boot ROM image is reachable.

`make archtest` is the cold start: `scripts/build-archtest.sh` (stamped)
fetches `riscv-arch-test` at the pinned commit into `build/archtest/upstream`
(every file and symlink verified against `reuse.lock.d/`, nothing unlisted),
copies it to `build/archtest/source`, applies the one-line generator patch of
the origin's decision record 0008 to the copy, generates the tests, builds the
self-checking images ACT4 selects for this SoC (`tests/archtest/dut/` is the
configuration; Sail produces the reference results), and writes
`build/archtest/`. Nothing of that is committed except
`tests/archtest/selection.txt`, which the build regenerates and refuses to
differ from. The suite then runs through `klt functional-verification`: the
`klt` on `PATH` must be the pinned one and its Python must import cocotb (the
venv above holds both). `KLT=<path>` names another one. On a test failure `klt`
exits 3 and `make` exits 2. `build-archtest.sh` runs the CVE2 fetch and
conversion itself, so the converted core need not be there beforehand.

What runs, and what it does not:

- 132 images, one cocotb test each. ACT4 selects them for the SoC's
  configuration out of 7167 candidates; `selection.txt` lists every other
  candidate with the criterion it fails. Pass or fail is ACT4's own
  self-check halt, read from the data SRAM.
- The tests run on a RAM that exists only in the testbench: the instruction
  SRAM elaborated 512 KB deep, as the RTL's default two-port memory, with the
  behavioural wrapper for both SRAMs. No image fits the ratified 4 KB. The
  suite therefore exercises the core as the SoC wires it, through the
  crossbar, the boot ROM, the UART and the timer; it does not exercise the
  `gf180-sram` macro, the SRAM seam, the 4 KB regions or the single-port
  arbitration of row 8a. There is no `SRAM_MODEL=seam` run of it.
- It needs a toolchain CI does not have: Sail 0.16, `riscv64-unknown-elf-gcc`
  16.1.0, Ruby 3.4.11 with the `udb` gems, `uv`, `jq` and `patch`
  ([`../docs/environment.md`](../docs/environment.md)). `scripts/setup-env.sh
  --check-act4` names what is missing. The suite is `local_only` in the item 9
  inventory; what CI runs of it is toolchain-free (`scripts/check.sh
  harness`). To attest item 9 where the toolchain is, note that under `klt
  signoff --attest` a bare `klt` resolves to the attesting `klt`
  ([`../README.md`](../README.md), Reproduce).

One full run takes about ten minutes on a dispatch worker: four to build, six
to simulate.

## Check scripts

```
python3 -I verification/tools/lint_records.py
python3 -I verification/tools/tests/test_lint_records.py
python3 -I verification/tools/tests/test_lint_rtl.py
python3 -I verification/tools/tests/test_check_stamped.py
python3 -I verification/tools/tests/test_runner_layer.py
python3 -I verification/tools/tests/test_fetch_sram_model.py
python3 -I verification/tools/tests/test_archtest_manifest.py
python3 -I verification/tools/tests/test_archtest_layer.py
python3 -I verification/tools/tests/test_fetch_arch_test.py
python3 -I verification/tools/tests/test_fetch_import.py
python3 -I verification/tools/tests/test_setup_env_check.py
verification/tools/lint_rtl.sh
```

`scripts/check.sh harness` runs the toolchain-free ones (plus the stamped-file
hashes) and is what the item 10 attestation executes.

