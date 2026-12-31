# Antenna grading of the committed SoC route (#221)

Both antenna checks report violations on `layout/out/soc_top.gds`, SHA-256
`6749021dda37a6479fcc7e0cd5c83d5a5a6f8029e5a02cbb3fec0da2867f0326`, the route
with eight antenna repair passes and `antenna_repair_ratio_margin: 92` on klt
0.10.14 (#221). The router's own check is clean on this stream; the deck's and
`klt erc`'s findings below are the open defects. The
[manifest](manifest.json) binds the reports, classification, the router's
flagged nets and four controls to this stream. The LVS and supply ERC records
cover the same GDS.

Moving the margin from 88 to 92 took the deck from 44 markers in 8 groups on
the previous stream (`dd75f661…`, 4,623 diodes; its record is at commit
`94764c0`) to 28 in 6 (9,405 diodes), while `klt erc` rose from 122 violating
gates to 124. The comparison and the regressions are in the
[trial record](../antenna-trials/README.md#margin-92-adopted-221).
Earlier streams: `8679da7c…` (72 markers in 9 groups, record at commit
`dd19a20`), `dbbd6465…` (121 in 17, at commit `65d2188`), `5f311273…` (479 in
79, at commit `bfeba46`), `36e46918…` (286 in 41, at commit `a037b3f`) and
`7da170b8…` (320 in 48, at commit `8b0b08f`).

| Tool | Model | Evidence |
|---|---|---|
| `klt erc` 0.10.14 with `--deck gf180mcu --pdk gf180mcu` | Cumulative conductor area divided by gate area, limit 400 for Metal1–Metal5. The report records whether the gate reaches contacted diffusion. The antenna ratio gives diffusion no credit. | [Manifest with the full report digest, all violating gate entries, and `klt erc --check`](soc_top.klt-erc-antenna.manifest.json) |
| OpenROAD `26Q4-1310-g98c6045c72` through klt 0.10.14 (`check_antennas`) | Side area (wire perimeter × thickness) divided by gate area and the diffusion the LEF declares, limit 400 for Metal1–Metal5 | [The router's flagged nets per pass](soc_top.router-antenna.json), from the route stage's log; the [route metrics](../route/soc_top_route_metrics.json) |
| KLayout 0.30.12 and the gf180mcuD antenna deck from open_pdks `f6eeac7` | For metal, perimeter × thickness divided by gate area plus weighted diffusion area. The multiplier is 2 for nominal oxide and 15 for 5 V oxide. The deck also checks Poly2, contact, and via rules. | [Report database](soc_top.pdk-antenna.lyrdb) and [run log](soc_top.pdk-antenna.klayout.txt). Host paths in these text files use `[PDK_ROOT]` and `[REPO]`. |

## Findings

Each PDK group is an open defect. Groups collect markers with the same rule
and reported measurements. The deck grades connectivity up to each rule's
layer, so a routed net can contribute multiple groups and a group can contain
markers from multiple nets.

For each metal rule, the net extractor follows conductors and vias up to the
flagged layer. A supported component has its full metal geometry covered by
the group's markers and its perimeter agrees with the deck within 0.001 µm.
The extractor then follows the complete route to pin labels and post-route
Verilog. A single routed name supports the association. The extraction lists
antenna cells reachable through the rule layer in `antenna_cells_at_layer`
and those on the completed net in `antenna_cells`. The corresponding metal
perimeters are `perimeter_um_at_layer` and `perimeter_um`. The
`marker_count` counts report items intersecting that metal component, with
their multiplicities. The deck supplies the credited diffusion area. [Net extraction](soc_top.antenna-nets.json) ·
[Classification](soc_top.antenna-classification.json)

<!-- BEGIN GENERATED ANTENNA GROUPS -->

The PDK deck reports **28 markers in 6 groups**.

| Association | Groups | Markers |
|---|---:|---:|
| Supported | 6 | 28 |
| Provisional | 0 | 0 |
| Unresolved | 0 | 0 |

Supported candidates name 6 distinct routed nets. klt reports 124 violating gates, of which 124 have supported net names. Observed overlap covers 3 klt gates. Overlap is unknown where no common identity is established.

| Rule | Groups | Markers |
|---|---:|---:|
| `ANT.16_i_ANT.4` | 3 | 21 |
| `ANT.16_ii_ANT.3` | 3 | 7 |

| Rule | Layer | Ratio | Limit | Gate (µm²) | Credited diffusion (µm²) | Perimeter (µm) | Markers | Candidate names | klt overlap |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| `ANT.16_i_ANT.4` | Metal3 | 611.52 | 400 | 0.420 | 1.035 | 2819.78 | 7 | `u_fabric/u_dsram/u_array/macro_q[0][1]` (supported) | observed |
| `ANT.16_i_ANT.4` | Metal3 | 570.37 | 400 | 0.420 | 1.035 | 2630.02 | 6 | `u_fabric/u_dsram/u_array/macro_q[3][25]` (supported) | observed |
| `ANT.16_i_ANT.4` | Metal3 | 519.20 | 400 | 0.420 | 1.035 | 2394.10 | 8 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][23]` (supported) | observed |
| `ANT.16_ii_ANT.3` | Metal2 | 481.49 | 400 | 0.501 | 0.000 | 447.16 | 2 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[2][4]` (supported) | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 479.55 | 400 | 0.501 | 0.000 | 445.36 | 2 | `u_fabric/u_dsram/u_array/macro_q[2][7]` (supported) | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 478.28 | 400 | 0.501 | 0.000 | 444.18 | 3 | `u_fabric/u_dsram/u_array/macro_q[1][18]` (supported) | unknown |

The router's own check flagged 54 nets and 55 pins after route pass 0, 9 nets and 9 pins after route pass 1, 5 nets and 5 pins after route pass 2, 1 nets and 1 pins after route pass 3, 0 nets and 0 pins after route pass 4, 1 nets and 1 pins after route pass 5, 0 nets and 0 pins after route pass 6 to 7 (pass 0 is the first route, before any repair; pass k is the reroute after repair pass k), and 0 nets and 0 pins on the final route, with 9405 diodes inserted in all. The [router net list](soc_top.router-antenna.json) names each net and pin flagged for repair with the layer, the router's side-area ratio and the limit it exceeded.

No supported deck net appears in the router's pre-repair violation lists.

klt erc reports **124 violating gates**. Each is an open defect under its model, which gives diffusion no credit. A gate whose net identity is not established is `unresolved`.

| Gate | Net | Pin labels | Gate (µm²) | Contacted diffusion | Layer | Ratio | Limit |
|---|---|---|---:|---|---|---:|---:|
| `gate138` | `u_fabric/net2105` | I,I0,I1,Z | 5.0860 | yes | Metal4 | 418.02 | 400 |
| `gate138` | `u_fabric/net2105` | I,I0,I1,Z | 5.0860 | yes | Metal5 | 485.58 | 400 |
| `gate176` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal2 | 441.21 | 400 |
| `gate176` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal3 | 456.72 | 400 |
| `gate176` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal4 | 456.72 | 400 |
| `gate176` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal5 | 456.72 | 400 |
| `gate67301` | `u_fabric/u_dsram/u_array/macro_q[0][19]` | I,I0 | 0.9215 | yes | Metal5 | 401.38 | 400 |
| `gate67306` | `u_fabric/u_dsram/u_array/macro_q[0][20]` | I,I0 | 0.9215 | yes | Metal3 | 402.01 | 400 |
| `gate67306` | `u_fabric/u_dsram/u_array/macro_q[0][20]` | I,I0 | 0.9215 | yes | Metal4 | 402.01 | 400 |
| `gate67306` | `u_fabric/u_dsram/u_array/macro_q[0][20]` | I,I0 | 0.9215 | yes | Metal5 | 402.01 | 400 |
| `gate67335` | `u_fabric/u_dsram/u_array/macro_q[0][26]` | I,I0 | 0.9215 | yes | Metal3 | 420.77 | 400 |
| `gate67335` | `u_fabric/u_dsram/u_array/macro_q[0][26]` | I,I0 | 0.9215 | yes | Metal4 | 420.77 | 400 |
| `gate67335` | `u_fabric/u_dsram/u_array/macro_q[0][26]` | I,I0 | 0.9215 | yes | Metal5 | 420.77 | 400 |
| `gate67340` | `u_fabric/u_dsram/u_array/macro_q[0][27]` | I,I0 | 0.9215 | yes | Metal3 | 406.73 | 400 |
| `gate67340` | `u_fabric/u_dsram/u_array/macro_q[0][27]` | I,I0 | 0.9215 | yes | Metal4 | 406.73 | 400 |
| `gate67340` | `u_fabric/u_dsram/u_array/macro_q[0][27]` | I,I0 | 0.9215 | yes | Metal5 | 406.73 | 400 |
| `gate67350` | `u_fabric/u_dsram/u_array/macro_q[0][29]` | I,I0 | 0.9215 | yes | Metal3 | 428.67 | 400 |
| `gate67350` | `u_fabric/u_dsram/u_array/macro_q[0][29]` | I,I0 | 0.9215 | yes | Metal4 | 435.61 | 400 |
| `gate67350` | `u_fabric/u_dsram/u_array/macro_q[0][29]` | I,I0 | 0.9215 | yes | Metal5 | 435.61 | 400 |
| `gate67355` | `u_fabric/u_dsram/u_array/macro_q[0][30]` | I,I0 | 0.9215 | yes | Metal3 | 412.42 | 400 |
| `gate67355` | `u_fabric/u_dsram/u_array/macro_q[0][30]` | I,I0 | 0.9215 | yes | Metal4 | 412.42 | 400 |
| `gate67355` | `u_fabric/u_dsram/u_array/macro_q[0][30]` | I,I0 | 0.9215 | yes | Metal5 | 412.42 | 400 |
| `gate67581` | `u_fabric/u_dsram/u_array/macro_q[2][17]` | I,I2 | 0.9215 | yes | Metal3 | 418.94 | 400 |
| `gate67581` | `u_fabric/u_dsram/u_array/macro_q[2][17]` | I,I2 | 0.9215 | yes | Metal4 | 418.94 | 400 |
| `gate67581` | `u_fabric/u_dsram/u_array/macro_q[2][17]` | I,I2 | 0.9215 | yes | Metal5 | 418.94 | 400 |
| `gate67734` | `u_fabric/u_dsram/u_array/macro_q[3][20]` | I,I3 | 0.9215 | yes | Metal3 | 569.10 | 400 |
| `gate67734` | `u_fabric/u_dsram/u_array/macro_q[3][20]` | I,I3 | 0.9215 | yes | Metal4 | 569.10 | 400 |
| `gate67734` | `u_fabric/u_dsram/u_array/macro_q[3][20]` | I,I3 | 0.9215 | yes | Metal5 | 569.10 | 400 |
| `gate67739` | `u_fabric/u_dsram/u_array/macro_q[3][21]` | I,I3 | 0.9215 | yes | Metal3 | 603.34 | 400 |
| `gate67739` | `u_fabric/u_dsram/u_array/macro_q[3][21]` | I,I3 | 0.9215 | yes | Metal4 | 603.34 | 400 |
| `gate67739` | `u_fabric/u_dsram/u_array/macro_q[3][21]` | I,I3 | 0.9215 | yes | Metal5 | 603.34 | 400 |
| `gate67756` | `u_fabric/u_dsram/u_array/macro_q[3][25]` | I,I3 | 0.9215 | yes | Metal3 | 531.91 | 400 |
| `gate67756` | `u_fabric/u_dsram/u_array/macro_q[3][25]` | I,I3 | 0.9215 | yes | Metal4 | 534.58 | 400 |
| `gate67756` | `u_fabric/u_dsram/u_array/macro_q[3][25]` | I,I3 | 0.9215 | yes | Metal5 | 534.58 | 400 |
| `gate67781` | `u_fabric/u_dsram/u_array/macro_q[0][0]` | I,I0 | 0.9215 | yes | Metal3 | 579.48 | 400 |
| `gate67781` | `u_fabric/u_dsram/u_array/macro_q[0][0]` | I,I0 | 0.9215 | yes | Metal4 | 579.48 | 400 |
| `gate67781` | `u_fabric/u_dsram/u_array/macro_q[0][0]` | I,I0 | 0.9215 | yes | Metal5 | 579.48 | 400 |
| `gate67784` | `u_fabric/u_dsram/u_array/macro_q[0][1]` | I,I0 | 0.9215 | yes | Metal3 | 565.16 | 400 |
| `gate67784` | `u_fabric/u_dsram/u_array/macro_q[0][1]` | I,I0 | 0.9215 | yes | Metal4 | 581.61 | 400 |
| `gate67784` | `u_fabric/u_dsram/u_array/macro_q[0][1]` | I,I0 | 0.9215 | yes | Metal5 | 581.61 | 400 |
| `gate67787` | `u_fabric/u_dsram/u_array/macro_q[0][3]` | I,I0 | 0.9215 | yes | Metal3 | 513.48 | 400 |
| `gate67787` | `u_fabric/u_dsram/u_array/macro_q[0][3]` | I,I0 | 0.9215 | yes | Metal4 | 513.48 | 400 |
| `gate67787` | `u_fabric/u_dsram/u_array/macro_q[0][3]` | I,I0 | 0.9215 | yes | Metal5 | 513.48 | 400 |
| `gate67789` | `u_fabric/u_dsram/u_array/macro_q[0][4]` | I,I0 | 0.9215 | yes | Metal3 | 517.28 | 400 |
| `gate67789` | `u_fabric/u_dsram/u_array/macro_q[0][4]` | I,I0 | 0.9215 | yes | Metal4 | 517.28 | 400 |
| `gate67789` | `u_fabric/u_dsram/u_array/macro_q[0][4]` | I,I0 | 0.9215 | yes | Metal5 | 517.28 | 400 |
| `gate67791` | `u_fabric/u_dsram/u_array/macro_q[0][5]` | I,I0 | 0.9215 | yes | Metal3 | 539.66 | 400 |
| `gate67791` | `u_fabric/u_dsram/u_array/macro_q[0][5]` | I,I0 | 0.9215 | yes | Metal4 | 539.66 | 400 |
| `gate67791` | `u_fabric/u_dsram/u_array/macro_q[0][5]` | I,I0 | 0.9215 | yes | Metal5 | 539.66 | 400 |
| `gate67793` | `u_fabric/u_dsram/u_array/macro_q[0][6]` | I,I0 | 0.9215 | yes | Metal3 | 601.66 | 400 |
| `gate67793` | `u_fabric/u_dsram/u_array/macro_q[0][6]` | I,I0 | 0.9215 | yes | Metal4 | 604.79 | 400 |
| `gate67793` | `u_fabric/u_dsram/u_array/macro_q[0][6]` | I,I0 | 0.9215 | yes | Metal5 | 604.79 | 400 |
| `gate67795` | `u_fabric/u_dsram/u_array/macro_q[0][7]` | I,I0 | 0.9215 | yes | Metal3 | 597.78 | 400 |
| `gate67795` | `u_fabric/u_dsram/u_array/macro_q[0][7]` | I,I0 | 0.9215 | yes | Metal4 | 597.78 | 400 |
| `gate67795` | `u_fabric/u_dsram/u_array/macro_q[0][7]` | I,I0 | 0.9215 | yes | Metal5 | 597.78 | 400 |
| `gate67797` | `u_fabric/u_dsram/u_array/macro_q[0][8]` | I,I0 | 0.9215 | yes | Metal3 | 572.98 | 400 |
| `gate67797` | `u_fabric/u_dsram/u_array/macro_q[0][8]` | I,I0 | 0.9215 | yes | Metal4 | 572.98 | 400 |
| `gate67797` | `u_fabric/u_dsram/u_array/macro_q[0][8]` | I,I0 | 0.9215 | yes | Metal5 | 572.98 | 400 |
| `gate67799` | `u_fabric/u_dsram/u_array/macro_q[0][9]` | I,I0 | 0.9215 | yes | Metal3 | 483.20 | 400 |
| `gate67799` | `u_fabric/u_dsram/u_array/macro_q[0][9]` | I,I0 | 0.9215 | yes | Metal4 | 483.20 | 400 |
| `gate67799` | `u_fabric/u_dsram/u_array/macro_q[0][9]` | I,I0 | 0.9215 | yes | Metal5 | 483.20 | 400 |
| `gate67801` | `u_fabric/u_dsram/u_array/macro_q[0][10]` | I,I0 | 0.9215 | yes | Metal3 | 536.54 | 400 |
| `gate67801` | `u_fabric/u_dsram/u_array/macro_q[0][10]` | I,I0 | 0.9215 | yes | Metal4 | 537.00 | 400 |
| `gate67801` | `u_fabric/u_dsram/u_array/macro_q[0][10]` | I,I0 | 0.9215 | yes | Metal5 | 537.00 | 400 |
| `gate67803` | `u_fabric/u_dsram/u_array/macro_q[0][11]` | I,I0 | 0.9215 | yes | Metal3 | 473.68 | 400 |
| `gate67803` | `u_fabric/u_dsram/u_array/macro_q[0][11]` | I,I0 | 0.9215 | yes | Metal4 | 473.68 | 400 |
| `gate67803` | `u_fabric/u_dsram/u_array/macro_q[0][11]` | I,I0 | 0.9215 | yes | Metal5 | 473.68 | 400 |
| `gate67805` | `u_fabric/u_dsram/u_array/macro_q[0][12]` | I,I0 | 0.9215 | yes | Metal3 | 464.44 | 400 |
| `gate67805` | `u_fabric/u_dsram/u_array/macro_q[0][12]` | I,I0 | 0.9215 | yes | Metal4 | 464.44 | 400 |
| `gate67805` | `u_fabric/u_dsram/u_array/macro_q[0][12]` | I,I0 | 0.9215 | yes | Metal5 | 464.44 | 400 |
| `gate67807` | `u_fabric/u_dsram/u_array/macro_q[0][13]` | I,I0 | 0.9215 | yes | Metal3 | 417.95 | 400 |
| `gate67807` | `u_fabric/u_dsram/u_array/macro_q[0][13]` | I,I0 | 0.9215 | yes | Metal4 | 419.37 | 400 |
| `gate67807` | `u_fabric/u_dsram/u_array/macro_q[0][13]` | I,I0 | 0.9215 | yes | Metal5 | 426.80 | 400 |
| `gate67809` | `u_fabric/u_dsram/u_array/macro_q[0][14]` | I,I0 | 0.9215 | yes | Metal3 | 465.56 | 400 |
| `gate67809` | `u_fabric/u_dsram/u_array/macro_q[0][14]` | I,I0 | 0.9215 | yes | Metal4 | 465.56 | 400 |
| `gate67809` | `u_fabric/u_dsram/u_array/macro_q[0][14]` | I,I0 | 0.9215 | yes | Metal5 | 465.56 | 400 |
| `gate67811` | `u_fabric/u_dsram/u_array/macro_q[0][15]` | I,I0 | 0.9215 | yes | Metal3 | 455.58 | 400 |
| `gate67811` | `u_fabric/u_dsram/u_array/macro_q[0][15]` | I,I0 | 0.9215 | yes | Metal4 | 455.58 | 400 |
| `gate67811` | `u_fabric/u_dsram/u_array/macro_q[0][15]` | I,I0 | 0.9215 | yes | Metal5 | 455.58 | 400 |
| `gate67950` | `u_fabric/u_dsram/u_array/macro_q[3][10]` | I,I3 | 0.9215 | yes | Metal3 | 417.48 | 400 |
| `gate67950` | `u_fabric/u_dsram/u_array/macro_q[3][10]` | I,I3 | 0.9215 | yes | Metal4 | 418.92 | 400 |
| `gate67950` | `u_fabric/u_dsram/u_array/macro_q[3][10]` | I,I3 | 0.9215 | yes | Metal5 | 418.92 | 400 |
| `gate69143` | `u_fabric/net2107` | A1,I,I0,Z | 2.5195 | yes | Metal3 | 504.33 | 400 |
| `gate69143` | `u_fabric/net2107` | A1,I,I0,Z | 2.5195 | yes | Metal4 | 551.59 | 400 |
| `gate69143` | `u_fabric/net2107` | A1,I,I0,Z | 2.5195 | yes | Metal5 | 720.92 | 400 |
| `gate69146` | `u_fabric/net2117` | I,I0,Z | 0.5235 | yes | Metal2 | 913.75 | 400 |
| `gate69146` | `u_fabric/net2117` | I,I0,Z | 0.5235 | yes | Metal3 | 1717.43 | 400 |
| `gate69146` | `u_fabric/net2117` | I,I0,Z | 0.5235 | yes | Metal4 | 1739.31 | 400 |
| `gate69146` | `u_fabric/net2117` | I,I0,Z | 0.5235 | yes | Metal5 | 2342.15 | 400 |
| `gate69147` | `u_fabric/net2123` | I,I0,Z | 0.5235 | yes | Metal2 | 853.63 | 400 |
| `gate69147` | `u_fabric/net2123` | I,I0,Z | 0.5235 | yes | Metal3 | 2033.58 | 400 |
| `gate69147` | `u_fabric/net2123` | I,I0,Z | 0.5235 | yes | Metal4 | 2160.60 | 400 |
| `gate69147` | `u_fabric/net2123` | I,I0,Z | 0.5235 | yes | Metal5 | 2160.60 | 400 |
| `gate69148` | `u_fabric/net2125` | I,I0,Z | 0.5235 | yes | Metal2 | 829.90 | 400 |
| `gate69148` | `u_fabric/net2125` | I,I0,Z | 0.5235 | yes | Metal3 | 1989.51 | 400 |
| `gate69148` | `u_fabric/net2125` | I,I0,Z | 0.5235 | yes | Metal4 | 2091.99 | 400 |
| `gate69148` | `u_fabric/net2125` | I,I0,Z | 0.5235 | yes | Metal5 | 2091.99 | 400 |
| `gate69149` | `u_fabric/net2068` | I,I0,Z | 0.5235 | yes | Metal2 | 754.57 | 400 |
| `gate69149` | `u_fabric/net2068` | I,I0,Z | 0.5235 | yes | Metal3 | 1910.71 | 400 |
| `gate69149` | `u_fabric/net2068` | I,I0,Z | 0.5235 | yes | Metal4 | 2035.13 | 400 |
| `gate69149` | `u_fabric/net2068` | I,I0,Z | 0.5235 | yes | Metal5 | 2035.13 | 400 |
| `gate69150` | `u_fabric/net2083` | I,I0,Z | 0.5235 | yes | Metal2 | 783.86 | 400 |
| `gate69150` | `u_fabric/net2083` | I,I0,Z | 0.5235 | yes | Metal3 | 1891.98 | 400 |
| `gate69150` | `u_fabric/net2083` | I,I0,Z | 0.5235 | yes | Metal4 | 2029.25 | 400 |
| `gate69150` | `u_fabric/net2083` | I,I0,Z | 0.5235 | yes | Metal5 | 2098.61 | 400 |
| `gate69281` | `u_fabric/net2121` | I,I0,Z | 0.5235 | yes | Metal2 | 890.14 | 400 |
| `gate69281` | `u_fabric/net2121` | I,I0,Z | 0.5235 | yes | Metal3 | 1303.39 | 400 |
| `gate69281` | `u_fabric/net2121` | I,I0,Z | 0.5235 | yes | Metal4 | 1421.42 | 400 |
| `gate69281` | `u_fabric/net2121` | I,I0,Z | 0.5235 | yes | Metal5 | 2676.72 | 400 |
| `gate69803` | `u_fabric/u_dsram/u_array/macro_q[0][31]` | I,I0 | 0.9215 | yes | Metal4 | 400.38 | 400 |
| `gate69803` | `u_fabric/u_dsram/u_array/macro_q[0][31]` | I,I0 | 0.9215 | yes | Metal5 | 428.40 | 400 |
| `gate69806` | `u_fabric/net2135` | I,I0,Z | 0.5235 | yes | Metal2 | 815.21 | 400 |
| `gate69806` | `u_fabric/net2135` | I,I0,Z | 0.5235 | yes | Metal3 | 1601.76 | 400 |
| `gate69806` | `u_fabric/net2135` | I,I0,Z | 0.5235 | yes | Metal4 | 1745.14 | 400 |
| `gate69806` | `u_fabric/net2135` | I,I0,Z | 0.5235 | yes | Metal5 | 2360.95 | 400 |
| `gate70060` | `u_fabric/u_dsram/u_array/macro_q[3][18]` | I,I3 | 0.9215 | yes | Metal3 | 591.41 | 400 |
| `gate70060` | `u_fabric/u_dsram/u_array/macro_q[3][18]` | I,I3 | 0.9215 | yes | Metal4 | 591.41 | 400 |
| `gate70060` | `u_fabric/u_dsram/u_array/macro_q[3][18]` | I,I3 | 0.9215 | yes | Metal5 | 591.41 | 400 |
| `gate70121` | `u_fabric/delaynet_14_clk_i` | I,Z | 1.6800 | yes | Metal5 | 500.44 | 400 |
| `gate70135` | `u_fabric/u_dsram/u_array/macro_q[3][23]` | I,I3 | 0.9215 | yes | Metal3 | 486.78 | 400 |
| `gate70135` | `u_fabric/u_dsram/u_array/macro_q[3][23]` | I,I3 | 0.9215 | yes | Metal4 | 486.78 | 400 |
| `gate70135` | `u_fabric/u_dsram/u_array/macro_q[3][23]` | I,I3 | 0.9215 | yes | Metal5 | 486.78 | 400 |
| `gate70191` | `u_fabric/u_dsram/u_array/macro_q[3][28]` | I,I3 | 0.9215 | yes | Metal3 | 514.24 | 400 |
| `gate70191` | `u_fabric/u_dsram/u_array/macro_q[3][28]` | I,I3 | 0.9215 | yes | Metal4 | 514.24 | 400 |
| `gate70191` | `u_fabric/u_dsram/u_array/macro_q[3][28]` | I,I3 | 0.9215 | yes | Metal5 | 514.24 | 400 |
| `gate70366` | `u_fabric/u_dsram/u_array/macro_q[0][2]` | I,I0 | 0.9215 | yes | Metal3 | 524.48 | 400 |
| `gate70366` | `u_fabric/u_dsram/u_array/macro_q[0][2]` | I,I0 | 0.9215 | yes | Metal4 | 524.48 | 400 |
| `gate70366` | `u_fabric/u_dsram/u_array/macro_q[0][2]` | I,I0 | 0.9215 | yes | Metal5 | 524.48 | 400 |
| `gate70419` | `u_fabric/u_dsram/u_array/macro_q[3][15]` | I,I3 | 0.9215 | yes | Metal3 | 412.11 | 400 |
| `gate70419` | `u_fabric/u_dsram/u_array/macro_q[3][15]` | I,I3 | 0.9215 | yes | Metal4 | 412.88 | 400 |
| `gate70419` | `u_fabric/u_dsram/u_array/macro_q[3][15]` | I,I3 | 0.9215 | yes | Metal5 | 416.57 | 400 |
| `gate70495` | `u_fabric/u_dsram/u_array/macro_q[3][14]` | I,I3 | 0.9215 | yes | Metal3 | 410.45 | 400 |
| `gate70495` | `u_fabric/u_dsram/u_array/macro_q[3][14]` | I,I3 | 0.9215 | yes | Metal4 | 410.45 | 400 |
| `gate70495` | `u_fabric/u_dsram/u_array/macro_q[3][14]` | I,I3 | 0.9215 | yes | Metal5 | 410.45 | 400 |
| `gate70513` | `u_fabric/_003_` | A2,I,ZN | 1.0570 | yes | Metal3 | 461.46 | 400 |
| `gate70513` | `u_fabric/_003_` | A2,I,ZN | 1.0570 | yes | Metal4 | 467.18 | 400 |
| `gate70513` | `u_fabric/_003_` | A2,I,ZN | 1.0570 | yes | Metal5 | 1063.10 | 400 |
| `gate70544` | `u_fabric/u_dsram/u_array/macro_q[3][22]` | I,I3 | 0.9215 | yes | Metal3 | 594.28 | 400 |
| `gate70544` | `u_fabric/u_dsram/u_array/macro_q[3][22]` | I,I3 | 0.9215 | yes | Metal4 | 594.28 | 400 |
| `gate70544` | `u_fabric/u_dsram/u_array/macro_q[3][22]` | I,I3 | 0.9215 | yes | Metal5 | 594.28 | 400 |
| `gate70548` | `u_fabric/u_dsram/u_array/macro_q[3][24]` | I,I3 | 0.9215 | yes | Metal3 | 536.22 | 400 |
| `gate70548` | `u_fabric/u_dsram/u_array/macro_q[3][24]` | I,I3 | 0.9215 | yes | Metal4 | 537.03 | 400 |
| `gate70548` | `u_fabric/u_dsram/u_array/macro_q[3][24]` | I,I3 | 0.9215 | yes | Metal5 | 537.03 | 400 |
| `gate70605` | `u_fabric/u_dsram/u_array/macro_q[3][16]` | I,I3 | 0.9215 | yes | Metal3 | 579.59 | 400 |
| `gate70605` | `u_fabric/u_dsram/u_array/macro_q[3][16]` | I,I3 | 0.9215 | yes | Metal4 | 580.05 | 400 |
| `gate70605` | `u_fabric/u_dsram/u_array/macro_q[3][16]` | I,I3 | 0.9215 | yes | Metal5 | 580.05 | 400 |
| `gate70787` | `u_fabric/u_dsram/u_array/macro_q[3][17]` | I,I3 | 0.9215 | yes | Metal3 | 646.70 | 400 |
| `gate70787` | `u_fabric/u_dsram/u_array/macro_q[3][17]` | I,I3 | 0.9215 | yes | Metal4 | 646.70 | 400 |
| `gate70787` | `u_fabric/u_dsram/u_array/macro_q[3][17]` | I,I3 | 0.9215 | yes | Metal5 | 646.70 | 400 |
| `gate70793` | `u_fabric/u_dsram/u_array/macro_q[3][26]` | I,I3 | 0.9215 | yes | Metal3 | 453.65 | 400 |
| `gate70793` | `u_fabric/u_dsram/u_array/macro_q[3][26]` | I,I3 | 0.9215 | yes | Metal4 | 464.24 | 400 |
| `gate70793` | `u_fabric/u_dsram/u_array/macro_q[3][26]` | I,I3 | 0.9215 | yes | Metal5 | 525.72 | 400 |
| `gate70804` | `u_fabric/u_dsram/u_array/macro_q[3][27]` | I,I3 | 0.9215 | yes | Metal3 | 473.82 | 400 |
| `gate70804` | `u_fabric/u_dsram/u_array/macro_q[3][27]` | I,I3 | 0.9215 | yes | Metal4 | 484.66 | 400 |
| `gate70804` | `u_fabric/u_dsram/u_array/macro_q[3][27]` | I,I3 | 0.9215 | yes | Metal5 | 549.67 | 400 |
| `gate70890` | `u_fabric/u_dsram/u_array/macro_q[3][13]` | I,I3 | 0.9215 | yes | Metal3 | 476.46 | 400 |
| `gate70890` | `u_fabric/u_dsram/u_array/macro_q[3][13]` | I,I3 | 0.9215 | yes | Metal4 | 482.14 | 400 |
| `gate70890` | `u_fabric/u_dsram/u_array/macro_q[3][13]` | I,I3 | 0.9215 | yes | Metal5 | 543.78 | 400 |
| `gate70989` | `u_fabric/u_dsram/u_array/macro_q[3][29]` | I,I3 | 0.9215 | yes | Metal3 | 502.23 | 400 |
| `gate70989` | `u_fabric/u_dsram/u_array/macro_q[3][29]` | I,I3 | 0.9215 | yes | Metal4 | 515.98 | 400 |
| `gate70989` | `u_fabric/u_dsram/u_array/macro_q[3][29]` | I,I3 | 0.9215 | yes | Metal5 | 549.77 | 400 |
| `gate71053` | `u_fabric/u_dsram/u_array/macro_q[3][19]` | I,I3 | 0.9215 | yes | Metal3 | 547.76 | 400 |
| `gate71053` | `u_fabric/u_dsram/u_array/macro_q[3][19]` | I,I3 | 0.9215 | yes | Metal4 | 554.78 | 400 |
| `gate71053` | `u_fabric/u_dsram/u_array/macro_q[3][19]` | I,I3 | 0.9215 | yes | Metal5 | 554.78 | 400 |
| `gate71179` | `u_fabric/u_dsram/u_array/macro_q[3][30]` | I,I3 | 0.9215 | yes | Metal3 | 424.49 | 400 |
| `gate71179` | `u_fabric/u_dsram/u_array/macro_q[3][30]` | I,I3 | 0.9215 | yes | Metal4 | 432.04 | 400 |
| `gate71179` | `u_fabric/u_dsram/u_array/macro_q[3][30]` | I,I3 | 0.9215 | yes | Metal5 | 542.78 | 400 |
| `gate71696` | `u_fabric/u_dsram/u_array/macro_q[3][31]` | I,I3 | 0.9215 | yes | Metal3 | 529.94 | 400 |
| `gate71696` | `u_fabric/u_dsram/u_array/macro_q[3][31]` | I,I3 | 0.9215 | yes | Metal4 | 531.65 | 400 |
| `gate71696` | `u_fabric/u_dsram/u_array/macro_q[3][31]` | I,I3 | 0.9215 | yes | Metal5 | 558.87 | 400 |
| `gate75953` | `u_fabric/timer_rdata[3]` | A1,I,Q | 0.5200 | yes | Metal4 | 442.82 | 400 |
| `gate75953` | `u_fabric/timer_rdata[3]` | A1,I,Q | 0.5200 | yes | Metal5 | 481.10 | 400 |
| `gate76152` | `u_fabric/timer_rdata[6]` | A1,I,Q | 0.5200 | yes | Metal4 | 442.28 | 400 |
| `gate76152` | `u_fabric/timer_rdata[6]` | A1,I,Q | 0.5200 | yes | Metal5 | 442.28 | 400 |
| `gate76187` | `u_fabric/timer_rdata[7]` | A1,I,Q | 0.5200 | yes | Metal3 | 418.02 | 400 |
| `gate76187` | `u_fabric/timer_rdata[7]` | A1,I,Q | 0.5200 | yes | Metal4 | 477.24 | 400 |
| `gate76187` | `u_fabric/timer_rdata[7]` | A1,I,Q | 0.5200 | yes | Metal5 | 477.24 | 400 |
| `gate76282` | `u_fabric/timer_rdata[4]` | A1,I,Q | 0.5200 | yes | Metal4 | 488.11 | 400 |
| `gate76282` | `u_fabric/timer_rdata[4]` | A1,I,Q | 0.5200 | yes | Metal5 | 488.11 | 400 |
| `gate104056` | `u_fabric/net2126` | I,I0,Z | 1.9450 | yes | Metal5 | 689.82 | 400 |
| `gate105166` | `u_fabric/net2110` | I,I0,Z | 2.0940 | yes | Metal3 | 477.40 | 400 |
| `gate105166` | `u_fabric/net2110` | I,I0,Z | 2.0940 | yes | Metal4 | 512.05 | 400 |
| `gate105166` | `u_fabric/net2110` | I,I0,Z | 2.0940 | yes | Metal5 | 514.61 | 400 |
| `gate105167` | `u_fabric/net2109` | I0,Z | 2.0940 | yes | Metal3 | 475.56 | 400 |
| `gate105167` | `u_fabric/net2109` | I0,Z | 2.0940 | yes | Metal4 | 483.60 | 400 |
| `gate105167` | `u_fabric/net2109` | I0,Z | 2.0940 | yes | Metal5 | 530.97 | 400 |
| `gate106255` | `u_fabric/net2082` | I,I0,Z | 2.0940 | yes | Metal3 | 466.48 | 400 |
| `gate106255` | `u_fabric/net2082` | I,I0,Z | 2.0940 | yes | Metal4 | 477.65 | 400 |
| `gate106255` | `u_fabric/net2082` | I,I0,Z | 2.0940 | yes | Metal5 | 497.36 | 400 |
| `gate106257` | `u_fabric/net2089` | I,I0,Z | 2.0940 | yes | Metal3 | 406.83 | 400 |
| `gate106257` | `u_fabric/net2089` | I,I0,Z | 2.0940 | yes | Metal4 | 408.71 | 400 |
| `gate106257` | `u_fabric/net2089` | I,I0,Z | 2.0940 | yes | Metal5 | 541.88 | 400 |
| `gate106470` | `u_fabric/net2112` | I,I0,Z | 2.0940 | yes | Metal5 | 603.97 | 400 |
| `gate108938` | `u_fabric/net2118` | I,I0,Z | 2.0940 | yes | Metal5 | 590.14 | 400 |
| `gate109587` | `u_fabric/net2122` | I,I0,Z | 2.0940 | yes | Metal3 | 402.30 | 400 |
| `gate109587` | `u_fabric/net2122` | I,I0,Z | 2.0940 | yes | Metal4 | 445.51 | 400 |
| `gate109587` | `u_fabric/net2122` | I,I0,Z | 2.0940 | yes | Metal5 | 559.85 | 400 |
| `gate111355` | `u_fabric/net2124` | I,I0,Z | 2.0940 | yes | Metal5 | 622.28 | 400 |
| `gate111993` | `u_fabric/net2075` | I,I0,Z | 2.0940 | yes | Metal5 | 553.73 | 400 |
| `gate113416` | `u_fabric/net2136` | A1,I,I0,Z | 2.5195 | yes | Metal5 | 508.16 | 400 |
| `gate113431` | `u_fabric/net2092` | A1,I,I0,Z | 2.5195 | yes | Metal5 | 450.79 | 400 |
| `gate113600` | `u_fabric/net2067` | I,I0,Z | 2.0940 | yes | Metal3 | 400.86 | 400 |
| `gate113600` | `u_fabric/net2067` | I,I0,Z | 2.0940 | yes | Metal4 | 406.01 | 400 |
| `gate113600` | `u_fabric/net2067` | I,I0,Z | 2.0940 | yes | Metal5 | 562.99 | 400 |
| `gate113817` | `u_fabric/net2069` | I,I0,Z | 2.0940 | yes | Metal3 | 493.82 | 400 |
| `gate113817` | `u_fabric/net2069` | I,I0,Z | 2.0940 | yes | Metal4 | 510.60 | 400 |
| `gate113817` | `u_fabric/net2069` | I,I0,Z | 2.0940 | yes | Metal5 | 511.51 | 400 |
| `gate114130` | `u_fabric/net2098` | I0,Z | 2.0940 | yes | Metal3 | 453.26 | 400 |
| `gate114130` | `u_fabric/net2098` | I0,Z | 2.0940 | yes | Metal4 | 481.46 | 400 |
| `gate114130` | `u_fabric/net2098` | I0,Z | 2.0940 | yes | Metal5 | 491.55 | 400 |
| `gate114492` | `u_fabric/net2084` | A1,I,I0,Z | 2.5195 | yes | Metal5 | 467.24 | 400 |
| `gate114501` | `u_fabric/net2080` | I,I0,Z | 2.0940 | yes | Metal3 | 427.45 | 400 |
| `gate114501` | `u_fabric/net2080` | I,I0,Z | 2.0940 | yes | Metal4 | 432.22 | 400 |
| `gate114501` | `u_fabric/net2080` | I,I0,Z | 2.0940 | yes | Metal5 | 552.42 | 400 |
| `gate115046` | `u_fabric/net2100` | I,I0,Z | 2.0940 | yes | Metal3 | 476.74 | 400 |
| `gate115046` | `u_fabric/net2100` | I,I0,Z | 2.0940 | yes | Metal4 | 499.10 | 400 |
| `gate115046` | `u_fabric/net2100` | I,I0,Z | 2.0940 | yes | Metal5 | 510.32 | 400 |
| `gate115435` | `u_fabric/net2095` | I,I0,Z | 2.0940 | yes | Metal3 | 478.89 | 400 |
| `gate115435` | `u_fabric/net2095` | I,I0,Z | 2.0940 | yes | Metal4 | 480.24 | 400 |
| `gate115435` | `u_fabric/net2095` | I,I0,Z | 2.0940 | yes | Metal5 | 480.24 | 400 |
| `gate115965` | `u_fabric/net2094` | I,I0,Z | 2.0940 | yes | Metal3 | 476.64 | 400 |
| `gate115965` | `u_fabric/net2094` | I,I0,Z | 2.0940 | yes | Metal4 | 484.56 | 400 |
| `gate115965` | `u_fabric/net2094` | I,I0,Z | 2.0940 | yes | Metal5 | 512.37 | 400 |
| `gate116552` | `u_fabric/net2137` | I,I0,Z | 2.0940 | yes | Metal3 | 425.39 | 400 |
| `gate116552` | `u_fabric/net2137` | I,I0,Z | 2.0940 | yes | Metal4 | 449.94 | 400 |
| `gate116552` | `u_fabric/net2137` | I,I0,Z | 2.0940 | yes | Metal5 | 522.08 | 400 |
| `gate117697` | `u_fabric/net2088` | I,I0,Z | 2.0940 | yes | Metal3 | 466.82 | 400 |
| `gate117697` | `u_fabric/net2088` | I,I0,Z | 2.0940 | yes | Metal4 | 479.71 | 400 |
| `gate117697` | `u_fabric/net2088` | I,I0,Z | 2.0940 | yes | Metal5 | 496.63 | 400 |
| `gate117906` | `u_fabric/net2078` | I,I0,Z | 2.0940 | yes | Metal3 | 444.29 | 400 |
| `gate117906` | `u_fabric/net2078` | I,I0,Z | 2.0940 | yes | Metal4 | 451.22 | 400 |
| `gate117906` | `u_fabric/net2078` | I,I0,Z | 2.0940 | yes | Metal5 | 510.83 | 400 |
| `gate118329` | `u_fabric/net2072` | I,I0,Z | 2.0940 | yes | Metal5 | 541.08 | 400 |
| `gate120085` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][4]` | I,I3 | 0.9215 | yes | Metal5 | 420.94 | 400 |
| `gate120106` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][3]` | I,I3 | 0.9215 | yes | Metal5 | 414.30 | 400 |
| `gate120124` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][6]` | I,I0 | 0.9215 | yes | Metal3 | 568.17 | 400 |
| `gate120124` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][6]` | I,I0 | 0.9215 | yes | Metal4 | 572.43 | 400 |
| `gate120124` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][6]` | I,I0 | 0.9215 | yes | Metal5 | 590.02 | 400 |
| `gate120161` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][13]` | I,I3 | 0.9215 | yes | Metal3 | 430.66 | 400 |
| `gate120161` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][13]` | I,I3 | 0.9215 | yes | Metal4 | 442.37 | 400 |
| `gate120161` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][13]` | I,I3 | 0.9215 | yes | Metal5 | 518.83 | 400 |
| `gate120168` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][30]` | I,I3 | 0.9215 | yes | Metal3 | 511.00 | 400 |
| `gate120168` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][30]` | I,I3 | 0.9215 | yes | Metal4 | 517.90 | 400 |
| `gate120168` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][30]` | I,I3 | 0.9215 | yes | Metal5 | 561.63 | 400 |
| `gate120189` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][29]` | I,I3 | 0.9215 | yes | Metal3 | 428.12 | 400 |
| `gate120189` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][29]` | I,I3 | 0.9215 | yes | Metal4 | 437.67 | 400 |
| `gate120189` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][29]` | I,I3 | 0.9215 | yes | Metal5 | 606.71 | 400 |
| `gate120210` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][25]` | I,I3 | 0.9215 | yes | Metal3 | 451.25 | 400 |
| `gate120210` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][25]` | I,I3 | 0.9215 | yes | Metal4 | 466.45 | 400 |
| `gate120210` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][25]` | I,I3 | 0.9215 | yes | Metal5 | 610.29 | 400 |
| `gate120281` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][18]` | I,I3 | 0.9215 | yes | Metal3 | 490.48 | 400 |
| `gate120281` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][18]` | I,I3 | 0.9215 | yes | Metal4 | 494.45 | 400 |
| `gate120281` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][18]` | I,I3 | 0.9215 | yes | Metal5 | 538.93 | 400 |
| `gate120403` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][26]` | I,I3 | 0.9215 | yes | Metal5 | 476.43 | 400 |
| `gate120405` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][22]` | I,I3 | 0.9215 | yes | Metal3 | 532.49 | 400 |
| `gate120405` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][22]` | I,I3 | 0.9215 | yes | Metal4 | 545.70 | 400 |
| `gate120405` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][22]` | I,I3 | 0.9215 | yes | Metal5 | 681.68 | 400 |
| `gate120411` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][21]` | I,I3 | 0.9215 | yes | Metal3 | 530.60 | 400 |
| `gate120411` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][21]` | I,I3 | 0.9215 | yes | Metal4 | 532.34 | 400 |
| `gate120411` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][21]` | I,I3 | 0.9215 | yes | Metal5 | 543.24 | 400 |
| `gate120414` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][16]` | I,I3 | 0.9215 | yes | Metal3 | 431.17 | 400 |
| `gate120414` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][16]` | I,I3 | 0.9215 | yes | Metal4 | 452.09 | 400 |
| `gate120414` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][16]` | I,I3 | 0.9215 | yes | Metal5 | 637.10 | 400 |
| `gate120594` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][13]` | I,I0 | 0.9215 | yes | Metal3 | 403.78 | 400 |
| `gate120594` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][13]` | I,I0 | 0.9215 | yes | Metal4 | 403.78 | 400 |
| `gate120594` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][13]` | I,I0 | 0.9215 | yes | Metal5 | 403.78 | 400 |
| `gate120755` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][15]` | I,I3 | 0.9215 | yes | Metal3 | 438.60 | 400 |
| `gate120755` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][15]` | I,I3 | 0.9215 | yes | Metal4 | 442.24 | 400 |
| `gate120755` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][15]` | I,I3 | 0.9215 | yes | Metal5 | 442.24 | 400 |
| `gate120756` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][15]` | I,I0 | 0.9215 | yes | Metal3 | 448.42 | 400 |
| `gate120756` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][15]` | I,I0 | 0.9215 | yes | Metal4 | 448.42 | 400 |
| `gate120756` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][15]` | I,I0 | 0.9215 | yes | Metal5 | 448.42 | 400 |
| `gate120764` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][3]` | I,I0 | 0.9215 | yes | Metal3 | 541.96 | 400 |
| `gate120764` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][3]` | I,I0 | 0.9215 | yes | Metal4 | 541.96 | 400 |
| `gate120764` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][3]` | I,I0 | 0.9215 | yes | Metal5 | 541.96 | 400 |
| `gate120767` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][4]` | I,I0 | 0.9215 | yes | Metal3 | 553.54 | 400 |
| `gate120767` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][4]` | I,I0 | 0.9215 | yes | Metal4 | 553.54 | 400 |
| `gate120767` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][4]` | I,I0 | 0.9215 | yes | Metal5 | 553.54 | 400 |
| `gate120772` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][8]` | I,I0 | 0.9215 | yes | Metal3 | 558.72 | 400 |
| `gate120772` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][8]` | I,I0 | 0.9215 | yes | Metal4 | 561.29 | 400 |
| `gate120772` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][8]` | I,I0 | 0.9215 | yes | Metal5 | 561.29 | 400 |
| `gate120875` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][11]` | I,I0 | 0.9215 | yes | Metal3 | 486.26 | 400 |
| `gate120875` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][11]` | I,I0 | 0.9215 | yes | Metal4 | 486.26 | 400 |
| `gate120875` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][11]` | I,I0 | 0.9215 | yes | Metal5 | 486.26 | 400 |
| `gate120961` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][19]` | I,I3 | 0.9215 | yes | Metal3 | 551.48 | 400 |
| `gate120961` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][19]` | I,I3 | 0.9215 | yes | Metal4 | 551.48 | 400 |
| `gate120961` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][19]` | I,I3 | 0.9215 | yes | Metal5 | 551.48 | 400 |
| `gate120971` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][12]` | I,I0 | 0.9215 | yes | Metal3 | 473.94 | 400 |
| `gate120971` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][12]` | I,I0 | 0.9215 | yes | Metal4 | 475.99 | 400 |
| `gate120971` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][12]` | I,I0 | 0.9215 | yes | Metal5 | 475.99 | 400 |
| `gate121061` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][17]` | I,I3 | 0.9215 | yes | Metal3 | 581.69 | 400 |
| `gate121061` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][17]` | I,I3 | 0.9215 | yes | Metal4 | 582.60 | 400 |
| `gate121061` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][17]` | I,I3 | 0.9215 | yes | Metal5 | 582.60 | 400 |
| `gate121067` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][23]` | I,I3 | 0.9215 | yes | Metal3 | 555.31 | 400 |
| `gate121067` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][23]` | I,I3 | 0.9215 | yes | Metal4 | 555.77 | 400 |
| `gate121067` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][23]` | I,I3 | 0.9215 | yes | Metal5 | 555.77 | 400 |
| `gate121070` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][12]` | I,I3 | 0.9215 | yes | Metal3 | 403.77 | 400 |
| `gate121070` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][12]` | I,I3 | 0.9215 | yes | Metal4 | 403.77 | 400 |
| `gate121070` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][12]` | I,I3 | 0.9215 | yes | Metal5 | 403.77 | 400 |
| `gate121072` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][7]` | I,I0 | 0.9215 | yes | Metal3 | 547.12 | 400 |
| `gate121072` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][7]` | I,I0 | 0.9215 | yes | Metal4 | 547.12 | 400 |
| `gate121072` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][7]` | I,I0 | 0.9215 | yes | Metal5 | 547.12 | 400 |
| `gate121128` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][14]` | I,I3 | 0.9215 | yes | Metal3 | 411.11 | 400 |
| `gate121128` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][14]` | I,I3 | 0.9215 | yes | Metal4 | 413.86 | 400 |
| `gate121128` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][14]` | I,I3 | 0.9215 | yes | Metal5 | 413.86 | 400 |
| `gate121129` | `u_fabric/net2114` | A1,I,I0,Z | 2.5195 | yes | Metal5 | 501.45 | 400 |
| `gate121146` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][14]` | I,I0 | 0.9215 | yes | Metal3 | 450.34 | 400 |
| `gate121146` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][14]` | I,I0 | 0.9215 | yes | Metal4 | 451.08 | 400 |
| `gate121146` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][14]` | I,I0 | 0.9215 | yes | Metal5 | 456.64 | 400 |
| `gate121165` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][26]` | I0 | 0.9215 | yes | Metal3 | 451.68 | 400 |
| `gate121165` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][26]` | I0 | 0.9215 | yes | Metal4 | 461.95 | 400 |
| `gate121165` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][26]` | I0 | 0.9215 | yes | Metal5 | 461.95 | 400 |
| `gate121247` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][27]` | I,I3 | 0.9215 | yes | Metal3 | 508.66 | 400 |
| `gate121247` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][27]` | I,I3 | 0.9215 | yes | Metal4 | 508.66 | 400 |
| `gate121247` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][27]` | I,I3 | 0.9215 | yes | Metal5 | 508.66 | 400 |
| `gate121411` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][24]` | I,I3 | 0.9215 | yes | Metal3 | 496.09 | 400 |
| `gate121411` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][24]` | I,I3 | 0.9215 | yes | Metal4 | 496.09 | 400 |
| `gate121411` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][24]` | I,I3 | 0.9215 | yes | Metal5 | 496.09 | 400 |
| `gate121421` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][1]` | I,I0 | 0.9215 | yes | Metal3 | 528.31 | 400 |
| `gate121421` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][1]` | I,I0 | 0.9215 | yes | Metal4 | 528.31 | 400 |
| `gate121421` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][1]` | I,I0 | 0.9215 | yes | Metal5 | 528.31 | 400 |
| `gate121431` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][10]` | I,I0 | 0.9215 | yes | Metal3 | 477.14 | 400 |
| `gate121431` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][10]` | I,I0 | 0.9215 | yes | Metal4 | 477.14 | 400 |
| `gate121431` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][10]` | I,I0 | 0.9215 | yes | Metal5 | 477.14 | 400 |
| `gate121448` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][31]` | I,I0 | 0.9215 | yes | Metal3 | 553.27 | 400 |
| `gate121448` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][31]` | I,I0 | 0.9215 | yes | Metal4 | 553.27 | 400 |
| `gate121448` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][31]` | I,I0 | 0.9215 | yes | Metal5 | 553.27 | 400 |
| `gate121460` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][0]` | I,I0 | 0.9215 | yes | Metal3 | 535.09 | 400 |
| `gate121460` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][0]` | I,I0 | 0.9215 | yes | Metal4 | 535.09 | 400 |
| `gate121460` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][0]` | I,I0 | 0.9215 | yes | Metal5 | 535.09 | 400 |
| `gate121463` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][20]` | I,I3 | 0.9215 | yes | Metal3 | 469.23 | 400 |
| `gate121463` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][20]` | I,I3 | 0.9215 | yes | Metal4 | 469.23 | 400 |
| `gate121463` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][20]` | I,I3 | 0.9215 | yes | Metal5 | 469.23 | 400 |
| `gate121468` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][2]` | I,I0 | 0.9215 | yes | Metal3 | 522.45 | 400 |
| `gate121468` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][2]` | I,I0 | 0.9215 | yes | Metal4 | 522.45 | 400 |
| `gate121468` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][2]` | I,I0 | 0.9215 | yes | Metal5 | 522.45 | 400 |
| `gate121525` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][5]` | I,I0 | 0.9215 | yes | Metal3 | 504.14 | 400 |
| `gate121525` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][5]` | I,I0 | 0.9215 | yes | Metal4 | 504.14 | 400 |
| `gate121525` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][5]` | I,I0 | 0.9215 | yes | Metal5 | 504.14 | 400 |
| `gate121710` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][28]` | I,I3 | 0.9215 | yes | Metal3 | 514.44 | 400 |
| `gate121710` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][28]` | I,I3 | 0.9215 | yes | Metal4 | 514.44 | 400 |
| `gate121710` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][28]` | I,I3 | 0.9215 | yes | Metal5 | 514.44 | 400 |
| `gate122146` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][9]` | I,I0 | 0.9215 | yes | Metal3 | 485.29 | 400 |
| `gate122146` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][9]` | I,I0 | 0.9215 | yes | Metal4 | 485.29 | 400 |
| `gate122146` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][9]` | I,I0 | 0.9215 | yes | Metal5 | 485.29 | 400 |

<!-- END GENERATED ANTENNA GROUPS -->

Klt 0.10.14 reports each violating gate's Poly2 bounding box in raw GDS
database units. Each of the 124 entries matches one extracted net on all
reported layer areas, gate area, box and label set. Klt reads labels on
Metal1, Metal3 and Metal5 in this run. Metal2 SRAM pin labels help name the
routed net but fall outside that label-set comparison. The routed names now
allow comparison across streams. Gate IDs belong to individual runs.
[Klt gate manifest](soc_top.klt-erc-antenna.manifest.json)

All 124 violating gates reach contacted diffusion and exceed the limit on
Metal5. Of these, 109 also exceed a lower-layer limit. Each of the 3 Metal3
deck groups has a `klt erc` violation on the same routed net. No `klt erc` row
names one of the three Metal2 deck nets. The ratios in the two reports use the
different models listed above.

## Router repair

The route is `layout/place_and_route.json` with
`max_antenna_repair_iterations: 8` and `antenna_repair_ratio_margin: 92`
(#221). The [router metrics](../route/soc_top_route_metrics.json) report 54
violating nets and 55 pins after the first detailed route, then 9, 5, 1, 0, 1,
0, 0 and 0 violating nets after the eight repair passes, with 9,405 diodes in
all (4,623 at margin 88) and 0 violating nets and pins at the end. The
[router net list](soc_top.router-antenna.json) names every flagged net and pin
per pass. The margin lowers the limit the repair works to; it does not change
how the router weights diffusion (`ANTENNAGATEPLUSDIFF 15` in the tech LEF,
against the deck's 2 for thin oxide).

**Where the remaining components connect.** All 6 groups have supported names
on SRAM `macro_q` nets. The router's pre-repair lists name none of them.

- **Three Metal3 thin-gate groups** (ratios 519.20 to 611.52, limit 400) are
  credited 1.035 µm² of diffusion, the SRAM output pin alone. None reaches an
  antenna cell through Metal3. The completed nets carry 6 to 11 cells,
  connected only through higher metal.
- **Three Metal2 thick-gate groups** (ratios 478.28 to 481.49) have no antenna
  cell anywhere on the net and receive zero diffusion credit. These same three
  nets account for seven Metal2 markers at margins 85, 88, 90 and 92 with
  seed 1. At margin 90 with seed 2, the deck reports 16 Metal2 markers in
  seven groups, all on different nets from the seed-1 Metal2 groups.

**Comparison with the margin-88 route.** The Metal3 thin-gate findings fell
from 5 groups and 37 markers to 3 and 21. Four deck nets are common to both
streams (D-SRAM `macro_q[0][1]` and the three Metal2), 4 are cleared and 2 are
new: D-SRAM `macro_q[3][25]` and I-SRAM `macro_q[3][23]`, both over the deck
limit on Metal3. Of the four retained nets, D-SRAM `macro_q[0][1]` rose from
456.337 to 611.519 on Metal3, and D-SRAM `macro_q[2][7]` rose from 477.461 to
479.550 on Metal2. In `klt erc`, 6 gate nets are cleared and 8 are new (122 to
124 gates). Its violating levels moved from 93 to 104 on Metal3, from 100 to
109 on Metal4 and from 122 to 124 on Metal5.

**The margin is not a monotonic control.** Across the graded streams the deck
counts do not fall steadily with the margin, and each route has cleared some
nets and added others. See the [trial record](../antenna-trials/README.md).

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
Pass the output directory and the route stage's OpenROAD `stdout.log` from
the collected shard. The script checks the ordered repair passes and the
final check against the committed route metrics before starting grading.
The repair checks in the log name the flagged nets and pins. The final log
block can contain counts alone. Pass the same shard's route response as the
third argument to classify its final violation list against supported deck
net names. Grading from the log alone leaves that overlap unknown.
After copying the published files, run `record_manifest.py` to refresh this
README's generated tables and the stage evidence.

```sh
layout/antenna/run_antenna.sh build/antenna \
    "build/fleet-run/s00/files/build/fleet/run/openroad-logs/<invocation id>/stdout.log"
python3 layout/antenna/record_manifest.py layout/out/antenna --update-docs
python3 -I layout/check_layout.py
```

The [published file list](../../antenna/evidence-files.json) includes the
GDS, reports, and logs of all four controls. The manifest and its validation
use that list. SRAM-internal antenna checking remains outside the scope of
this SoC record.
