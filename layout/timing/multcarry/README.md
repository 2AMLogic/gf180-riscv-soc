# How much a shorter multiplier carry gains on top of the prefix adder (#267)

**Every timing figure here is a logic-only pre-route STA estimate with SRAM
paths unconstrained.** No macro Liberty is read, each design stops after
clock-tree synthesis on an unrouted layout with placement-estimated
parasitics, and nothing here is a signoff Fmax or measured.

This follows [the ALU adder study](../adder/README.md) (#261), whose best
variant, `prefix`, is limited by the multiplier. No committed netlist and no
stamped file changes.

## Result

- A parallel-prefix final adder in the multiply-accumulate gains **+4.57 ns**
  of worst setup slack over `prefix` at the limiting corner, `ss_125C_3v00`:
  −19.82 → −15.25 ns at a 40 ns period. It gains at all five corners.
- **25 MHz is not met.** `ss_125C_3v00` is **15.25 ns** short. The other four
  corners meet it in this experiment (`prefix` alone misses `ss_n40C_3v00`
  too).
- It costs **+7376 µm²** of mapped standard-cell area over `prefix`
  (+25038 µm² after clock-tree synthesis). 3299 µm² of the mapped figure comes
  from the module boundary alone, see the `boundary` control.
- The shorter structure survives: the multiplier's carry depth goes from
  **27 to 13 cells**, the same in the mapped and the post-CTS netlist.
- The limiting path still goes through the multiplier. Its largest part is now
  the carry-save reduction of the partial products, not the final adder.

## Where the prefix-only path is

The expression is `cve2_multdiv_fast.sv` (pinned, hash-verified), branch
`gen_mult_fast`:

```systemverilog
assign mac_res_signed =
    $signed({sign_a, mult_op_a}) * $signed({sign_b, mult_op_b}) + $signed(accum);
```

`mult_op_a`/`mult_op_b` are the 16-bit operand halves, `accum` the 34-bit
partial sum selected by the multiplier state, and `mac_res_d[31:0]` (from
`mac_res_signed[33:0]`) reaches `multdiv_result_o`.

Yosys maps the expression as a carry-save tree of partial products that leaves
two addends, `A` and `B`, followed by one carry-propagate adder `A + B`.
[`trace.py`](trace.py) simulates the mapped multiplier and that tree on the
same 16384 random operand vectors and names each net on the path
([`results/prefix/worst_path_ss_125C_3v00.json`](results/prefix/worst_path_ss_125C_3v00.json)).
This is equality on random vectors, not a proof.

The path is 46 cells and 56.09 ns of data delay. In the multiplier:

| Stage | Cells | Delay (ns) | What the nets are |
|---|---:|---:|---|
| operand select | 2 | 2.47 | `mult_op_a[7]` |
| carry-save tree | 8 | 18.38 | tree nodes of column 8, ending at `A[8]` and `A[8]^B[8]` |
| **final adder carry** | **22** | **20.17** | carry into bits 9 to 18, 26 and 28, then `multdiv_result_o[31]` |
| ALU-block result mux | 1 | 1.33 | |

So the carry propagates from bit 8 to bit 31 through 22 cells: 36 % of the
data path, 48 % of the 42.35 ns spent in the multiplier and its result mux.
Of the 22, nine are not equal to a single named signal. For five of them the
JSON gives the adder bits and incoming carry that determine the net
(`carry_window`). The other four have no window of seven bits or fewer: three
between the carries into bits 18 and 22, and one just before
`multdiv_result_o[31]`.

## The designs

Each is the complete SoC, synthesized from `synth/soc_top.request.json` with
only the converted-core entry of `sources` replaced, then placed with
`layout/place_and_route.json` to `target_stage: cts`, as in #261.

| Netlist | ALU adder | Multiply-accumulate | Netlist sha256 |
|---|---|---|---|
| `baseline` | inferred `+` | inferred | `362202fb` |
| `prefix` | #261 Kogge-Stone cells | inferred | `0231af7f` |
| `boundary` (control) | same | the same expression in its own module | `54859573` |
| `both` | same | own module: Yosys `maccmap` carry-save tree, then a 35-bit Kogge-Stone adder of gf180 cells | `17753528` |

`boundary` is there because a module boundary by itself stops optimization
across it. `baseline` and `prefix` were rerun; their netlists and all their
five-corner figures match #261's.

## Timing at the five logic corners

Worst setup slack (ns), propagated clock, 40 ns period; logic-only pre-route
STA estimates with SRAM paths unconstrained. **Depth** is counted as in #261:
standard cells on the worst path's data arc, launching flop excluded, buffers
and inverters included. Δ is against `prefix`.

| Corner | baseline | depth | prefix | depth | boundary | depth | Δ | both | depth | Δ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `ss_n40C_3v00` | −5.62 | 64 | −1.45 | 49 | −1.66 | 52 | −0.21 | 1.58 | 42 | +3.04 |
| `ss_125C_3v00` | −26.76 | 62 | −19.82 | 46 | −20.06 | 51 | −0.24 | −15.25 | 45 | +4.57 |
| `tt_025C_3v30` | 6.98 | 64 | 10.50 | 49 | 10.38 | 51 | −0.12 | 12.50 | 45 | +2.00 |
| `ff_n40C_3v60` | 21.10 | 64 | 23.19 | 50 | 23.13 | 54 | −0.06 | 24.22 | 44 | +1.03 |
| `ff_125C_3v60` | 12.11 | 60 | 15.51 | 50 | 15.21 | 54 | −0.30 | 17.19 | 44 | +1.68 |

`ss_125C_3v00` limits every design. The same ODB, placed and repaired at that
corner, is timed at every corner.

## Multiplier carry depth

One rule for every netlist ([`analyze.py`](analyze.py)): standard cells on the
longest path inside `cve2_multdiv_fast` from an operand, tree node or addend
bit to a driver of `multdiv_result_o` or `imd_val_d_o[0]`, buffers included.
It covers the final adder and the result muxing after it, over all bits, so it
is not the cell count of the one path above.

| | baseline | prefix | boundary | both |
|---|---:|---:|---:|---:|
| Mapped | 27 | 27 | 30 | **13** |
| Post-CTS | 27 | 27 | 31 | **13** |

Inside `both`, the added adder is 484 cells as synthesized and 489 after CTS
(five buffers), with a longest operand-to-sum path of 10 cells. Across the
whole `u_mac` module place-and-route removed 79 buffers, added 105 and swapped
one `clkinv` for an `inv`; it did not restructure the adder or the tree.
In the ALU adder of `both` it added buffers, so its longest path is 10 cells
there against 9 in `prefix`.

## Area

| Netlist | Mapped (µm²) | Δ vs prefix | Post-CTS (µm²) | Δ vs prefix | of which multiplier/divider (µm²) |
|---|---:|---:|---:|---:|---:|
| `baseline` | 582913 | −4055 | 685052 | +4140 | 73423 |
| `prefix` | 586968 | 0 | 680912 | 0 | 73809 |
| `boundary` | 590267 | +3299 | 688509 | +7598 | 78088 |
| `both` | 594344 | +7376 | 705950 | +25038 | 85119 |

Standard cells only, as defined in #261.

## The combined design's limiting path

`ss_125C_3v00`, slack −15.25 ns:

- Launch: `u_core/u_cve2_core/if_stage_i/_627_` (IF/ID instruction register)
- Capture: `u_core/u_cve2_core/register_file_i/_6918_`
- 45 cells, 51.5 ns of data delay: register-file read → multiplier (35.0 ns
  with the ALU-block result mux) → `id_stage_i` and `wb_i` write-back →
  register file.
- In the multiplier: operand select 2.5 ns, **carry-save tree 12 cells,
  20.8 ns** (a chain of `xor`/`xnor` cells in column 24), Kogge-Stone adder
  9 cells, 7.5 ns (to `mac_res[26]`), result muxing and ALU-block mux 4.2 ns.

The next thing to shorten in the multiplier is therefore the carry-save tree.
A shallower reduction was not tried, and nothing measured here shows that
15.25 ns can be recovered in the multiplier.

## Equivalence

[`equiv.py`](equiv.py) proves the mapped multiply-accumulate equal to the RTL
expression for every value of `sign_a`, `sign_b`, the two 16-bit operands and
the 34-bit `accum`, on all 35 sum bits (34 are used), with ABC's `&cec`; the
cells' functions come from the `ss_125C_3v00` Liberty.

- `boundary` and `both` synthesized modules: equivalent
  ([`results/equivalence.json`](results/equivalence.json)).
- Negative control, sum bit 17 inverted: both rejected, each with operand
  values on which the sums differ (recorded in the same file).
- Post-CTS `u_mac` cells of both: equivalent (`post_cts_cone_equivalent` in
  [`results/summary.json`](results/summary.json)).
- The ALU adder in both netlists: proven by #261's script
  ([`results/equivalence_alu_adder.json`](results/equivalence_alu_adder.json)),
  and again on its post-CTS cells.

These cover the replaced arithmetic. No whole-SoC equivalence or simulation of
the variants was run.

## What this does not establish

- Portable RTL. `both` instantiates gf180 cells. A change to the core's origin
  needs its own check that the structure survives its synthesis.
- Other adder topologies, or a different reduction tree.
- Routed timing, timing through the SRAM macros, hold signoff, power,
  congestion.
- Seed and thread sensitivity: one run of each, seed 1, 2 threads. The
  `boundary` control moved by up to 0.30 ns against `prefix` without changing
  any arithmetic.

## Reproduce

Same tools and `PATH` as [#261](../adder/README.md#reproduce). About 45 minutes
on a loaded 16-vCPU host.

```sh
layout/timing/multcarry/run.sh        # refuses if build/timing/mult-* exist
```

| File | What |
|---|---|
| `run.sh` | everything below, in order |
| `gen_variant.py` | the `boundary` and `both` core copies |
| `synth.sh`, `pnr.sh` | four syntheses and four place-and-routes to CTS |
| [`../adder/sta_corners.sh`](../adder/sta_corners.sh) | five-corner STA |
| `equiv.py` | the proofs and negative controls |
| `trace.py`, `netsim.py` | naming the nets of a multiplier path |
| `analyze.py` | results, carry depths, post-CTS proofs, tables |
| `results/summary.json` | the timing, area and depth figures |
| `results/<netlist>/` | requests, responses, CTS metrics, STA per corner, worst path at the limiting corner |
| `results/tool_versions.txt`, `results/inputs.sha256` | tool, PDK and input identities |
