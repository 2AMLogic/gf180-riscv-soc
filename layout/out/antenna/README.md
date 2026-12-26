# Antenna grading of the committed SoC route (#221)

Both antenna checks report violations on `layout/out/soc_top.gds`, SHA-256
`7da170b88394c3ded41d658d53d83d8ca654d6d56f0bf15f8992adf6d7af088e`.
The [manifest](manifest.json) binds the reports, classification, and four
controls to this stream. The LVS and supply ERC records cover the same GDS.

| Tool | Model | Evidence |
|---|---|---|
| `klt erc` 0.10.10 with `--deck gf180mcu --pdk gf180mcu` | Cumulative conductor area divided by gate area, limit 400 for Metal1–Metal5. The report records whether the gate reaches contacted diffusion. The antenna ratio gives diffusion no credit. | [Manifest with the full report digest, all violating gate entries, and `klt erc --check`](soc_top.klt-erc-antenna.manifest.json) |
| KLayout 0.30.12 and the gf180mcuD antenna deck from open_pdks `f6eeac7` | For metal, perimeter × thickness divided by gate area plus weighted diffusion area. The multiplier is 2 for nominal oxide and 15 for 5 V oxide. The deck also checks Poly2, contact, and via rules. | [Report database](soc_top.pdk-antenna.lyrdb) and [run log](soc_top.pdk-antenna.klayout.txt). Host paths in these text files use `[PDK_ROOT]` and `[REPO]`. |

## Findings

Each PDK group is an open defect. Groups collect markers with the same rule
and reported measurements. The deck grades connectivity up to each rule's
layer, so a routed net can contribute multiple groups and a group can contain
markers from multiple nets.

A supported candidate has a marker on the flagged metal, matching recomputed
perimeter, and a single routed name from GDS pin labels and post-route
Verilog. Other candidates are provisional. A group's association status is
the strongest evidence for any candidate in that group. The
[classification](soc_top.antenna-classification.json) preserves the marker
locations, candidate perimeters and pin names, and violating klt levels.
The [extraction](soc_top.antenna-nets.json) records the associations before
classification.

<!-- BEGIN GENERATED ANTENNA GROUPS -->

The PDK deck reports **320 markers in 48 groups**.

| Association | Groups | Markers |
|---|---:|---:|
| Supported | 30 | 238 |
| Provisional | 15 | 76 |
| Unresolved | 3 | 6 |

Supported candidates name 30 distinct routed nets. klt reports 117 violating gates, of which 5 have supported net names. Observed overlap covers 0 klt gates. Overlap is unknown where no common identity is established.

| Rule | Groups | Markers |
|---|---:|---:|
| `ANT.16_i_ANT.3` | 4 | 16 |
| `ANT.16_i_ANT.4` | 28 | 217 |
| `ANT.16_i_ANT.6` | 6 | 45 |
| `ANT.16_ii_ANT.3` | 5 | 12 |
| `ANT.16_ii_ANT.4` | 5 | 30 |

