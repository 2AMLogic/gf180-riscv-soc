# Antenna grading of the committed SoC route (#221)

Both antenna checks report violations on `layout/out/soc_top.gds`, SHA-256
`8679da7c80d6ca5676f8dace2cd2604481b86812b10d44eab8bf25d196e83af1`, the route
with eight antenna repair passes and `antenna_repair_ratio_margin: 90` on klt
0.10.14 (#221). The router's own check is clean on this stream; the deck's and
`klt erc`'s findings below are the open defects. The
[manifest](manifest.json) binds the reports, classification, the router's
flagged nets and four controls to this stream. The LVS and supply ERC records
cover the same GDS.

Raising the margin from 85 took the deck from 121 markers in 17 groups on the
previous stream (`dbbd6465…`, 2,925 diodes; its record is at commit `65d2188`)
to 72 in 9, while `klt erc` rose from 120 violating gates to 121. The
comparison is in the
[trial record](../antenna-trials/README.md#margin-90-graded-and-adopted-221).
Earlier streams: `5f311273…` (479 markers in 79 groups, record at commit
`bfeba46`), `36e46918…` (286 in 41, at commit `a037b3f`) and `7da170b8…`
(320 in 48, at commit `8b0b08f`).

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

The PDK deck reports **72 markers in 9 groups**.

| Association | Groups | Markers |
|---|---:|---:|
| Supported | 9 | 72 |
| Provisional | 0 | 0 |
| Unresolved | 0 | 0 |

Supported candidates name 9 distinct routed nets. klt reports 121 violating gates, of which 121 have supported net names. Observed overlap covers 6 klt gates. Overlap is unknown where no common identity is established.

| Rule | Groups | Markers |
|---|---:|---:|
| `ANT.16_i_ANT.4` | 6 | 65 |
| `ANT.16_ii_ANT.3` | 3 | 7 |

| Rule | Layer | Ratio | Limit | Gate (µm²) | Credited diffusion (µm²) | Perimeter (µm) | Markers | Candidate names | klt overlap |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| `ANT.16_i_ANT.4` | Metal3 | 575.71 | 400 | 0.420 | 1.035 | 2654.66 | 6 | `u_fabric/u_dsram/u_array/macro_q[0][5]` (supported) | observed |
| `ANT.16_i_ANT.4` | Metal3 | 555.78 | 400 | 0.420 | 1.035 | 2562.78 | 17 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][8]` (supported) | observed |
| `ANT.16_i_ANT.4` | Metal3 | 532.76 | 400 | 0.420 | 1.035 | 2456.62 | 7 | `u_fabric/u_dsram/u_array/macro_q[3][17]` (supported) | observed |
| `ANT.16_i_ANT.4` | Metal3 | 484.31 | 400 | 0.420 | 1.035 | 2233.22 | 10 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][12]` (supported) | observed |
| `ANT.16_i_ANT.4` | Metal3 | 449.48 | 400 | 0.420 | 1.035 | 2072.62 | 19 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][7]` (supported) | observed |
| `ANT.16_i_ANT.4` | Metal3 | 415.89 | 400 | 0.420 | 1.035 | 1917.70 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][4]` (supported) | observed |
| `ANT.16_ii_ANT.3` | Metal2 | 481.49 | 400 | 0.501 | 0.000 | 447.16 | 2 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[2][4]` (supported) | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 478.28 | 400 | 0.501 | 0.000 | 444.18 | 3 | `u_fabric/u_dsram/u_array/macro_q[1][18]` (supported) | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 476.26 | 400 | 0.501 | 0.000 | 442.30 | 2 | `u_fabric/u_dsram/u_array/macro_q[2][7]` (supported) | unknown |

The router's own check flagged 54 nets and 55 pins after route pass 0, 11 nets and 11 pins after route pass 1, 7 nets and 7 pins after route pass 2, 2 nets and 2 pins after route pass 3, 1 nets and 1 pins after route pass 4, 0 nets and 0 pins after route pass 5 to 7 (pass 0 is the first route, before any repair; pass k is the reroute after repair pass k), and 0 nets and 0 pins on the final route, with 6213 diodes inserted in all. The [router net list](soc_top.router-antenna.json) names each net and pin flagged for repair with the layer, the router's side-area ratio and the limit it exceeded.

klt erc reports **121 violating gates**. Each is an open defect under its model, which gives diffusion no credit. A gate whose net identity is not established is `unresolved`.

| Gate | Net | Pin labels | Gate (µm²) | Contacted diffusion | Layer | Ratio | Limit |
|---|---|---|---:|---|---|---:|---:|
| `gate140` | `u_fabric/net2105` | I,I0,I1,Z | 5.0860 | yes | Metal3 | 400.44 | 400 |
| `gate140` | `u_fabric/net2105` | I,I0,I1,Z | 5.0860 | yes | Metal4 | 417.80 | 400 |
| `gate140` | `u_fabric/net2105` | I,I0,I1,Z | 5.0860 | yes | Metal5 | 481.52 | 400 |
| `gate176` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal2 | 498.11 | 400 |
| `gate176` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal3 | 513.72 | 400 |
| `gate176` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal4 | 516.29 | 400 |
| `gate176` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal5 | 516.29 | 400 |
| `gate67305` | `u_fabric/u_dsram/u_array/macro_q[0][20]` | I,I0 | 0.9215 | yes | Metal3 | 401.25 | 400 |
| `gate67305` | `u_fabric/u_dsram/u_array/macro_q[0][20]` | I,I0 | 0.9215 | yes | Metal4 | 401.25 | 400 |
| `gate67305` | `u_fabric/u_dsram/u_array/macro_q[0][20]` | I,I0 | 0.9215 | yes | Metal5 | 401.25 | 400 |
| `gate67335` | `u_fabric/u_dsram/u_array/macro_q[0][26]` | I,I0 | 0.9215 | yes | Metal3 | 418.82 | 400 |
| `gate67335` | `u_fabric/u_dsram/u_array/macro_q[0][26]` | I,I0 | 0.9215 | yes | Metal4 | 418.82 | 400 |
| `gate67335` | `u_fabric/u_dsram/u_array/macro_q[0][26]` | I,I0 | 0.9215 | yes | Metal5 | 418.82 | 400 |
| `gate67350` | `u_fabric/u_dsram/u_array/macro_q[0][29]` | I,I0 | 0.9215 | yes | Metal3 | 411.08 | 400 |
| `gate67350` | `u_fabric/u_dsram/u_array/macro_q[0][29]` | I,I0 | 0.9215 | yes | Metal4 | 411.08 | 400 |
| `gate67350` | `u_fabric/u_dsram/u_array/macro_q[0][29]` | I,I0 | 0.9215 | yes | Metal5 | 411.08 | 400 |
| `gate67355` | `u_fabric/u_dsram/u_array/macro_q[0][30]` | I,I0 | 0.9215 | yes | Metal3 | 411.40 | 400 |
| `gate67355` | `u_fabric/u_dsram/u_array/macro_q[0][30]` | I,I0 | 0.9215 | yes | Metal4 | 411.85 | 400 |
| `gate67355` | `u_fabric/u_dsram/u_array/macro_q[0][30]` | I,I0 | 0.9215 | yes | Metal5 | 411.85 | 400 |
| `gate67582` | `u_fabric/u_dsram/u_array/macro_q[2][17]` | I,I2 | 0.9215 | yes | Metal3 | 418.34 | 400 |
| `gate67582` | `u_fabric/u_dsram/u_array/macro_q[2][17]` | I,I2 | 0.9215 | yes | Metal4 | 418.34 | 400 |
| `gate67582` | `u_fabric/u_dsram/u_array/macro_q[2][17]` | I,I2 | 0.9215 | yes | Metal5 | 418.34 | 400 |
| `gate67725` | `u_fabric/u_dsram/u_array/macro_q[3][17]` | I,I3 | 0.9215 | yes | Metal3 | 604.76 | 400 |
| `gate67725` | `u_fabric/u_dsram/u_array/macro_q[3][17]` | I,I3 | 0.9215 | yes | Metal4 | 606.70 | 400 |
| `gate67725` | `u_fabric/u_dsram/u_array/macro_q[3][17]` | I,I3 | 0.9215 | yes | Metal5 | 606.70 | 400 |
| `gate67738` | `u_fabric/u_dsram/u_array/macro_q[3][20]` | I,I3 | 0.9215 | yes | Metal3 | 527.35 | 400 |
| `gate67738` | `u_fabric/u_dsram/u_array/macro_q[3][20]` | I,I3 | 0.9215 | yes | Metal4 | 527.35 | 400 |
| `gate67738` | `u_fabric/u_dsram/u_array/macro_q[3][20]` | I,I3 | 0.9215 | yes | Metal5 | 527.35 | 400 |
| `gate67747` | `u_fabric/u_dsram/u_array/macro_q[3][22]` | I,I3 | 0.9215 | yes | Metal3 | 593.67 | 400 |
| `gate67747` | `u_fabric/u_dsram/u_array/macro_q[3][22]` | I,I3 | 0.9215 | yes | Metal4 | 593.67 | 400 |
| `gate67747` | `u_fabric/u_dsram/u_array/macro_q[3][22]` | I,I3 | 0.9215 | yes | Metal5 | 593.67 | 400 |
| `gate67784` | `u_fabric/u_dsram/u_array/macro_q[0][0]` | I,I0 | 0.9215 | yes | Metal3 | 573.11 | 400 |
| `gate67784` | `u_fabric/u_dsram/u_array/macro_q[0][0]` | I,I0 | 0.9215 | yes | Metal4 | 573.11 | 400 |
| `gate67784` | `u_fabric/u_dsram/u_array/macro_q[0][0]` | I,I0 | 0.9215 | yes | Metal5 | 573.11 | 400 |
| `gate67787` | `u_fabric/u_dsram/u_array/macro_q[0][1]` | I,I0 | 0.9215 | yes | Metal3 | 564.18 | 400 |
| `gate67787` | `u_fabric/u_dsram/u_array/macro_q[0][1]` | I,I0 | 0.9215 | yes | Metal4 | 570.05 | 400 |
| `gate67787` | `u_fabric/u_dsram/u_array/macro_q[0][1]` | I,I0 | 0.9215 | yes | Metal5 | 570.05 | 400 |
| `gate67789` | `u_fabric/u_dsram/u_array/macro_q[0][2]` | I,I0 | 0.9215 | yes | Metal3 | 519.99 | 400 |
| `gate67789` | `u_fabric/u_dsram/u_array/macro_q[0][2]` | I,I0 | 0.9215 | yes | Metal4 | 519.99 | 400 |
| `gate67789` | `u_fabric/u_dsram/u_array/macro_q[0][2]` | I,I0 | 0.9215 | yes | Metal5 | 519.99 | 400 |
| `gate67791` | `u_fabric/u_dsram/u_array/macro_q[0][3]` | I,I0 | 0.9215 | yes | Metal3 | 514.56 | 400 |
| `gate67791` | `u_fabric/u_dsram/u_array/macro_q[0][3]` | I,I0 | 0.9215 | yes | Metal4 | 514.56 | 400 |
| `gate67791` | `u_fabric/u_dsram/u_array/macro_q[0][3]` | I,I0 | 0.9215 | yes | Metal5 | 514.56 | 400 |
| `gate67793` | `u_fabric/u_dsram/u_array/macro_q[0][4]` | I,I0 | 0.9215 | yes | Metal3 | 507.82 | 400 |
| `gate67793` | `u_fabric/u_dsram/u_array/macro_q[0][4]` | I,I0 | 0.9215 | yes | Metal4 | 507.82 | 400 |
| `gate67793` | `u_fabric/u_dsram/u_array/macro_q[0][4]` | I,I0 | 0.9215 | yes | Metal5 | 507.82 | 400 |
| `gate67795` | `u_fabric/u_dsram/u_array/macro_q[0][5]` | I,I0 | 0.9215 | yes | Metal3 | 516.15 | 400 |
| `gate67795` | `u_fabric/u_dsram/u_array/macro_q[0][5]` | I,I0 | 0.9215 | yes | Metal4 | 528.69 | 400 |
| `gate67795` | `u_fabric/u_dsram/u_array/macro_q[0][5]` | I,I0 | 0.9215 | yes | Metal5 | 528.69 | 400 |
| `gate67797` | `u_fabric/u_dsram/u_array/macro_q[0][6]` | I,I0 | 0.9215 | yes | Metal3 | 566.62 | 400 |
| `gate67797` | `u_fabric/u_dsram/u_array/macro_q[0][6]` | I,I0 | 0.9215 | yes | Metal4 | 566.62 | 400 |
| `gate67797` | `u_fabric/u_dsram/u_array/macro_q[0][6]` | I,I0 | 0.9215 | yes | Metal5 | 566.62 | 400 |
| `gate67799` | `u_fabric/u_dsram/u_array/macro_q[0][7]` | I,I0 | 0.9215 | yes | Metal3 | 593.22 | 400 |
| `gate67799` | `u_fabric/u_dsram/u_array/macro_q[0][7]` | I,I0 | 0.9215 | yes | Metal4 | 593.22 | 400 |
| `gate67799` | `u_fabric/u_dsram/u_array/macro_q[0][7]` | I,I0 | 0.9215 | yes | Metal5 | 593.22 | 400 |
| `gate67801` | `u_fabric/u_dsram/u_array/macro_q[0][8]` | I,I0 | 0.9215 | yes | Metal3 | 598.46 | 400 |
| `gate67801` | `u_fabric/u_dsram/u_array/macro_q[0][8]` | I,I0 | 0.9215 | yes | Metal4 | 598.46 | 400 |
| `gate67801` | `u_fabric/u_dsram/u_array/macro_q[0][8]` | I,I0 | 0.9215 | yes | Metal5 | 598.46 | 400 |
| `gate67803` | `u_fabric/u_dsram/u_array/macro_q[0][9]` | I,I0 | 0.9215 | yes | Metal3 | 479.65 | 400 |
| `gate67803` | `u_fabric/u_dsram/u_array/macro_q[0][9]` | I,I0 | 0.9215 | yes | Metal4 | 479.65 | 400 |
| `gate67803` | `u_fabric/u_dsram/u_array/macro_q[0][9]` | I,I0 | 0.9215 | yes | Metal5 | 479.65 | 400 |
| `gate67805` | `u_fabric/u_dsram/u_array/macro_q[0][10]` | I,I0 | 0.9215 | yes | Metal3 | 528.80 | 400 |
| `gate67805` | `u_fabric/u_dsram/u_array/macro_q[0][10]` | I,I0 | 0.9215 | yes | Metal4 | 528.80 | 400 |
| `gate67805` | `u_fabric/u_dsram/u_array/macro_q[0][10]` | I,I0 | 0.9215 | yes | Metal5 | 528.80 | 400 |
| `gate67807` | `u_fabric/u_dsram/u_array/macro_q[0][11]` | I,I0 | 0.9215 | yes | Metal3 | 468.32 | 400 |
| `gate67807` | `u_fabric/u_dsram/u_array/macro_q[0][11]` | I,I0 | 0.9215 | yes | Metal4 | 468.32 | 400 |
| `gate67807` | `u_fabric/u_dsram/u_array/macro_q[0][11]` | I,I0 | 0.9215 | yes | Metal5 | 468.32 | 400 |
| `gate67809` | `u_fabric/u_dsram/u_array/macro_q[0][12]` | I,I0 | 0.9215 | yes | Metal3 | 463.26 | 400 |
| `gate67809` | `u_fabric/u_dsram/u_array/macro_q[0][12]` | I,I0 | 0.9215 | yes | Metal4 | 463.26 | 400 |
| `gate67809` | `u_fabric/u_dsram/u_array/macro_q[0][12]` | I,I0 | 0.9215 | yes | Metal5 | 463.26 | 400 |
| `gate67813` | `u_fabric/u_dsram/u_array/macro_q[0][14]` | I,I0 | 0.9215 | yes | Metal3 | 461.79 | 400 |
| `gate67813` | `u_fabric/u_dsram/u_array/macro_q[0][14]` | I,I0 | 0.9215 | yes | Metal4 | 461.79 | 400 |
| `gate67813` | `u_fabric/u_dsram/u_array/macro_q[0][14]` | I,I0 | 0.9215 | yes | Metal5 | 461.79 | 400 |
| `gate67815` | `u_fabric/u_dsram/u_array/macro_q[0][15]` | I,I0 | 0.9215 | yes | Metal3 | 455.09 | 400 |
| `gate67815` | `u_fabric/u_dsram/u_array/macro_q[0][15]` | I,I0 | 0.9215 | yes | Metal4 | 455.09 | 400 |
| `gate67815` | `u_fabric/u_dsram/u_array/macro_q[0][15]` | I,I0 | 0.9215 | yes | Metal5 | 455.09 | 400 |
| `gate69150` | `u_fabric/net2107` | A1,I,I0,Z | 2.5195 | yes | Metal3 | 532.84 | 400 |
| `gate69150` | `u_fabric/net2107` | A1,I,I0,Z | 2.5195 | yes | Metal4 | 567.69 | 400 |
| `gate69150` | `u_fabric/net2107` | A1,I,I0,Z | 2.5195 | yes | Metal5 | 707.96 | 400 |
| `gate69155` | `u_fabric/net2117` | I,I0,Z | 0.5235 | yes | Metal2 | 843.77 | 400 |
| `gate69155` | `u_fabric/net2117` | I,I0,Z | 0.5235 | yes | Metal3 | 1645.58 | 400 |
| `gate69155` | `u_fabric/net2117` | I,I0,Z | 0.5235 | yes | Metal4 | 1734.21 | 400 |
| `gate69155` | `u_fabric/net2117` | I,I0,Z | 0.5235 | yes | Metal5 | 2337.05 | 400 |
| `gate69158` | `u_fabric/net2125` | I,I0,Z | 0.5235 | yes | Metal2 | 883.44 | 400 |
| `gate69158` | `u_fabric/net2125` | I,I0,Z | 0.5235 | yes | Metal3 | 2043.22 | 400 |
| `gate69158` | `u_fabric/net2125` | I,I0,Z | 0.5235 | yes | Metal4 | 2086.07 | 400 |
| `gate69158` | `u_fabric/net2125` | I,I0,Z | 0.5235 | yes | Metal5 | 2086.07 | 400 |
| `gate69284` | `u_fabric/net2083` | I,I0,Z | 0.5235 | yes | Metal2 | 918.10 | 400 |
| `gate69284` | `u_fabric/net2083` | I,I0,Z | 0.5235 | yes | Metal3 | 2055.43 | 400 |
| `gate69284` | `u_fabric/net2083` | I,I0,Z | 0.5235 | yes | Metal4 | 2124.04 | 400 |
| `gate69284` | `u_fabric/net2083` | I,I0,Z | 0.5235 | yes | Metal5 | 2166.30 | 400 |
| `gate69808` | `u_fabric/net2135` | I,I0,Z | 0.5235 | yes | Metal2 | 727.14 | 400 |
| `gate69808` | `u_fabric/net2135` | I,I0,Z | 0.5235 | yes | Metal3 | 1476.43 | 400 |
| `gate69808` | `u_fabric/net2135` | I,I0,Z | 0.5235 | yes | Metal4 | 1602.97 | 400 |
| `gate69808` | `u_fabric/net2135` | I,I0,Z | 0.5235 | yes | Metal5 | 2279.51 | 400 |
| `gate69809` | `u_fabric/net2123` | I,I0,Z | 0.5235 | yes | Metal2 | 894.26 | 400 |
| `gate69809` | `u_fabric/net2123` | I,I0,Z | 0.5235 | yes | Metal3 | 2066.81 | 400 |
| `gate69809` | `u_fabric/net2123` | I,I0,Z | 0.5235 | yes | Metal4 | 2155.08 | 400 |
| `gate69809` | `u_fabric/net2123` | I,I0,Z | 0.5235 | yes | Metal5 | 2155.08 | 400 |
| `gate69814` | `u_fabric/net2068` | I,I0,Z | 0.5235 | yes | Metal2 | 696.43 | 400 |
| `gate69814` | `u_fabric/net2068` | I,I0,Z | 0.5235 | yes | Metal3 | 1449.73 | 400 |
| `gate69814` | `u_fabric/net2068` | I,I0,Z | 0.5235 | yes | Metal4 | 1579.96 | 400 |
| `gate69814` | `u_fabric/net2068` | I,I0,Z | 0.5235 | yes | Metal5 | 2220.35 | 400 |
| `gate69829` | `u_fabric/_003_` | A2,ZN | 1.0570 | yes | Metal3 | 669.40 | 400 |
| `gate69829` | `u_fabric/_003_` | A2,ZN | 1.0570 | yes | Metal4 | 673.85 | 400 |
| `gate69829` | `u_fabric/_003_` | A2,ZN | 1.0570 | yes | Metal5 | 940.86 | 400 |
| `gate69854` | `u_fabric/net2121` | I,I0,Z | 0.5235 | yes | Metal2 | 884.01 | 400 |
| `gate69854` | `u_fabric/net2121` | I,I0,Z | 0.5235 | yes | Metal3 | 1690.07 | 400 |
| `gate69854` | `u_fabric/net2121` | I,I0,Z | 0.5235 | yes | Metal4 | 1765.21 | 400 |
| `gate69854` | `u_fabric/net2121` | I,I0,Z | 0.5235 | yes | Metal5 | 2410.68 | 400 |
| `gate70133` | `u_fabric/delaynet_14_clk_i` | I,Z | 1.6800 | yes | Metal5 | 511.05 | 400 |
| `gate70141` | `u_fabric/u_dsram/u_array/macro_q[3][23]` | I,I3 | 0.9215 | yes | Metal3 | 484.24 | 400 |
| `gate70141` | `u_fabric/u_dsram/u_array/macro_q[3][23]` | I,I3 | 0.9215 | yes | Metal4 | 484.24 | 400 |
| `gate70141` | `u_fabric/u_dsram/u_array/macro_q[3][23]` | I,I3 | 0.9215 | yes | Metal5 | 484.24 | 400 |
| `gate70205` | `u_fabric/u_dsram/u_array/macro_q[3][28]` | I,I3 | 0.9215 | yes | Metal3 | 513.25 | 400 |
| `gate70205` | `u_fabric/u_dsram/u_array/macro_q[3][28]` | I,I3 | 0.9215 | yes | Metal4 | 513.25 | 400 |
| `gate70205` | `u_fabric/u_dsram/u_array/macro_q[3][28]` | I,I3 | 0.9215 | yes | Metal5 | 513.25 | 400 |
| `gate70451` | `u_fabric/u_dsram/u_array/macro_q[3][15]` | I,I3 | 0.9215 | yes | Metal3 | 410.04 | 400 |
| `gate70451` | `u_fabric/u_dsram/u_array/macro_q[3][15]` | I,I3 | 0.9215 | yes | Metal4 | 412.69 | 400 |
| `gate70451` | `u_fabric/u_dsram/u_array/macro_q[3][15]` | I,I3 | 0.9215 | yes | Metal5 | 412.69 | 400 |
| `gate70499` | `u_fabric/u_dsram/u_array/macro_q[3][14]` | I,I3 | 0.9215 | yes | Metal3 | 406.73 | 400 |
| `gate70499` | `u_fabric/u_dsram/u_array/macro_q[3][14]` | I,I3 | 0.9215 | yes | Metal4 | 406.73 | 400 |
| `gate70499` | `u_fabric/u_dsram/u_array/macro_q[3][14]` | I,I3 | 0.9215 | yes | Metal5 | 406.73 | 400 |
| `gate70559` | `u_fabric/u_dsram/u_array/macro_q[3][18]` | I,I3 | 0.9215 | yes | Metal3 | 553.96 | 400 |
| `gate70559` | `u_fabric/u_dsram/u_array/macro_q[3][18]` | I,I3 | 0.9215 | yes | Metal4 | 556.59 | 400 |
| `gate70559` | `u_fabric/u_dsram/u_array/macro_q[3][18]` | I,I3 | 0.9215 | yes | Metal5 | 556.59 | 400 |
| `gate70709` | `u_fabric/u_dsram/u_array/macro_q[3][16]` | I,I3 | 0.9215 | yes | Metal3 | 582.25 | 400 |
| `gate70709` | `u_fabric/u_dsram/u_array/macro_q[3][16]` | I,I3 | 0.9215 | yes | Metal4 | 582.25 | 400 |
| `gate70709` | `u_fabric/u_dsram/u_array/macro_q[3][16]` | I,I3 | 0.9215 | yes | Metal5 | 582.25 | 400 |
| `gate70722` | `u_fabric/u_dsram/u_array/macro_q[3][24]` | I,I3 | 0.9215 | yes | Metal3 | 531.29 | 400 |
| `gate70722` | `u_fabric/u_dsram/u_array/macro_q[3][24]` | I,I3 | 0.9215 | yes | Metal4 | 534.66 | 400 |
| `gate70722` | `u_fabric/u_dsram/u_array/macro_q[3][24]` | I,I3 | 0.9215 | yes | Metal5 | 539.95 | 400 |
| `gate70805` | `u_fabric/u_dsram/u_array/macro_q[3][13]` | I,I3 | 0.9215 | yes | Metal3 | 472.99 | 400 |
| `gate70805` | `u_fabric/u_dsram/u_array/macro_q[3][13]` | I,I3 | 0.9215 | yes | Metal4 | 478.03 | 400 |
| `gate70805` | `u_fabric/u_dsram/u_array/macro_q[3][13]` | I,I3 | 0.9215 | yes | Metal5 | 551.33 | 400 |
| `gate70808` | `u_fabric/u_dsram/u_array/macro_q[3][29]` | I,I3 | 0.9215 | yes | Metal3 | 499.43 | 400 |
| `gate70808` | `u_fabric/u_dsram/u_array/macro_q[3][29]` | I,I3 | 0.9215 | yes | Metal4 | 513.17 | 400 |
| `gate70808` | `u_fabric/u_dsram/u_array/macro_q[3][29]` | I,I3 | 0.9215 | yes | Metal5 | 541.45 | 400 |
| `gate70915` | `u_fabric/u_dsram/u_array/macro_q[3][26]` | I,I3 | 0.9215 | yes | Metal3 | 456.14 | 400 |
| `gate70915` | `u_fabric/u_dsram/u_array/macro_q[3][26]` | I,I3 | 0.9215 | yes | Metal4 | 467.39 | 400 |
| `gate70915` | `u_fabric/u_dsram/u_array/macro_q[3][26]` | I,I3 | 0.9215 | yes | Metal5 | 520.49 | 400 |
| `gate71052` | `u_fabric/u_dsram/u_array/macro_q[3][19]` | I,I3 | 0.9215 | yes | Metal3 | 565.66 | 400 |
| `gate71052` | `u_fabric/u_dsram/u_array/macro_q[3][19]` | I,I3 | 0.9215 | yes | Metal4 | 565.66 | 400 |
| `gate71052` | `u_fabric/u_dsram/u_array/macro_q[3][19]` | I,I3 | 0.9215 | yes | Metal5 | 565.66 | 400 |
| `gate71053` | `u_fabric/u_dsram/u_array/macro_q[3][21]` | I,I3 | 0.9215 | yes | Metal3 | 594.32 | 400 |
| `gate71053` | `u_fabric/u_dsram/u_array/macro_q[3][21]` | I,I3 | 0.9215 | yes | Metal4 | 594.32 | 400 |
| `gate71053` | `u_fabric/u_dsram/u_array/macro_q[3][21]` | I,I3 | 0.9215 | yes | Metal5 | 594.32 | 400 |
| `gate71058` | `u_fabric/u_dsram/u_array/macro_q[3][25]` | I,I3 | 0.9215 | yes | Metal3 | 513.63 | 400 |
| `gate71058` | `u_fabric/u_dsram/u_array/macro_q[3][25]` | I,I3 | 0.9215 | yes | Metal4 | 519.72 | 400 |
| `gate71058` | `u_fabric/u_dsram/u_array/macro_q[3][25]` | I,I3 | 0.9215 | yes | Metal5 | 558.65 | 400 |
| `gate71060` | `u_fabric/u_dsram/u_array/macro_q[3][27]` | I,I3 | 0.9215 | yes | Metal3 | 518.50 | 400 |
| `gate71060` | `u_fabric/u_dsram/u_array/macro_q[3][27]` | I,I3 | 0.9215 | yes | Metal4 | 522.27 | 400 |
| `gate71060` | `u_fabric/u_dsram/u_array/macro_q[3][27]` | I,I3 | 0.9215 | yes | Metal5 | 522.27 | 400 |
| `gate71392` | `u_fabric/u_dsram/u_array/macro_q[3][30]` | I,I3 | 0.9215 | yes | Metal3 | 478.58 | 400 |
| `gate71392` | `u_fabric/u_dsram/u_array/macro_q[3][30]` | I,I3 | 0.9215 | yes | Metal4 | 483.03 | 400 |
| `gate71392` | `u_fabric/u_dsram/u_array/macro_q[3][30]` | I,I3 | 0.9215 | yes | Metal5 | 503.83 | 400 |
| `gate71604` | `u_fabric/u_dsram/u_array/macro_q[3][31]` | I,I3 | 0.9215 | yes | Metal3 | 528.84 | 400 |
| `gate71604` | `u_fabric/u_dsram/u_array/macro_q[3][31]` | I,I3 | 0.9215 | yes | Metal4 | 530.72 | 400 |
| `gate71604` | `u_fabric/u_dsram/u_array/macro_q[3][31]` | I,I3 | 0.9215 | yes | Metal5 | 557.94 | 400 |
| `gate75597` | `u_fabric/timer_rdata[3]` | A1,I,Q | 0.5200 | yes | Metal4 | 473.30 | 400 |
| `gate75597` | `u_fabric/timer_rdata[3]` | A1,I,Q | 0.5200 | yes | Metal5 | 473.30 | 400 |
| `gate75598` | `u_fabric/timer_rdata[6]` | A1,I,Q | 0.5200 | yes | Metal4 | 425.85 | 400 |
| `gate75598` | `u_fabric/timer_rdata[6]` | A1,I,Q | 0.5200 | yes | Metal5 | 453.23 | 400 |
| `gate76173` | `u_fabric/timer_rdata[7]` | A1,I,Q | 0.5200 | yes | Metal4 | 460.60 | 400 |
| `gate76173` | `u_fabric/timer_rdata[7]` | A1,I,Q | 0.5200 | yes | Metal5 | 473.30 | 400 |
| `gate76280` | `u_fabric/timer_rdata[4]` | A1,I,Q | 0.5200 | yes | Metal4 | 487.16 | 400 |
| `gate76280` | `u_fabric/timer_rdata[4]` | A1,I,Q | 0.5200 | yes | Metal5 | 487.16 | 400 |
| `gate102814` | `u_fabric/net2084` | A1,I,I0,Z | 2.5195 | yes | Metal5 | 491.82 | 400 |
| `gate104062` | `u_fabric/net2126` | I,I0,Z | 1.9450 | yes | Metal5 | 698.08 | 400 |
| `gate105176` | `u_fabric/net2109` | I0,Z | 2.0940 | yes | Metal3 | 481.40 | 400 |
| `gate105176` | `u_fabric/net2109` | I0,Z | 2.0940 | yes | Metal4 | 488.70 | 400 |
| `gate105176` | `u_fabric/net2109` | I0,Z | 2.0940 | yes | Metal5 | 528.92 | 400 |
| `gate105177` | `u_fabric/net2110` | I,I0,Z | 2.0940 | yes | Metal3 | 499.85 | 400 |
| `gate105177` | `u_fabric/net2110` | I,I0,Z | 2.0940 | yes | Metal4 | 508.59 | 400 |
| `gate105177` | `u_fabric/net2110` | I,I0,Z | 2.0940 | yes | Metal5 | 512.57 | 400 |
| `gate106495` | `u_fabric/net2112` | I,I0,Z | 2.0940 | yes | Metal4 | 411.99 | 400 |
| `gate106495` | `u_fabric/net2112` | I,I0,Z | 2.0940 | yes | Metal5 | 566.22 | 400 |
| `gate107602` | `u_fabric/net2122` | I,I0,Z | 2.0940 | yes | Metal5 | 627.79 | 400 |
| `gate107763` | `u_fabric/net2114` | A1,I,I0,Z | 2.5195 | yes | Metal4 | 418.52 | 400 |
| `gate107763` | `u_fabric/net2114` | A1,I,I0,Z | 2.5195 | yes | Metal5 | 433.83 | 400 |
| `gate108943` | `u_fabric/net2118` | I,I0,Z | 2.0940 | yes | Metal5 | 637.33 | 400 |
| `gate111498` | `u_fabric/net2124` | I,I0,Z | 2.0940 | yes | Metal5 | 634.51 | 400 |
| `gate112852` | `u_fabric/net2082` | I,I0,Z | 2.0940 | yes | Metal3 | 452.60 | 400 |
| `gate112852` | `u_fabric/net2082` | I,I0,Z | 2.0940 | yes | Metal4 | 459.52 | 400 |
| `gate112852` | `u_fabric/net2082` | I,I0,Z | 2.0940 | yes | Metal5 | 540.71 | 400 |
| `gate113663` | `u_fabric/net2136` | A1,I,I0,Z | 2.5195 | yes | Metal5 | 507.72 | 400 |
| `gate113667` | `u_fabric/net2067` | I,I0,Z | 2.0940 | yes | Metal5 | 587.32 | 400 |
| `gate114035` | `u_fabric/net2080` | I,I0,Z | 2.0940 | yes | Metal5 | 581.95 | 400 |
| `gate114257` | `u_fabric/net2069` | I0,Z | 2.0940 | yes | Metal3 | 497.09 | 400 |
| `gate114257` | `u_fabric/net2069` | I0,Z | 2.0940 | yes | Metal4 | 505.01 | 400 |
| `gate114257` | `u_fabric/net2069` | I0,Z | 2.0940 | yes | Metal5 | 505.01 | 400 |
| `gate114264` | `u_fabric/net2098` | I0,Z | 2.0940 | yes | Metal3 | 474.50 | 400 |
| `gate114264` | `u_fabric/net2098` | I0,Z | 2.0940 | yes | Metal4 | 482.77 | 400 |
| `gate114264` | `u_fabric/net2098` | I0,Z | 2.0940 | yes | Metal5 | 487.68 | 400 |
| `gate114787` | `u_fabric/net2100` | I,I0,Z | 2.0940 | yes | Metal3 | 454.90 | 400 |
| `gate114787` | `u_fabric/net2100` | I,I0,Z | 2.0940 | yes | Metal4 | 463.67 | 400 |
| `gate114787` | `u_fabric/net2100` | I,I0,Z | 2.0940 | yes | Metal5 | 535.25 | 400 |
| `gate115032` | `u_fabric/net2094` | I,I0,Z | 2.0940 | yes | Metal3 | 455.50 | 400 |
| `gate115032` | `u_fabric/net2094` | I,I0,Z | 2.0940 | yes | Metal4 | 465.27 | 400 |
| `gate115032` | `u_fabric/net2094` | I,I0,Z | 2.0940 | yes | Metal5 | 539.80 | 400 |
| `gate115681` | `u_fabric/net2095` | I,I0,Z | 2.0940 | yes | Metal3 | 461.48 | 400 |
| `gate115681` | `u_fabric/net2095` | I,I0,Z | 2.0940 | yes | Metal4 | 467.75 | 400 |
| `gate115681` | `u_fabric/net2095` | I,I0,Z | 2.0940 | yes | Metal5 | 489.77 | 400 |
| `gate115687` | `u_fabric/net2089` | I,I0,Z | 2.0940 | yes | Metal4 | 406.26 | 400 |
| `gate115687` | `u_fabric/net2089` | I,I0,Z | 2.0940 | yes | Metal5 | 554.94 | 400 |
| `gate116235` | `u_fabric/net2092` | A1,I,I0,Z | 2.5195 | yes | Metal5 | 446.98 | 400 |
| `gate116526` | `u_fabric/net2137` | I,I0,Z | 2.0940 | yes | Metal3 | 404.79 | 400 |
| `gate116526` | `u_fabric/net2137` | I,I0,Z | 2.0940 | yes | Metal4 | 416.50 | 400 |
| `gate116526` | `u_fabric/net2137` | I,I0,Z | 2.0940 | yes | Metal5 | 537.28 | 400 |
| `gate117265` | `u_fabric/net2075` | I,I0,Z | 2.0940 | yes | Metal5 | 547.46 | 400 |
| `gate117709` | `u_fabric/net2088` | I,I0,Z | 2.0940 | yes | Metal3 | 473.78 | 400 |
| `gate117709` | `u_fabric/net2088` | I,I0,Z | 2.0940 | yes | Metal4 | 480.35 | 400 |
| `gate117709` | `u_fabric/net2088` | I,I0,Z | 2.0940 | yes | Metal5 | 502.89 | 400 |
| `gate117854` | `u_fabric/net2078` | I0,Z | 2.0940 | yes | Metal3 | 475.61 | 400 |
| `gate117854` | `u_fabric/net2078` | I0,Z | 2.0940 | yes | Metal4 | 488.65 | 400 |
| `gate117854` | `u_fabric/net2078` | I0,Z | 2.0940 | yes | Metal5 | 488.65 | 400 |
| `gate118161` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][26]` | I,I0 | 0.9215 | yes | Metal3 | 467.38 | 400 |
| `gate118161` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][26]` | I,I0 | 0.9215 | yes | Metal4 | 467.38 | 400 |
| `gate118161` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][26]` | I,I0 | 0.9215 | yes | Metal5 | 467.38 | 400 |
| `gate118371` | `u_fabric/net2072` | I0,Z | 2.0940 | yes | Metal3 | 487.05 | 400 |
| `gate118371` | `u_fabric/net2072` | I0,Z | 2.0940 | yes | Metal4 | 488.12 | 400 |
| `gate118371` | `u_fabric/net2072` | I0,Z | 2.0940 | yes | Metal5 | 488.12 | 400 |
| `gate118398` | `u_fabric/net2086` | A1,I,I0,Z | 2.5195 | yes | Metal5 | 408.88 | 400 |
| `gate120077` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][8]` | I,I3 | 0.9215 | yes | Metal5 | 407.45 | 400 |
| `gate120101` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][26]` | I,I3 | 0.9215 | yes | Metal3 | 403.15 | 400 |
| `gate120101` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][26]` | I,I3 | 0.9215 | yes | Metal4 | 413.37 | 400 |
| `gate120101` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][26]` | I,I3 | 0.9215 | yes | Metal5 | 438.12 | 400 |
| `gate120165` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][21]` | I,I3 | 0.9215 | yes | Metal3 | 512.73 | 400 |
| `gate120165` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][21]` | I,I3 | 0.9215 | yes | Metal4 | 519.23 | 400 |
| `gate120165` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][21]` | I,I3 | 0.9215 | yes | Metal5 | 569.38 | 400 |
| `gate120168` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][30]` | I,I3 | 0.9215 | yes | Metal3 | 468.46 | 400 |
| `gate120168` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][30]` | I,I3 | 0.9215 | yes | Metal4 | 477.76 | 400 |
| `gate120168` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][30]` | I,I3 | 0.9215 | yes | Metal5 | 596.08 | 400 |
| `gate120283` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][25]` | I,I3 | 0.9215 | yes | Metal3 | 528.85 | 400 |
| `gate120283` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][25]` | I,I3 | 0.9215 | yes | Metal4 | 531.85 | 400 |
| `gate120283` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][25]` | I,I3 | 0.9215 | yes | Metal5 | 560.88 | 400 |
| `gate120401` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][22]` | I,I3 | 0.9215 | yes | Metal3 | 612.28 | 400 |
| `gate120401` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][22]` | I,I3 | 0.9215 | yes | Metal4 | 618.96 | 400 |
| `gate120401` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][22]` | I,I3 | 0.9215 | yes | Metal5 | 618.96 | 400 |
| `gate120406` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][13]` | I,I3 | 0.9215 | yes | Metal3 | 464.95 | 400 |
| `gate120406` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][13]` | I,I3 | 0.9215 | yes | Metal4 | 471.61 | 400 |
| `gate120406` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][13]` | I,I3 | 0.9215 | yes | Metal5 | 486.21 | 400 |
| `gate120407` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][29]` | I,I3 | 0.9215 | yes | Metal3 | 458.49 | 400 |
| `gate120407` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][29]` | I,I3 | 0.9215 | yes | Metal4 | 474.44 | 400 |
| `gate120407` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][29]` | I,I3 | 0.9215 | yes | Metal5 | 601.79 | 400 |
| `gate120413` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][16]` | I,I3 | 0.9215 | yes | Metal3 | 529.14 | 400 |
| `gate120413` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][16]` | I,I3 | 0.9215 | yes | Metal4 | 536.92 | 400 |
| `gate120413` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][16]` | I,I3 | 0.9215 | yes | Metal5 | 536.92 | 400 |
| `gate120598` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][13]` | I,I0 | 0.9215 | yes | Metal3 | 403.58 | 400 |
| `gate120598` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][13]` | I,I0 | 0.9215 | yes | Metal4 | 403.58 | 400 |
| `gate120598` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][13]` | I,I0 | 0.9215 | yes | Metal5 | 403.58 | 400 |
| `gate120606` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][4]` | I,I0 | 0.9215 | yes | Metal3 | 548.42 | 400 |
| `gate120606` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][4]` | I,I0 | 0.9215 | yes | Metal4 | 548.87 | 400 |
| `gate120606` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][4]` | I,I0 | 0.9215 | yes | Metal5 | 548.87 | 400 |
| `gate120621` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][18]` | I,I3 | 0.9215 | yes | Metal3 | 415.35 | 400 |
| `gate120621` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][18]` | I,I3 | 0.9215 | yes | Metal4 | 426.24 | 400 |
| `gate120621` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][18]` | I,I3 | 0.9215 | yes | Metal5 | 592.22 | 400 |
| `gate120649` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][11]` | I,I3 | 0.9215 | yes | Metal4 | 400.99 | 400 |
| `gate120649` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][11]` | I,I3 | 0.9215 | yes | Metal5 | 400.99 | 400 |
| `gate120650` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][3]` | I,I0 | 0.9215 | yes | Metal3 | 546.67 | 400 |
| `gate120650` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][3]` | I,I0 | 0.9215 | yes | Metal4 | 550.23 | 400 |
| `gate120650` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][3]` | I,I0 | 0.9215 | yes | Metal5 | 550.23 | 400 |
| `gate120652` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][11]` | I,I0 | 0.9215 | yes | Metal3 | 482.52 | 400 |
| `gate120652` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][11]` | I,I0 | 0.9215 | yes | Metal4 | 482.52 | 400 |
| `gate120652` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][11]` | I,I0 | 0.9215 | yes | Metal5 | 482.52 | 400 |
| `gate120653` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][6]` | I,I0 | 0.9215 | yes | Metal3 | 576.61 | 400 |
| `gate120653` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][6]` | I,I0 | 0.9215 | yes | Metal4 | 576.61 | 400 |
| `gate120653` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][6]` | I,I0 | 0.9215 | yes | Metal5 | 576.61 | 400 |
| `gate120763` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][15]` | I,I0 | 0.9215 | yes | Metal3 | 447.33 | 400 |
| `gate120763` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][15]` | I,I0 | 0.9215 | yes | Metal4 | 447.33 | 400 |
| `gate120763` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][15]` | I,I0 | 0.9215 | yes | Metal5 | 447.33 | 400 |
| `gate120764` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][15]` | I,I3 | 0.9215 | yes | Metal5 | 480.92 | 400 |
| `gate120781` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][8]` | I,I0 | 0.9215 | yes | Metal3 | 572.82 | 400 |
| `gate120781` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][8]` | I,I0 | 0.9215 | yes | Metal4 | 574.29 | 400 |
| `gate120781` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][8]` | I,I0 | 0.9215 | yes | Metal5 | 574.29 | 400 |
| `gate120954` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][17]` | I,I3 | 0.9215 | yes | Metal3 | 587.32 | 400 |
| `gate120954` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][17]` | I,I3 | 0.9215 | yes | Metal4 | 593.48 | 400 |
| `gate120954` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][17]` | I,I3 | 0.9215 | yes | Metal5 | 593.48 | 400 |
| `gate120960` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][19]` | I,I3 | 0.9215 | yes | Metal3 | 548.76 | 400 |
| `gate120960` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][19]` | I,I3 | 0.9215 | yes | Metal4 | 548.76 | 400 |
| `gate120960` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][19]` | I,I3 | 0.9215 | yes | Metal5 | 548.76 | 400 |
| `gate121062` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][23]` | I,I3 | 0.9215 | yes | Metal3 | 556.80 | 400 |
| `gate121062` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][23]` | I,I3 | 0.9215 | yes | Metal4 | 556.80 | 400 |
| `gate121062` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][23]` | I,I3 | 0.9215 | yes | Metal5 | 556.80 | 400 |
| `gate121092` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][7]` | I,I0 | 0.9215 | yes | Metal3 | 563.83 | 400 |
| `gate121092` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][7]` | I,I0 | 0.9215 | yes | Metal4 | 568.27 | 400 |
| `gate121092` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][7]` | I,I0 | 0.9215 | yes | Metal5 | 568.27 | 400 |
| `gate121096` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[1][6]` | I,I1 | 0.9215 | yes | Metal5 | 401.08 | 400 |
| `gate121121` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][12]` | I,I3 | 0.9215 | yes | Metal3 | 407.04 | 400 |
| `gate121121` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][12]` | I,I3 | 0.9215 | yes | Metal4 | 412.57 | 400 |
| `gate121121` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][12]` | I,I3 | 0.9215 | yes | Metal5 | 412.57 | 400 |
| `gate121128` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][12]` | I,I0 | 0.9215 | yes | Metal3 | 477.45 | 400 |
| `gate121128` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][12]` | I,I0 | 0.9215 | yes | Metal4 | 477.91 | 400 |
| `gate121128` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][12]` | I,I0 | 0.9215 | yes | Metal5 | 477.91 | 400 |
| `gate121130` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][14]` | I,I3 | 0.9215 | yes | Metal3 | 409.14 | 400 |
| `gate121130` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][14]` | I,I3 | 0.9215 | yes | Metal4 | 414.09 | 400 |
| `gate121130` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][14]` | I,I3 | 0.9215 | yes | Metal5 | 414.09 | 400 |
| `gate121145` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][14]` | I,I0 | 0.9215 | yes | Metal3 | 447.85 | 400 |
| `gate121145` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][14]` | I,I0 | 0.9215 | yes | Metal4 | 448.57 | 400 |
| `gate121145` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][14]` | I,I0 | 0.9215 | yes | Metal5 | 457.33 | 400 |
| `gate121246` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][27]` | I,I3 | 0.9215 | yes | Metal3 | 508.70 | 400 |
| `gate121246` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][27]` | I,I3 | 0.9215 | yes | Metal4 | 508.70 | 400 |
| `gate121246` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][27]` | I,I3 | 0.9215 | yes | Metal5 | 508.70 | 400 |
| `gate121405` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][24]` | I,I3 | 0.9215 | yes | Metal3 | 489.73 | 400 |
| `gate121405` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][24]` | I,I3 | 0.9215 | yes | Metal4 | 489.73 | 400 |
| `gate121405` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][24]` | I,I3 | 0.9215 | yes | Metal5 | 489.73 | 400 |
| `gate121424` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][1]` | I,I0 | 0.9215 | yes | Metal3 | 524.61 | 400 |
| `gate121424` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][1]` | I,I0 | 0.9215 | yes | Metal4 | 524.61 | 400 |
| `gate121424` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][1]` | I,I0 | 0.9215 | yes | Metal5 | 524.61 | 400 |
| `gate121426` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][10]` | I,I0 | 0.9215 | yes | Metal3 | 475.33 | 400 |
| `gate121426` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][10]` | I,I0 | 0.9215 | yes | Metal4 | 475.33 | 400 |
| `gate121426` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][10]` | I,I0 | 0.9215 | yes | Metal5 | 475.33 | 400 |
| `gate121442` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][31]` | I,I0 | 0.9215 | yes | Metal3 | 547.83 | 400 |
| `gate121442` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][31]` | I,I0 | 0.9215 | yes | Metal4 | 547.83 | 400 |
| `gate121442` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][31]` | I,I0 | 0.9215 | yes | Metal5 | 547.83 | 400 |
| `gate121458` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][20]` | I,I3 | 0.9215 | yes | Metal3 | 468.17 | 400 |
| `gate121458` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][20]` | I,I3 | 0.9215 | yes | Metal4 | 468.17 | 400 |
| `gate121458` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][20]` | I,I3 | 0.9215 | yes | Metal5 | 468.17 | 400 |
| `gate121472` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][0]` | I,I0 | 0.9215 | yes | Metal3 | 530.05 | 400 |
| `gate121472` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][0]` | I,I0 | 0.9215 | yes | Metal4 | 530.05 | 400 |
| `gate121472` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][0]` | I,I0 | 0.9215 | yes | Metal5 | 530.05 | 400 |
| `gate121484` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][2]` | I,I0 | 0.9215 | yes | Metal3 | 518.83 | 400 |
| `gate121484` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][2]` | I,I0 | 0.9215 | yes | Metal4 | 518.83 | 400 |
| `gate121484` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][2]` | I,I0 | 0.9215 | yes | Metal5 | 518.83 | 400 |
| `gate121522` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][5]` | I,I0 | 0.9215 | yes | Metal3 | 502.23 | 400 |
| `gate121522` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][5]` | I,I0 | 0.9215 | yes | Metal4 | 502.23 | 400 |
| `gate121522` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][5]` | I,I0 | 0.9215 | yes | Metal5 | 502.23 | 400 |
| `gate121722` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][28]` | I,I3 | 0.9215 | yes | Metal3 | 513.50 | 400 |
| `gate121722` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][28]` | I,I3 | 0.9215 | yes | Metal4 | 513.50 | 400 |
| `gate121722` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][28]` | I,I3 | 0.9215 | yes | Metal5 | 513.50 | 400 |
| `gate121854` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][9]` | I,I0 | 0.9215 | yes | Metal3 | 481.96 | 400 |
| `gate121854` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][9]` | I,I0 | 0.9215 | yes | Metal4 | 481.96 | 400 |
| `gate121854` | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][9]` | I,I0 | 0.9215 | yes | Metal5 | 481.96 | 400 |

