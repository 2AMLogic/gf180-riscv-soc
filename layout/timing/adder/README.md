# How much a shorter ALU adder gains at the slow corner (#261)

**Every timing figure here is a logic-only pre-route STA estimate with SRAM
paths unconstrained.** No macro Liberty is read, each design stops after
clock-tree synthesis on an unrouted layout with placement-estimated
parasitics, and nothing here is a signoff Fmax or measured.

This is the experiment the [#220 study](../README.md) proposed. No committed
netlist and no stamped file changes.

## Result

- A structural parallel-prefix (Kogge-Stone) adder gains **+6.94 ns** of
  worst setup slack at the limiting corner, `ss_125C_3v00`: −26.76 → −19.82 ns
  at a 40 ns period. It adds **4055 µm²** of mapped standard-cell area (+0.70 %).
- A ripple chain of the library's `addf_*` cells **loses 33.21 ns** there
  (−59.98 ns) and saves 547 µm².
- The prefix adder does not close 25 MHz. With it, the worst path goes through
  the multiplier and no longer through the ALU adder.

**Recommendation for the core's origin: replace the ALU adder with a
parallel-prefix structure, through a decision record there; do not map it onto
`addf_*` as a ripple chain.** The trade is +6.94 ns for +4055 µm² mapped. See
[What this does not establish](#what-this-does-not-establish) before writing
that change: what was tested is a cell-level netlist, not portable RTL.

**Follow-up (#268).** The same tree written as plain Verilog does not keep
this gain through synthesis (+0.44 ns) unless its internal wires carry
`(* keep *)` (+7.62 ns). That record, with the proposal for the origin, is
[`RTL.md`](RTL.md).

## The three netlists

Each is the complete SoC, from `synth/soc_top.request.json`. The one override
is the converted-core entry of `sources`, which points at a copy made by
[`gen_variant.py`](gen_variant.py) where the ALU's
`$unsigned(adder_in_a) + $unsigned(adder_in_b)` is an instance `u_adder` of
library cells. Physical settings are `layout/place_and_route.json`, tap-gap
cell exclusions included, with `target_stage: cts` and the netlist replaced.

| Netlist | Adder | Netlist sha256 |
|---|---|---|
| `baseline` | the inferred `+` (byte-identical to `synth/soc_top_synth.v`) | `362202fb` |
| `prefix` | Kogge-Stone carry tree of `nand2`/`nor2`, `aoi21`/`oai21`, `inv`, `xor2` | `0231af7f` |
| `fulladder` | 33 `addf_1`, carry out to carry in | `2c2e024b` |

## Timing at the five logic corners

Worst setup slack, propagated clock, 40 ns period; logic-only pre-route STA
estimates with SRAM paths unconstrained. Δ is against `baseline`.

**Depth** is the number of standard cells on the worst path's data arc between
the launching and the capturing register: the launching flop (clock-to-Q) and
the clock-tree cells are not counted; buffers and inverters are.

| Corner | baseline slack (ns) | depth | prefix slack (ns) | Δ (ns) | depth | fulladder slack (ns) | Δ (ns) | depth |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `ss_n40C_3v00` | −5.62 | 64 | −1.45 | +4.16 | 49 | −29.12 | −23.51 | 73 |
| `ss_125C_3v00` | −26.76 | 62 | −19.82 | +6.94 | 46 | −59.98 | −33.21 | 74 |
| `tt_025C_3v30` | 6.98 | 64 | 10.50 | +3.52 | 49 | −8.86 | −15.84 | 74 |
| `ff_n40C_3v60` | 21.10 | 64 | 23.19 | +2.09 | 50 | 12.50 | −8.60 | 70 |
| `ff_125C_3v60` | 12.11 | 60 | 15.51 | +3.40 | 50 | −0.06 | −12.18 | 74 |

The limiting corner is `ss_125C_3v00` for all three. The same ODB, placed and
repaired at `ss_125C_3v00`, is timed at every corner.

## Area

| Netlist | Mapped std-cell area (µm²) | Δ | Post-CTS std-cell area (µm²) | Δ | of which ALU (µm²) |
|---|---:|---:|---:|---:|---:|
| `baseline` | 582913 | 0 | 685052 | 0 | 21614 |
| `prefix` | 586968 | +4055 | 680912 | −4140 | 27128 |
| `fulladder` | 582367 | −547 | 677772 | −7279 | 20582 |

Mapped area is `klt synthesize`'s `area_um2` (macros excluded). Post-CTS area
sums the LEF footprint of every placed standard cell except endcaps, tap cells
and fill, so it includes repair buffers and the clock tree. The prefix netlist
is larger as mapped and smaller after CTS: the cells outside the ALU end up
smaller than in `baseline` by more than the ALU grew.

## The variants survive into the final netlist

Read from the post-CTS netlist of each variant by [`analyze.py`](analyze.py)
(`adder_cone` in [`results/summary.json`](results/summary.json)):

| | `prefix` | `fulladder` |
|---|---|---|
| Instances under `alu_i/u_adder/` | 466, as synthesized | 34, as synthesized |
| Cells | 79 `nand2`, 89 `nor2`, 78 `oai21`, 57 `aoi21`, 94 `inv`, 2 `clkinv`, 66 `xor2`, 1 `tiel` | 32 `addf_2`, 1 `addf_1`, 1 `tiel` |
| Longest operand-to-sum path | **9 cells** | 33 cells |
| Buffers place-and-route put inside the cone | 0 | 0 |

Place-and-route resized cells and swapped symmetric pins; it did not
restructure either adder. On the `fulladder` worst path 32 of the 74 cells are
`addf` stages at about 1.8 ns each, 58.7 ns in all.

## Equivalence

[`equiv.py`](equiv.py) reads the sum expression from the pinned, hash-verified
`cve2_alu.sv`, takes the cells' Boolean functions from the `ss_125C_3v00`
Liberty, and has Yosys SAT prove each variant's adder equal to it for every
pair of 33-bit inputs, all 34 result bits including the carry out.

- Synthesized netlists: both equivalent
  ([`results/equivalence.json`](results/equivalence.json)). The control, the
  same netlist with `y[17]` inverted, is rejected for both.
- Post-CTS adder cones: both equivalent (`post_cts_cone_equivalent`).

This covers the adder. The rest of each netlist is unchanged RTL through the
same synthesis; no whole-SoC equivalence or simulation of the variants was run.

## Worst path of the best variant

`prefix`, `ss_125C_3v00`, slack −19.82 ns (logic-only pre-route estimate):

- Launch: `u_core/u_cve2_core/if_stage_i/_629_` (IF/ID instruction register)
- Capture: `u_core/u_cve2_core/register_file_i/_6347_`
- 46 cells: register-file read (`register_file_i`, with its buffers) →
  **multiplier/divider** (`ex_block_i/.../multdiv_i`, 32 cells, then one
  `ex_block_i` result mux; 42.3 ns with the mux) → `id_stage_i` and `wb_i`
  write-back muxing → register-file write. The register-file cells on both
  ends total 9 cells, 10.4 ns.

The stages are in
[`results/prefix/worst_path_ss_125C_3v00.json`](results/prefix/worst_path_ss_125C_3v00.json).
Inside `multdiv_i` the path is `xor3`/`xnor3` reduction followed by a long
`aoi21`/`oai21` chain, which looks like the carry of the multiply-accumulate;
it was not traced to source lines. [The multiplier carry study](../multcarry/README.md)
(#267) traces and shortens it.

The `baseline` worst path, for comparison, runs IF/ID → `id_stage_i` (16
cells, 17.1 ns) → ALU (34 cells, 36.7 ns) → `cs_registers_i` (8 cells,
6.5 ns) into the `mcounters` counter.

## What this does not establish

- **Portable RTL for the origin.** `prefix` instantiates gf180 cells, which is
  why its structure survives. A prefix adder written in technology-independent
  RTL may be re-chained by mapping, as the inferred `+` was. The origin needs
  its own check that the structure survives its synthesis.
- Other topologies. One prefix adder (Kogge-Stone, the minimum-depth, most
  wiring case) and one full-adder arrangement (ripple) were tried. A sparser
  prefix tree or a carry-select use of `addf_*` was not.
- Routed timing, timing through the SRAM macros, hold signoff, power, routing
  congestion (Kogge-Stone is wiring-heavy).
- Seed, thread-count and engine sensitivity: one run of each, seed 1,
  2 threads. For scale, the `baseline` netlist here gives −26.71 ns in-flow
  against −25.77 ns in #220, where the macro views were at an older
  `gf180-sram` pin. A change of the order of 1 ns can come from inputs that
  have nothing to do with the adder; both gaps above are several times that.

## Reproduce

Needs klt 0.10.10 (`.github/klt-version`) first on `PATH`, `yosys`, `sv2v`,
`openroad`, `iverilog` and `verilator` (for `convert-cve2.sh`), and the
`gf180mcuD` PDK. Without a host klt at the pin:

```sh
uv venv build/klt-venv
uv pip install --python build/klt-venv/bin/python klayout-tools==0.10.10
export PATH="$PWD/build/klt-venv/bin:$PATH"
layout/timing/adder/run.sh        # refuses if build/timing/adder-* exist
```

| File | What |
|---|---|
| `run.sh` | everything below, in order |
| `gen_variant.py` | the two adder variants and the core copy that instantiates them |
| `synth.sh` | three syntheses through [`../synth_variant.sh`](../synth_variant.sh) |
| `pnr.sh` | three place-and-routes to CTS through [`../probe.sh`](../probe.sh) |
| `sta_corners.sh`, `dump.tcl` | [`../sta_probe.tcl`](../sta_probe.tcl) at five corners; flat netlist and cell list |
| `equiv.py`, `analyze.py` | the proofs; the results and tables |
| `results/summary.json` | every figure on this page |
| `results/<netlist>/` | synthesis and place-and-route requests and responses, CTS metrics, STA summary per corner, worst path at the limiting corner |
| `results/tool_versions.txt`, `results/inputs.sha256` | tool, PDK and input identities |
