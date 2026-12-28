# Preliminary STA with the SRAM macro paths, five corners (#263)

**Preliminary, pre-route, not signoff evidence.** The design is stopped after
clock-tree synthesis, unrouted, with placement-estimated parasitics. The
logic-to-macro corner pairings below are this run's own and are **outside
signoff**: `spec/soc.md` requires a decision record for each pairing before it
counts, and none is made here. Nothing here is a signoff Fmax or measured, and
none of it feeds item 5; routed STA and functional verification belong to #27.

## Result

Worst slack in ns at a 40 ns period (25 MHz) on `clk_i`. "Std" is
standard cell to standard cell, "Into" ends on an SRAM input, "Out" starts at
an SRAM read output.

| Logic corner | SRAM view | Offset | Std setup | Std hold | Into setup | Into hold | Out setup | Out hold | SRAM→SRAM |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `ss_n40C_3v00` | `ss_n40C_2v97` | -30 mV | -5.62 | +1.21 | -0.72 | +2.83 | +12.22 | +9.02 | no path |
| `ss_125C_3v00` | `ss_125C_2v97` | -30 mV | -26.76 | +1.71 | -19.56 | +4.36 | +0.62 | +12.72 | no path |
| `tt_025C_3v30` | `tt_025C_3v30` | +0 mV | +6.98 | +0.83 | +10.43 | +1.77 | +19.22 | +7.16 | no path |
| `ff_n40C_3v60` | `ff_n40C_3v63` | +30 mV | +21.10 | +0.46 | +23.01 | +0.67 | +27.43 | +4.57 | no path |
| `ff_125C_3v60` | `ff_125C_3v63` | +30 mV | +12.11 | +0.66 | +15.20 | +1.21 | +22.21 | +6.46 | no path |

- At `ss_125C_3v00`, the worst setup corner, paths **into SRAM miss by
  19.56 ns** (to `A[7]` of the first instruction macro). Standard-cell paths
  miss by 26.76 ns, so the macro paths are not the worst class. `ss_n40C_3v00`
  also misses, into SRAM by 0.72 ns.
