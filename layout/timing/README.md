# Why the logic misses 25 MHz at the slow corner (#220)

**Every figure on this page is logic only, macro paths unconstrained.** No
macro Liberty is read, every run stops after clock-tree synthesis on an
unrouted design with placement-estimated parasitics, and nothing here is a
signoff Fmax or measured. The corner is `ss_125C_3v00` throughout.

A later preliminary run times the SRAM macro paths at five corners:
[`MACRO-STA.md`](MACRO-STA.md) (#263). The routed design is timed with extracted
RC in [`ROUTED-STA.md`](ROUTED-STA.md) (#277).

## Finding

The deficit is cell delay on the core's one-cycle execute path. It is not
clock skew, not wire delay, and not a synthesis, repair or clock-tree setting.

- On the current netlist the worst setup slack after clock-tree synthesis is
  **−25.77 ns** at a 40 ns period, with 2579 violating endpoints and an
  in-flow 15.20 MHz (logic only, macro paths unconstrained).
- The ten worst paths all start at one bit of the core's IF/ID instruction
  register and cross **61 to 63 levels of logic**: 64.3 to 64.9 ns of cell
  delay against 0.01 to 0.03 ns of wire delay (logic only, macro paths
  unconstrained).
- Clock skew on the worst path is **−0.34 ns of −25.74 ns**, 1.3 % (logic
  only, macro paths unconstrained). The 7.91 ns skew metric in the response
  belongs to other launch and capture pairs.
- Three single-change experiments moved the worst slack by **+0.61 ns**
  (synthesis clock constraint), **−0.51 ns** (setup repair margin) and
  **+0.19 ns** (clock-tree buffer) (logic only, macro paths unconstrained).
- A rerun of the baseline reproduced it byte for byte, so each of those
  deltas is its experiment's own effect.

**Next change:** shorten the adder in the core's ALU, at the core's origin,
through a decision record. See [Recommendation](#recommendation).

## Every run

| | |
|---|---|
| Netlist | `synth/soc_top_synth.v`, sha256 `362202fb9731aabf1e06bc5b6b7bece6d96a5956c42de0ff337efa8b5c9973b0`. `synth_variant.sh 40 40` reproduces it byte for byte on the toolchain below ([`runs/synth-40/`](runs/synth-40/)). `synth-10ns` places `c2f760da5586f09a…` and `synth-andor` `aa1d9ae183122109…` |
| Tools | klt 0.10.10 (`a798840b…`, the pin in `.github/klt-version`), OpenROAD `26Q3-1510-g6cb3f2b704` (klt's docker wrapper, `openroad/orfs@sha256:bb7f3169…`), Yosys `0.67+post` (`b8e7da6f`), sv2v v0.0.13 |
| PDK, library, corner | `gf180mcuD`, open_pdks `f6eeac7`; `gf180mcu_fd_sc_mcu7t5v0` at `ss_125C_3v00` (Liberty deck `sha256:5d2f37ba…`), interconnect corner `nom` |
| Request | [`layout/out/route/place_and_route.request.json`](../out/route/place_and_route.request.json), the committed route's, with `target_stage: cts` and its artifacts under `build/`: 40 ns on `clk_i`, `seed: 1`, 2 threads, the nine masters wider than the tap gap excluded (`library.dont_use`) |
| Macro views | `gf180-sram` `4f336bf8…` ([`macro-views.lock.json`](../macro-views.lock.json)), the pin before #218, for every run |
| Timing basis | klt's in-flow figures: the `report_*_metric` values at the end of the `cts` stage, ideal clock, placement-estimated parasitics. The path reports: [`sta_probe.tcl`](sta_probe.tcl), OpenSTA in the same OpenROAD on the stage's ODB, parasitics re-estimated on the final placement, with a propagated and with an ideal clock |

The committed evidence was made on klt 0.10.0, OpenROAD 26Q4-1310, 16
threads and the previous netlist, and is routed, so it is not compared with
these runs; the baseline was run fresh.

The request without the exclusion — `layout/place_and_route.json` as
committed before #222, and what `LAYOUT_TARGET_STAGE=cts layout/run_pnr.sh`
derived then — fails at `place` on this toolchain: `[WARNING DPL-0701]
NegotiationLegalizer did not fully converge. Violations remain: 4`
([`runs/no-exclusion/`](runs/no-exclusion/)). Every other run therefore
derives from the committed route's request, which since #222 is
`layout/place_and_route.json` itself.

## The ten worst register-to-register paths at `ss_125C_3v00`

`baseline`, propagated clock — logic only, macro paths unconstrained. Cell
delay includes the clock-to-Q column; logic depth counts the cells between
the two registers. Instance paths are under `u_core/u_cve2_core/`. `klt sta`
gives a stage table for its worst path only
(2AMLogic/klayout-tools#11198), so this table is read from `sta_probe.tcl`.

| # | Startpoint | Endpoint | Logic depth | Clock-to-Q (ns) | Cell delay (ns) | Wire delay (ns) | Launch latency (ns) | Capture latency (ns) | Skew (ns) | Setup (ns) | Slack (ns) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `if_stage_i/_614_` | `cs_registers_i/mcycle_counter_i/_819_` | 63 | 3.189 | 64.52 | 0.0247 | 5.3511 | 5.0153 | -0.3358 | 0.8676 | -25.7444 |
| 2 | `if_stage_i/_614_` | `cs_registers_i/mcycle_counter_i/_818_` | 63 | 3.189 | 64.51 | 0.0247 | 5.3511 | 5.0153 | -0.3358 | 0.8681 | -25.7402 |
| 3 | `if_stage_i/_614_` | `cs_registers_i/gen_cntrs[1].gen_imp.mcounters_variable_i/_475_` | 63 | 3.189 | 64.88 | 0.0242 | 5.3511 | 5.0250 | -0.3261 | 0.4870 | -25.7209 |
| 4 | `if_stage_i/_614_` | `cs_registers_i/gen_cntrs[1].gen_imp.mcounters_variable_i/_489_` | 62 | 3.189 | 64.39 | 0.0246 | 5.3511 | 5.0055 | -0.3456 | 0.9145 | -25.6787 |
| 5 | `if_stage_i/_614_` | `if_stage_i/prefetch_buffer_i/fifo_i/_894_` | 61 | 3.189 | 64.92 | 0.0148 | 5.3511 | 4.9846 | -0.3665 | 0.3508 | -25.6551 |
| 6 | `if_stage_i/_614_` | `cs_registers_i/gen_cntrs[1].gen_imp.mcounters_variable_i/_477_` | 63 | 3.189 | 64.81 | 0.0244 | 5.3511 | 5.0358 | -0.3153 | 0.4825 | -25.6366 |
| 7 | `if_stage_i/_614_` | `cs_registers_i/gen_cntrs[1].gen_imp.mcounters_variable_i/_482_` | 62 | 3.189 | 64.36 | 0.0243 | 5.3511 | 5.0127 | -0.3384 | 0.9066 | -25.6280 |
| 8 | `if_stage_i/_614_` | `cs_registers_i/gen_cntrs[1].gen_imp.mcounters_variable_i/_484_` | 62 | 3.189 | 64.34 | 0.0249 | 5.3511 | 5.0055 | -0.3456 | 0.9065 | -25.6211 |
| 9 | `if_stage_i/_614_` | `cs_registers_i/gen_cntrs[1].gen_imp.mcounters_variable_i/_491_` | 62 | 3.189 | 64.32 | 0.0243 | 5.3511 | 5.0106 | -0.3405 | 0.8967 | -25.5787 |
| 10 | `if_stage_i/_614_` | `cs_registers_i/minstret_counter_i/_736_` | 62 | 3.189 | 64.73 | 0.0324 | 5.3511 | 5.0087 | -0.3424 | 0.4720 | -25.5772 |

`if_stage_i/_614_` is `instr_rdata_id_o[2]`, a bit of the IF/ID pipeline
register: each path is the core's decode, register-file read, execute and
write-back in one cycle. The endpoints are the `mcycle`, `minstret` and
`mcounters` counters of `cs_registers_i` and the prefetch buffer's
`instr_addr_q`.

By block, the worst path spends 11.1 ns in `id_stage_i` (11 cells), 37.5 ns
in `ex_block_i/alu_i` (35 cells) and 11.4 ns in `cs_registers_i` (15 cells)
(logic only, macro paths unconstrained). All ten cross 35 cells of `alu_i`,
37.5 to 37.9 ns of their 61.1 to 61.7 ns of logic-cell delay. On the worst
path, 22 consecutive levels of `alu_i` repeat one three-cell group (`oai31`,
`oai211`, `and3`), about 23 ns: a serial carry chain.

## How much of the worst slack is clock skew

Worst slack −25.7444 ns = required 44.1477 − arrival 69.8921 (logic only,
macro paths unconstrained):

- required = period 40 + capture latency 5.0153 − setup time 0.8676 − clock
  reconvergence pessimism 0
- arrival = launch latency 5.3511 + clock-to-Q 3.1889 + logic cells 61.3269
  + wire 0.0247
- skew = capture − launch = **−0.3358 ns**, which is 1.3 % of the deficit.
  At zero skew the slack would be −25.41 ns.

Across the ten paths the launch latency is 5.3511 ns and the capture
latency 4.985 to 5.036 ns (logic only, macro paths unconstrained). The
skew metric in the response, 7.91 ns, and the STA session's 5.97 ns (launch
6.865, capture −0.891) are the worst pair anywhere in the design, not this
path. The same-edge latency spread over all sinks is 4.98 to 6.89 ns
rise-to-rise and 4.72 to 7.53 ns fall-to-fall.

## Violating endpoints by block

`baseline`, 2599 setup-violating endpoints — logic only, macro paths
unconstrained. klt's own count at the end of the `cts` stage is 2579, on the
ideal clock and without the re-estimated parasitics. A block is the first two
levels of the endpoint's instance path.

| Block | Violating endpoints | Share | TNS (ns) |
|---|---:|---:|---:|
| `u_core/u_cve2_core` | 2294 | 88.3 % | -43599.8 |
| `u_fabric/u_timer` | 161 | 6.2 % | -2765.2 |
| `u_fabric/u_uart` | 56 | 2.2 % | -960.8 |
| `u_fabric/u_gpio` | 41 | 1.6 % | -763.0 |
| `u_fabric/u_rom` | 31 | 1.2 % | -734.5 |
| `u_fabric/u_xbar` | 10 | 0.4 % | -185.4 |
| `u_fabric/g_isram_1rw.u_isram` | 2 | 0.1 % | -38.1 |
| `u_fabric/u_dsram` | 2 | 0.1 % | -29.9 |
| `u_fabric` | 1 | 0.0 % | -11.7 |
| `u_core` | 1 | 0.0 % | -2.1 |
| all | 2599 | 100 % | -49090.5 |

Inside `u_core/u_cve2_core` the endpoints are `register_file_i` 992 (every
bit of the register file), `cs_registers_i` 904, `if_stage_i` 251,
`id_stage_i` 58, `ex_block_i` 47 and `load_store_unit_i` 42 (logic only,
macro paths unconstrained).

The worst path ending in each block, `baseline` — logic only, macro paths
unconstrained:

| Endpoint block | Worst path | Depth | Cell delay (ns) | Wire delay (ns) | Skew (ns) | Slack (ns) |
|---|---|---:|---:|---:|---:|---:|
| `cs_registers` | `if_stage_i/_614_` → `cs_registers_i/mcycle_counter_i/_819_` | 63 | 64.52 | 0.0247 | -0.3358 | -25.74 |
| `if_stage` | `if_stage_i/_614_` → `if_stage_i/prefetch_buffer_i/fifo_i/_894_` | 61 | 64.92 | 0.0148 | -0.3665 | -25.66 |
| `register_file` | `if_stage_i/_629_` → `register_file_i/_7083_` | 46 | 64.85 | 0.0502 | -0.0740 | -25.37 |
| `load_store` | `if_stage_i/_614_` → `load_store_unit_i/_929_` | 62 | 63.95 | 0.0249 | -0.3512 | -24.71 |
| `rom` | `if_stage_i/_614_` → `u_fabric/u_rom/_462_` | 59 | 65.39 | 0.0174 | +1.5061 | -24.69 |
| `gpio` | `if_stage_i/_614_` → `u_fabric/u_gpio/_230_` | 56 | 61.47 | 0.0328 | +1.4557 | -20.94 |
| `id_stage` | `if_stage_i/_614_` → `id_stage_i/_0835_` | 54 | 59.82 | 0.0118 | -0.0345 | -20.28 |
| `xbar` | `if_stage_i/_614_` → `u_fabric/u_xbar/_459_` | 56 | 60.15 | 0.0170 | +1.5143 | -19.55 |
| `uart` | `if_stage_i/_614_` → `u_fabric/u_uart/_847_` | 55 | 59.71 | 0.0174 | +1.4884 | -19.31 |
| `timer` | `if_stage_i/_614_` → `u_fabric/u_timer/_1297_` | 54 | 58.32 | 0.0265 | +1.4714 | -17.78 |
| `ex_block` | `if_stage_i/_614_` → `ex_block_i/genblk2.gen_multdiv_fast.multdiv_i/_6383_` | 49 | 53.38 | 0.0122 | -0.0472 | -14.16 |

Every one starts at the IF/ID instruction register and crosses
`ex_block_i`: 32 to 45 cells and 34 to 48 ns (logic only, macro paths
unconstrained), before the crossbar, the peripheral, the register file or
the CSR block adds its own levels. On ten of the eleven, 33 to 35 of those
cells are in `alu_i`.

## Experiments

One change each, in the setup of `baseline` — logic only, macro paths
unconstrained. "STA worst" is the OpenSTA worst setup slack with an ideal and
with a propagated clock.

| Run | Change | Netlist sha256 | Worst slack (ns) | Δ baseline | TNS (ns) | Violating endpoints | Fmax (MHz) | Skew metric (ns) | Hold (ns) | STA worst, ideal / propagated (ns) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `baseline` | none: the committed route's request (nine masters excluded) stopped after CTS | `362202fb` | -25.7733 | +0.0000 | -49191.7 | 2579 | 15.2037 | 7.9082 | 1.53 | -26.2706 / -25.7444 |
| `baseline-rerun` | none: a second run of `baseline` (negative control) | `362202fb` | -25.7733 | +0.0000 | -49191.7 | 2579 | 15.2037 | 7.9082 | 1.53 | -26.2706 / -25.7444 |
| `synth-10ns` | synthesis `constraints.clock_period_ns` 40 → 10 (netlist `c2f760da…`) | `c2f760da` | -25.1672 | +0.6061 | -47008.1 | 2602 | 15.3451 | 7.8650 | 1.67 | -25.6511 / -25.0517 |
| `repair-margin` | `constraints.setup_margin_ns` null → 5.0 | `362202fb` | -26.2829 | -0.5096 | -50575.4 | 2606 | 15.0868 | 7.9076 | 1.53 | -27.0033 / -26.4584 |
| `cts-buffer` | `library.cts_buffer` buf_4 → clkbuf_16 | `362202fb` | -25.5811 | +0.1922 | -49765.7 | 2602 | 15.2483 | 5.2206 | 1.63 | -25.5139 / -25.6791 |
| `synth-andor` | synthesis `constraints.dont_use` the AND and OR compound families (netlist `aa1d9ae1…`); the `place` stage failed, so there is no timing result | `aa1d9ae1` | failed at `place` | — | — | — | — | — | — | — |

- `synth-10ns`: `constraints.clock_period_ns` 40 → 10 in the synthesis
  request, which klt passes to ABC as its delay target
  ([`runs/synth-10/`](runs/synth-10/)). ABC's own critical-path estimate is
  unchanged at 41.98 ns and the netlist is 1.6 % larger; after CTS its worst
  path still has 58 levels and 64.1 ns of cell delay. It gains 0.61 ns of
  worst slack and 2184 ns of total negative slack, with 23 more violating
  endpoints.
- `repair-margin`: `constraints.setup_margin_ns: 5.0`, so `repair_timing`
  aims 5 ns beyond zero at the placement estimate. It loses 0.51 ns of worst
  slack and 1384 ns of total negative slack.
- `cts-buffer`: `library.cts_buffer` `buf_4` → `clkbuf_16`. It cuts the skew
  metric from 7.91 to 5.22 ns and the rise-to-rise latency spread from 1.91
  to 0.39 ns, and gains 0.19 ns: the worst path had no skew to lose.
- `synth-andor`: `constraints.dont_use` on the AND and OR compound cells
  ([`runs/synth-40-andor/`](runs/synth-40-andor/)). Not completed: its
  `place` stage failed with one legalization violation left, so there is no
  timing result.

**Negative control.** `baseline-rerun` is a second run of `baseline`. Its
floorplan, placement and CTS ODB files and its post-CTS DEF are byte-identical
to `baseline`'s, and so are the three stage metric files and every figure of
the response and of the STA session. That is what an identical rerun does at
seed 1, 2 threads and this engine; it says nothing about another seed, thread
count or netlist perturbation.

## Recommendation

None of the changes tried closes the gap: the best gains 0.61 ns of 25.77
(logic only, macro paths unconstrained). No placement, repair or clock-tree
setting changes the level count, and 61 to 63 levels at about 1 ns each do
not fit in 40 ns.

**Next change: shorten the adder in the core's ALU, at the core's origin,
through a decision record.** The core is used unmodified here, so this is a
proposal and nothing was changed in this repository. Every block's worst path
crosses `ex_block_i`, on ten of the eleven through 33 to 35 cells of `alu_i`,
and on the worst path 22 of them are one serial chain (logic only, macro
paths unconstrained). Yosys
expands the inferred `+` in `cve2_alu` into full adders and a Brent–Kung
look-ahead unit (`_90_lcu_brent_kung` in its `techmap.v`), so the chain is
produced after that expansion, in the mapping; klt's own documentation warns
that ABC's area recovery "may still chain logic (e.g. a balanced AND/prefix
tree re-chained into a serial chain)". A structural prefix adder whose nodes
are kept through synthesis, or a mapping onto the library's own full-adder
cells (`addf_1`, `addf_2`, `addf_4`), is the one change that reaches every
worst path at once.

If that chain fell to a few levels the worst path would lose on the order of
15 to 20 ns. That is an estimate from the level count, not a measurement,
and it would still leave the path about 40 levels deep, with the 11 cells of
`id_stage_i` and the 15 of `cs_registers_i` next, before 25 MHz closes at
`ss_125C_3v00`.

**Follow-up (#261).** A prefix adder and an `addf_*` ripple adder were then
synthesized and timed at all five corners: [`adder/`](adder/README.md).
The prefix adder was then written as portable RTL:
[`adder/RTL.md`](adder/RTL.md) (#268).

## What is not established

- Timing through the SRAM macros, and any corner other than `ss_125C_3v00`.
- Routed timing: parasitics are placement estimates and wire delay, 0.01 to
  0.05 ns on these paths, will be larger after routing.
- Why ABC maps the adder into a serial chain: no ABC script or techmap
  variant was tried, and no prefix adder was synthesized to measure the gain.
- Why the four cells, and the one in `synth-andor`, could not be legalized.
- Any effect of another seed, thread count, engine version or netlist
  perturbation.

## Files

| File | What |
|---|---|
| `probe.sh` | derives `layout/place_and_route.json` with `target_stage: cts` and one change, and runs `klt place-and-route` at 2 threads; `synth-10ns` differs from `baseline` in `netlist`, `repair-margin` in `constraints.setup_margin_ns`, `cts-buffer` in `library.cts_buffer`, and in nothing else |
| `synth_variant.sh` | synthesizes `synth/soc_top.request.json` with one synthesis clock period and optional overrides, into `build/`; the committed netlist is never rewritten. Its generated inputs under `build/synth/` come from `synth/prepare_inputs.sh`, which rewrites them on every run |
| `sta.sh`, `sta_probe.tcl`, `parse_sta.py` | the OpenSTA session on a probe's post-CTS ODB, and the summary of its report as JSON |
| `summarize.py` | prints the four tables above from `runs/`; `TABLE=runs|paths|blocks|block_paths` |
| `runs/<name>/` | `overrides.json`, the run's one change against `layout/place_and_route.json`; the derived `request.json`, klt's `response.json`, the stage's `soc_top_cts_metrics.json`, `sta.json` and `change.json`. `runs/baseline/sta.txt` is the full STA report |
| `runs/synth-*/` | the synthesis variants' requests and responses |

## Reproduce

With klt 0.10.10 first on `PATH`, an `openroad` (klt's docker wrapper carries
`26Q3-1510-g6cb3f2b704`), `yosys` and `sv2v`, after `layout/fetch-sram-views.sh`,
`scripts/fetch-cve2.sh` and `scripts/convert-cve2.sh`. Each run's one change is
its `overrides.json`; klt refuses an existing non-empty `build/timing/NAME/`,
so a rerun needs a new name.

```sh
layout/timing/synth_variant.sh 40 40                # the committed netlist, byte for byte
layout/timing/probe.sh baseline "$(cat layout/timing/runs/baseline/overrides.json)"
layout/timing/sta.sh baseline
layout/timing/probe.sh repair-margin "$(cat layout/timing/runs/repair-margin/overrides.json)"
layout/timing/synth_variant.sh 10 10                # the netlist synth-10ns places
layout/timing/probe.sh synth-10ns "$(cat layout/timing/runs/synth-10ns/overrides.json)"
python3 -I layout/timing/summarize.py               # the runs table
```
