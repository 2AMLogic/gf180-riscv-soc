# Antenna grading of the committed SoC route (#221)

Both antenna checks report violations on `layout/out/soc_top.gds`, SHA-256
`dbbd6465755c1a43abe6f2be9ad95424150d07b2590e9f1c37f98708fbfa4a38`, the route
with eight antenna repair passes and `antenna_repair_ratio_margin: 85` on klt
0.10.14 (#221). The router's own check is clean on this stream; the deck's and
`klt erc`'s findings below are the open defects. The
[manifest](manifest.json) binds the reports, classification, the router's
flagged nets and four controls to this stream. The LVS and supply ERC records
cover the same GDS.

The margin took the deck from 479 markers in 79 groups on the previous stream
(`5f311273…`, the same netlist and macro pin, 72 diodes; its record is at
commit `bfeba46`) to 121 in 17, and `klt erc` from 125 violating gates to 120.
The comparison of all three margins tried is in the
[trial record](../antenna-trials/README.md). Earlier streams: `36e46918…`
(286 markers in 41 groups, record at commit `a037b3f`) and `7da170b8…` (320 in
48, at commit `8b0b08f`).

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

A supported candidate has a marker on the flagged metal, matching recomputed
perimeter, and a single routed name from GDS pin labels and post-route
Verilog. Other candidates are provisional. A group's association status is
the strongest evidence for any candidate in that group. The
[classification](soc_top.antenna-classification.json) preserves the marker
locations, candidate perimeters and pin names, and violating klt levels.
The [extraction](soc_top.antenna-nets.json) records the associations before
classification.

<!-- BEGIN GENERATED ANTENNA GROUPS -->

The PDK deck reports **121 markers in 17 groups**.

| Association | Groups | Markers |
|---|---:|---:|
| Supported | 5 | 44 |
| Provisional | 10 | 73 |
| Unresolved | 2 | 4 |

Supported candidates name 5 distinct routed nets. klt reports 120 violating gates, of which 5 have supported net names. Observed overlap covers 0 klt gates. Overlap is unknown where no common identity is established.

| Rule | Groups | Markers |
|---|---:|---:|
| `ANT.16_i_ANT.4` | 14 | 114 |
| `ANT.16_ii_ANT.3` | 3 | 7 |

| Rule | Layer | Ratio | Limit | Gate (µm²) | Credited diffusion (µm²) | Perimeter (µm) | Markers | Candidate names | klt overlap |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| `ANT.16_i_ANT.4` | Metal3 | 590.13 | 400 | 0.420 | 1.035 | 2721.14 | 8 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][3]` (provisional) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 563.08 | 400 | 0.420 | 1.035 | 2596.42 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][8]` (provisional) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 549.36 | 400 | 0.420 | 1.035 | 2533.18 | 9 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][29]` (provisional) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 505.11 | 400 | 0.420 | 1.035 | 2329.14 | 8 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][26]` (provisional) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 502.99 | 400 | 0.420 | 1.035 | 2319.36 | 9 | `u_fabric/u_dsram/u_array/macro_q[3][16]` (provisional) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 426.90 | 400 | 0.420 | 1.035 | 1968.50 | 8 | `u_fabric/u_dsram/u_array/macro_q[3][14]` (provisional) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 424.39 | 400 | 0.420 | 1.035 | 1956.90 | 6 | `u_fabric/u_dsram/u_array/macro_q[0][8]` (provisional) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 410.55 | 400 | 0.420 | 1.445 | 2517.10 | 9 | `u_fabric/u_dsram/u_array/macro_q[0][9]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 410.15 | 400 | 0.420 | 1.445 | 2514.66 | 8 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][9]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 406.16 | 400 | 0.420 | 1.445 | 2490.22 | 9 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][11]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 405.17 | 400 | 0.420 | 1.445 | 2484.16 | 8 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][10]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 404.84 | 400 | 0.420 | 1.035 | 1866.78 | 9 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][23]` (provisional) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 402.57 | 400 | 0.420 | 1.035 | 1856.30 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][7]` (provisional) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 400.74 | 400 | 0.420 | 1.856 | 3066.10 | 10 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][6]` (supported) | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 481.49 | 400 | 0.501 | 0.000 | 447.16 | 2 | — | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 478.28 | 400 | 0.501 | 0.000 | 444.18 | 3 | `u_fabric/u_dsram/u_array/macro_q[1][18]` (provisional) | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 477.46 | 400 | 0.501 | 0.000 | 443.42 | 2 | — | unknown |

