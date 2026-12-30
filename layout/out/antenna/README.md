# Antenna grading of the committed SoC route (#221)

Both antenna checks report violations on `layout/out/soc_top.gds`, SHA-256
`dd75f661496c5334a7e0a1e2f791704424d414273da8f4ab198335053ee1257d`, the route
with eight antenna repair passes and `antenna_repair_ratio_margin: 88` on klt
0.10.14 (#221). The router's own check is clean on this stream; the deck's and
`klt erc`'s findings below are the open defects. The
[manifest](manifest.json) binds the reports, classification, the router's
flagged nets and four controls to this stream. The LVS and supply ERC records
cover the same GDS.

Moving the margin from 90 to 88 took the deck from 72 markers in 9 groups on
the previous stream (`8679da7c…`, 6,213 diodes; its record is at commit
`dd19a20`) to 44 in 8, while `klt erc` rose from 121 violating gates to 122.
The comparison is in the
[trial record](../antenna-trials/README.md#margin-88-graded-and-adopted-221).
Earlier streams: `dbbd6465…` (121 markers in 17 groups, record at commit
`65d2188`), `5f311273…` (479 in 79, at commit `bfeba46`), `36e46918…` (286 in
41, at commit `a037b3f`) and `7da170b8…` (320 in 48, at commit `8b0b08f`).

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

The PDK deck reports **44 markers in 8 groups**.

| Association | Groups | Markers |
|---|---:|---:|
| Supported | 8 | 44 |
| Provisional | 0 | 0 |
| Unresolved | 0 | 0 |

Supported candidates name 8 distinct routed nets. klt reports 122 violating gates, of which 122 have supported net names. Observed overlap covers 5 klt gates. Overlap is unknown where no common identity is established.

| Rule | Groups | Markers |
|---|---:|---:|
| `ANT.16_i_ANT.4` | 5 | 37 |
| `ANT.16_ii_ANT.3` | 3 | 7 |

| Rule | Layer | Ratio | Limit | Gate (µm²) | Credited diffusion (µm²) | Perimeter (µm) | Markers | Candidate names | klt overlap |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| `ANT.16_i_ANT.4` | Metal3 | 549.72 | 400 | 0.420 | 1.035 | 2534.82 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][7]` (supported) | observed |
| `ANT.16_i_ANT.4` | Metal3 | 504.63 | 400 | 0.420 | 1.035 | 2326.90 | 8 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][26]` (supported) | observed |
| `ANT.16_i_ANT.4` | Metal3 | 479.52 | 400 | 0.420 | 1.035 | 2211.14 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][3]` (supported) | observed |
| `ANT.16_i_ANT.4` | Metal3 | 456.34 | 400 | 0.420 | 1.035 | 2104.22 | 9 | `u_fabric/u_dsram/u_array/macro_q[0][1]` (supported) | observed |
| `ANT.16_i_ANT.4` | Metal3 | 412.82 | 400 | 0.420 | 1.035 | 1903.54 | 8 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][6]` (supported) | observed |
| `ANT.16_ii_ANT.3` | Metal2 | 481.49 | 400 | 0.501 | 0.000 | 447.16 | 2 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[2][4]` (supported) | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 478.28 | 400 | 0.501 | 0.000 | 444.18 | 3 | `u_fabric/u_dsram/u_array/macro_q[1][18]` (supported) | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 477.46 | 400 | 0.501 | 0.000 | 443.42 | 2 | `u_fabric/u_dsram/u_array/macro_q[2][7]` (supported) | unknown |

The router's own check flagged 54 nets and 55 pins after route pass 0, 11 nets and 11 pins after route pass 1, 3 nets and 3 pins after route pass 2, 5 nets and 6 pins after route pass 3, 1 nets and 1 pins after route pass 4, 0 nets and 0 pins after route pass 5 to 6, 1 nets and 1 pins after route pass 7 (pass 0 is the first route, before any repair; pass k is the reroute after repair pass k), and 0 nets and 0 pins on the final route, with 4623 diodes inserted in all. The [router net list](soc_top.router-antenna.json) names each net and pin flagged for repair with the layer, the router's side-area ratio and the limit it exceeded.

| Before repair pass | Supported deck net | Router pin | Router layer | Router ratio | Limit |
|---:|---|---|---|---:|---:|
| 1 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][6]` | `u_fabric/g_isram_1rw.u_isram/u_array/_50_/I0` | Metal3 | 1141.29 | 400 |
| 1 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][7]` | `u_fabric/g_isram_1rw.u_isram/u_array/_49_/I0` | Metal3 | 515.17 | 400 |
| 2 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][3]` | `u_fabric/g_isram_1rw.u_isram/u_array/_53_/I0` | Metal3 | 875.97 | 400 |

klt erc reports **122 violating gates**. Each is an open defect under its model, which gives diffusion no credit. A gate whose net identity is not established is `unresolved`.