- Paths **out of SRAM meet setup at all five corners**, by only 0.62 ns at
  `ss_125C_3v00`. That figure rests on a CLK-to-Q value extrapolated beyond
  the table (see [Limits](#limits-of-the-result)).
- OpenSTA reports positive hold slack for every timed class. At
  `ff_n40C_3v60`, the minimum is +0.46 ns between standard cells, +0.67 ns
  into `CEN` and +4.57 ns out of SRAM. That output margin can be optimistic.
  The fast-cold minimum-delay path uses a 2.5682 ns CLK-to-Q arc from a table
  characterized at the **last** Q crossing across bits and reads. The earliest
  Q crossing needed to bound hold is uncharacterized.
  [Characterization measurements](https://github.com/2AMLogic/gf180-sram/blob/4bd198270ebd03b223607cd4e2c5e1dc105e56e8/views/reports/sram_256x32.liberty-coverage.json#L31-L32)

## Worst path per class

| Logic corner | SRAM view | Offset (mV) | Path class | Check | Slack (ns) | Startpoint | Endpoint | Coverage |
|---|---|---:|---|---|---:|---|---|---|
| `ss_n40C_3v00` | `ss_n40C_2v97` | -30 | standard cells only | setup | -5.6178 | `u_core/u_cve2_core/if_stage_i/_695_/Q` | `u_core/u_cve2_core/cs_registers_i/gen_cntrs[1].gen_imp.mcounters_variable_i/_477_/D` | covered |
| `ss_n40C_3v00` | `ss_n40C_2v97` | -30 | standard cells only | hold | 1.2091 | `u_fabric/u_gpio/_245_/Q` | `u_fabric/u_gpio/_253_/D` | covered |
| `ss_n40C_3v00` | `ss_n40C_2v97` | -30 | into SRAM | setup | -0.7214 | `u_core/u_cve2_core/if_stage_i/_695_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/A[7]` | covered |
| `ss_n40C_3v00` | `ss_n40C_2v97` | -30 | into SRAM | hold | 2.8313 | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/_418_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[2].u_macro/CEN` | covered |
| `ss_n40C_3v00` | `ss_n40C_2v97` | -30 | out of SRAM | setup | 12.2240 | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/Q[1]` | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/fifo_i/_913_/D` | covered |
| `ss_n40C_3v00` | `ss_n40C_2v97` | -30 | out of SRAM | hold | 9.0183 | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/Q[28]` | `u_core/u_cve2_core/load_store_unit_i/_965_/D` | covered |
| `ss_n40C_3v00` | `ss_n40C_2v97` | -30 | SRAM to SRAM | setup |  |  |  | uncovered (no timed path) |
| `ss_n40C_3v00` | `ss_n40C_2v97` | -30 | SRAM to SRAM | hold |  |  |  | uncovered (no timed path) |
| `ss_125C_3v00` | `ss_125C_2v97` | -30 | standard cells only | setup | -26.7648 | `u_core/u_cve2_core/if_stage_i/_639_/Q` | `u_core/u_cve2_core/cs_registers_i/gen_cntrs[1].gen_imp.mcounters_variable_i/_477_/D` | covered |
| `ss_125C_3v00` | `ss_125C_2v97` | -30 | standard cells only | hold | 1.7085 | `u_fabric/u_gpio/_245_/Q` | `u_fabric/u_gpio/_253_/D` | covered |
| `ss_125C_3v00` | `ss_125C_2v97` | -30 | into SRAM | setup | -19.5551 | `u_core/u_cve2_core/if_stage_i/_639_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/A[7]` | covered |
| `ss_125C_3v00` | `ss_125C_2v97` | -30 | into SRAM | hold | 4.3610 | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/_418_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[2].u_macro/CEN` | covered |
| `ss_125C_3v00` | `ss_125C_2v97` | -30 | out of SRAM | setup | 0.6206 | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/Q[1]` | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/fifo_i/_913_/D` | covered |
| `ss_125C_3v00` | `ss_125C_2v97` | -30 | out of SRAM | hold | 12.7176 | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/Q[29]` | `u_core/u_cve2_core/load_store_unit_i/_966_/D` | covered |
| `ss_125C_3v00` | `ss_125C_2v97` | -30 | SRAM to SRAM | setup |  |  |  | uncovered (no timed path) |
| `ss_125C_3v00` | `ss_125C_2v97` | -30 | SRAM to SRAM | hold |  |  |  | uncovered (no timed path) |
| `tt_025C_3v30` | `tt_025C_3v30` | +0 | standard cells only | setup | 6.9811 | `u_core/u_cve2_core/if_stage_i/_695_/Q` | `u_core/u_cve2_core/cs_registers_i/gen_cntrs[1].gen_imp.mcounters_variable_i/_477_/D` | covered |
| `tt_025C_3v30` | `tt_025C_3v30` | +0 | standard cells only | hold | 0.8288 | `u_fabric/u_gpio/_245_/Q` | `u_fabric/u_gpio/_253_/D` | covered |
| `tt_025C_3v30` | `tt_025C_3v30` | +0 | into SRAM | setup | 10.4259 | `u_core/u_cve2_core/if_stage_i/_695_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/A[7]` | covered |
| `tt_025C_3v30` | `tt_025C_3v30` | +0 | into SRAM | hold | 1.7669 | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/_418_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[2].u_macro/CEN` | covered |
| `tt_025C_3v30` | `tt_025C_3v30` | +0 | out of SRAM | setup | 19.2172 | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/Q[1]` | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/fifo_i/_913_/D` | covered |
| `tt_025C_3v30` | `tt_025C_3v30` | +0 | out of SRAM | hold | 7.1605 | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/Q[28]` | `u_core/u_cve2_core/load_store_unit_i/_965_/D` | covered |
| `tt_025C_3v30` | `tt_025C_3v30` | +0 | SRAM to SRAM | setup |  |  |  | uncovered (no timed path) |
| `tt_025C_3v30` | `tt_025C_3v30` | +0 | SRAM to SRAM | hold |  |  |  | uncovered (no timed path) |
| `ff_n40C_3v60` | `ff_n40C_3v63` | +30 | standard cells only | setup | 21.1003 | `u_core/u_cve2_core/if_stage_i/_695_/Q` | `u_core/u_cve2_core/cs_registers_i/gen_cntrs[1].gen_imp.mcounters_variable_i/_477_/D` | covered |
| `ff_n40C_3v60` | `ff_n40C_3v63` | +30 | standard cells only | hold | 0.4624 | `u_fabric/u_gpio/_245_/Q` | `u_fabric/u_gpio/_253_/D` | covered |
| `ff_n40C_3v60` | `ff_n40C_3v63` | +30 | into SRAM | setup | 23.0090 | `u_core/u_cve2_core/if_stage_i/_695_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/A[7]` | covered |
| `ff_n40C_3v60` | `ff_n40C_3v63` | +30 | into SRAM | hold | 0.6654 | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/_418_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[2].u_macro/CEN` | covered |
| `ff_n40C_3v60` | `ff_n40C_3v63` | +30 | out of SRAM | setup | 27.4268 | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/Q[1]` | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/fifo_i/_913_/D` | covered |
| `ff_n40C_3v60` | `ff_n40C_3v63` | +30 | out of SRAM | hold | 4.5743 | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/Q[25]` | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/fifo_i/_844_/D` | covered |
| `ff_n40C_3v60` | `ff_n40C_3v63` | +30 | SRAM to SRAM | setup |  |  |  | uncovered (no timed path) |
| `ff_n40C_3v60` | `ff_n40C_3v63` | +30 | SRAM to SRAM | hold |  |  |  | uncovered (no timed path) |
| `ff_125C_3v60` | `ff_125C_3v63` | +30 | standard cells only | setup | 12.1127 | `u_core/u_cve2_core/if_stage_i/_629_/Q` | `u_core/u_cve2_core/cs_registers_i/gen_cntrs[1].gen_imp.mcounters_variable_i/_477_/D` | covered |
| `ff_125C_3v60` | `ff_125C_3v63` | +30 | standard cells only | hold | 0.6567 | `u_fabric/u_gpio/_245_/Q` | `u_fabric/u_gpio/_253_/D` | covered |
| `ff_125C_3v60` | `ff_125C_3v63` | +30 | into SRAM | setup | 15.1957 | `u_core/u_cve2_core/if_stage_i/_629_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/A[7]` | covered |
| `ff_125C_3v60` | `ff_125C_3v63` | +30 | into SRAM | hold | 1.2099 | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/_418_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[2].u_macro/CEN` | covered |
| `ff_125C_3v60` | `ff_125C_3v63` | +30 | out of SRAM | setup | 22.2064 | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/Q[1]` | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/fifo_i/_913_/D` | covered |
| `ff_125C_3v60` | `ff_125C_3v63` | +30 | out of SRAM | hold | 6.4617 | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/Q[25]` | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/fifo_i/_844_/D` | covered |
| `ff_125C_3v60` | `ff_125C_3v63` | +30 | SRAM to SRAM | setup |  |  |  | uncovered (no timed path) |
| `ff_125C_3v60` | `ff_125C_3v63` | +30 | SRAM to SRAM | hold |  |  |  | uncovered (no timed path) |

**SRAM-to-SRAM paths** are counted in their own class (launched at a macro
`CLK`, ending on a macro input) and in neither "Into" nor "Out". The run finds
none at any corner: no combinational route leads from a `Q` to a macro input.

Full path reports: [`runs/macro-sta/`](runs/macro-sta/), one `<corner>.txt`
each, sections `PATH_<std|enter|leave|between>_<setup|hold>`;
[`record.json`](runs/macro-sta/record.json) holds the same figures and the
input digests.

## Evidence that the macro arcs are timed

At every corner the run lists all eight instances (four
`g_isram_1rw.u_isram`, four `u_dsram`) resolved to cell `sram_256x32` of that
corner's `sram_256x32__<corner>` library (section `INSTANCES`), and refuses the
corner otherwise. For setup and hold separately, a covered input path must
show a library input check, and a covered output path must show a read
CLK-to-Q arc. The corresponding macro pin must have finite slack for that
check. The slow-hot report shows both.

- **Macro input check** (`PATH_enter_setup`): data arrives at
  `u_isram/.../g_macro[0].u_macro/A[7]` at 66.83 ns; required is 47.28 ns, the
  40 ns edge plus 7.28 ns of propagated clock to that macro's `CLK` plus the
  view's 0.00 ns setup check. `PATH_enter_hold` applies the view's 0.75 ns hold
  check at `CEN`.
- **Read CLK-to-Q arc** (`PATH_leave_setup`): `CLK` at 7.28 ns, a 6.91 ns arc
  to `g_macro[0].u_macro/Q[1]`, then 15 standard cells to a flip-flop in the
  core's prefetch buffer.

## Coverage

| Path class or mode | State |
|---|---|
| Read access (`!CEN & GWEN`): `A`, `CEN`, `GWEN` checks; `CLK` → `Q` | covered |
| Write access (`!CEN & !GWEN`): `A`, `CEN`, `D`, `WEN` checks; `GWEN` | covered |
| Macro pins with a finite setup and hold slack | all: `A` 64, `CEN` 8, `D` 256, `GWEN` 8, `WEN` 256, `Q` 256 |
| `CEN` and `WEN` rising setup and falling hold | **uncovered**: the view has no such arc |
| SRAM → SRAM | **uncovered**: no such path exists in the netlist |
| Clock-gate enable check | covered, inside "Std" |
| Reset recovery and removal | timed, not tabled (section `OTHER_ASYNC_*`); all meet |
| Macro `CLK` minimum pulse width | checked, the worst pin meets (section `MIN_PULSE`) |
| Input ports (10) and output ports (18) | **uncovered**: no I/O delays; 27 unconstrained endpoints (18 output ports and 9 input synchronizer flip-flops), none a macro pin |

No `set_case_analysis` is applied: `CEN` and `GWEN` are driven by logic, so STA
evaluates the read and write `when` conditions together. A pin counted as
covered has a timed path, not every transition checked.

## Inputs

| | |
|---|---|
| Netlist | `synth/soc_top_synth.v`, sha256 `362202fb9731aabf1e06bc5b6b7bece6d96a5956c42de0ff337efa8b5c9973b0` |
| Design checkpoint | soc_top_cts.odb (post clock-tree synthesis, unrouted), sha256 `ed8711f8c96973b3e9b934d291e4d3fa5afcba219be8a8a666c9347101659467`; built from [`runs/macro-sta/request.json`](runs/macro-sta/request.json) (`layout/place_and_route.json` stopped at `cts`, `ss_125C_3v00`, seed 1, 2 threads) |
| Tools | klt 0.10.10 (place-and-route), OpenROAD/OpenSTA `26Q3-1510-g6cb3f2b704` |
| PDK | `gf180mcuD`, open_pdks f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7, `gf180mcu_fd_sc_mcu7t5v0` |
| Constraints | `clk_i` 40 ns, 50 % duty; no input or output delays; no case analysis; no timing exceptions |
| Clock | propagated through the inserted clock tree; no uncertainty, derate or transition constraint |
| Interconnect | estimate_parasitics -placement, set_wire_rc -layer Metal2, one technology RC at every corner |

The probe-time record binds the request, klt response, netlist and physical
view digests to this ODB. All five corners use the same checkpoint, constraints
and interconnect estimate. [Checkpoint record](runs/macro-sta/checkpoint.json)

| Logic corner | Standard-cell Liberty SHA-256 | SRAM Liberty path (at the commit below) | SRAM Liberty SHA-256 |
|---|---|---|---|
| `ss_n40C_3v00` | `08847da4bb78d75ba004e79bb1540dd43fa8d4ed694b84ed5c182d0809520a93` | `views/liberty/sram_256x32__ss_n40C_2v97.lib` | `79a2afa3a96cc9fa00a7998d4020b013b894507d68bedf6734c00ac034977955` |
| `ss_125C_3v00` | `5d2f37ba6f43e33aeba26dc1da55c96394a862eeec4148043f1d48bdf65ccea6` | `views/liberty/sram_256x32__ss_125C_2v97.lib` | `8daf517dd88d09bd6c826b837d5a03aa9a7bd85458ea4be3855f1b1f25dab4b7` |
| `tt_025C_3v30` | `f9dee07cf158324934b0c59144d970a2e8313f43533ede6283ec3c136f82fe53` | `views/liberty/sram_256x32__tt_025C_3v30.lib` | `a7ef07c9642eec42a7f0274bd183d1bb95e451509c692e33405d253782e61ca7` |
| `ff_n40C_3v60` | `a222740b574d0699c8a416400bd9746ecb8556bc87a515ab7fb80f911e2cd74b` | `views/liberty/sram_256x32__ff_n40C_3v63.lib` | `8029079528deac41872447d62e2eb0e117a979e5d28050dbea3bd5505602eee4` |
| `ff_125C_3v60` | `f7d93ac4452c3388e27e8f88149c4f6a4ed1aaed344e93cec095914d374ed945` | `views/liberty/sram_256x32__ff_125C_3v63.lib` | `05648d9cd96dad7cfc945f8f40f8dbe9ad257febe4309096ac51e49e83763be8` |

SRAM views: [`2AMLogic/gf180-sram` `4bd19827`](https://github.com/2AMLogic/gf180-sram/tree/4bd198270ebd03b223607cd4e2c5e1dc105e56e8/views/liberty),
pinned in [`sram-liberty.lock.json`](sram-liberty.lock.json) (full commit
`4bd198270ebd03b223607cd4e2c5e1dc105e56e8`). This is not the `consumes` edge in `reuse.lock.json`, which this run
leaves where it is.

**Correspondence to the placed macro.** `fetch-sram-liberty.sh` fetches these
at the Liberty commit and fails unless the LEF and GDS carry the digests of
`layout/macro-views.lock.json`, and the schematic netlist the digest below (the
same file as at `70515821`, which the Liberty headers cite as their DUT).

| Upstream path | SHA-256 |
|---|---|
| `views/sram_256x32.lef` | `385e99f2590df8370b7ccbc9a1f7bcc7e2f0659329f8def7f36660c6e8a38787` |
| `layout/macro/sram_256x32.gds` | `ac091fa9c7211ec88c437dda35237fb6898ee71948b0f85f221e1a5c4a27c5fe` |
| `design/netlist/sram_256x32.spice` | `3229b739044abbbf8a6f00701cf434e04e39b65d99109f8f22366144ee822643` |

## Limits of the result

Of the SRAM views ([upstream README](https://github.com/2AMLogic/gf180-sram/blob/4bd198270ebd03b223607cd4e2c5e1dc105e56e8/views/README.md#the-liberty-timing-views-liberty-issue-200),
[coverage report](https://github.com/2AMLogic/gf180-sram/blob/4bd198270ebd03b223607cd4e2c5e1dc105e56e8/views/reports/sram_256x32.liberty-coverage.json),
and each `.lib` header):

- Delay and constraint data come from a reduced array (rows 0, 15 and 41) with
  a 20 fF stand-in per bit line and no wire RC, at schematic level.
- Input pin capacitances do include extracted wire capacitance.
- The read `Q` arc has delay and rise/fall transition tables at one input slew
  (0.08 ns) and two loads (0.02 and 0.1 pF).
- `CEN` and `WEN` lack rising setup and falling hold checks.
- Constraints are single values, independent of data and clock slew.
- No `max_capacitance`, `min_period` or power.

Observed in this run:

- **`Q` loads leave the table.** Over 256 nets the load is 0.0065 to 0.146 pF:
  64 are above 0.1 pF and 31 below 0.02 pF, so OpenSTA extrapolates. The worst
  `ss_125C` out-of-SRAM path drives 0.12 pF.
- **The per-corner maximum SRAM `CLK` slew ranges from 0.22 to 0.68 ns.**
  The table has a single 0.08 ns slew point.
- **The checkpoint was optimized without the macro views.** klt ran
  place-and-route with no `macros[].lib`, so repair and clock-tree synthesis
  saw no macro timing. Macro `CLK` arrival is 7.28 to 8.15 ns at `ss_125C`.
  Slack on macro paths is that of this checkpoint, not of a macro-aware flow.
- No clock uncertainty, on-chip variation derate or slew limit is applied, and
  one interconnect RC serves every corner.
- The standard-cell figures are not a rerun of [the #220 study](README.md):
  the macro views placed have moved since, and macro pin loads now come from
  Liberty.

The upstream model improvements beyond these views are tracked in
[gf180-sram#1013](https://github.com/2AMLogic/gf180-sram/issues/1013) and [#1015](https://github.com/2AMLogic/gf180-sram/issues/1015).

## Reproduce

With klt 0.10.10 first on `PATH`, `openroad`, and the pinned PDK:

```sh
layout/fetch-sram-views.sh              # placed LEF and GDS
layout/timing/fetch-sram-liberty.sh     # Liberty views, digests verified
layout/timing/probe.sh macro-sta        # place and route to cts
layout/timing/macro_sta.py macro-sta    # five corners -> build/timing/macro-sta/macro-sta/
python3 -I layout/tests/test-macro-sta.py
```

Use a new name for each placement run. The probe records the request, netlist,
LEF and GDS digests before placement, checks them again after CTS, then records
the response and ODB digests in `checkpoint.json`. Before starting OpenROAD,
`macro_sta.py` checks that record, the netlist digest in the klt response and
the locked SRAM identity. Older probes without this record require a fresh
placement run.

The timing fetch stops if shared evidence fails verification. It warns for each
unavailable Liberty and installs the verified corners. The driver times each
available pair. For a missing view or missing path evidence it marks the corner
uncovered, gives a reason in `record.json` and `tables.md`, leaves its slack
blank and exits 1 after processing the remaining corners. A covered corner
requires standard-cell, SRAM-input and SRAM-output paths for both setup and
hold. An empty SRAM-to-SRAM class is valid for this design. Negative slack is
a timing result.