The router's own check flagged 54 nets and 55 pins after route pass 0, 18 nets and 19 pins after route pass 1, 5 nets and 5 pins after route pass 2, 2 nets and 2 pins after route pass 3, 0 nets and 0 pins after route pass 4, 1 nets and 1 pins after route pass 5, 0 nets and 0 pins after route pass 6 to 7 (pass 0 is the first route, before any repair; pass k is the reroute after repair pass k), and 0 nets and 0 pins on the final route, with 2925 diodes inserted in all. The [router net list](soc_top.router-antenna.json) names each net and pin flagged for repair with the layer, the router's side-area ratio and the limit it exceeded.

klt erc reports **120 violating gates**. Each is an open defect under its model, which gives diffusion no credit. A gate whose net identity is not established is `unresolved`.

| Gate | Net | Pin labels | Gate (µm²) | Contacted diffusion | Layer | Ratio | Limit |
|---|---|---|---:|---|---|---:|---:|
| `gate10` | unresolved | I,I0,I1,Z | 5.0860 | yes | Metal3 | 404.63 | 400 |
| `gate10` | unresolved | I,I0,I1,Z | 5.0860 | yes | Metal4 | 419.31 | 400 |
| `gate10` | unresolved | I,I0,I1,Z | 5.0860 | yes | Metal5 | 506.68 | 400 |
| `gate175` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal2 | 410.34 | 400 |
| `gate175` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal3 | 428.07 | 400 |
| `gate175` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal4 | 444.36 | 400 |
| `gate175` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal5 | 444.36 | 400 |
| `gate67296` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 419.62 | 400 |
| `gate67306` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 415.02 | 400 |
| `gate67306` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 422.81 | 400 |
| `gate67306` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 427.30 | 400 |
| `gate67341` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 404.79 | 400 |
| `gate67341` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 404.79 | 400 |
| `gate67341` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 404.79 | 400 |
| `gate67356` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 429.84 | 400 |
| `gate67356` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 429.84 | 400 |
| `gate67356` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 429.84 | 400 |
| `gate67731` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 547.34 | 400 |
| `gate67731` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 549.93 | 400 |
| `gate67731` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 554.41 | 400 |
| `gate67736` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 589.02 | 400 |
| `gate67736` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 589.02 | 400 |
| `gate67736` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 589.02 | 400 |
| `gate67745` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 483.28 | 400 |
| `gate67745` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 483.28 | 400 |
| `gate67745` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 483.28 | 400 |
| `gate67778` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 541.89 | 400 |
| `gate67778` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 541.89 | 400 |
| `gate67778` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 541.89 | 400 |
| `gate67781` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 611.69 | 400 |
| `gate67781` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 618.19 | 400 |
| `gate67781` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 618.19 | 400 |
| `gate67783` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 534.51 | 400 |
| `gate67783` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 534.51 | 400 |
| `gate67783` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 534.51 | 400 |
| `gate67785` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 514.13 | 400 |
| `gate67785` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 514.13 | 400 |
| `gate67785` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 514.13 | 400 |
| `gate67787` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 514.19 | 400 |
| `gate67787` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 514.19 | 400 |
| `gate67787` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 514.19 | 400 |
| `gate67789` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 553.83 | 400 |
| `gate67789` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 553.83 | 400 |
| `gate67789` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 553.83 | 400 |
| `gate67791` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 565.94 | 400 |
| `gate67791` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 566.57 | 400 |
| `gate67791` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 566.57 | 400 |
| `gate67793` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 566.65 | 400 |
| `gate67793` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 566.65 | 400 |
| `gate67793` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 566.65 | 400 |
| `gate67795` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 544.51 | 400 |
| `gate67795` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 547.24 | 400 |
| `gate67795` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 556.01 | 400 |
| `gate67797` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 491.56 | 400 |
| `gate67797` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 491.56 | 400 |
| `gate67797` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 491.56 | 400 |
| `gate67799` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 530.09 | 400 |
| `gate67799` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 530.09 | 400 |
| `gate67799` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 530.09 | 400 |
| `gate67801` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 465.53 | 400 |
| `gate67801` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 465.53 | 400 |
| `gate67801` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 465.53 | 400 |
| `gate67803` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 461.37 | 400 |
| `gate67803` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 461.37 | 400 |
| `gate67803` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 461.37 | 400 |
| `gate67806` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 455.76 | 400 |
| `gate67806` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 455.76 | 400 |
| `gate67806` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 455.76 | 400 |
| `gate67808` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 449.18 | 400 |
| `gate67808` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 449.18 | 400 |
| `gate67808` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 449.18 | 400 |
| `gate69138` | unresolved | A1,I,I0,Z | 2.5195 | yes | Metal3 | 463.25 | 400 |
| `gate69138` | unresolved | A1,I,I0,Z | 2.5195 | yes | Metal4 | 494.72 | 400 |
| `gate69138` | unresolved | A1,I,I0,Z | 2.5195 | yes | Metal5 | 749.63 | 400 |
| `gate69140` | unresolved | I,I0,Z | 0.5235 | yes | Metal2 | 867.61 | 400 |
| `gate69140` | unresolved | I,I0,Z | 0.5235 | yes | Metal3 | 2062.31 | 400 |
| `gate69140` | unresolved | I,I0,Z | 0.5235 | yes | Metal4 | 2116.63 | 400 |
| `gate69140` | unresolved | I,I0,Z | 0.5235 | yes | Metal5 | 2116.63 | 400 |
| `gate69143` | unresolved | I,I0,Z | 0.5235 | yes | Metal2 | 892.44 | 400 |
| `gate69143` | unresolved | I,I0,Z | 0.5235 | yes | Metal3 | 2061.63 | 400 |
| `gate69143` | unresolved | I,I0,Z | 0.5235 | yes | Metal4 | 2149.37 | 400 |
| `gate69143` | unresolved | I,I0,Z | 0.5235 | yes | Metal5 | 2149.37 | 400 |
| `gate69272` | unresolved | I0,Z | 0.5235 | yes | Metal2 | 751.71 | 400 |
| `gate69272` | unresolved | I0,Z | 0.5235 | yes | Metal3 | 1910.44 | 400 |
| `gate69272` | unresolved | I0,Z | 0.5235 | yes | Metal4 | 1994.69 | 400 |
| `gate69272` | unresolved | I0,Z | 0.5235 | yes | Metal5 | 1994.69 | 400 |
| `gate69274` | unresolved | I0,Z | 0.5235 | yes | Metal2 | 752.93 | 400 |
| `gate69274` | unresolved | I0,Z | 0.5235 | yes | Metal3 | 1907.81 | 400 |
| `gate69274` | unresolved | I0,Z | 0.5235 | yes | Metal4 | 1981.99 | 400 |
| `gate69274` | unresolved | I0,Z | 0.5235 | yes | Metal5 | 1981.99 | 400 |
| `gate69790` | unresolved | I,I1 | 0.9215 | yes | Metal5 | 410.58 | 400 |
| `gate69803` | unresolved | I,I0,Z | 0.5235 | yes | Metal2 | 942.44 | 400 |
| `gate69803` | unresolved | I,I0,Z | 0.5235 | yes | Metal3 | 2121.74 | 400 |
| `gate69803` | unresolved | I,I0,Z | 0.5235 | yes | Metal4 | 2146.82 | 400 |
| `gate69803` | unresolved | I,I0,Z | 0.5235 | yes | Metal5 | 2195.67 | 400 |
| `gate69807` | unresolved | I,I0,Z | 0.5235 | yes | Metal2 | 859.33 | 400 |
| `gate69807` | unresolved | I,I0,Z | 0.5235 | yes | Metal3 | 1984.32 | 400 |
| `gate69807` | unresolved | I,I0,Z | 0.5235 | yes | Metal4 | 2104.57 | 400 |
| `gate69807` | unresolved | I,I0,Z | 0.5235 | yes | Metal5 | 2178.73 | 400 |
| `gate69808` | unresolved | I,I2 | 0.9215 | yes | Metal3 | 435.53 | 400 |
| `gate69808` | unresolved | I,I2 | 0.9215 | yes | Metal4 | 439.28 | 400 |
| `gate69808` | unresolved | I,I2 | 0.9215 | yes | Metal5 | 439.28 | 400 |
| `gate69869` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 419.78 | 400 |
| `gate69869` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 419.78 | 400 |
| `gate69869` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 419.78 | 400 |
| `gate70124` | unresolved | I,Z | 1.6800 | yes | Metal5 | 494.58 | 400 |
| `gate70199` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 510.14 | 400 |
| `gate70199` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 510.14 | 400 |
| `gate70199` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 510.14 | 400 |
| `gate70409` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 406.97 | 400 |
| `gate70409` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 407.74 | 400 |
| `gate70409` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 411.43 | 400 |
| `gate70487` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 402.30 | 400 |
| `gate70487` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 402.92 | 400 |
| `gate70487` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 402.92 | 400 |
| `gate70504` | unresolved | A2,I,ZN | 1.0570 | yes | Metal5 | 1137.97 | 400 |
| `gate70511` | unresolved | I0,Z | 0.5235 | yes | Metal2 | 729.43 | 400 |
| `gate70511` | unresolved | I0,Z | 0.5235 | yes | Metal3 | 1884.78 | 400 |
| `gate70511` | unresolved | I0,Z | 0.5235 | yes | Metal4 | 1975.36 | 400 |
| `gate70511` | unresolved | I0,Z | 0.5235 | yes | Metal5 | 1975.36 | 400 |
| `gate70534` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 531.55 | 400 |
| `gate70534` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 539.30 | 400 |
| `gate70534` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 591.86 | 400 |
| `gate70536` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 513.79 | 400 |
| `gate70536` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 523.41 | 400 |
| `gate70536` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 570.89 | 400 |
| `gate70545` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 597.61 | 400 |
| `gate70545` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 603.11 | 400 |
| `gate70545` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 614.29 | 400 |
| `gate70546` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 496.79 | 400 |
| `gate70546` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 505.97 | 400 |
| `gate70546` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 592.22 | 400 |
| `gate70614` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 539.23 | 400 |
| `gate70614` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 542.95 | 400 |
| `gate70614` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 561.28 | 400 |
| `gate70791` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 506.49 | 400 |
| `gate70791` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 516.29 | 400 |
| `gate70791` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 574.20 | 400 |
| `gate70800` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 492.28 | 400 |
| `gate70800` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 517.35 | 400 |
| `gate70800` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 551.62 | 400 |
| `gate70802` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 469.39 | 400 |
| `gate70802` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 473.27 | 400 |
| `gate70802` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 538.82 | 400 |
| `gate70805` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 412.41 | 400 |
| `gate70805` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 426.60 | 400 |
| `gate70805` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 593.66 | 400 |
| `gate70821` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 401.96 | 400 |
| `gate70821` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 415.54 | 400 |
| `gate70821` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 597.51 | 400 |
| `gate71048` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 509.05 | 400 |
| `gate71048` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 520.37 | 400 |
| `gate71048` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 570.47 | 400 |
| `gate71174` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 411.95 | 400 |
| `gate71180` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 415.38 | 400 |
| `gate71299` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 450.86 | 400 |
| `gate71299` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 455.75 | 400 |
| `gate71299` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 517.94 | 400 |
| `gate71765` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 522.37 | 400 |
| `gate71765` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 524.08 | 400 |
| `gate71765` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 551.29 | 400 |
| `gate75591` | `u_fabric/timer_rdata[6]` | A1,I,Q | 0.5200 | yes | Metal4 | 436.09 | 400 |
| `gate75591` | `u_fabric/timer_rdata[6]` | A1,I,Q | 0.5200 | yes | Metal5 | 436.09 | 400 |
| `gate75653` | `u_fabric/timer_rdata[3]` | A1,I,Q | 0.5200 | yes | Metal3 | 437.00 | 400 |
| `gate75653` | `u_fabric/timer_rdata[3]` | A1,I,Q | 0.5200 | yes | Metal4 | 467.20 | 400 |
| `gate75653` | `u_fabric/timer_rdata[3]` | A1,I,Q | 0.5200 | yes | Metal5 | 467.20 | 400 |
| `gate76067` | `u_fabric/timer_rdata[7]` | A1,I,Q | 0.5200 | yes | Metal3 | 405.56 | 400 |
| `gate76067` | `u_fabric/timer_rdata[7]` | A1,I,Q | 0.5200 | yes | Metal4 | 473.51 | 400 |
| `gate76067` | `u_fabric/timer_rdata[7]` | A1,I,Q | 0.5200 | yes | Metal5 | 473.51 | 400 |
| `gate76198` | `u_fabric/timer_rdata[4]` | A1,I,Q | 0.5200 | yes | Metal3 | 405.22 | 400 |
| `gate76198` | `u_fabric/timer_rdata[4]` | A1,I,Q | 0.5200 | yes | Metal4 | 480.66 | 400 |
| `gate76198` | `u_fabric/timer_rdata[4]` | A1,I,Q | 0.5200 | yes | Metal5 | 508.04 | 400 |
| `gate102184` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 480.03 | 400 |
| `gate102184` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 496.68 | 400 |
| `gate102184` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 496.68 | 400 |
| `gate102491` | unresolved | A1,I,I0,Z | 2.5195 | yes | Metal5 | 460.84 | 400 |
| `gate102783` | unresolved | A1,I0,Z | 2.5195 | yes | Metal3 | 412.54 | 400 |
| `gate102783` | unresolved | A1,I0,Z | 2.5195 | yes | Metal4 | 418.79 | 400 |
| `gate102783` | unresolved | A1,I0,Z | 2.5195 | yes | Metal5 | 418.79 | 400 |
| `gate105180` | unresolved | I,I0,Z | 2.0940 | yes | Metal3 | 494.27 | 400 |
| `gate105180` | unresolved | I,I0,Z | 2.0940 | yes | Metal4 | 509.20 | 400 |
| `gate105180` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 509.20 | 400 |
| `gate105181` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 486.10 | 400 |
| `gate105181` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 486.61 | 400 |
| `gate105181` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 529.65 | 400 |
| `gate106229` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 489.33 | 400 |
| `gate106229` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 490.72 | 400 |
| `gate106229` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 490.72 | 400 |
| `gate106605` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 489.40 | 400 |
| `gate106605` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 502.60 | 400 |
| `gate106605` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 502.60 | 400 |
| `gate108893` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 663.29 | 400 |
| `gate109724` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 617.67 | 400 |
| `gate111277` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 636.22 | 400 |
| `gate111728` | unresolved | I,I0,Z | 1.9450 | yes | Metal5 | 674.36 | 400 |
| `gate113679` | unresolved | A1,I,I0,Z | 2.5195 | yes | Metal5 | 480.62 | 400 |
| `gate113684` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 499.67 | 400 |
| `gate113684` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 500.11 | 400 |
| `gate113684` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 500.11 | 400 |
| `gate114356` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 488.53 | 400 |
| `gate114356` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 505.11 | 400 |
| `gate114356` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 505.11 | 400 |
| `gate114362` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 466.56 | 400 |
| `gate114362` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 482.82 | 400 |
| `gate114362` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 487.73 | 400 |
| `gate115134` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 574.38 | 400 |
| `gate115687` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 546.85 | 400 |
| `gate115960` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 549.78 | 400 |
| `gate116240` | unresolved | A1,I,I0,Z | 2.5195 | yes | Metal5 | 463.10 | 400 |
| `gate116533` | unresolved | I,I0,Z | 2.0940 | yes | Metal3 | 434.67 | 400 |
| `gate116533` | unresolved | I,I0,Z | 2.0940 | yes | Metal4 | 444.24 | 400 |
| `gate116533` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 530.32 | 400 |
| `gate116745` | unresolved | I,I0,Z | 2.0940 | yes | Metal3 | 456.49 | 400 |
| `gate116745` | unresolved | I,I0,Z | 2.0940 | yes | Metal4 | 458.75 | 400 |
| `gate116745` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 500.92 | 400 |
| `gate117187` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 477.90 | 400 |
| `gate117187` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 478.90 | 400 |
| `gate117187` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 483.82 | 400 |
| `gate117846` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 478.01 | 400 |
| `gate117846` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 486.82 | 400 |
| `gate117846` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 486.82 | 400 |
| `gate117862` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 480.88 | 400 |
| `gate117862` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 487.17 | 400 |
| `gate117862` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 487.17 | 400 |
| `gate118324` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 478.78 | 400 |
| `gate118324` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 479.83 | 400 |
| `gate118324` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 491.92 | 400 |
| `gate120116` | unresolved | I0 | 0.9215 | yes | Metal3 | 524.42 | 400 |
| `gate120116` | unresolved | I0 | 0.9215 | yes | Metal4 | 524.74 | 400 |
| `gate120116` | unresolved | I0 | 0.9215 | yes | Metal5 | 546.34 | 400 |
| `gate120147` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 427.97 | 400 |
| `gate120147` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 439.05 | 400 |
| `gate120147` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 516.09 | 400 |
| `gate120154` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 502.75 | 400 |
| `gate120154` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 518.88 | 400 |
| `gate120154` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 573.94 | 400 |
| `gate120160` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 505.20 | 400 |
| `gate120160` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 509.08 | 400 |
| `gate120160` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 565.92 | 400 |
| `gate120161` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 404.08 | 400 |
| `gate120161` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 416.22 | 400 |
| `gate120161` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 475.35 | 400 |
| `gate120171` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 552.77 | 400 |
| `gate120171` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 553.23 | 400 |
| `gate120171` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 553.23 | 400 |
| `gate120302` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 483.85 | 400 |
| `gate120302` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 498.66 | 400 |
| `gate120302` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 592.82 | 400 |
| `gate120382` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 448.20 | 400 |
| `gate120382` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 448.66 | 400 |
| `gate120382` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 448.66 | 400 |
| `gate120393` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 483.19 | 400 |
| `gate120533` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 589.05 | 400 |
| `gate120533` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 596.78 | 400 |
| `gate120533` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 633.30 | 400 |
| `gate120539` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 524.92 | 400 |
| `gate120539` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 528.02 | 400 |
| `gate120539` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 528.02 | 400 |
| `gate120598` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 401.87 | 400 |
| `gate120598` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 406.03 | 400 |
| `gate120598` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 411.05 | 400 |
| `gate120635` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 457.80 | 400 |
| `gate120635` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 467.41 | 400 |
| `gate120635` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 545.05 | 400 |
| `gate120687` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 529.38 | 400 |
| `gate120687` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 530.34 | 400 |
| `gate120687` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 530.34 | 400 |
| `gate120691` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 479.02 | 400 |
| `gate120691` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 479.02 | 400 |
| `gate120691` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 479.02 | 400 |
| `gate120705` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 569.62 | 400 |
| `gate120705` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 569.62 | 400 |
| `gate120705` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 569.62 | 400 |
| `gate120917` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 542.54 | 400 |
| `gate120917` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 544.03 | 400 |
| `gate120917` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 544.03 | 400 |
| `gate120948` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 545.67 | 400 |
| `gate120948` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 545.67 | 400 |
| `gate120948` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 545.67 | 400 |
| `gate120961` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 546.32 | 400 |
| `gate120961` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 546.32 | 400 |
| `gate120961` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 546.32 | 400 |
| `gate121058` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 576.75 | 400 |
| `gate121058` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 576.75 | 400 |
| `gate121058` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 576.75 | 400 |
| `gate121061` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 548.06 | 400 |
| `gate121061` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 552.40 | 400 |
| `gate121061` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 558.44 | 400 |
| `gate121115` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 464.24 | 400 |
| `gate121115` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 464.24 | 400 |
| `gate121115` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 464.24 | 400 |
| `gate121120` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 400.40 | 400 |
| `gate121120` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 410.51 | 400 |
| `gate121147` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 449.36 | 400 |
| `gate121147` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 449.36 | 400 |
| `gate121147` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 449.36 | 400 |
| `gate121233` | unresolved | I0 | 0.9215 | yes | Metal3 | 455.63 | 400 |
| `gate121233` | unresolved | I0 | 0.9215 | yes | Metal4 | 460.68 | 400 |
| `gate121233` | unresolved | I0 | 0.9215 | yes | Metal5 | 460.68 | 400 |
| `gate121246` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 506.63 | 400 |
| `gate121246` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 506.63 | 400 |
| `gate121246` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 506.63 | 400 |
| `gate121409` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 488.32 | 400 |
| `gate121409` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 488.32 | 400 |
| `gate121409` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 488.32 | 400 |
| `gate121420` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 524.06 | 400 |
| `gate121420` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 524.06 | 400 |
| `gate121420` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 524.06 | 400 |
| `gate121422` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 472.74 | 400 |
| `gate121422` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 472.74 | 400 |
| `gate121422` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 472.74 | 400 |
| `gate121442` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 544.12 | 400 |
| `gate121442` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 544.12 | 400 |
| `gate121442` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 544.12 | 400 |
| `gate121452` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 466.07 | 400 |
| `gate121452` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 466.07 | 400 |
| `gate121452` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 466.07 | 400 |
| `gate121462` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 528.60 | 400 |
| `gate121462` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 528.60 | 400 |
| `gate121462` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 528.60 | 400 |
| `gate121480` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 522.40 | 400 |
| `gate121480` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 522.85 | 400 |
| `gate121480` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 522.85 | 400 |
| `gate121523` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 500.55 | 400 |
| `gate121523` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 500.55 | 400 |
| `gate121523` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 500.55 | 400 |
| `gate121720` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 511.81 | 400 |
| `gate121720` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 511.81 | 400 |
| `gate121720` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 511.81 | 400 |
| `gate121854` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 479.25 | 400 |
| `gate121854` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 479.25 | 400 |
| `gate121854` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 479.25 | 400 |