<!-- END GENERATED ANTENNA GROUPS -->

Klt 0.10.14 reports each violating gate's Poly2 bounding box in raw GDS
database units. Each of the 121 entries matches one extracted net on all
reported layer areas, gate area, box and label set. Klt reads labels on
Metal1, Metal3 and Metal5 in this run. Metal2 SRAM pin labels help name the
routed net but fall outside that label-set comparison. The routed names now
allow comparison across streams. Gate IDs belong to individual runs.
[Klt gate manifest](soc_top.klt-erc-antenna.manifest.json)

All 121 violating gates reach contacted diffusion and exceed the limit on
Metal5. Of these, 106 also exceed a lower-layer limit. Each of the 6 Metal3
deck groups has a `klt erc` violation on the same routed net. No `klt erc` row
names one of the three Metal2 deck nets. The ratios in the two reports use the
different models listed above.

## Router repair

The route is `layout/place_and_route.json` with
`max_antenna_repair_iterations: 8` and `antenna_repair_ratio_margin: 90`
(#221). The [router metrics](../route/soc_top_route_metrics.json) report 54
violating nets and 55 pins after the first detailed route, then 11, 7, 2, 1, 0,
0 and 0 violating nets (and as many pins) after the repair passes, with 6,213
diodes in all (2,925 at margin 85) and 0 violating nets and pins at the end.
The [router net list](soc_top.router-antenna.json) names every flagged net and
pin per pass. The margin lowers the limit the repair works to; it does not
change how the router weights diffusion (`ANTENNAGATEPLUSDIFF 15` in the tech
LEF, against the deck's 2 for thin oxide).

**Where the remaining components connect.** All 9 groups have supported names
on SRAM `macro_q` nets. The router flagged one of the nine, I-SRAM
`macro_q[0][7]`, once: before repair pass 1, at mux pin `_49_/I0`, with a
Metal3 ratio of 515.17 against its limit of 400 ([router net
list](soc_top.router-antenna.json)). No later pass lists it, but the deck still
reports 19 markers on it at 449.48; its nine antenna cells are on the completed
net and none is connected through Metal3. The router flagged none of the other
eight in any pass.

- **Six Metal3 thin-gate groups** (ratios 415.89 to 575.71, limit 400) are
  credited 1.035 µm² of diffusion, the SRAM output pin alone. None reaches an
  antenna cell through Metal3. Each completed net does carry 3 to 11 cells,
  connected only through higher metal. More diodes on these nets would not
  change the Metal3 verdict unless they connect at or below Metal3.
- **Three Metal2 thick-gate groups** (ratios 476.26 to 481.49) have no antenna
  cell anywhere on the net and receive zero diffusion credit. They account for
  seven markers in every graded stream.

**Comparison with the margin-85 route.** The Metal3 thin-gate findings fell
from 14 groups and 114 markers to 6 and 65. Five deck nets are common to both
streams (two Metal3, the three Metal2), 12 are cleared and 4 are new: D-SRAM
`macro_q[0][5]` and `macro_q[3][17]`, and I-SRAM `macro_q[0][4]` and
`macro_q[0][12]`. All four exceed the deck limit on Metal3. In `klt erc`, 6
gate nets are cleared and 7 are new (120 to 121 gates). Its violating levels
moved from 101 to 98 on Metal3, from 103 to 106 on Metal4 and from 120 to 121
on Metal5.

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
