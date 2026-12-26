# Antenna rules of the committed route (issue #221): both checks fail, every finding named

`layout/out/soc_top.gds` (sha256 `7da170b88394c3ded41d658d53d83d8ca654d6d56f0bf15f8992adf088e`,
the #218 route of the committed netlist) was graded by the two antenna checks
that exist for gf180mcu. **Neither passes.** Every finding of both is tied to
a net through the stream's own connectivity and classified against the PDK's
deck, which is the reference rule set. The deck's findings are real and
listed below as open defects, 41 of its 48 groups tied to a net. `klt erc`'s
117 are not tied to a net in this record; the controls below show the two
differences between the tools' models.

| | `klt erc` | PDK deck |
|---|---|---|
| Tool | klt 0.10.10 (`.github/klt-version`), its KLayout wheel 0.30.14, `--deck gf180mcu --pdk gf180mcu` | standalone KLayout 0.30.12, `gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc` with `-rd decks=antenna`, open_pdks `f6eeac7` (`klt pdk find` checks the pin) |
| Model | at each level of the spec's stackup, the gate net's cumulative conductor area ÷ its gate area, limit 400 (`antenna.rb`'s `ANT.16_*` limits, "area approximates perimeter"). No credit for diffusion: a protected gate reads the same as a bare one, with `has_contacted_diffusion: true` beside it | `antenna.rb` rule by rule: perimeter × thickness of the net's shapes on one metal ÷ (gate area + MF × diffusion area), limit 400. MF is 15 for the 5 V oxide (gates under `Dualgate`, the cell library's) and 2 for the nominal oxide (the SRAM's). Metal1 to Metal4 are 0.54 µm thick, Metal5, the 11K top metal, 1.19 µm. `ANT.1`, `ANT.8` and the via rules are checked too |
| Verdict | `status: violations`, exit 3: **117 violating gate nets of 191 606**. `erc_status: clean` | **320 items on five rules**, in **48 groups** by rule, ratio and perimeter, so at least 48 nets:
`ANT.16_i_ANT.3` 4, `_ANT.4` 28, `_ANT.6` 6 (nominal oxide, the SRAM's gates),
`ANT.16_ii_ANT.3` 5, `_ANT.4` 5 (5 V oxide, the library's gates); 41 groups are
tied to 40 nets. `ANT.16_*_ANT.2` (Metal1) and the other rules have no item |
| Committed | [`soc_top.klt-erc-antenna.manifest.json`](soc_top.klt-erc-antenna.manifest.json): the report is 632 MB of JSON (sha256 `4c54562b48bf…`, in the manifest), so the manifest keeps its sha256, every field but the gate tables, and the 117 violating gate entries whole; `check` is `klt erc --check` on the report, which re-hashes the stream, the spec and the deck | [`soc_top.pdk-antenna.lyrdb`](soc_top.pdk-antenna.lyrdb) and [`its log`](soc_top.pdk-antenna.klayout.txt), as the deck wrote them except that host paths are `<PDK_ROOT>` and `<REPO>` |
| The router, for comparison | 16 nets and 25 pins still violating after `repair_antennas` (242 nets and 293 pins before it, 310 diodes added): `antenna__violating__nets` and `antenna__violating__pins` in [`../route/soc_top_route_metrics.json`](../route/soc_top_route_metrics.json). That run's stdout, which names the nets (`KLT_ANTENNA_CANDIDATES`), was not kept, so the router's list cannot be compared net by net | |

`manifest.json` binds this directory to the stream (its sha256) and to the
digest of every file in it; `python3 -I layout/check_layout.py` fails when a
new route is committed without a new record.

## What the findings are

### The deck's: 48 groups, at least 48 nets, all open defects

The deck's 320 items are 48 groups by rule, ratio and perimeter; a group can
stand for two nets whose routing is a mirror image (the SRAM arrays are
placed in mirrored pairs), and one net can break two rules. **41 groups are
tied to 40 nets**, by the net names of the as-built post-route Verilog
[`../route/soc_top.v`](../route/soc_top.v); the other 7 groups are listed
after the table with their place, as the record could not tie them to a net.
Everything here is in
[`soc_top.antenna-classification.json`](soc_top.antenna-classification.json);
[`soc_top.antenna-nets.json`](soc_top.antenna-nets.json) is the raw tying
of items to nets, with each net's pins and areas.

| Net | Rule | Layer | Ratio | Limit | Gate (µm²) | Diffusion (µm²) | Perimeter (µm) | klt erc |
|---|---|---|---|---|---|---|---|---|
| `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][7]` | ANT.16_i_ANT.6 | Metal5 (thin) | 793 | 400 | 0.42 | 1.86 | 2753 | passes |
| `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[1][4]` | ANT.16_i_ANT.6 | Metal5 (thin) | 523 | 400 | 0.42 | 1.45 | 1454 | passes |
| `u_fabric/u_dsram/u_array/macro_q[3][16]` | ANT.16_i_ANT.4 | Metal3 (thin) | 491 | 400 | 0.42 | 1.45 | 3013 | passes |
| `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][31]` | ANT.16_i_ANT.4 | Metal3 (thin) | 481 | 400 | 0.42 | 1.45 | 2948 | passes |
| `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[2][29]` | ANT.16_i_ANT.6 | Metal5 (thin) | 479 | 400 | 0.42 | 1.45 | 1333 | passes |
| `u_fabric/u_dsram/u_array/macro_q[3][19]` | ANT.16_i_ANT.4 | Metal3 (thin) | 466 | 400 | 0.42 | 1.45 | 2858 | passes |
| `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][0]` | ANT.16_i_ANT.4 | Metal3 (thin) | 464 | 400 | 0.42 | 1.45 | 2844 | passes |
| `u_fabric/u_dsram/u_array/macro_q[0][6]` | ANT.16_i_ANT.4 | Metal3 (thin) | 460 | 400 | 0.42 | 1.45 | 2823 | passes |
| `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][1]` | ANT.16_i_ANT.4 | Metal3 (thin) | 457 | 400 | 0.42 | 1.45 | 2803 | passes |
| `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][16]` | ANT.16_i_ANT.4 | Metal3 (thin) | 454 | 400 | 0.42 | 1.45 | 2786 | passes |
| `u_fabric/u_dsram/u_array/macro_q[0][2]` | ANT.16_i_ANT.4 | Metal3 (thin) | 452 | 400 | 0.42 | 1.45 | 2774 | passes |
| `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][2]` | ANT.16_i_ANT.4 | Metal3 (thin) | 451 | 400 | 0.42 | 1.45 | 2764 | passes |
| `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][30]` | ANT.16_i_ANT.6 | Metal5 (thin) | 449 | 400 | 0.42 | 1.45 | 1251 | passes |
| `u_fabric/u_dsram/u_array/macro_q[0][3]` | ANT.16_i_ANT.4 | Metal3 (thin) | 446 | 400 | 0.42 | 1.45 | 2731 | passes |
| `u_fabric/u_dsram/u_array/macro_q[2][28] or u_fabric/u_dsram/u_array/macro_q[3][28]` | ANT.16_i_ANT.4 | Metal3 (thin) | 444 | 400 | 0.42 | 1.45 | 2723 | passes |
| `u_fabric/u_dsram/u_array/macro_q[0][20] or u_fabric/u_dsram/u_array/macro_q[3][20]` | ANT.16_i_ANT.4 | Metal3 (thin) | 442 | 400 | 0.42 | 1.45 | 2709 | passes |
| `u_fabric/u_dsram/u_array/macro_q[0][4]` | ANT.16_i_ANT.4 | Metal3 (thin) | 440 | 400 | 0.42 | 1.45 | 2695 | passes |
| `u_fabric/u_dsram/u_array/macro_q[0][27] or u_fabric/u_dsram/u_array/macro_q[3][27]` | ANT.16_i_ANT.4 | Metal3 (thin) | 435 | 400 | 0.42 | 1.45 | 2667 | passes |
| `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][5]` | ANT.16_i_ANT.4 | Metal3 (thin) | 434 | 400 | 0.42 | 1.45 | 2659 | passes |
| `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][18]` | ANT.16_i_ANT.4 | Metal3 (thin) | 429 | 400 | 0.42 | 1.45 | 2630 | passes |
| `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[2][24] or u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][24]` | ANT.16_i_ANT.4 | Metal3 (thin) | 421 | 400 | 0.42 | 1.45 | 2583 | passes |
| `u_fabric/u_dsram/u_array/macro_q[2][23] or u_fabric/u_dsram/u_array/macro_q[3][23]` | ANT.16_i_ANT.4 | Metal3 (thin) | 415 | 400 | 0.42 | 1.45 | 2546 | passes |
| `u_fabric/u_dsram/u_array/macro_q[3][26]` | ANT.16_i_ANT.4 | Metal3 (thin) | 413 | 400 | 0.42 | 1.45 | 2529 | passes |
| `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][9]` | ANT.16_i_ANT.4 | Metal3 (thin) | 410 | 400 | 0.42 | 1.45 | 2514 | passes |
| `u_fabric/u_dsram/u_array/macro_q[0][9]` | ANT.16_i_ANT.4 | Metal3 (thin) | 410 | 400 | 0.42 | 1.45 | 2514 | passes |
| `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][11] or u_fabric/g_isram_1rw.u_isram/u_array/macro_q[2][11]` | ANT.16_i_ANT.4 | Metal3 (thin) | 406 | 400 | 0.42 | 1.45 | 2489 | passes |
| `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][10]` | ANT.16_i_ANT.4 | Metal3 (thin) | 404 | 400 | 0.42 | 1.45 | 2477 | passes |
| `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][8] or u_fabric/g_isram_1rw.u_isram/u_array/macro_q[1][8]` | ANT.16_i_ANT.6 | Metal5 (thin) | 402 | 400 | 0.42 | 1.86 | 1397 | passes |
| `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][8]` | ANT.16_i_ANT.6 | Metal5 (thin) | 402 | 400 | 0.42 | 1.86 | 1397 | passes |
| `u_fabric/u_dsram/u_array/macro_q[3][22]` | ANT.16_ii_ANT.4 | Metal3 (thick) | 1662 | 400 | 0.501 | 0 | 1544 | passes |
| `u_core/u_cve2_core/cs_registers_i/mtval_d[11]` | ANT.16_ii_ANT.4 | Metal3 (thick) | 639 | 400 | 0.523 | 0 | 619 | passes |
| `net2045` | ANT.16_ii_ANT.4 | Metal3 (thick) | 613 | 400 | 0.523 | 0 | 594 | passes |
| `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[2][4]` | ANT.16_ii_ANT.3 | Metal2 (thick) | 481 | 400 | 0.501 | 0 | 447 | passes |
| `u_fabric/u_dsram/u_array/macro_q[1][18]` | ANT.16_ii_ANT.3 | Metal2 (thick) | 478 | 400 | 0.501 | 0 | 444 | passes |
| `u_fabric/u_dsram/u_array/macro_q[2][7]` | ANT.16_ii_ANT.3 | Metal2 (thick) | 477 | 400 | 0.501 | 0 | 443 | passes |
| `u_fabric/u_dsram/u_array/macro_q[3][10]` | ANT.16_ii_ANT.4 | Metal3 (thick) | 444 | 400 | 0.501 | 0 | 413 | passes |
| `net2148` | ANT.16_ii_ANT.4 | Metal3 (thick) | 439 | 400 | 1.6 | 0 | 1298 | passes |
| `net2148` | ANT.16_ii_ANT.4 | Metal3 (thick) | 439 | 400 | 1.6 | 0 | 1298 | passes |
| `u_core/u_cve2_core/ex_block_i/genblk2.gen_multdiv_fast.multdiv_i/_2520_` | ANT.16_ii_ANT.4 | Metal3 (thick) | 439 | 400 | 1.6 | 0 | 1298 | passes |
| `u_fabric/net2103` | ANT.16_ii_ANT.3 | Metal2 (thick) | 431 | 400 | 0.523 | 0 | 418 | passes |
| `u_fabric/u_dsram/u_array/macro_q[1][26]` | ANT.16_ii_ANT.3 | Metal2 (thick) | 426 | 400 | 0.501 | 0 | 396 | passes |

| Net | klt erc layer, ratio (limit 400) | Deck, no diffusion credit | Diffusion the deck credits (µm²) | Antenna cells |

The 7 groups that were not tied to a net (10 of the 320 items):

| Rule | Oxide | Ratio | Gate (µm²) | Perimeter (µm) | Items | Items' extent (µm) |
|---|---|---|---|---|---|---|
| `ANT.16_i_ANT.3` | thin | 967 | 0.42 | 752 | 4 | (1084, 1022) to (1104, 1392) |
| `ANT.16_i_ANT.3` | thin | 934 | 0.42 | 727 | 4 | (367, 1027) to (388, 1392) |
| `ANT.16_i_ANT.3` | thin | 557 | 0.42 | 433 | 4 | (367, 564) to (388, 781) |
| `ANT.16_i_ANT.3` | thin | 479 | 0.42 | 372 | 4 | (1084, 564) to (1104, 747) |
| `ANT.16_i_ANT.4` | thin | 557 | 0.42 | 2571 | 6 | (66, 448) to (1346, 677) |
| `ANT.16_i_ANT.4` | thin | 503 | 0.42 | 2321 | 6 | (639, 1295) to (1797, 1508) |
| `ANT.16_i_ANT.4` | thin | 462 | 0.42 | 2129 | 6 | (334, 1274) to (1395, 1508) |
| `ANT.16_i_ANT.4` | thin | 444 | 0.42 | 2724 | 6 | (1469, 1439) to (2827, 1508) |
| `ANT.16_i_ANT.4` | thin | 425 | 0.42 | 1960 | 6 | (1833, 1306) to (2809, 1508) |
| `ANT.16_i_ANT.6` | thin | 1333 | 0.42 | 2789 | 5 | (120, 1259) to (1537, 1508) |

They fall in two kinds.

**29 nets carry a gate of an SRAM**: the `macro_q` bus, the macros' output
bits. Each has 0.42 µm² of the macro's nominal-oxide gates on it, and this
stream's metal after it: 2.45 to 3.0 mm of Metal3 perimeter, or 1.25 to
2.75 mm of Metal5. With the deck's factor 2 for that oxide, the 1.445 µm² of
diffusion on most of them (an `antenna` cell, 0.41 µm², and the source and
drain of a SoC driver, 1.035 µm²) lifts the limit to 2.45 mm of Metal3;
these nets are just over it. The router never saw them: its checker reads
the LEF `ANTENNA` data of the cells, and `views/sram_256x32.lef` at
`eafc1c9` has none. A diode on each of these nets at the SoC level, or in
the macro, clears it; that is a `gf180-sram` matter as much as this SoC's.
Seven of the rows name two nets (`a or b`): the record found one connected
net under the rule's shapes that the Verilog gives two names, which it
cannot explain; both are listed.

**11 5 V nets carry no diffusion the deck credits**: six are `macro_q` bits
too (the macro's output gives the net no credited diffusion on the SoC
side), five are SoC nets (`mtval_d[11]`, `net2045`, `net2103`, `net2148`,
the multiplier's `_2520_`) with one small gate and no driver diffusion on
the net. They break the rule by 6 to 315 %: a 0.50 µm² gate on 400 to
450 µm of Metal2, or 1.5 m of Metal3 for `macro_q[3][22]`. A diode on the
net clears each; the router's checker did not flag them (its 16 are other
nets, by its own model), so its repair placed none.

In every row `klt erc` passes the net: its cumulative area over the gate
area stays under 400 where the deck's perimeter × thickness does not.

### `klt erc`'s 117 gate nets: not tied to a net in this record

**This part of the grading is not finished.** The report gives each
violating gate net a label set, a gate area and an area per level, and no
location; no net of the stream reproduced those areas within 0.02 µm², so
[`name_nets.py`](../../antenna/name_nets.py) tied none of the 117 to a
name. What the report does say about them, and the record keeps
([`manifest`](soc_top.klt-erc-antenna.manifest.json), `violating_gates`):

- all 117 reach diffusion (`has_contacted_diffusion: true`), which the deck
  credits and `klt erc` does not;
- their label sets are an `antenna` cell's `I` beside the pins of the cells
  it protects: `I,I0` on 34 gates, `I,I3` on 33, `I,I0,Z` on 18, `I0,Z` on
  10, `I3` on 6, and twelve other combinations on the rest;
- every one of them violates on Metal5 (16 on that layer alone), the worst at a
  ratio of 2 566;

That is the shape of the `diode` control below, but the record does not
establish it net by net, and it does not say how many of the 117 are among
the deck's nets. The gap is filed as
[2AMLogic/klayout-tools#11338](https://github.com/2AMLogic/klayout-tools/issues/11338):
a violating gate entry with a location or a net name would have closed it.


## Negative controls

Four small layouts, built from the pinned cell library by
[`make_controls.py`](../../antenna/make_controls.py): an `inv_1` whose input
drives nothing but its own gate, an `endcap` beside it, and where named a
Metal1 wire on that input. The wire touches no diffusion in any of them but
the diode one. [`run_controls.sh`](../../antenna/run_controls.sh) builds and
grades each with both tools and fails when a tool does not flag what it must.
Their layouts, `klt erc` reports and deck reports are in
[`controls/`](controls/).

| Control | The gate net | `klt erc` | PDK deck (`ANT.16_ii_ANT.2`) |
|---|---|---|---|
| `unprotected` | a 3 000 µm × 0.8 µm Metal1 wire, no diode | **flags**: Metal1 ratio 2 180 (limit 400) | **flags**: ratio 2 941 (perimeter × 0.54 = 3 241 µm² over 1.102 µm² of gate) |
| `diode` | a 640 µm wire and one `antenna` cell on the net | **flags**: ratio 467, `has_contacted_diffusion: true` | passes: the cell's 0.41 µm² of diode at MF 15 lifts the denominator to 7.26 µm² |
| `thin` | a 1 500 µm × 0.23 µm wire, no diode | passes: 345 µm² of area over 1.102 µm² of gate is 315 | **flags**: ratio 1 471 (perimeter × 0.54 = 1 621 µm²) |
| `no_wire` | the input alone | passes | passes |

The first is the control the issue asks for: one planted long wire on an
unprotected gate is flagged by both tools. The next two are the two model
differences of the record: a net with a diode that `klt erc` flags and the
deck passes, and a narrow wire the deck flags and `klt erc` passes.

## What the flow's own means can clear

`repair_antennas` repairs what OpenROAD's checker flags: an area ratio per
layer from the LEF `ANTENNA` data of the cells. It has none for the SRAM
(`views/sram_256x32.lef` at `eafc1c9` carries no `ANTENNA` statement), so it
never saw the SRAM's gates, and it does not share the deck's perimeter model,
so it did not see the narrow primary-input wires either. More repair passes
(`max_antenna_repair_iterations`) or layer jumps therefore cannot reach the
48 nets of this record; they would only work on the router's own 16. Each
defect names what would clear it: a diode on the net at the SoC level, which
the router can place once the macro's LEF carries its pin antenna data (an
issue for `gf180-sram`), or a limit change, which is the foundry's.

## Reproduce

From the repository root with uvx, a gf180mcuD at the pinned revision and a
standalone `klayout`. The whole run took 45 minutes on a worker with a load
average near 100.

```sh
layout/antenna/run_antenna.sh            # writes build/antenna, the record
python3 -I layout/check_layout.py        # the committed record is bound to the committed stream
```

The steps, each on its own: `klt erc --top soc_top --deck gf180mcu --pdk
gf180mcu --format json -o …` on `layout/out/soc_top.gds` and
`layout/erc-supply-spec.json` (19 minutes, single-threaded, exit 3);
`klt erc --check` on the report (exit 0, `status: match`);
[`klt_manifest.py`](../../antenna/klt_manifest.py); `klayout -b -r
gf180mcu.drc -rd input=layout/out/soc_top.gds -rd report=… -rd topcell=soc_top
-rd decks=antenna -rd variant=gf180mcuD -rd run_mode=deep -rd threads=2` (4
minutes); [`parse_lyrdb.py`](../../antenna/parse_lyrdb.py);
[`name_nets.py`](../../antenna/name_nets.py), which flattens the stream,
extracts its connectivity and names the findings from the post-route Verilog
(25 minutes); [`classify.py`](../../antenna/classify.py);
[`run_controls.sh`](../../antenna/run_controls.sh);
[`record_manifest.py`](../../antenna/record_manifest.py).

The `klt erc` report was written twice for this record, 5 hours apart, by
two sessions: the JSON was the same both times, sha256 `4c54562b…`.

## Limits

- **Two tools, one deck.** The "reference" is the PDK's own KLayout deck,
  not a signoff antenna checker. Its model is what `antenna.rb` at `f6eeac7`
  computes; a foundry deck could differ, in the ratios and in the diffusion
  credit.
- **Names are the post-route Verilog's.** A net is tied to its name through
  the instance names OpenROAD wrote into the stream (property 1) and the pin
  labels of the cells; the SRAM is a black box for names, so a finding on one
  of its gates is reported by SRAM instance and pin.
- **Antenna inside the SRAM is out of scope** (#221): the record counts the
  SRAM's input gates where this stream's metal reaches them and says nothing
  about the macro's own wiring.
- **No change to the route was made.** The route is the #218 stream, byte for
  byte; its LVS and supply ERC records are unchanged and still bound to it.
- **`klt erc`'s per-level remedy fields** (`remedy`) are kept in the manifest
  as written; they name a diode insertion or a layer jump on the net's label,
  not on the net.
