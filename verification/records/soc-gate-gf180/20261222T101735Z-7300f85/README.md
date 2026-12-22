# soc-gate-gf180: the boot firmware on the synthesized gf180 netlist (zero delay)

The first firmware run on `synth/soc_top_synth.v`, for #203, at `7300f85`.
**Simulation evidence only: zero-delay gate-level simulation of the function
of the mapped netlist. It says nothing about timing, and nothing here is
measured.** It is one firmware test, not an equivalence proof between the
netlist and the RTL.

`make -C verification soc-gate-gf180` compiles the committed netlist with the
`gf180mcu_fd_sc_mcu7t5v0` Verilog cell models of the pinned PDK
(`primitives.v` and the library file, `FUNCTIONAL`: no specify blocks, no
delay, no SDF) and the pinned `sram_256x32` functional model, and runs the
repo-owned bench `verification/tests/soc_gate_gf180/test_boot_gate.py`. The
iverilog command line in `soc-gate-gf180.log.txt` names the four sources; the
five `ok` lines above it are the input check, with the sha256 of each file it
passed to the compiler.

## Inputs and their pins

| Input | File | sha256 | Pin |
| --- | --- | --- | --- |
| Netlist | `synth/soc_top_synth.v` | `f43025bef62a07a317f3b024f56fc72c74ca0600ff7f1bdfb222a815dedfd7d1` | `manifests/item1-inventory.json`, `derived_sha256` |
| Cell primitives | `<home>/.ciel/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/verilog/primitives.v` | `ccc0f447f71ce35c635e08d49eb0ed77aa2ec91cf31d8e3e45a246114d3cae92` | open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7`, `.github/open-pdks-revision` |
| Cell models | the same directory, `gf180mcu_fd_sc_mcu7t5v0.v` | `9a21c5f98200acfe77d8ba52067164e0802284dc1c1e117f0e64fb6ac42eb64b` | the same |
| Macro model | `build/sram-model/sram_256x32.v` | `6c848fb3b2c96bcdce1a2dea318612ecf115edb48925cf9cbc718c3d08daa732` | `reuse.lock.json`, gf180-sram `4f336bf83c19ea3e927da18601be46c8791a8837` |

`tools/check_gate_inputs.py` hashes the exact paths the compiler reads
(`inputs.json`) and refuses the run when any is not the pinned one. The two
cell-model digests are recorded here, not pinned in the repo: their pin is the
open_pdks revision, read from the variant's `SOURCES` file as
`scripts/setup-env.sh --check` reads it.

## The clean run

| Test | Result | Observed |
| --- | --- | --- |
| `boot_result_block_matches_rtl_boot_test` | PASS | sig `0x600dc0de`, mtvec `0x1`, traps 2, mcause 5, mepc `0xc0`, mtval `0x30000000`, resume `0xd00dfeed`, boots 1 |
| `core_clock_stops_and_restarts_through_the_icgtp_2` | PASS | the block again after a reset from completion, boots 2; the gate, below |
| `reset_mid_run_preserves_boot_count` | PASS | boots 2 after the mid-run reset, 3 after a reset from completion; the block each time |

The result block is the one `test_boot.py` checks on RTL, read here through
the bank-0 D-SRAM macro instance (`u_fabric.u_dsram.u_array.g_macro[0].u_macro.mem`,
preloaded once per test; the boot count survives a reset). The values equal
the RTL run's: `verification/records/soc-rtl/20261210T134248Z-8aaa5c3/behavioural-boot.log.txt`
records `mtvec readback 0x1, last mepc 0xc0, mtval 0x30000000`. Every word
the bench read was defined: the bench fails on the first X or Z it reads
(`gate-boot: xz`). The mid-run reset was asserted once the boot count first
read 1 and before the resume word was written, as the bench checks.

## The clock gate

The core clock is the `icgtp_2`'s `Q` (`u_core.core_clock_gate_i.u_icg`):
`Q = clk_i & latch`, the latch following `E | TE` while `clk_i` is low. `E` is
the core's `clock_en` (`fetch_enable_q & (core_busy_q | ...)`), which the
core's asynchronous reset clears at once; `TE` is the test enable, tied low.

| Observation | Cycles |
| --- | --- |
| Out of reset: `clk_i` cycles with no core clock edge, `E = 0`, before the first core clock cycle | 3 |
| From the first core clock cycle to the resume word: `clk_i` cycles stopped | 0 |
| Around a reset asserted while the core runs: core clock cycles stopped | 7, of which 3 after the reset was released |
| Over the gate test: `clk_i` cycles, core clock cycles, stopped | 192, 179, 13 |
| `E`, `TE`, `core_sleep_o` at every falling edge of `clk_i` | `(0, 0, 0)` and `(1, 0, 0)` only |

So the run shows the core clock stopped and restarted through the cell, at
every reset: held off while `E` is 0, released when `E` returns, and open for
the whole run in between.

**What it does not show.** `firmware/boot/boot.S` has no `wfi` and ends in a
spin loop, so the controller never sleeps the core: `core_sleep_o` never
rises, and the sleep-then-wake path through the gate (the controller clearing
`clock_en` on a `wfi`, an interrupt setting it again) is not exercised. What
stops the clock here is the reset of `fetch_enable_q`, not a sleep. The cell
runs at zero delay: its latch's setup and hold around `clk_i`, the gating
glitch it exists to prevent and its delay are not simulated, and this record
says nothing about them.

## Negative control: one cell changed

`make -C verification soc-gate-gf180-negative` runs the clean target, then
`tools/check_gate_negative.py` copies the netlist and changes one cell in the
copy (`planted-fault.diff.txt`): in `module cve2_clock_gate`, the `icgtp_2`'s
`E` is wired to `scan_cg_en_i`, the tied-low test enable, instead of `en_i`.
The latch never opens and the core clock never runs. The same bench on the
copy (sha256 `9667bee1cf00ce5748f0ae3b30da0d968f35562a8f2c695b15b2fde2f86ca177`,
standing in for the inventory pin; the PDK and macro-model checks unchanged,
`negative-inputs.json`) fails every test at its named assertion:

| Test | Failure |
| --- | --- |
| `boot_result_block_matches_rtl_boot_test` | `gate-boot: wait: D-SRAM word resume (index 6) never became 0xd00dfeed in 3000 cycles; last 0x0` |
| `core_clock_stops_and_restarts_through_the_icgtp_2` | `gate-boot: gate: the core clock did not restart within 3000 clk_i cycles` |
| `reset_mid_run_preserves_boot_count` | `gate-boot: wait: boot count never became 1 in 3000 cycles; last 0` |

`negative-results.xml` carries the three `AssertionError`s;
`negative-detail.log.txt` is the faulted run's own log;
`soc-gate-gf180-negative.log.txt` has the clean run followed by the check.

## Controls that must fail

Each stops the target before the simulator (no iverilog command in its log)
and names the reason; none is reported as a pass.

| Control | How | Result |
| --- | --- | --- |
| Changed netlist | `GATE_NETLIST=<a copy with one line appended>` | exit 2: `netlist ... sha256 3804147118..., pinned f43025bef6...` |
| No PDK | `PDK_ROOT=/nonexistent/pdk` | exit 2: `PDK not found: no .../gf180mcuD/SOURCES` |
| No macro model | `MACRO_MODEL=/nonexistent/sram_256x32.v` | exit 2: `macro model missing`, with `scripts/fetch-sram-model.sh` |
| No cocotb | `PYTHON_BIN=/usr/bin/python3` | exit 2: `cocotb not importable` |

## Limits of this record

- **One firmware image**, `firmware/boot/boot_rom.hex`. The origin's other
  benches and its architectural tests have not run on this netlist.
- **No timing**: FUNCTIONAL models, no SDF. Nothing here is evidence for STA
  or for the post-route netlist (#27, #29).
- The macro model is functional only
  (`spec/macro-views-interim-decision.md`).
- **Not in CI**: the target needs the PDK, which CI does not install. Its pin
  check, fault check and runner targets are tested in
  `scripts/check.sh harness` without a simulator.

## Provenance

Icarus Verilog `13.0`, cocotb `2.0.1` and Python 3.12.4 in the venv, on
`7300f85`; `scripts/setup-env.sh --check` passes (`setup-env-check.log.txt`).
sv2v `v0.0.13` is pinned and checked but not used: the netlist is committed.
`provenance.json` carries the digests of every input and of the faulted copy.
Logs carry `<worktree>`, `<home>` and `<scratch>` in place of absolute paths.
