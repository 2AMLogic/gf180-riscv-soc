# Preliminary post-route STA of the adopted SoC with the SRAM views (#277)

**Preliminary, not signoff evidence, and outside item 5.** It times the adopted
margin-85 route of #276 with extracted wire RC. The logic-to-SRAM corner
pairings are outside signoff (`spec/soc.md` needs a decision record for each),
the SRAM model has the [limits below](#limits-of-the-result), and no functional
verification is part of it. Nothing here is a signoff Fmax or measured. #27 owns
signoff STA. A later route (#221) is not covered: this record is tied to the
digests under [Inputs](#inputs). **The committed stream is no longer the one
timed here:** #221 replaced it with later routes, now the margin-91 one of the sized read mux netlist (`08649b3d…`), which
has not had this analysis. `routed_sta.py` checks the committed Verilog and GDS
against the digests below, so it does not rerun at this commit; use `65d2188`.

## Result

**Neither 25 MHz nor the 12.5 MHz fallback meets setup on the analysed paths.**
Worst slack in ns, lowest over the three interconnect RC corners:

| Period | Logic corner | Std setup | Std hold | Into setup | Into hold | Out setup | Out hold | SRAM→SRAM |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| 40 | `ss_n40C_3v00` | -12.28 | +1.12 | -16.42 | +4.92 | +7.89 | +6.96 | no path |
| 40 | `ss_125C_3v00` | -36.47 | +1.59 | -41.47 | +7.14 | -5.23 | +10.01 | no path |
| 40 | `tt_025C_3v30` | +2.06 | +0.77 | -1.25 | +3.20 | +15.86 | +5.71 | no path |
| 40 | `ff_n40C_3v60` | +18.19 | +0.43 | +15.84 | +1.52 | +25.05 | +3.67 | no path |
| 40 | `ff_125C_3v60` | +7.87 | +0.61 | +5.50 | +2.35 | +18.92 | +5.32 | no path |
| 80 | `ss_n40C_3v00` | +27.73 | +1.12 | +23.58 | +4.92 | +47.89 | +6.96 | no path |
| 80 | `ss_125C_3v00` | +3.53 | +1.59 | **-1.47** | +7.14 | +34.77 | +10.01 | no path |
| 80 | `tt_025C_3v30` | +42.06 | +0.77 | +38.75 | +3.20 | +55.86 | +5.71 | no path |
| 80 | `ff_n40C_3v60` | +58.19 | +0.43 | +55.84 | +1.52 | +65.05 | +3.67 | no path |
| 80 | `ff_125C_3v60` | +47.87 | +0.61 | +45.50 | +2.35 | +58.92 | +5.32 | no path |

"Std" is standard cell to standard cell, "Into" ends on an SRAM input, "Out"
starts at an SRAM read output.

| Frequency | Setup | Hold |
|---|---|---|
| 25 MHz (40 ns) | **fails**: `ss_125C` (Std, Into, Out), `ss_n40C` (Std, Into), `tt` (Into, at `max` RC). Both `ff` corners pass | passes, all corners |
| 12.5 MHz (80 ns) | **fails** at one point: Into SRAM at `ss_125C`, `max` RC, by 1.47 ns. At `nom` and `min` RC it meets. All other classes and corners pass | passes, all corners |

The verdicts cover register-to-register, register-to-SRAM and SRAM-to-register
paths on `clk_i`. What they do not cover is under [Coverage](#coverage). The
80 ns result at `ss_125C` is within a few ns either way and rests on values
outside the SRAM model's tables, so it is not a safe fallback claim.

Full rows with startpoint, endpoint and the RC corner of each worst value are
in [`runs/routed-sta/tables.md`](runs/routed-sta/tables.md).

## Limiting paths

The same paths limit 40 and 80 ns (one clock, no multicycle).

- **Setup, Std and Into:** from `u_core/u_cve2_core/if_stage_i/_627_/Q` (IF/ID
  instruction register) through the register file, multiplier/divider, ALU and
  crossbar. Std ends in `u_fabric/u_rom/_469_/D` or `_482_/D`; Into ends at
  `u_isram/.../g_macro[0].u_macro/A[3]` (`WEN[24]` at `ff_125C`). At `ss_125C`,
  `max` RC, the data arrives at `A[3]` at 92.82 ns against 51.35 ns required.
- **Setup, Out:** from instruction-SRAM `g_macro[3].u_macro/Q[13]` to
  `u_core/.../if_stage_i/_615_/D` (`_622_/D` at the `ff` corners).
- **Hold:** `u_fabric/u_gpio/_247_/Q` to `_255_/D` (Std), the prefetch buffer to
  `g_macro[1].u_macro/CEN` (Into), `g_macro[1].u_macro/Q[23]` to the prefetch
  FIFO (Out).

## SRAM arcs and instances

At each of the 15 logic/RC pairs all eight instances (four
`g_isram_1rw.u_isram`, four `u_dsram`) resolve to `sram_256x32` of the paired
`sram_256x32__<corner>` library (section `INSTANCES` of each report). From
`ss_125C_3v00.max`, 40 ns:

- **Macro input check** (`PATH_enter_setup`): capture `CLK` of `g_macro[0]` at
  51.35 ns, `library setup time` 0.00, at `A[3]`. `PATH_enter_hold` applies the
  view's 0.70 ns hold check at `g_macro[3].u_macro/D[14]`.
- **Read CLK-to-Q arc** (`PATH_leave_setup`): `CLK` of `g_macro[3]` at 12.99 ns,
  a 9.40 ns arc to `Q[13]`, then the core logic.

**SRAM-to-SRAM** is its own class. There is no such path in the netlist: it is
reported uncovered, with no slack.

## RC extraction

OpenRCX (`extract_parasitics`) on the wires and vias of the routed DEF, written
to SPEF and back-annotated with `read_spef`. The model inputs are the PDK's
`libs.tech/librelane/rules.openrcx.gf180mcuD.{nom,min,max}`, each with the
technology LEF of the same name; their digests are in `record.json`. **All three
RC corners are run against all five logic corners**; the table above takes the
minimum. The extraction includes coupling capacitance as the extractor emits it;
no crosstalk delay analysis is run. Temperature does not change the RC.

| Net set | Eligible | Annotated (each RC corner) |
|---|---:|---:|
| Signal nets with two or more terminals | 21890 | 21890 |
| of which clock tree | 282 | 282 |
| of which SRAM-facing | 356 | 356 |
| of which carry an antenna diode | 1240 | 1240 |
| Nets on reported worst paths, per run | 136 to 173 | all |

No clock, SRAM-facing or limiting-path net lacks RC. OpenSTA also reports 1544
"unannotated drivers" and no partial annotation: none drives an eligible net
(they are outputs with nothing connected; this was a one-off manual
`report_parasitic_annotation -report_unannotated` check at `nom`, not part of
the committed flow, which records only the coverage above). Supply nets are not extracted, and IR drop
is not modelled.

## Electrical limit violations

Count basis: rows of `report_check_types -max_slew -max_capacitance -violators`
per logic/RC pair, against the Liberty limits of that corner. A row is a pin.
Transition lists every violating pin on a net; capacitance lists the driver.
Counts are not summed over corners. Each row, with net, pin, driver cell type,
value, limit, worst-path flag and antenna-diode flag, is in
[`runs/routed-sta/violations.csv.gz`](runs/routed-sta/violations.csv.gz).

| Across the 15 runs | max-transition | max-capacitance |
|---|---|---|
| Violating pins | 20 to 147 | 19 to 26 |
| Violating nets | 18 to 24 | 19 to 26 |
| Of those nets, on a reported worst path | 1 or 2 | 1 or 2 |
| Of those nets, carrying antenna diodes | 1 to 4 | 2 to 5 |

"On a reported worst path" means any net, clock path included, of the worst
path of any class, check or period in that run. It does not count the other
failing paths. At `ss_125C_3v00`, `max` RC:

- Worst: the write-enable inverters `u_array/_16_/ZN` to `_19_/ZN`
  (`clkinv_1`), 53.6 to 57.8 ns against 15.6 ns, and 1.26 to 1.36 pF against
  0.346 pF. They drive the `wen` nets of the four macros of an array.
- On a worst path: `u_fabric/_076_/Z` (`mux2_1`, SRAM address bit 5) at 35.7 ns
  and 0.84 pF against 0.354 pF, and
  `compressed_decoder_i/_342_/ZN` (`nor4_1`) at 17.7 ns.

The route response of the adopted shard reports 433 and 27. Those aggregate its
own 15 liberty corners, including 1.8 V and 5 V libraries, on global-route
estimates, and are not comparable with these.

**Unsupported:** the SRAM Liberty has no `max_capacitance` limit and no
`max_transition` limit, so no macro pin is checked. That is not a pass: the
address input of the limiting Into path has a 35.7 ns transition.

## Comparison with the pre-route run at 40 ns

Routed `nom` minus the committed [pre-route run](MACRO-STA.md); all rows, with
the `min`/`max` range, are in
[`tables.md`](runs/routed-sta/tables.md#routed-minus-pre-route-at-40-ns-ns-positive-is-more-slack-routed).
At `ss_125C_3v00`:

| Class | Setup pre → routed | Hold pre → routed |
|---|---|---|
| Std | -26.76 → -32.96 (-6.19) | +1.71 → +1.61 (-0.10) |
| Into | -19.56 → -37.08 (-17.53) | +4.36 → +7.69 (+3.33) |
| Out | +0.62 → -2.59 (-3.21) | +12.72 → +10.26 (-2.46) |

Setup is worse in every class at every corner. Std hold changes by at most
0.10 ns, Into hold rises and Out hold falls.

The netlist, Liberty digests, period and constraint set are the same. These
differ, so a delta is not the effect of routing alone:

| | Pre-route | This run |
|---|---|---|
| Database | post-CTS ODB of a separate run, klt 0.10.10 | routed DEF, klt 0.10.14 |
| Buffering and clock tree | as of CTS | its own placement, CTS and routing-stage changes, plus 2 925 antenna diodes |
| Interconnect | placement estimate, one Metal2 RC, clock included | extracted, three RC corners |
| Macro `CLK` arrival, `ss_125C` | 7.28 to 8.15 ns | 10.87 to 12.28 ns (`nom`) |
| Max macro `CLK` slew, `ss_125C` | 0.68 ns | 6.16 ns (`nom`) |
| `Q` net load | 0.007 to 0.146 pF | 0.005 to 0.379 pF (`nom`) |

The pre-route worst Std and Into paths start at another bit of the same
instruction register (`_639_`) and end at `mcounters` `_477_/D` and `A[7]`.
The baseline has no 80 ns run.

## Coverage

| Path class or mode | State |
|---|---|
| Std, Into, Out: setup and hold | covered at all 5 logic and 3 RC corners, both periods |
| SRAM → SRAM | **uncovered**: no such path |
| Read and write access: `A`, `CEN`, `D`, `WEN`, `GWEN` checks, `CLK` → `Q` | covered |
| `CEN` and `WEN` rising setup and falling hold | **uncovered**: the view has no such arc |
| Reset recovery and removal | timed, not tabled (`OTHER_ASYNC_*`); all meet at 40 ns and 80 ns |
| Macro `CLK` minimum pulse width | checked, worst pin meets (`MIN_PULSE`) |
| Input ports (10), output ports (18) | **uncovered**: no I/O delays; 27 unconstrained endpoints (18 output ports, 9 synchronizer flip-flops), none a macro pin |
| Clock uncertainty, derate, crosstalk, IR drop | **not applied** |

No `set_case_analysis`, false path or multicycle path is set. A limiting path is
the worst that STA finds structurally; it is not shown to be functionally
exercisable.

## Limits of the result

Of the SRAM model, carried from [`MACRO-STA.md`](MACRO-STA.md#limits-of-the-result):

- Delay and constraint data come from a reduced array (rows 0, 15 and 41) with a
  20 fF stand-in per bit line and no wire RC, at schematic level.
- The read `Q` arc has tables at one input slew (0.08 ns) and two loads (0.02
  and 0.1 pF). The fast-corner output hold can be optimistic: the earliest `Q`
  crossing is uncharacterized.
- `CEN` and `WEN` lack rising setup and falling hold checks.
- Constraints are single values, independent of data and clock slew.
- No `max_capacitance`, `max_transition`, `min_period` or power.

Extrapolation observed in this run:

- **Macro `CLK` slew is 1.8 to 6.9 ns** (maximum per run), 23 to 86 times the
  table's one slew point. A single-slew table cannot show the effect.
- **`Q` loads leave the table:** 145 to 167 of 256 `Q`
  nets are above the 0.1 pF table limit and 26 to 34 below 0.02 pF (largest
  0.433 pF). The `Q[13]` arc of the limiting Out path drives 0.344 pF.
- Standard cells driven past their `max_transition` limit are beyond their
  characterized range too.

The route was optimized without the macro Liberty (klt ran place-and-route with
no `macros[].lib`), so repair and clock-tree synthesis saw no macro timing.

## Inputs

All three artifacts are from shard `rs-20261229T012839Z-8259ef84/s00` of
[`artifacts.manifest.json`](../out/antenna-trials/artifacts.manifest.json). The
driver checks each against the manifest and the digest below, and the Verilog
and GDS also against the committed copies; it stops on a missing or different
file.

| Artifact | SHA-256 |
|---|---|
| Routed `soc_top.def` | `74e1226ecbb55b171af819e98e5283f4625e0438dc411ac774b16cd3617ef35a` |
| `layout/out/route/soc_top.v` | `bd7087e0d9528d3fd53c0823cbba733928ce5e4dee64217daf6548343e377d59` |
| `layout/out/soc_top.gds` | `dbbd6465755c1a43abe6f2be9ad95424150d07b2590e9f1c37f98708fbfa4a38` |

| | |
|---|---|
| Tools | OpenROAD/OpenSTA/OpenRCX `26Q3-1510-g6cb3f2b704`. The route itself used `26Q4-1310-g98c6045c72` |
| PDK | `gf180mcuD`, open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7`, `gf180mcu_fd_sc_mcu7t5v0` |
| SRAM views | `2AMLogic/gf180-sram` `4bd198270ebd03b223607cd4e2c5e1dc105e56e8`, pinned in [`sram-liberty.lock.json`](sram-liberty.lock.json) |
| Constraints | `clk_i` 40 ns and 80 ns, 50 % duty, propagated through the routed tree with extracted RC; nothing else |

`record.json` holds the digests of every Liberty, rules file, technology LEF,
script and report.

## Reproduce

With `openroad`, the pinned PDK, and `klt` with access to the fleet artifact
broker (needed only if the DEF is not already restored):

```sh
layout/fetch-sram-views.sh              # placed LEF and GDS
layout/timing/fetch-sram-liberty.sh     # Liberty views, digests verified
layout/timing/routed_sta.py             # restore, extract, time; rewrites runs/routed-sta/
python3 -I layout/tests/test-routed-sta.py
```

The run takes about half an hour with two threads. A second run on the same host
gave identical slacks and violation counts. Reports are gzipped, one per
logic/RC pair, each holding both periods. Changing a script makes the test fail
until the record is regenerated.
