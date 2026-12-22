# soc-gate-gf180: the boot run with both cell models pinned by digest

Supersedes `20261222T101735Z-7300f85`, whose input check compared only the
open_pdks revision in `SOURCES` for the cell models: edited model files passed
it, and `GATE_CELL_MODELS` could compile files other than the ones checked.
Run at `c141ea5`. **Simulation evidence only: zero-delay gate-level simulation,
no timing, nothing measured, and no equivalence proof.** The netlist, bench,
boot image, macro model and planted fault are those of the earlier record,
which describes them, the clock-gate observations and the coverage limits.

## Inputs

Both cell-model files are now checked against
`verification/tools/gate_cell_model_pins.json` for open_pdks
`f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7`, at the paths Icarus compiles
(`inputs.json`). The digests are those of the pinned install and match the
ones the earlier record observed.

## Results

- `make -C verification soc-gate-gf180`: 3 tests PASS
  (`soc-gate-gf180.log.txt`).
- `make -C verification soc-gate-gf180-negative`: the faulted netlist fails all
  3 tests at their named assertions (`soc-gate-gf180-negative.log.txt`,
  `negative-results.xml`).

## Controls that must fail

Each exits 2 before iverilog runs and names the reason. For the first three,
the scratch PDK copies keep `SOURCES` intact and append one comment line.

| Control | Change | Log |
| --- | --- | --- |
| Changed primitives | `PDK_ROOT` copy with `primitives.v` edited | `control-changed-primitives.log.txt` |
| Changed cell library | `PDK_ROOT` copy with `gf180mcu_fd_sc_mcu7t5v0.v` edited | `control-changed-cell-library.log.txt` |
| Changed compiled models | original `PDK_ROOT`, `GATE_CELL_MODELS` naming the two edited files | `control-changed-compiled-models.log.txt` |
| Changed netlist | one line appended to a copy | `control-changed-netlist.log.txt` |
| No PDK | `PDK_ROOT=/nonexistent/pdk` | `control-missing-pdk.log.txt` |
| No macro model | `MACRO_MODEL=/nonexistent/sram_256x32.v` | `control-missing-model.log.txt` |
| No cocotb | `PYTHON_BIN=/usr/bin/python3` | `control-missing-cocotb.log.txt` |

## Provenance

Icarus Verilog 13.0, cocotb 2.0.1, Python 3.12.3; `scripts/setup-env.sh --check`
passes (`setup-env-check.log.txt`). Logs carry `<worktree>`, `<home>` and
`<scratch>` in place of absolute paths.