<!-- END GENERATED ANTENNA GROUPS -->

The klt report gives violating gates a label set, a gate area, and per-layer
areas. areas. All 120 violating gates in this run reach contacted diffusion, and all
violate on Metal5; 103 also violate on a lower layer, which the table above
lists as its own row. The protected-wire control below shows one
way the tools can disagree. Attribution of model differences on the SoC
requires a common net identity. Location data for these klt findings is
tracked in
[klayout-tools#11326](https://github.com/2AMLogic/klayout-tools/issues/11326).

## Router repair

The route is `layout/place_and_route.json` with
`max_antenna_repair_iterations: 8` and `antenna_repair_ratio_margin: 85`
(#221). The [router metrics](../route/soc_top_route_metrics.json) report 54
violating nets and 55 pins after the first detailed route, then 18/19, 5/5,
2/2, 0/0, 1/1, 0/0 and 0/0 after the repair passes, with 2,925 diodes in all
(72 before) and 0 violating nets and 0 pins at the end. The
[router net list](soc_top.router-antenna.json) names every flagged net and pin
per pass. The margin lowers the limit the repair works to; it does not change
how the router weights diffusion (`ANTENNAGATEPLUSDIFF 15` in the tech LEF,
against the deck's 2 for thin oxide).

**What it cleared.** Every Metal5 thin-gate group (`ANT.16_i_ANT.6`, 37 groups,
210 markers) is gone, and Metal3 (`ANT.16_i_ANT.4`) fell from 39 groups and 262
markers to 14 and 114. Of the 472 thin-gate markers in 76 groups, 114 in 14
remain.

**What is left.** All 14 thin-gate groups are Metal3 findings naming SRAM
`macro_q` nets. Nine have a deck ratio of 402.6 to 590.1 with 1.035 µm² of
credited diffusion, the macro's own output pin, so no antenna cell is credited
to them; all nine names are provisional. The router did not ask for a cell on
them at this margin; why is not established. The other five have 1.445 or
1.856 µm² credited (antenna cells on the net), have supported names, and are
just over the limit, at 400.7 to 410.5. The three `ANT.16_ii_ANT.3` Metal2
thick-gate groups (7 markers) are unchanged in all four streams: two are
unresolved and one names `u_fabric/u_dsram/u_array/macro_q[1][18]`
provisionally.

**What got worse.** `klt erc`, which gives diffusion no credit, reports fewer
gates (125 to 120) but more violating levels below Metal5: Metal3 79 to 101 and
Metal4 83 to 103. Its gates cannot be matched across streams by identity
([klayout-tools#11326](https://github.com/2AMLogic/klayout-tools/issues/11326)),
so which nets moved is not established.

**What was not tried.** Only margins 60, 75 and 85 were routed. Each
remaining group is an open defect (#221), listed above with its net, layer,
measured ratio and limit.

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