| Gate | Net | Pin labels | Gate (µm²) | Contacted diffusion | Layer | Ratio | Limit |
|---|---|---|---:|---|---|---:|---:|
| `gate138` | `u_fabric/net2105` | I,I0,I1,Z | 5.0860 | yes | Metal4 | 416.17 | 400 |
| `gate138` | `u_fabric/net2105` | I,I0,I1,Z | 5.0860 | yes | Metal5 | 522.36 | 400 |
| `gate177` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal2 | 433.43 | 400 |
| `gate177` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal3 | 446.04 | 400 |
| `gate177` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal4 | 446.04 | 400 |
| `gate177` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal5 | 446.04 | 400 |
| `gate67296` | `u_fabric/u_dsram/u_array/macro_q[0][18]` | I,I0 | 0.9215 | yes | Metal5 | 405.35 | 400 |
| `gate67341` | `u_fabric/u_dsram/u_array/macro_q[0][27]` | I,I0 | 0.9215 | yes | Metal3 | 404.63 | 400 |
| `gate67341` | `u_fabric/u_dsram/u_array/macro_q[0][27]` | I,I0 | 0.9215 | yes | Metal4 | 404.63 | 400 |
| `gate67341` | `u_fabric/u_dsram/u_array/macro_q[0][27]` | I,I0 | 0.9215 | yes | Metal5 | 404.63 | 400 |
| `gate67356` | `u_fabric/u_dsram/u_array/macro_q[0][30]` | I,I0 | 0.9215 | yes | Metal3 | 430.90 | 400 |
| `gate67356` | `u_fabric/u_dsram/u_array/macro_q[0][30]` | I,I0 | 0.9215 | yes | Metal4 | 430.90 | 400 |
| `gate67356` | `u_fabric/u_dsram/u_array/macro_q[0][30]` | I,I0 | 0.9215 | yes | Metal5 | 430.90 | 400 |
| `gate67583` | `u_fabric/u_dsram/u_array/macro_q[2][17]` | I,I2 | 0.9215 | yes | Metal3 | 420.54 | 400 |
| `gate67583` | `u_fabric/u_dsram/u_array/macro_q[2][17]` | I,I2 | 0.9215 | yes | Metal4 | 420.54 | 400 |
| `gate67583` | `u_fabric/u_dsram/u_array/macro_q[2][17]` | I,I2 | 0.9215 | yes | Metal5 | 420.54 | 400 |
| `gate67718` | `u_fabric/u_dsram/u_array/macro_q[3][16]` | I,I3 | 0.9215 | yes | Metal3 | 551.15 | 400 |
| `gate67718` | `u_fabric/u_dsram/u_array/macro_q[3][16]` | I,I3 | 0.9215 | yes | Metal4 | 557.64 | 400 |
| `gate67718` | `u_fabric/u_dsram/u_array/macro_q[3][16]` | I,I3 | 0.9215 | yes | Metal5 | 590.83 | 400 |
| `gate67727` | `u_fabric/u_dsram/u_array/macro_q[3][18]` | I,I3 | 0.9215 | yes | Metal3 | 520.02 | 400 |
| `gate67727` | `u_fabric/u_dsram/u_array/macro_q[3][18]` | I,I3 | 0.9215 | yes | Metal4 | 526.74 | 400 |
| `gate67727` | `u_fabric/u_dsram/u_array/macro_q[3][18]` | I,I3 | 0.9215 | yes | Metal5 | 586.08 | 400 |
| `gate67732` | `u_fabric/u_dsram/u_array/macro_q[3][19]` | I,I3 | 0.9215 | yes | Metal3 | 581.79 | 400 |
| `gate67732` | `u_fabric/u_dsram/u_array/macro_q[3][19]` | I,I3 | 0.9215 | yes | Metal4 | 582.77 | 400 |
| `gate67732` | `u_fabric/u_dsram/u_array/macro_q[3][19]` | I,I3 | 0.9215 | yes | Metal5 | 582.77 | 400 |
| `gate67761` | `u_fabric/u_dsram/u_array/macro_q[3][26]` | I,I3 | 0.9215 | yes | Metal3 | 458.77 | 400 |
| `gate67761` | `u_fabric/u_dsram/u_array/macro_q[3][26]` | I,I3 | 0.9215 | yes | Metal4 | 469.10 | 400 |
| `gate67761` | `u_fabric/u_dsram/u_array/macro_q[3][26]` | I,I3 | 0.9215 | yes | Metal5 | 525.41 | 400 |
| `gate67782` | `u_fabric/u_dsram/u_array/macro_q[0][0]` | I,I0 | 0.9215 | yes | Metal3 | 572.09 | 400 |
| `gate67782` | `u_fabric/u_dsram/u_array/macro_q[0][0]` | I,I0 | 0.9215 | yes | Metal4 | 572.09 | 400 |
| `gate67782` | `u_fabric/u_dsram/u_array/macro_q[0][0]` | I,I0 | 0.9215 | yes | Metal5 | 572.09 | 400 |
| `gate67786` | `u_fabric/u_dsram/u_array/macro_q[0][2]` | I,I0 | 0.9215 | yes | Metal3 | 555.11 | 400 |
| `gate67786` | `u_fabric/u_dsram/u_array/macro_q[0][2]` | I,I0 | 0.9215 | yes | Metal4 | 555.11 | 400 |
| `gate67786` | `u_fabric/u_dsram/u_array/macro_q[0][2]` | I,I0 | 0.9215 | yes | Metal5 | 555.11 | 400 |
| `gate67788` | `u_fabric/u_dsram/u_array/macro_q[0][3]` | I,I0 | 0.9215 | yes | Metal3 | 514.34 | 400 |
| `gate67788` | `u_fabric/u_dsram/u_array/macro_q[0][3]` | I,I0 | 0.9215 | yes | Metal4 | 514.34 | 400 |
| `gate67788` | `u_fabric/u_dsram/u_array/macro_q[0][3]` | I,I0 | 0.9215 | yes | Metal5 | 514.34 | 400 |
| `gate67790` | `u_fabric/u_dsram/u_array/macro_q[0][4]` | I,I0 | 0.9215 | yes | Metal3 | 506.86 | 400 |
| `gate67790` | `u_fabric/u_dsram/u_array/macro_q[0][4]` | I,I0 | 0.9215 | yes | Metal4 | 506.86 | 400 |
| `gate67790` | `u_fabric/u_dsram/u_array/macro_q[0][4]` | I,I0 | 0.9215 | yes | Metal5 | 506.86 | 400 |
| `gate67792` | `u_fabric/u_dsram/u_array/macro_q[0][5]` | I,I0 | 0.9215 | yes | Metal3 | 535.65 | 400 |
| `gate67792` | `u_fabric/u_dsram/u_array/macro_q[0][5]` | I,I0 | 0.9215 | yes | Metal4 | 535.65 | 400 |
| `gate67792` | `u_fabric/u_dsram/u_array/macro_q[0][5]` | I,I0 | 0.9215 | yes | Metal5 | 535.65 | 400 |
| `gate67794` | `u_fabric/u_dsram/u_array/macro_q[0][6]` | I,I0 | 0.9215 | yes | Metal3 | 574.32 | 400 |
| `gate67794` | `u_fabric/u_dsram/u_array/macro_q[0][6]` | I,I0 | 0.9215 | yes | Metal4 | 574.32 | 400 |
| `gate67794` | `u_fabric/u_dsram/u_array/macro_q[0][6]` | I,I0 | 0.9215 | yes | Metal5 | 574.32 | 400 |
| `gate67796` | `u_fabric/u_dsram/u_array/macro_q[0][7]` | I,I0 | 0.9215 | yes | Metal3 | 582.18 | 400 |
| `gate67796` | `u_fabric/u_dsram/u_array/macro_q[0][7]` | I,I0 | 0.9215 | yes | Metal4 | 582.18 | 400 |
| `gate67796` | `u_fabric/u_dsram/u_array/macro_q[0][7]` | I,I0 | 0.9215 | yes | Metal5 | 582.18 | 400 |
| `gate67798` | `u_fabric/u_dsram/u_array/macro_q[0][8]` | I,I0 | 0.9215 | yes | Metal3 | 593.50 | 400 |
| `gate67798` | `u_fabric/u_dsram/u_array/macro_q[0][8]` | I,I0 | 0.9215 | yes | Metal4 | 593.50 | 400 |
| `gate67798` | `u_fabric/u_dsram/u_array/macro_q[0][8]` | I,I0 | 0.9215 | yes | Metal5 | 593.50 | 400 |
| `gate67800` | `u_fabric/u_dsram/u_array/macro_q[0][9]` | I,I0 | 0.9215 | yes | Metal3 | 479.93 | 400 |
| `gate67800` | `u_fabric/u_dsram/u_array/macro_q[0][9]` | I,I0 | 0.9215 | yes | Metal4 | 479.93 | 400 |
| `gate67800` | `u_fabric/u_dsram/u_array/macro_q[0][9]` | I,I0 | 0.9215 | yes | Metal5 | 479.93 | 400 |
| `gate67802` | `u_fabric/u_dsram/u_array/macro_q[0][10]` | I,I0 | 0.9215 | yes | Metal3 | 525.40 | 400 |
| `gate67802` | `u_fabric/u_dsram/u_array/macro_q[0][10]` | I,I0 | 0.9215 | yes | Metal4 | 525.40 | 400 |
| `gate67802` | `u_fabric/u_dsram/u_array/macro_q[0][10]` | I,I0 | 0.9215 | yes | Metal5 | 525.40 | 400 |
| `gate67804` | `u_fabric/u_dsram/u_array/macro_q[0][11]` | I,I0 | 0.9215 | yes | Metal3 | 467.34 | 400 |
| `gate67804` | `u_fabric/u_dsram/u_array/macro_q[0][11]` | I,I0 | 0.9215 | yes | Metal4 | 467.34 | 400 |
| `gate67804` | `u_fabric/u_dsram/u_array/macro_q[0][11]` | I,I0 | 0.9215 | yes | Metal5 | 467.34 | 400 |
| `gate67806` | `u_fabric/u_dsram/u_array/macro_q[0][12]` | I,I0 | 0.9215 | yes | Metal3 | 463.51 | 400 |
| `gate67806` | `u_fabric/u_dsram/u_array/macro_q[0][12]` | I,I0 | 0.9215 | yes | Metal4 | 463.51 | 400 |
| `gate67806` | `u_fabric/u_dsram/u_array/macro_q[0][12]` | I,I0 | 0.9215 | yes | Metal5 | 463.51 | 400 |
| `gate67808` | `u_fabric/u_dsram/u_array/macro_q[0][13]` | I,I0 | 0.9215 | yes | Metal4 | 428.18 | 400 |
| `gate67808` | `u_fabric/u_dsram/u_array/macro_q[0][13]` | I,I0 | 0.9215 | yes | Metal5 | 428.18 | 400 |
| `gate67810` | `u_fabric/u_dsram/u_array/macro_q[0][14]` | I,I0 | 0.9215 | yes | Metal3 | 459.86 | 400 |
| `gate67810` | `u_fabric/u_dsram/u_array/macro_q[0][14]` | I,I0 | 0.9215 | yes | Metal4 | 459.86 | 400 |
| `gate67810` | `u_fabric/u_dsram/u_array/macro_q[0][14]` | I,I0 | 0.9215 | yes | Metal5 | 459.86 | 400 |
| `gate67812` | `u_fabric/u_dsram/u_array/macro_q[0][15]` | I,I0 | 0.9215 | yes | Metal3 | 449.61 | 400 |
| `gate67812` | `u_fabric/u_dsram/u_array/macro_q[0][15]` | I,I0 | 0.9215 | yes | Metal4 | 449.61 | 400 |
| `gate67812` | `u_fabric/u_dsram/u_array/macro_q[0][15]` | I,I0 | 0.9215 | yes | Metal5 | 449.61 | 400 |
| `gate67946` | `u_fabric/u_dsram/u_array/macro_q[3][7]` | I,I3 | 0.9215 | yes | Metal5 | 403.43 | 400 |
| `gate69142` | `u_fabric/net2107` | A1,I,I0,Z | 2.5195 | yes | Metal3 | 458.04 | 400 |
| `gate69142` | `u_fabric/net2107` | A1,I,I0,Z | 2.5195 | yes | Metal4 | 500.03 | 400 |
| `gate69142` | `u_fabric/net2107` | A1,I,I0,Z | 2.5195 | yes | Metal5 | 737.30 | 400 |
| `gate69147` | `u_fabric/net2117` | I,I0,Z | 0.5235 | yes | Metal2 | 835.37 | 400 |
| `gate69147` | `u_fabric/net2117` | I,I0,Z | 0.5235 | yes | Metal3 | 2020.37 | 400 |
| `gate69147` | `u_fabric/net2117` | I,I0,Z | 0.5235 | yes | Metal4 | 2109.34 | 400 |
| `gate69147` | `u_fabric/net2117` | I,I0,Z | 0.5235 | yes | Metal5 | 2109.34 | 400 |
| `gate69150` | `u_fabric/net2123` | I,I0,Z | 0.5235 | yes | Metal2 | 837.13 | 400 |
| `gate69150` | `u_fabric/net2123` | I,I0,Z | 0.5235 | yes | Metal3 | 1612.75 | 400 |
| `gate69150` | `u_fabric/net2123` | I,I0,Z | 0.5235 | yes | Metal4 | 1749.94 | 400 |
| `gate69150` | `u_fabric/net2123` | I,I0,Z | 0.5235 | yes | Metal5 | 2391.27 | 400 |
| `gate69151` | `u_fabric/net2125` | I,I0,Z | 0.5235 | yes | Metal2 | 817.85 | 400 |
| `gate69151` | `u_fabric/net2125` | I,I0,Z | 0.5235 | yes | Metal3 | 1957.73 | 400 |
| `gate69151` | `u_fabric/net2125` | I,I0,Z | 0.5235 | yes | Metal4 | 2079.35 | 400 |
| `gate69151` | `u_fabric/net2125` | I,I0,Z | 0.5235 | yes | Metal5 | 2110.31 | 400 |
| `gate69153` | `u_fabric/net2083` | I,I0,Z | 0.5235 | yes | Metal2 | 937.19 | 400 |
| `gate69153` | `u_fabric/net2083` | I,I0,Z | 0.5235 | yes | Metal3 | 2057.65 | 400 |
| `gate69153` | `u_fabric/net2083` | I,I0,Z | 0.5235 | yes | Metal4 | 2163.39 | 400 |
| `gate69153` | `u_fabric/net2083` | I,I0,Z | 0.5235 | yes | Metal5 | 2229.55 | 400 |
| `gate69212` | `u_fabric/net2121` | I,I0,Z | 0.5235 | yes | Metal2 | 856.38 | 400 |
| `gate69212` | `u_fabric/net2121` | I,I0,Z | 0.5235 | yes | Metal3 | 1687.96 | 400 |
| `gate69212` | `u_fabric/net2121` | I,I0,Z | 0.5235 | yes | Metal4 | 1789.88 | 400 |
| `gate69212` | `u_fabric/net2121` | I,I0,Z | 0.5235 | yes | Metal5 | 2374.26 | 400 |
| `gate69284` | `u_fabric/net2068` | I0,Z | 0.5235 | yes | Metal2 | 751.29 | 400 |
| `gate69284` | `u_fabric/net2068` | I0,Z | 0.5235 | yes | Metal3 | 1910.73 | 400 |
| `gate69284` | `u_fabric/net2068` | I0,Z | 0.5235 | yes | Metal4 | 1995.68 | 400 |
| `gate69284` | `u_fabric/net2068` | I0,Z | 0.5235 | yes | Metal5 | 1995.68 | 400 |
| `gate69809` | `u_fabric/net2135` | I,I0,Z | 0.5235 | yes | Metal2 | 897.02 | 400 |
| `gate69809` | `u_fabric/net2135` | I,I0,Z | 0.5235 | yes | Metal3 | 2070.71 | 400 |
| `gate69809` | `u_fabric/net2135` | I,I0,Z | 0.5235 | yes | Metal4 | 2138.59 | 400 |
| `gate69809` | `u_fabric/net2135` | I,I0,Z | 0.5235 | yes | Metal5 | 2149.79 | 400 |
| `gate69828` | `u_fabric/_003_` | A2,ZN | 1.0570 | yes | Metal3 | 666.51 | 400 |
| `gate69828` | `u_fabric/_003_` | A2,ZN | 1.0570 | yes | Metal4 | 671.05 | 400 |
| `gate69828` | `u_fabric/_003_` | A2,ZN | 1.0570 | yes | Metal5 | 939.55 | 400 |
| `gate70127` | `u_fabric/delaynet_14_clk_i` | I,Z | 1.6800 | yes | Metal5 | 505.78 | 400 |
| `gate70139` | `u_fabric/u_dsram/u_array/macro_q[3][23]` | I,I3 | 0.9215 | yes | Metal3 | 485.06 | 400 |
| `gate70139` | `u_fabric/u_dsram/u_array/macro_q[3][23]` | I,I3 | 0.9215 | yes | Metal4 | 485.06 | 400 |
| `gate70139` | `u_fabric/u_dsram/u_array/macro_q[3][23]` | I,I3 | 0.9215 | yes | Metal5 | 485.06 | 400 |
| `gate70202` | `u_fabric/u_dsram/u_array/macro_q[3][28]` | I,I3 | 0.9215 | yes | Metal3 | 511.90 | 400 |
| `gate70202` | `u_fabric/u_dsram/u_array/macro_q[3][28]` | I,I3 | 0.9215 | yes | Metal4 | 511.90 | 400 |
| `gate70202` | `u_fabric/u_dsram/u_array/macro_q[3][28]` | I,I3 | 0.9215 | yes | Metal5 | 511.90 | 400 |
| `gate70414` | `u_fabric/u_dsram/u_array/macro_q[3][15]` | I,I3 | 0.9215 | yes | Metal3 | 409.10 | 400 |
| `gate70414` | `u_fabric/u_dsram/u_array/macro_q[3][15]` | I,I3 | 0.9215 | yes | Metal4 | 409.87 | 400 |
| `gate70414` | `u_fabric/u_dsram/u_array/macro_q[3][15]` | I,I3 | 0.9215 | yes | Metal5 | 413.55 | 400 |
| `gate70493` | `u_fabric/u_dsram/u_array/macro_q[3][14]` | I,I3 | 0.9215 | yes | Metal3 | 404.81 | 400 |
| `gate70493` | `u_fabric/u_dsram/u_array/macro_q[3][14]` | I,I3 | 0.9215 | yes | Metal4 | 404.81 | 400 |
| `gate70493` | `u_fabric/u_dsram/u_array/macro_q[3][14]` | I,I3 | 0.9215 | yes | Metal5 | 404.81 | 400 |
| `gate70537` | `u_fabric/u_dsram/u_array/macro_q[3][22]` | I,I3 | 0.9215 | yes | Metal3 | 544.75 | 400 |
| `gate70537` | `u_fabric/u_dsram/u_array/macro_q[3][22]` | I,I3 | 0.9215 | yes | Metal4 | 551.58 | 400 |
| `gate70537` | `u_fabric/u_dsram/u_array/macro_q[3][22]` | I,I3 | 0.9215 | yes | Metal5 | 576.01 | 400 |
| `gate70546` | `u_fabric/u_dsram/u_array/macro_q[3][17]` | I,I3 | 0.9215 | yes | Metal3 | 612.00 | 400 |
| `gate70546` | `u_fabric/u_dsram/u_array/macro_q[3][17]` | I,I3 | 0.9215 | yes | Metal4 | 616.34 | 400 |
| `gate70546` | `u_fabric/u_dsram/u_array/macro_q[3][17]` | I,I3 | 0.9215 | yes | Metal5 | 616.34 | 400 |
| `gate70549` | `u_fabric/u_dsram/u_array/macro_q[3][24]` | I,I3 | 0.9215 | yes | Metal3 | 535.61 | 400 |
| `gate70549` | `u_fabric/u_dsram/u_array/macro_q[3][24]` | I,I3 | 0.9215 | yes | Metal4 | 541.73 | 400 |
| `gate70549` | `u_fabric/u_dsram/u_array/macro_q[3][24]` | I,I3 | 0.9215 | yes | Metal5 | 559.80 | 400 |
| `gate70557` | `u_fabric/u_dsram/u_array/macro_q[3][29]` | I,I3 | 0.9215 | yes | Metal4 | 403.51 | 400 |
| `gate70557` | `u_fabric/u_dsram/u_array/macro_q[3][29]` | I,I3 | 0.9215 | yes | Metal5 | 631.04 | 400 |
| `gate70802` | `u_fabric/u_dsram/u_array/macro_q[3][25]` | I,I3 | 0.9215 | yes | Metal3 | 494.51 | 400 |
| `gate70802` | `u_fabric/u_dsram/u_array/macro_q[3][25]` | I,I3 | 0.9215 | yes | Metal4 | 508.16 | 400 |
| `gate70802` | `u_fabric/u_dsram/u_array/macro_q[3][25]` | I,I3 | 0.9215 | yes | Metal5 | 572.64 | 400 |
| `gate70805` | `u_fabric/u_dsram/u_array/macro_q[3][21]` | I,I3 | 0.9215 | yes | Metal3 | 513.55 | 400 |
| `gate70805` | `u_fabric/u_dsram/u_array/macro_q[3][21]` | I,I3 | 0.9215 | yes | Metal4 | 524.73 | 400 |
| `gate70805` | `u_fabric/u_dsram/u_array/macro_q[3][21]` | I,I3 | 0.9215 | yes | Metal5 | 582.85 | 400 |
| `gate70806` | `u_fabric/u_dsram/u_array/macro_q[3][6]` | I,I3 | 0.9215 | yes | Metal5 | 406.09 | 400 |
| `gate71037` | `u_fabric/u_dsram/u_array/macro_q[3][13]` | I,I3 | 0.9215 | yes | Metal3 | 486.51 | 400 |
| `gate71037` | `u_fabric/u_dsram/u_array/macro_q[3][13]` | I,I3 | 0.9215 | yes | Metal4 | 494.19 | 400 |
| `gate71037` | `u_fabric/u_dsram/u_array/macro_q[3][13]` | I,I3 | 0.9215 | yes | Metal5 | 538.73 | 400 |
| `gate71049` | `u_fabric/u_dsram/u_array/macro_q[3][20]` | I,I3 | 0.9215 | yes | Metal3 | 570.15 | 400 |
| `gate71049` | `u_fabric/u_dsram/u_array/macro_q[3][20]` | I,I3 | 0.9215 | yes | Metal4 | 570.15 | 400 |
| `gate71049` | `u_fabric/u_dsram/u_array/macro_q[3][20]` | I,I3 | 0.9215 | yes | Metal5 | 570.15 | 400 |
| `gate71055` | `u_fabric/u_dsram/u_array/macro_q[3][27]` | I,I3 | 0.9215 | yes | Metal3 | 417.78 | 400 |
| `gate71055` | `u_fabric/u_dsram/u_array/macro_q[3][27]` | I,I3 | 0.9215 | yes | Metal4 | 424.84 | 400 |
| `gate71055` | `u_fabric/u_dsram/u_array/macro_q[3][27]` | I,I3 | 0.9215 | yes | Metal5 | 585.33 | 400 |
| `gate71071` | `u_fabric/u_dsram/u_array/macro_q[3][30]` | I,I3 | 0.9215 | yes | Metal5 | 565.77 | 400 |
| `gate71178` | `u_fabric/u_dsram/u_array/macro_q[3][5]` | I,I3 | 0.9215 | yes | Metal5 | 462.14 | 400 |
| `gate71766` | `u_fabric/u_dsram/u_array/macro_q[3][31]` | I,I3 | 0.9215 | yes | Metal3 | 520.85 | 400 |
| `gate71766` | `u_fabric/u_dsram/u_array/macro_q[3][31]` | I,I3 | 0.9215 | yes | Metal4 | 523.19 | 400 |
| `gate71766` | `u_fabric/u_dsram/u_array/macro_q[3][31]` | I,I3 | 0.9215 | yes | Metal5 | 550.94 | 400 |
| `gate72061` | `u_fabric/u_dsram/u_array/macro_q[0][1]` | I,I0 | 0.9215 | yes | Metal3 | 562.59 | 400 |
| `gate72061` | `u_fabric/u_dsram/u_array/macro_q[0][1]` | I,I0 | 0.9215 | yes | Metal4 | 566.17 | 400 |
| `gate72061` | `u_fabric/u_dsram/u_array/macro_q[0][1]` | I,I0 | 0.9215 | yes | Metal5 | 566.17 | 400 |
| `gate75594` | `u_fabric/timer_rdata[6]` | A1,I,Q | 0.5200 | yes | Metal4 | 445.31 | 400 |
| `gate75594` | `u_fabric/timer_rdata[6]` | A1,I,Q | 0.5200 | yes | Metal5 | 445.31 | 400 |
| `gate75595` | `u_fabric/timer_rdata[3]` | A1,I,Q | 0.5200 | yes | Metal4 | 431.50 | 400 |
| `gate75595` | `u_fabric/timer_rdata[3]` | A1,I,Q | 0.5200 | yes | Metal5 | 477.84 | 400 |
| `gate76165` | `u_fabric/timer_rdata[7]` | A1,I,Q | 0.5200 | yes | Metal4 | 469.44 | 400 |
| `gate76165` | `u_fabric/timer_rdata[7]` | A1,I,Q | 0.5200 | yes | Metal5 | 469.44 | 400 |
| `gate76264` | `u_fabric/timer_rdata[4]` | A1,I,Q | 0.5200 | yes | Metal4 | 474.40 | 400 |
| `gate76264` | `u_fabric/timer_rdata[4]` | A1,I,Q | 0.5200 | yes | Metal5 | 498.94 | 400 |
| `gate102494` | `u_fabric/net2069` | I0,Z | 2.0940 | yes | Metal3 | 488.62 | 400 |
| `gate102494` | `u_fabric/net2069` | I0,Z | 2.0940 | yes | Metal4 | 505.25 | 400 |
| `gate102494` | `u_fabric/net2069` | I0,Z | 2.0940 | yes | Metal5 | 505.25 | 400 |
| `gate105172` | `u_fabric/net2110` | I,I0,Z | 2.0940 | yes | Metal3 | 496.99 | 400 |
| `gate105172` | `u_fabric/net2110` | I,I0,Z | 2.0940 | yes | Metal4 | 513.37 | 400 |
| `gate105172` | `u_fabric/net2110` | I,I0,Z | 2.0940 | yes | Metal5 | 513.37 | 400 |
| `gate105173` | `u_fabric/net2109` | I0,Z | 2.0940 | yes | Metal3 | 479.10 | 400 |
| `gate105173` | `u_fabric/net2109` | I0,Z | 2.0940 | yes | Metal4 | 485.88 | 400 |
| `gate105173` | `u_fabric/net2109` | I0,Z | 2.0940 | yes | Metal5 | 528.92 | 400 |
| `gate106255` | `u_fabric/net2089` | I0,Z | 2.0940 | yes | Metal3 | 489.33 | 400 |
| `gate106255` | `u_fabric/net2089` | I0,Z | 2.0940 | yes | Metal4 | 490.72 | 400 |
| `gate106255` | `u_fabric/net2089` | I0,Z | 2.0940 | yes | Metal5 | 490.72 | 400 |
| `gate106492` | `u_fabric/net2112` | I0,Z | 2.0940 | yes | Metal3 | 469.98 | 400 |
| `gate106492` | `u_fabric/net2112` | I0,Z | 2.0940 | yes | Metal4 | 502.09 | 400 |
| `gate106492` | `u_fabric/net2112` | I0,Z | 2.0940 | yes | Metal5 | 502.09 | 400 |
| `gate108913` | `u_fabric/net2118` | I,I0,Z | 2.0940 | yes | Metal5 | 656.60 | 400 |
| `gate111049` | `u_fabric/net2122` | I,I0,Z | 2.0940 | yes | Metal5 | 612.59 | 400 |
| `gate111354` | `u_fabric/net2124` | I,I0,Z | 2.0940 | yes | Metal5 | 642.39 | 400 |
| `gate111956` | `u_fabric/net2126` | I,I0,Z | 1.9450 | yes | Metal5 | 662.18 | 400 |
| `gate112930` | `u_fabric/net2084` | A1,I,I0,Z | 2.5195 | yes | Metal3 | 413.83 | 400 |
| `gate112930` | `u_fabric/net2084` | A1,I,I0,Z | 2.5195 | yes | Metal4 | 421.06 | 400 |
| `gate112930` | `u_fabric/net2084` | A1,I,I0,Z | 2.5195 | yes | Metal5 | 421.06 | 400 |
| `gate113676` | `u_fabric/net2136` | A1,I,I0,Z | 2.5195 | yes | Metal5 | 507.71 | 400 |
| `gate113680` | `u_fabric/net2067` | I0,Z | 2.0940 | yes | Metal3 | 495.75 | 400 |
| `gate113680` | `u_fabric/net2067` | I0,Z | 2.0940 | yes | Metal4 | 500.43 | 400 |
| `gate113680` | `u_fabric/net2067` | I0,Z | 2.0940 | yes | Metal5 | 500.43 | 400 |
| `gate114257` | `u_fabric/net2098` | I0,Z | 2.0940 | yes | Metal3 | 466.45 | 400 |
| `gate114257` | `u_fabric/net2098` | I0,Z | 2.0940 | yes | Metal4 | 482.71 | 400 |
| `gate114257` | `u_fabric/net2098` | I0,Z | 2.0940 | yes | Metal5 | 487.62 | 400 |
| `gate114933` | `u_fabric/net2100` | I0,Z | 2.0940 | yes | Metal3 | 465.61 | 400 |
| `gate114933` | `u_fabric/net2100` | I0,Z | 2.0940 | yes | Metal4 | 496.57 | 400 |
| `gate114933` | `u_fabric/net2100` | I0,Z | 2.0940 | yes | Metal5 | 496.57 | 400 |
| `gate115372` | `u_fabric/net2080` | I,I0,Z | 2.0940 | yes | Metal5 | 573.38 | 400 |
| `gate115958` | `u_fabric/net2094` | I,I0,Z | 2.0940 | yes | Metal3 | 462.07 | 400 |
| `gate115958` | `u_fabric/net2094` | I,I0,Z | 2.0940 | yes | Metal4 | 464.74 | 400 |
| `gate115958` | `u_fabric/net2094` | I,I0,Z | 2.0940 | yes | Metal5 | 525.88 | 400 |
| `gate116092` | `u_fabric/net2092` | A1,I,I0,Z | 2.5195 | yes | Metal5 | 443.78 | 400 |
| `gate116534` | `u_fabric/net2137` | I,I0,Z | 2.0940 | yes | Metal3 | 431.29 | 400 |
| `gate116534` | `u_fabric/net2137` | I,I0,Z | 2.0940 | yes | Metal4 | 453.93 | 400 |
| `gate116534` | `u_fabric/net2137` | I,I0,Z | 2.0940 | yes | Metal5 | 513.93 | 400 |
| `gate117032` | `u_fabric/net2082` | I,I0,Z | 2.0940 | yes | Metal5 | 596.75 | 400 |
| `gate117182` | `u_fabric/net2075` | I,I0,Z | 2.0940 | yes | Metal5 | 542.35 | 400 |
| `gate117517` | `u_fabric/net2088` | I,I0,Z | 2.0940 | yes | Metal3 | 404.98 | 400 |
| `gate117517` | `u_fabric/net2088` | I,I0,Z | 2.0940 | yes | Metal4 | 411.96 | 400 |
| `gate117517` | `u_fabric/net2088` | I,I0,Z | 2.0940 | yes | Metal5 | 542.42 | 400 |
| `gate117969` | `u_fabric/net2078` | I0,Z | 2.0940 | yes | Metal3 | 474.43 | 400 |
| `gate117969` | `u_fabric/net2078` | I0,Z | 2.0940 | yes | Metal4 | 487.04 | 400 |
| `gate117969` | `u_fabric/net2078` | I0,Z | 2.0940 | yes | Metal5 | 487.04 | 400 |
| `gate118370` | `u_fabric/net2072` | I0,Z | 2.0940 | yes | Metal3 | 487.14 | 400 |
| `gate118370` | `u_fabric/net2072` | I0,Z | 2.0940 | yes | Metal4 | 488.22 | 400 |
| `gate118370` | `u_fabric/net2072` | I0,Z | 2.0940 | yes | Metal5 | 488.22 | 400 |
| `gate120053` | `u_fabric/net2095` | I,I0,Z | 2.0940 | yes | Metal5 | 542.87 | 400 |
| `gate120116` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][22]` | I,I3 | 0.9215 | yes | Metal3 | 514.91 | 400 |
| `gate120116` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][22]` | I,I3 | 0.9215 | yes | Metal4 | 539.03 | 400 |
| `gate120116` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][22]` | I,I3 | 0.9215 | yes | Metal5 | 698.95 | 400 |
| `gate120140` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][6]` | I,I0 | 0.9215 | yes | Metal3 | 568.23 | 400 |
| `gate120140` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][6]` | I,I0 | 0.9215 | yes | Metal4 | 570.66 | 400 |
| `gate120140` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][6]` | I,I0 | 0.9215 | yes | Metal5 | 589.58 | 400 |
| `gate120196` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][26]` | I,I3 | 0.9215 | yes | Metal5 | 451.35 | 400 |
| `gate120202` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][25]` | I,I3 | 0.9215 | yes | Metal3 | 407.00 | 400 |
| `gate120202` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][25]` | I,I3 | 0.9215 | yes | Metal4 | 423.64 | 400 |
| `gate120202` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][25]` | I,I3 | 0.9215 | yes | Metal5 | 633.79 | 400 |
| `gate120302` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][30]` | I,I3 | 0.9215 | yes | Metal3 | 523.44 | 400 |
| `gate120302` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][30]` | I,I3 | 0.9215 | yes | Metal4 | 531.25 | 400 |
| `gate120302` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][30]` | I,I3 | 0.9215 | yes | Metal5 | 568.57 | 400 |
| `gate120394` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][21]` | I,I3 | 0.9215 | yes | Metal3 | 455.11 | 400 |
| `gate120394` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][21]` | I,I3 | 0.9215 | yes | Metal4 | 469.71 | 400 |
| `gate120394` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][21]` | I,I3 | 0.9215 | yes | Metal5 | 605.68 | 400 |
| `gate120402` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[1][6]` | I,I1 | 0.9215 | yes | Metal5 | 422.01 | 400 |
| `gate120529` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][13]` | I,I0 | 0.9215 | yes | Metal3 | 400.90 | 400 |
| `gate120529` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][13]` | I,I0 | 0.9215 | yes | Metal4 | 400.90 | 400 |
| `gate120529` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][13]` | I,I0 | 0.9215 | yes | Metal5 | 400.90 | 400 |
| `gate120542` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][18]` | I,I3 | 0.9215 | yes | Metal3 | 511.95 | 400 |
| `gate120542` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][18]` | I,I3 | 0.9215 | yes | Metal4 | 512.40 | 400 |
| `gate120542` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][18]` | I,I3 | 0.9215 | yes | Metal5 | 512.40 | 400 |
| `gate120592` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][3]` | I,I0 | 0.9215 | yes | Metal3 | 537.13 | 400 |
| `gate120592` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][3]` | I,I0 | 0.9215 | yes | Metal4 | 539.70 | 400 |
| `gate120592` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][3]` | I,I0 | 0.9215 | yes | Metal5 | 539.70 | 400 |
| `gate120593` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][16]` | I,I3 | 0.9215 | yes | Metal3 | 549.16 | 400 |
| `gate120593` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][16]` | I,I3 | 0.9215 | yes | Metal4 | 556.40 | 400 |
| `gate120593` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][16]` | I,I3 | 0.9215 | yes | Metal5 | 556.40 | 400 |
| `gate120604` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][4]` | I,I0 | 0.9215 | yes | Metal3 | 545.38 | 400 |
| `gate120604` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][4]` | I,I0 | 0.9215 | yes | Metal4 | 546.51 | 400 |
| `gate120604` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][4]` | I,I0 | 0.9215 | yes | Metal5 | 546.51 | 400 |
| `gate120666` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][15]` | I,I3 | 0.9215 | yes | Metal3 | 406.00 | 400 |
| `gate120666` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][15]` | I,I3 | 0.9215 | yes | Metal4 | 411.98 | 400 |
| `gate120666` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][15]` | I,I3 | 0.9215 | yes | Metal5 | 472.08 | 400 |
| `gate120803` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][15]` | I,I0 | 0.9215 | yes | Metal3 | 445.39 | 400 |
| `gate120803` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][15]` | I,I0 | 0.9215 | yes | Metal4 | 445.39 | 400 |
| `gate120803` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][15]` | I,I0 | 0.9215 | yes | Metal5 | 445.39 | 400 |
| `gate120807` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][29]` | I,I3 | 0.9215 | yes | Metal5 | 626.72 | 400 |
| `gate120814` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][11]` | I,I0 | 0.9215 | yes | Metal3 | 485.95 | 400 |
| `gate120814` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][11]` | I,I0 | 0.9215 | yes | Metal4 | 485.95 | 400 |
| `gate120814` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][11]` | I,I0 | 0.9215 | yes | Metal5 | 485.95 | 400 |
| `gate120827` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][8]` | I,I0 | 0.9215 | yes | Metal3 | 554.54 | 400 |
| `gate120827` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][8]` | I,I0 | 0.9215 | yes | Metal4 | 554.54 | 400 |
| `gate120827` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][8]` | I,I0 | 0.9215 | yes | Metal5 | 554.54 | 400 |
| `gate120915` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][23]` | I,I3 | 0.9215 | yes | Metal3 | 530.64 | 400 |
| `gate120915` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][23]` | I,I3 | 0.9215 | yes | Metal4 | 533.78 | 400 |
| `gate120915` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][23]` | I,I3 | 0.9215 | yes | Metal5 | 563.24 | 400 |
| `gate120956` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][19]` | I,I3 | 0.9215 | yes | Metal3 | 554.45 | 400 |
| `gate120956` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][19]` | I,I3 | 0.9215 | yes | Metal4 | 559.85 | 400 |
| `gate120956` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][19]` | I,I3 | 0.9215 | yes | Metal5 | 559.85 | 400 |
| `gate120961` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][12]` | I,I3 | 0.9215 | yes | Metal5 | 405.66 | 400 |
| `gate121031` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][7]` | I,I0 | 0.9215 | yes | Metal3 | 544.03 | 400 |
| `gate121031` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][7]` | I,I0 | 0.9215 | yes | Metal4 | 544.67 | 400 |
| `gate121031` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][7]` | I,I0 | 0.9215 | yes | Metal5 | 544.67 | 400 |
| `gate121034` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][17]` | I,I3 | 0.9215 | yes | Metal3 | 580.55 | 400 |
| `gate121034` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][17]` | I,I3 | 0.9215 | yes | Metal4 | 580.55 | 400 |
| `gate121034` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][17]` | I,I3 | 0.9215 | yes | Metal5 | 580.55 | 400 |
| `gate121108` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][18]` | I,I0 | 0.9215 | yes | Metal5 | 407.52 | 400 |
| `gate121114` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][12]` | I,I0 | 0.9215 | yes | Metal3 | 474.23 | 400 |
| `gate121114` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][12]` | I,I0 | 0.9215 | yes | Metal4 | 474.23 | 400 |
| `gate121114` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][12]` | I,I0 | 0.9215 | yes | Metal5 | 474.23 | 400 |
| `gate121119` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][13]` | I,I3 | 0.9215 | yes | Metal3 | 467.22 | 400 |
| `gate121119` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][13]` | I,I3 | 0.9215 | yes | Metal4 | 473.43 | 400 |
| `gate121119` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][13]` | I,I3 | 0.9215 | yes | Metal5 | 473.43 | 400 |
| `gate121127` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][14]` | I,I3 | 0.9215 | yes | Metal3 | 400.56 | 400 |
| `gate121127` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][14]` | I,I3 | 0.9215 | yes | Metal4 | 401.68 | 400 |
| `gate121127` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][14]` | I,I3 | 0.9215 | yes | Metal5 | 412.05 | 400 |
| `gate121131` | `u_fabric/net2114` | A1,I,I0,Z | 2.5195 | yes | Metal5 | 463.47 | 400 |
| `gate121151` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][14]` | I,I0 | 0.9215 | yes | Metal3 | 456.85 | 400 |
| `gate121151` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][14]` | I,I0 | 0.9215 | yes | Metal4 | 456.85 | 400 |
| `gate121151` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][14]` | I,I0 | 0.9215 | yes | Metal5 | 456.85 | 400 |
| `gate121152` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][26]` | I0 | 0.9215 | yes | Metal3 | 449.68 | 400 |
| `gate121152` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][26]` | I0 | 0.9215 | yes | Metal4 | 458.47 | 400 |
| `gate121152` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][26]` | I0 | 0.9215 | yes | Metal5 | 458.47 | 400 |
| `gate121241` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][27]` | I,I3 | 0.9215 | yes | Metal3 | 507.95 | 400 |
| `gate121241` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][27]` | I,I3 | 0.9215 | yes | Metal4 | 507.95 | 400 |
| `gate121241` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][27]` | I,I3 | 0.9215 | yes | Metal5 | 507.95 | 400 |
| `gate121405` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][24]` | I,I3 | 0.9215 | yes | Metal3 | 489.85 | 400 |
| `gate121405` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][24]` | I,I3 | 0.9215 | yes | Metal4 | 489.85 | 400 |
| `gate121405` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][24]` | I,I3 | 0.9215 | yes | Metal5 | 489.85 | 400 |
| `gate121420` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][1]` | I,I0 | 0.9215 | yes | Metal3 | 523.08 | 400 |
| `gate121420` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][1]` | I,I0 | 0.9215 | yes | Metal4 | 523.08 | 400 |
| `gate121420` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][1]` | I,I0 | 0.9215 | yes | Metal5 | 523.08 | 400 |
| `gate121439` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][10]` | I,I0 | 0.9215 | yes | Metal3 | 474.13 | 400 |
| `gate121439` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][10]` | I,I0 | 0.9215 | yes | Metal4 | 474.13 | 400 |
| `gate121439` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][10]` | I,I0 | 0.9215 | yes | Metal5 | 474.13 | 400 |
| `gate121440` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][31]` | I,I0 | 0.9215 | yes | Metal3 | 545.04 | 400 |
| `gate121440` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][31]` | I,I0 | 0.9215 | yes | Metal4 | 545.04 | 400 |
| `gate121440` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][31]` | I,I0 | 0.9215 | yes | Metal5 | 545.04 | 400 |
| `gate121454` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][20]` | I,I3 | 0.9215 | yes | Metal3 | 467.29 | 400 |
| `gate121454` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][20]` | I,I3 | 0.9215 | yes | Metal4 | 467.29 | 400 |
| `gate121454` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][20]` | I,I3 | 0.9215 | yes | Metal5 | 467.29 | 400 |
| `gate121472` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][0]` | I,I0 | 0.9215 | yes | Metal3 | 529.06 | 400 |
| `gate121472` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][0]` | I,I0 | 0.9215 | yes | Metal4 | 529.06 | 400 |
| `gate121472` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][0]` | I,I0 | 0.9215 | yes | Metal5 | 529.06 | 400 |
| `gate121482` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][2]` | I,I0 | 0.9215 | yes | Metal3 | 523.03 | 400 |
| `gate121482` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][2]` | I,I0 | 0.9215 | yes | Metal4 | 523.49 | 400 |
| `gate121482` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][2]` | I,I0 | 0.9215 | yes | Metal5 | 523.49 | 400 |
| `gate121544` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][5]` | I,I0 | 0.9215 | yes | Metal3 | 501.17 | 400 |
| `gate121544` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][5]` | I,I0 | 0.9215 | yes | Metal4 | 501.17 | 400 |
| `gate121544` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][5]` | I,I0 | 0.9215 | yes | Metal5 | 501.17 | 400 |
| `gate121720` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][28]` | I,I3 | 0.9215 | yes | Metal3 | 510.85 | 400 |
| `gate121720` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][28]` | I,I3 | 0.9215 | yes | Metal4 | 510.85 | 400 |
| `gate121720` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][28]` | I,I3 | 0.9215 | yes | Metal5 | 510.85 | 400 |
| `gate121854` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][9]` | I,I0 | 0.9215 | yes | Metal3 | 480.99 | 400 |
| `gate121854` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][9]` | I,I0 | 0.9215 | yes | Metal4 | 480.99 | 400 |
| `gate121854` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][9]` | I,I0 | 0.9215 | yes | Metal5 | 480.99 | 400 |

<!-- END GENERATED ANTENNA GROUPS -->

Klt 0.10.14 reports each violating gate's Poly2 bounding box in raw GDS
database units. Each of the 122 entries matches one extracted net on all
reported layer areas, gate area, box and label set. Klt reads labels on
Metal1, Metal3 and Metal5 in this run. Metal2 SRAM pin labels help name the
routed net but fall outside that label-set comparison. The routed names now
allow comparison across streams. Gate IDs belong to individual runs.
[Klt gate manifest](soc_top.klt-erc-antenna.manifest.json)

All 122 violating gates reach contacted diffusion and exceed the limit on
Metal5. Of these, 100 also exceed a lower-layer limit. Each of the 5 Metal3
deck groups has a `klt erc` violation on the same routed net. No `klt erc` row
names one of the three Metal2 deck nets. The ratios in the two reports use the
different models listed above.

## Router repair

The route is `layout/place_and_route.json` with
`max_antenna_repair_iterations: 8` and `antenna_repair_ratio_margin: 88`
(#221). The [router metrics](../route/soc_top_route_metrics.json) report 54
violating nets and 55 pins after the first detailed route, then 11, 3, 5, 1, 0,
0, 1 and 0 violating nets after the eight repair passes, with 4,623 diodes in
all (6,213 at margin 90) and 0 violating nets and pins at the end. The
[router net list](soc_top.router-antenna.json) names every flagged net and pin
per pass. The margin lowers the limit the repair works to; it does not change
how the router weights diffusion (`ANTENNAGATEPLUSDIFF 15` in the tech LEF,
against the deck's 2 for thin oxide).

**Where the remaining components connect.** All 8 groups have supported names
on SRAM `macro_q` nets. Before repair pass 1, the router flagged I-SRAM
`macro_q[0][6]` and `macro_q[0][7]` on Metal3. Before pass 2 it flagged
`macro_q[0][3]` on the same layer. OpenROAD escapes the first index's brackets
(for example, `macro_q\[0\][6]`). The I0 connections on muxes `_50_`, `_49_`
and `_53_` in the [routed Verilog](../route/soc_top.v) confirm the three
matches. The final router check after pass 8 was clean.

- **Five Metal3 thin-gate groups** (ratios 412.82 to 549.72, limit 400) are
  credited 1.035 µm² of diffusion, the SRAM output pin alone. None reaches an
  antenna cell through Metal3. Four of the completed nets carry 1 to 7 cells,
  connected only through higher metal; I-SRAM `macro_q[0][26]` carries none.
- **Three Metal2 thick-gate groups** (ratios 477.46 to 481.49) have no antenna
  cell anywhere on the net and receive zero diffusion credit. These same three
  nets account for seven Metal2 markers at margins 85, 88, 90 and 92 with
  seed 1. At margin 90 with seed 2, the deck reports 16 Metal2 markers in
  seven groups, all on different nets from the seed-1 Metal2 groups.

**Comparison with the margin-90 route.** The Metal3 thin-gate findings fell
from 6 groups and 65 markers to 5 and 37. Four deck nets are common to both
streams (I-SRAM `macro_q[0][7]` and the three Metal2), 5 are cleared and 4 are
new: D-SRAM `macro_q[0][1]`, and I-SRAM `macro_q[0][3]`, `macro_q[0][6]` and
`macro_q[0][26]`. All four exceed the deck limit on Metal3. Of the four
retained nets, I-SRAM `macro_q[0][7]` rose from 449.484 to 549.720 on Metal3,
and D-SRAM `macro_q[2][7]` rose from 476.255 to 477.461 on Metal2. In `klt erc`, 6
gate nets are cleared and 7 are new (121 to 122 gates). Its violating levels
moved from 98 to 93 on Metal3, from 106 to 100 on Metal4 and from 121 to 122
on Metal5.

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
The repair checks provide the flagged nets and pins. The final check
provides counts only. When those counts are nonzero, the router record
uses `"nets": null` for the unavailable final listing.
After copying the published files, run `record_manifest.py` to refresh this
README's generated tables and the stage evidence.

```sh
layout/antenna/run_antenna.sh build/antenna \
    build/fleet-run/s00/files/build/fleet/run/openroad-logs/<invocation id>/stdout.log
python3 layout/antenna/record_manifest.py layout/out/antenna --update-docs
python3 -I layout/check_layout.py
```

The [published file list](../../antenna/evidence-files.json) includes the
GDS, reports, and logs of all four controls. The manifest and its validation
use that list. SRAM-internal antenna checking remains outside the scope of
this SoC record.