| Rule | Layer | Ratio | Limit | Gate (µm²) | Credited diffusion (µm²) | Perimeter (µm) | Markers | Candidate names | klt overlap |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| `ANT.16_i_ANT.3` | Metal2 | 967.26 | 400 | 0.420 | 0.000 | 752.31 | 4 | `u_fabric/delaynet_14_clk_i` (provisional), `u_fabric/g_isram_1rw.port_addr[2]` (provisional) | unknown |
| `ANT.16_i_ANT.3` | Metal2 | 934.08 | 400 | 0.420 | 0.000 | 726.51 | 4 | `u_fabric/delaynet_14_clk_i` (provisional), `u_fabric/g_isram_1rw.port_addr[2]` (provisional) | unknown |
| `ANT.16_i_ANT.3` | Metal2 | 556.53 | 400 | 0.420 | 0.000 | 432.86 | 4 | `net2162` (provisional), `u_fabric/delaynet_14_clk_i` (provisional) | unknown |
| `ANT.16_i_ANT.3` | Metal2 | 478.77 | 400 | 0.420 | 0.000 | 372.38 | 4 | `net2162` (provisional), `u_fabric/delaynet_14_clk_i` (provisional) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 557.49 | 400 | 0.420 | 1.035 | 2570.66 | 6 | `u_fabric/u_dsram/u_array/macro_q[0][0]` (provisional) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 503.33 | 400 | 0.420 | 1.035 | 2320.90 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][26]` (provisional) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 491.47 | 400 | 0.420 | 1.445 | 3013.26 | 9 | `u_fabric/u_dsram/u_array/macro_q[3][16]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 480.77 | 400 | 0.420 | 1.445 | 2947.64 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][31]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 466.08 | 400 | 0.420 | 1.445 | 2857.58 | 9 | `u_fabric/u_dsram/u_array/macro_q[3][19]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 463.87 | 400 | 0.420 | 1.445 | 2844.04 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][0]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 461.79 | 400 | 0.420 | 1.035 | 2129.38 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][15]` (provisional) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 460.45 | 400 | 0.420 | 1.445 | 2823.06 | 10 | `u_fabric/u_dsram/u_array/macro_q[0][6]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 457.22 | 400 | 0.420 | 1.445 | 2803.26 | 8 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][1]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 454.39 | 400 | 0.420 | 1.445 | 2785.90 | 9 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][16]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 452.38 | 400 | 0.420 | 1.445 | 2773.58 | 8 | `u_fabric/u_dsram/u_array/macro_q[0][2]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 450.88 | 400 | 0.420 | 1.445 | 2764.42 | 8 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][2]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 445.51 | 400 | 0.420 | 1.445 | 2731.48 | 7 | `u_fabric/u_dsram/u_array/macro_q[0][3]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 444.34 | 400 | 0.420 | 1.445 | 2724.30 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][28]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 444.13 | 400 | 0.420 | 1.445 | 2722.98 | 7 | `u_fabric/u_dsram/u_array/macro_q[3][28]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 441.78 | 400 | 0.420 | 1.445 | 2708.62 | 9 | `u_fabric/u_dsram/u_array/macro_q[3][20]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 439.56 | 400 | 0.420 | 1.445 | 2694.98 | 7 | `u_fabric/u_dsram/u_array/macro_q[0][4]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 435.02 | 400 | 0.420 | 1.445 | 2667.18 | 9 | `u_fabric/u_dsram/u_array/macro_q[3][27]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 433.71 | 400 | 0.420 | 1.445 | 2659.14 | 8 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][5]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 428.88 | 400 | 0.420 | 1.445 | 2629.50 | 11 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][18]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 425.12 | 400 | 0.420 | 1.035 | 1960.26 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][27]` (provisional) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 421.31 | 400 | 0.420 | 1.445 | 2583.08 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][24]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 415.30 | 400 | 0.420 | 1.445 | 2546.22 | 7 | `u_fabric/u_dsram/u_array/macro_q[3][23]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 412.55 | 400 | 0.420 | 1.445 | 2529.42 | 8 | `u_fabric/u_dsram/u_array/macro_q[3][26]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 410.07 | 400 | 0.420 | 1.445 | 2514.20 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][9]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 409.96 | 400 | 0.420 | 1.445 | 2513.54 | 7 | `u_fabric/u_dsram/u_array/macro_q[0][9]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 406.01 | 400 | 0.420 | 1.445 | 2489.30 | 10 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][11]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 403.97 | 400 | 0.420 | 1.445 | 2476.78 | 8 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][10]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 1333.11 | 400 | 0.420 | 1.035 | 2789.44 | 5 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][3]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 792.96 | 400 | 0.420 | 1.856 | 2753.12 | 10 | `VDD` (provisional), `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][7]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 522.75 | 400 | 0.420 | 1.445 | 1454.40 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[1][4]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 479.28 | 400 | 0.420 | 1.445 | 1333.44 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[2][29]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 449.49 | 400 | 0.420 | 1.445 | 1250.56 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][30]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 402.45 | 400 | 0.420 | 1.856 | 1397.28 | 9 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][8]` (supported) | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 481.49 | 400 | 0.501 | 0.000 | 447.16 | 2 | — | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 478.12 | 400 | 0.501 | 0.000 | 444.03 | 3 | `u_fabric/u_dsram/u_array/macro_q[1][18]` (provisional) | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 477.46 | 400 | 0.501 | 0.000 | 443.42 | 2 | — | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 431.13 | 400 | 0.523 | 0.000 | 417.96 | 2 | — | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 426.03 | 400 | 0.501 | 0.000 | 395.66 | 3 | `u_fabric/u_dsram/u_array/macro_q[1][26]` (provisional) | unknown |
| `ANT.16_ii_ANT.4` | Metal3 | 1662.27 | 400 | 0.501 | 0.000 | 1543.76 | 4 | `u_fabric/u_dsram/u_array/macro_q[3][22]` (provisional) | unknown |
| `ANT.16_ii_ANT.4` | Metal3 | 638.55 | 400 | 0.523 | 0.000 | 619.04 | 6 | `u_core/u_cve2_core/cs_registers_i/mtval_d[11]` (provisional) | unknown |
| `ANT.16_ii_ANT.4` | Metal3 | 613.22 | 400 | 0.523 | 0.000 | 594.48 | 5 | `net2045` (provisional) | unknown |
| `ANT.16_ii_ANT.4` | Metal3 | 444.23 | 400 | 0.501 | 0.000 | 412.56 | 4 | `u_fabric/u_dsram/u_array/macro_q[3][10]` (provisional) | unknown |
| `ANT.16_ii_ANT.4` | Metal3 | 439.15 | 400 | 1.595 | 0.000 | 1297.52 | 11 | `net2148` (provisional) | unknown |

<!-- END GENERATED ANTENNA GROUPS -->

The klt report gives violating gates a label set, a gate area, and per-layer
areas. All violating gates in this run reach contacted diffusion and violate
on Metal5. The protected-wire control below shows one way the tools can
disagree. Attribution of model differences on the SoC requires a common net
identity. Location data for these klt findings is tracked in
[klayout-tools#11338](https://github.com/2AMLogic/klayout-tools/issues/11338).

## Router comparison and repair

The [router metrics](../route/soc_top_route_metrics.json) report 242 violating
nets and 293 pins before repair, 310 inserted diodes, and 16 violating nets
and 25 pins after repair. These metrics contain aggregate counts. Net-level
overlap with the deck or klt is unknown. The pinned SRAM LEF omits
`ANTENNA*` pin data, and the router and PDK deck use different ratio models.

The [post-route Verilog](../route/soc_top.v) connects two antenna cells to
`net2045` and one to `net2148`. Cell placement and the diffusion credited by
the deck at a given layer are separate measurements. Using the reported
gate area and diffusion for the Metal5 group with ratio 793, one additional
0.41 µm² diode would still leave a ratio near 662 against a limit of 400,
even if the deck credited the entire additional diffusion. Repair efficacy
remains open in #221 and needs grading on a new route.

## Negative controls

[The four controls](controls/) use the pinned cell library. Each contains
an `inv_1` input, with the test geometry described below.

| Control | Geometry | klt | PDK deck |
|---|---|---|---|
| `unprotected` | 3,000 µm × 0.8 µm Metal1 wire on the unprotected input | Flags | Flags |
| `diode` | 640 µm Metal1 wire with an antenna cell on the net | Flags | Passes |
| `thin` | 1,500 µm × 0.23 µm Metal1 wire on the unprotected input | Passes | Flags |
| `no_wire` | Input alone | Passes | Passes |

## Reproduce

From the repository root with uvx, the pinned gf180mcuD PDK and standalone
KLayout, run the grading and copy the resulting evidence into the record.
To refresh this README's generated tables and the stage evidence, run
`record_manifest.py` after copying the published files.

```sh
layout/antenna/run_antenna.sh            # writes build/antenna
python3 layout/antenna/record_manifest.py layout/out/antenna --update-docs
python3 -I layout/check_layout.py
```

The [published file list](../../antenna/evidence-files.json) includes the
GDS, reports, and logs of all four controls. The manifest and its validation
use that list. SRAM-internal antenna checking remains outside the scope of
this SoC record.
