# The prefix adder as portable RTL (#268)

**Every timing figure here is a logic-only pre-route STA estimate with SRAM
paths unconstrained**, from an unrouted post-CTS layout, as in
[`README.md`](README.md) (#261). Nothing here is a signoff Fmax or measured.

## Result

- **Plain RTL loses the gain.** [`prefix_rtl.v`](prefix_rtl.v), a Kogge-Stone
  adder using only `&`, `|`, `^` and shifts, is re-chained by synthesis: depth
  19 cells, and +0.44 ns at `ss_125C_3v00` where the cell-level version
  has +6.94 ns.
- **`(* keep *)` on the tree's `g` and `p` wires keeps it.** Depth 10 as mapped
  (11 post-CTS), and +7.62 ns at that corner.
- The price is area: +5736 µm² mapped (cell-level: +4055), and +8961 µm²
  post-CTS, where the cell-level version ended 4140 µm² *below* the baseline.
- 25 MHz is still not met (−19.15 ns). The worst path with `keep` goes through
  the multiplier, not the ALU adder.

**What "lost" means here:** worst setup slack more than 1 ns below the
cell-level version at the same corner, 1 ns being the size of change that
[`README.md`](README.md#what-this-does-not-establish) attributes to unrelated
inputs. As written, the RTL is 1.74 to 6.51 ns below it at all five corners:
lost. With `keep` it is 0.10 to 0.67 ns above it: not lost, and not
distinguishably better.

## Structure

`(* keep *)` was the one remedy tried. It was chosen because it is in the RTL,
not in one tool's request. `rtl-keep` is `prefix_rtl.v` with that attribute
added to its two array declarations by [`gen_variant.py`](gen_variant.py):

```verilog
(* keep *) wire [WIDTH-1:0] g [0:LEVELS];
(* keep *) wire [WIDTH-1:0] p [0:LEVELS];
```

Depth counts cells on the longest path from the 66 operand bits to any of the
34 sum bits, including the carry out. After CTS the analyzer locates each sum
by its mapped driver instance and output pin, then follows the flat netlist
back to the operand buses, counting intervening buffers. The cell totals also
include unused logic retained by `keep`.

| Adder | Cells, mapped | Depth, mapped | Cells, post-CTS | Depth, post-CTS |
|---|---:|---:|---:|---:|
| cell-level (#261) | 466 | **9** | 466 | **9** |
| `rtl` | 161 | **19** | 163 (2 `buf`) | **19** |
| `rtl-keep` | 595 | **10** | 609 (12 `buf`, 2 `clkbuf`) | **11** |

The cell-level cell counts and post-CTS depth are #261's. Its mapped depth was
recomputed with the same function as the other two, on the 465-instance source
module; the netlist's 466th cell is a tie cell added by synthesis, which adds
no depth (`cell_level_module` in
[`results/rtl_summary.json`](results/rtl_summary.json)). `rtl` maps to 29 `xor3`/`xnor3` cells and a
linear carry chain: bit *n* of the sum is about n/2 cells deep. The `keep`
version pays for its AND-OR form with 157 `clkinv`; it was not rewritten in
alternating polarity to remove them.

## Slack at the five logic corners

Worst setup slack in ns, propagated clock, 40 ns period; Δ against `baseline`
in brackets; after the slash, the number of cells on the whole worst path.

| Corner | `baseline` | cell-level | `rtl` | `rtl-keep` |
|---|---:|---:|---:|---:|
| `ss_n40C_3v00` | −5.62 / 64 | −1.45 (+4.16) / 49 | −4.98 (+0.63) / 56 | −0.99 (+4.63) / 47 |
| `ss_125C_3v00` | −26.76 / 62 | −19.82 (+6.94) / 46 | −26.33 (+0.44) / 58 | −19.15 (+7.62) / 45 |
| `tt_025C_3v30` | 6.98 / 64 | 10.50 (+3.52) / 49 | 7.37 (+0.39) / 55 | 10.79 (+3.81) / 51 |
| `ff_n40C_3v60` | 21.10 / 64 | 23.19 (+2.09) / 50 | 21.45 (+0.35) / 57 | 23.34 (+2.24) / 51 |
| `ff_125C_3v60` | 12.11 / 60 | 15.51 (+3.40) / 50 | 12.46 (+0.35) / 60 | 15.61 (+3.50) / 50 |

## Area

| Netlist | Mapped std-cell area (µm²) | Δ | Post-CTS std-cell area (µm²) | Δ | of which ALU (µm²) |
|---|---:|---:|---:|---:|---:|
| `baseline` | 582913 | 0 | 685052 | 0 | 21614 |
| cell-level | 586968 | +4055 | 680912 | −4140 | 27128 |
| `rtl` | 583548 | +634 | 691587 | +6535 | 23390 |
| `rtl-keep` | 588649 | +5736 | 694012 | +8961 | 33273 |

`baseline` and cell-level are the committed #261 records
([`results/summary.json`](results/summary.json)). Before printing deltas,
`rtl_analyze.py` checks the shared input digests in `results/inputs.sha256`,
the complete synthesis source digests, the synthesis and placement requests
and tool versions, the Yosys build in the mapped netlist,
and the OpenROAD engine, Liberty, clock and top in each corner's STA report.
A mismatch stops the comparison and names the differing input or tool.

Post-CTS area includes repair buffering across the SoC and varies by several
thousand µm² between netlists. The ALU column gives the local figure.

## Equivalence

[`rtl_equiv.py`](rtl_equiv.py) uses the #261 proof (`equiv.prove`): Yosys SAT
against the sum expression in the pinned `cve2_alu.sv`, all pairs of 33-bit
inputs, all 34 output bits. Proved for both RTL forms and for the mapped
`soc_exp_adder` module of both netlists. Every negative control is rejected:
`y[17]` inverted (all four), and one carry shifted a bit too far in the tree
(both RTL forms). Results:
[`results/rtl_equivalence.json`](results/rtl_equivalence.json).

The **post-CTS** cones of these two netlists were not proved: `analyze.cone()`
finds operand bits by the cell-level instance names, which mapped RTL does not
have. No whole-SoC equivalence or simulation was run.

## What this does not establish

- **Another library or flow.** Only gf180 `mcu7t5v0` with `klt synthesize`
  0.10.10 (Yosys 0.67, ABC) was run. Nothing was synthesized on sky130 cells.
- **A flattening flow.** This flow synthesizes module by module (`synth`
  without `-flatten`), so the adder was mapped alone, inside its own module.
  The adder inlined into the ALU, or a flattened design, was not tried.
- Other remedies (`keep_hierarchy`, klt's `arithmetic.adders` setting, an ABC
  script), routed timing, hold signoff, power and congestion. One run of each.

## Proposal for sky130-riscv-soc

> **Replace the ALU's inferred adder with an explicit prefix adder, and keep
> its tree through synthesis.**
>
> 1. Take [`prefix_rtl.v`](prefix_rtl.v) as a module of its own. Rename it from
>    `soc_exp_adder`, and add `(* keep *)` to the `g` and `p` declarations.
>    Without the attribute there is no useful gain.
> 2. In `cve2_alu`, replace
>    `assign adder_result_ext_o = $unsigned(adder_in_a) + $unsigned(adder_in_b);`
>    with an instance of it (`a`, `b` 33 bits, `y` 34 bits). This modifies the
>    core, so it needs a decision record there.
> 3. Before accepting it, on your own library: prove it against `a + b`, check
>    the attribute survives your `sv2v` step, and compare operand-to-sum depth
>    and STA slack with the current netlist. A depth near 2·log2(33) or below
>    means the tree survived; a depth near 19 means it did not.
>
> Evidence, gf180 only, logic-only pre-route estimates at `ss_125C_3v00`:
> +7.62 ns of setup slack for +5736 µm² mapped; −26.76 → −19.15 ns at a 40 ns
> period. These numbers will not carry over to sky130; the need to check that
> the structure survived will.

## Reproduce

Same requirements as [`README.md`](README.md#reproduce):

```sh
layout/timing/adder/rtl_run.sh    # refuses if build/timing/adder-rtl* exist
```

| File | What |
|---|---|
| `prefix_rtl.v` | the adder |
| `rtl_run.sh` | everything below, in order |
| `gen_variant.py` (`rtl`, `rtl-keep`) | the core copy that instantiates it |
| `rtl_synth.sh` | two syntheses through [`../synth_variant.sh`](../synth_variant.sh) |
| `rtl_equiv.py` | the proofs and their controls |
| `sta_corners.sh adder-rtl adder-rtl-keep` | five-corner STA |
| `rtl_analyze.py`, `rtl_compare.py` | operand-to-sum depth, baseline checks and comparison tables |
| `results/rtl_summary.json`, `results/rtl/`, `results/rtl-keep/` | figures, requests, responses, STA per corner |
| `results/rtl_inputs.sha256` | digests of the adder sources |
