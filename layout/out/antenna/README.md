# Antenna grading of the committed SoC route (#221)

Both antenna checks report violations on `layout/out/soc_top.gds`, SHA-256
`5f3112739b55d84eaf1148afb0c521d5fc36628106a5da71562e1beaa08feb6c`, the route
with eight antenna repair passes at the `gf180-sram` pin past the pin antenna
data (#221, `78d1e25`). The router's own check is clean on this stream; the
deck's and `klt erc`'s findings below are the open defects. The
[manifest](manifest.json) binds the reports, classification, the router's
flagged nets and four controls to this stream. The LVS and supply ERC records
cover the same GDS.

**The pin move made the deck's count worse, not better:** 479 markers in 79
groups, against 286 in 41 on the stream before it
(`36e46918…`, the same netlist and request at `eafc1c9`, whose LEF carries
no pin antenna data; its record is at commit `a037b3f`). The pin bump is the
only change between the two streams, so the difference is its effect; what it
cleared and what it grew is in [Router repair](#router-repair). The stream
before that (`7da170b8…`, one repair pass) was graded at 320 markers in 48
groups and 117 `klt erc` gates; its record is at commit `8b0b08f`.

| Tool | Model | Evidence |
|---|---|---|
| `klt erc` 0.10.10 with `--deck gf180mcu --pdk gf180mcu` | Cumulative conductor area divided by gate area, limit 400 for Metal1–Metal5. The report records whether the gate reaches contacted diffusion. The antenna ratio gives diffusion no credit. | [Manifest with the full report digest, all violating gate entries, and `klt erc --check`](soc_top.klt-erc-antenna.manifest.json) |
| OpenROAD `26Q4-1310-g98c6045c72` through klt 0.10.10 (`check_antennas`) | Side area (wire perimeter × thickness) divided by gate area and the diffusion the LEF declares, limit 400 for Metal1–Metal5 | [The router's flagged nets per pass](soc_top.router-antenna.json), from the route stage's log; the [route metrics](../route/soc_top_route_metrics.json) |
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

The PDK deck reports **479 markers in 79 groups**.

| Association | Groups | Markers |
|---|---:|---:|
| Supported | 72 | 445 |
| Provisional | 5 | 30 |
| Unresolved | 2 | 4 |

Supported candidates name 73 distinct routed nets. klt reports 125 violating gates, of which 5 have supported net names. Observed overlap covers 0 klt gates. Overlap is unknown where no common identity is established.

| Rule | Groups | Markers |
|---|---:|---:|
| `ANT.16_i_ANT.4` | 39 | 262 |
| `ANT.16_i_ANT.6` | 37 | 210 |
| `ANT.16_ii_ANT.3` | 3 | 7 |

| Rule | Layer | Ratio | Limit | Gate (µm²) | Credited diffusion (µm²) | Perimeter (µm) | Markers | Candidate names | klt overlap |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| `ANT.16_i_ANT.4` | Metal3 | 638.62 | 400 | 0.420 | 1.035 | 2944.74 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][31]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 631.13 | 400 | 0.420 | 1.035 | 2910.22 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][19]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 629.87 | 400 | 0.420 | 1.035 | 2904.42 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][4]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 614.81 | 400 | 0.420 | 1.035 | 2834.98 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][0]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 606.56 | 400 | 0.420 | 1.035 | 2796.90 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][1]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 604.86 | 400 | 0.420 | 1.035 | 2789.06 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][2]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 603.88 | 400 | 0.420 | 1.035 | 2784.58 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][16]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 599.27 | 400 | 0.420 | 1.035 | 2763.30 | 6 | `u_fabric/u_dsram/u_array/macro_q[0][2]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 591.25 | 400 | 0.420 | 1.035 | 2726.34 | 6 | `u_fabric/u_dsram/u_array/macro_q[0][3]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 590.83 | 400 | 0.420 | 1.035 | 2724.40 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][28]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 590.81 | 400 | 0.420 | 1.035 | 2724.30 | 7 | `u_fabric/u_dsram/u_array/macro_q[3][28]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 584.50 | 400 | 0.420 | 1.035 | 2695.18 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][3]` (provisional) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 584.21 | 400 | 0.420 | 1.035 | 2693.86 | 6 | `u_fabric/u_dsram/u_array/macro_q[0][4]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 584.05 | 400 | 0.420 | 1.035 | 2693.14 | 8 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][27]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 576.44 | 400 | 0.420 | 1.035 | 2658.02 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][5]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 560.69 | 400 | 0.420 | 1.035 | 2585.42 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][24]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 553.65 | 400 | 0.420 | 1.035 | 2552.94 | 7 | `u_fabric/u_dsram/u_array/macro_q[3][23]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 545.35 | 400 | 0.420 | 1.035 | 2514.66 | 6 | `u_fabric/u_dsram/u_array/macro_q[0][9]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 544.62 | 400 | 0.420 | 1.035 | 2511.30 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][9]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 537.58 | 400 | 0.420 | 1.035 | 2478.82 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][10]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 536.20 | 400 | 0.420 | 1.035 | 2472.50 | 8 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][29]` (provisional) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 530.05 | 400 | 0.420 | 1.035 | 2444.10 | 6 | `u_fabric/u_dsram/u_array/macro_q[0][11]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 529.12 | 400 | 0.420 | 1.035 | 2439.82 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][20]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 522.80 | 400 | 0.420 | 1.035 | 2410.70 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][12]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 521.54 | 400 | 0.420 | 1.035 | 2404.90 | 6 | `u_fabric/u_dsram/u_array/macro_q[0][12]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 510.37 | 400 | 0.420 | 1.035 | 2353.38 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][21]` (provisional) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 507.26 | 400 | 0.420 | 1.035 | 2339.02 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][14]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 505.03 | 400 | 0.420 | 1.035 | 2328.74 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][26]` (provisional) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 499.44 | 400 | 0.420 | 1.035 | 2302.98 | 6 | `u_fabric/u_dsram/u_array/macro_q[0][15]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 493.98 | 400 | 0.420 | 1.445 | 3028.62 | 13 | `u_fabric/u_dsram/u_array/macro_q[3][16]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 462.79 | 400 | 0.420 | 1.445 | 2837.42 | 9 | `u_fabric/u_dsram/u_array/macro_q[0][6]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 438.03 | 400 | 0.420 | 1.035 | 2019.82 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][26]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 434.63 | 400 | 0.420 | 1.035 | 2004.14 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][14]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 420.06 | 400 | 0.420 | 1.035 | 1936.94 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][12]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 420.02 | 400 | 0.420 | 1.035 | 1936.74 | 6 | `u_fabric/u_dsram/u_array/macro_q[3][12]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 412.00 | 400 | 0.420 | 1.035 | 1899.78 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][20]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 411.27 | 400 | 0.420 | 1.035 | 1896.42 | 6 | `u_fabric/u_dsram/u_array/macro_q[3][11]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 410.88 | 400 | 0.420 | 1.445 | 2519.14 | 8 | `u_fabric/u_dsram/u_array/macro_q[3][26]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 403.26 | 400 | 0.420 | 1.035 | 1859.46 | 6 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][10]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 1522.05 | 400 | 0.420 | 1.035 | 3184.80 | 5 | `u_fabric/u_dsram/u_array/macro_q[3][17]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 1511.88 | 400 | 0.420 | 1.035 | 3163.52 | 5 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][22]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 1458.36 | 400 | 0.420 | 1.035 | 3051.52 | 5 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][17]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 1382.89 | 400 | 0.420 | 1.035 | 2893.60 | 5 | `u_fabric/u_dsram/u_array/macro_q[0][7]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 1381.28 | 400 | 0.420 | 1.035 | 2890.24 | 10 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][8]` (supported), `u_fabric/u_dsram/u_array/macro_q[0][8]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 1376.23 | 400 | 0.420 | 1.035 | 2879.68 | 6 | `u_fabric/u_dsram/u_array/macro_q[3][18]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 1354.31 | 400 | 0.420 | 1.035 | 2833.80 | 5 | `u_fabric/u_dsram/u_array/macro_q[0][0]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 1332.57 | 400 | 0.420 | 1.035 | 2788.32 | 5 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][23]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 1318.65 | 400 | 0.420 | 1.035 | 2759.20 | 5 | `u_fabric/u_dsram/u_array/macro_q[3][25]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 1318.12 | 400 | 0.420 | 1.035 | 2758.08 | 5 | `u_fabric/u_dsram/u_array/macro_q[3][24]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 1317.05 | 400 | 0.420 | 1.035 | 2755.84 | 5 | `u_fabric/u_dsram/u_array/macro_q[3][31]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 1287.07 | 400 | 0.420 | 1.035 | 2693.12 | 5 | `u_fabric/u_dsram/u_array/macro_q[0][5]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 1243.18 | 400 | 0.420 | 1.035 | 2601.28 | 5 | `u_fabric/u_dsram/u_array/macro_q[0][10]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 1233.32 | 400 | 0.420 | 1.035 | 2580.64 | 6 | `u_fabric/u_dsram/u_array/macro_q[3][13]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 1093.84 | 400 | 0.420 | 1.035 | 2288.80 | 5 | `u_fabric/u_dsram/u_array/macro_q[0][14]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 1059.59 | 400 | 0.420 | 1.035 | 2217.12 | 5 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][15]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 1007.67 | 400 | 0.420 | 1.035 | 2108.48 | 5 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][15]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 966.45 | 400 | 0.420 | 1.035 | 2022.24 | 5 | `u_fabric/u_dsram/u_array/macro_q[3][15]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 891.94 | 400 | 0.420 | 1.035 | 1866.32 | 6 | `u_fabric/u_dsram/u_array/macro_q[3][21]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 816.58 | 400 | 0.420 | 1.035 | 1708.64 | 5 | `u_fabric/u_dsram/u_array/macro_q[3][20]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 770.55 | 400 | 0.420 | 1.035 | 1612.32 | 5 | `u_fabric/u_dsram/u_array/macro_q[0][20]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 749.14 | 400 | 0.420 | 1.035 | 1567.52 | 5 | `u_fabric/u_dsram/u_array/macro_q[0][25]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 732.54 | 400 | 0.420 | 1.035 | 1532.80 | 5 | `u_fabric/u_dsram/u_array/macro_q[0][24]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 712.74 | 400 | 0.420 | 1.035 | 1491.36 | 5 | `u_fabric/u_dsram/u_array/macro_q[1][1]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 702.57 | 400 | 0.420 | 1.035 | 1470.08 | 5 | `u_fabric/u_dsram/u_array/macro_q[3][0]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 687.05 | 400 | 0.420 | 1.035 | 1437.60 | 5 | `u_fabric/u_dsram/u_array/macro_q[3][14]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 664.66 | 400 | 0.420 | 1.035 | 1390.76 | 6 | `u_fabric/u_dsram/u_array/macro_q[3][19]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 660.28 | 400 | 0.420 | 1.035 | 1381.60 | 5 | `u_fabric/u_dsram/u_array/macro_q[1][6]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 547.96 | 400 | 0.420 | 1.445 | 1524.52 | 7 | `VDD` (provisional), `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[2][17]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 542.08 | 400 | 0.420 | 1.445 | 1508.16 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][21]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 527.02 | 400 | 0.420 | 1.445 | 1466.28 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][6]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 522.75 | 400 | 0.420 | 1.445 | 1454.40 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][11]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 515.11 | 400 | 0.420 | 1.445 | 1433.12 | 7 | `VDD` (provisional), `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[1][7]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 513.90 | 400 | 0.420 | 1.445 | 1429.76 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][4]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 463.98 | 400 | 0.420 | 1.445 | 1290.88 | 7 | `u_fabric/u_dsram/u_array/macro_q[0][22]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 417.27 | 400 | 0.420 | 1.035 | 873.12 | 5 | `u_fabric/u_dsram/u_array/macro_q[0][1]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 413.10 | 400 | 0.420 | 1.445 | 1149.32 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[2][18]` (supported) | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 481.49 | 400 | 0.501 | 0.000 | 447.16 | 2 | — | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 478.28 | 400 | 0.501 | 0.000 | 444.18 | 3 | `u_fabric/u_dsram/u_array/macro_q[1][18]` (provisional) | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 477.46 | 400 | 0.501 | 0.000 | 443.42 | 2 | — | unknown |

The router's own check flagged 56 nets and 58 pins after route pass 0, 10 nets and 10 pins after route pass 1, 4 nets and 4 pins after route pass 2, 0 nets and 0 pins after route pass 3 to 7 (pass 0 is the first route, before any repair; pass k is the reroute after repair pass k), and 0 nets and 0 pins on the final route, with 72 diodes inserted in all. The [router net list](soc_top.router-antenna.json) names each net and pin flagged for repair with the layer, the router's side-area ratio and the limit it exceeded.

klt erc reports **125 violating gates**. Each is an open defect under its model, which gives diffusion no credit. A gate whose net identity is not established is `unresolved`.

| Gate | Net | Pin labels | Gate (µm²) | Contacted diffusion | Layer | Ratio | Limit |
|---|---|---|---:|---|---|---:|---:|
| `gate134` | unresolved | I,I0,I1,Z | 5.0860 | yes | Metal5 | 465.24 | 400 |
| `gate172` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal2 | 423.92 | 400 |
| `gate172` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal3 | 440.11 | 400 |
| `gate172` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal4 | 440.11 | 400 |
| `gate172` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal5 | 440.11 | 400 |
| `gate67305` | unresolved | I0 | 0.9215 | yes | Metal5 | 486.14 | 400 |
| `gate67315` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 490.78 | 400 |
| `gate67325` | unresolved | I0 | 0.9215 | yes | Metal5 | 469.58 | 400 |
| `gate67330` | unresolved | I0 | 0.9215 | yes | Metal5 | 482.84 | 400 |
| `gate67726` | unresolved | I3 | 0.9215 | yes | Metal5 | 862.07 | 400 |
| `gate67731` | unresolved | I3 | 0.9215 | yes | Metal5 | 790.67 | 400 |
| `gate67736` | unresolved | I3 | 0.9215 | yes | Metal5 | 656.66 | 400 |
| `gate67741` | unresolved | I3 | 0.9215 | yes | Metal5 | 663.32 | 400 |
| `gate67746` | unresolved | I3 | 0.9215 | yes | Metal5 | 699.04 | 400 |
| `gate67759` | unresolved | I3 | 0.9215 | yes | Metal5 | 763.70 | 400 |
| `gate67764` | unresolved | I3 | 0.9215 | yes | Metal5 | 759.49 | 400 |
| `gate67769` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 542.08 | 400 |
| `gate67769` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 542.08 | 400 |
| `gate67769` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 542.08 | 400 |
| `gate67790` | unresolved | I3 | 0.9215 | yes | Metal5 | 760.18 | 400 |
| `gate67791` | unresolved | I0 | 0.9215 | yes | Metal5 | 773.02 | 400 |
| `gate67794` | unresolved | I0 | 0.9215 | yes | Metal3 | 423.02 | 400 |
| `gate67794` | unresolved | I0 | 0.9215 | yes | Metal4 | 429.83 | 400 |
| `gate67794` | unresolved | I0 | 0.9215 | yes | Metal5 | 638.07 | 400 |
| `gate67796` | unresolved | I0 | 0.9215 | yes | Metal3 | 514.07 | 400 |
| `gate67796` | unresolved | I0 | 0.9215 | yes | Metal4 | 514.07 | 400 |
| `gate67796` | unresolved | I0 | 0.9215 | yes | Metal5 | 514.07 | 400 |
| `gate67798` | unresolved | I0 | 0.9215 | yes | Metal3 | 507.63 | 400 |
| `gate67798` | unresolved | I0 | 0.9215 | yes | Metal4 | 507.63 | 400 |
| `gate67798` | unresolved | I0 | 0.9215 | yes | Metal5 | 507.63 | 400 |
| `gate67800` | unresolved | I0 | 0.9215 | yes | Metal3 | 502.72 | 400 |
| `gate67800` | unresolved | I0 | 0.9215 | yes | Metal4 | 502.72 | 400 |
| `gate67800` | unresolved | I0 | 0.9215 | yes | Metal5 | 502.72 | 400 |
| `gate67802` | unresolved | I0 | 0.9215 | yes | Metal5 | 745.37 | 400 |
| `gate67804` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 586.35 | 400 |
| `gate67804` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 586.35 | 400 |
| `gate67804` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 586.35 | 400 |
| `gate67806` | unresolved | I0 | 0.9215 | yes | Metal5 | 797.20 | 400 |
| `gate67808` | unresolved | I0 | 0.9215 | yes | Metal5 | 796.06 | 400 |
| `gate67810` | unresolved | I0 | 0.9215 | yes | Metal3 | 475.45 | 400 |
| `gate67810` | unresolved | I0 | 0.9215 | yes | Metal4 | 475.45 | 400 |
| `gate67810` | unresolved | I0 | 0.9215 | yes | Metal5 | 475.45 | 400 |
| `gate67812` | unresolved | I0 | 0.9215 | yes | Metal5 | 729.26 | 400 |
| `gate67814` | unresolved | I0 | 0.9215 | yes | Metal3 | 464.78 | 400 |
| `gate67814` | unresolved | I0 | 0.9215 | yes | Metal4 | 464.78 | 400 |
| `gate67814` | unresolved | I0 | 0.9215 | yes | Metal5 | 464.78 | 400 |
| `gate67816` | unresolved | I0 | 0.9215 | yes | Metal3 | 459.02 | 400 |
| `gate67816` | unresolved | I0 | 0.9215 | yes | Metal4 | 459.02 | 400 |
| `gate67816` | unresolved | I0 | 0.9215 | yes | Metal5 | 459.02 | 400 |
| `gate67818` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 420.87 | 400 |
| `gate67818` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 420.87 | 400 |
| `gate67820` | unresolved | I0 | 0.9215 | yes | Metal5 | 648.12 | 400 |
| `gate67822` | unresolved | I0 | 0.9215 | yes | Metal3 | 443.60 | 400 |
| `gate67822` | unresolved | I0 | 0.9215 | yes | Metal4 | 443.60 | 400 |
| `gate67822` | unresolved | I0 | 0.9215 | yes | Metal5 | 443.60 | 400 |
| `gate67847` | unresolved | I1 | 0.9215 | yes | Metal5 | 463.37 | 400 |
| `gate67857` | unresolved | I1 | 0.9215 | yes | Metal5 | 431.37 | 400 |
| `gate67947` | unresolved | I3 | 0.9215 | yes | Metal5 | 451.26 | 400 |
| `gate69166` | unresolved | I0,Z | 0.5235 | yes | Metal2 | 736.34 | 400 |
| `gate69166` | unresolved | I0,Z | 0.5235 | yes | Metal3 | 1513.75 | 400 |
| `gate69166` | unresolved | I0,Z | 0.5235 | yes | Metal4 | 1632.48 | 400 |
| `gate69166` | unresolved | I0,Z | 0.5235 | yes | Metal5 | 2249.34 | 400 |
| `gate69227` | unresolved | A1,I0,Z | 2.5195 | yes | Metal3 | 427.19 | 400 |
| `gate69227` | unresolved | A1,I0,Z | 2.5195 | yes | Metal4 | 446.73 | 400 |
| `gate69227` | unresolved | A1,I0,Z | 2.5195 | yes | Metal5 | 707.06 | 400 |
| `gate69236` | unresolved | I0,Z | 0.5235 | yes | Metal2 | 698.16 | 400 |
| `gate69236` | unresolved | I0,Z | 0.5235 | yes | Metal3 | 1851.64 | 400 |
| `gate69236` | unresolved | I0,Z | 0.5235 | yes | Metal4 | 1974.56 | 400 |
| `gate69236` | unresolved | I0,Z | 0.5235 | yes | Metal5 | 1974.56 | 400 |
| `gate69298` | unresolved | I0,Z | 0.5235 | yes | Metal2 | 727.38 | 400 |
| `gate69298` | unresolved | I0,Z | 0.5235 | yes | Metal3 | 1417.67 | 400 |
| `gate69298` | unresolved | I0,Z | 0.5235 | yes | Metal4 | 1512.84 | 400 |
| `gate69298` | unresolved | I0,Z | 0.5235 | yes | Metal5 | 2301.97 | 400 |
| `gate69851` | unresolved | A2,ZN | 1.0570 | yes | Metal3 | 666.55 | 400 |
| `gate69851` | unresolved | A2,ZN | 1.0570 | yes | Metal4 | 671.10 | 400 |
| `gate69851` | unresolved | A2,ZN | 1.0570 | yes | Metal5 | 937.73 | 400 |
| `gate69885` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 594.40 | 400 |
| `gate69885` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 594.40 | 400 |
| `gate69885` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 594.40 | 400 |
| `gate70125` | unresolved | I,Z | 1.6800 | yes | Metal5 | 488.05 | 400 |
| `gate70160` | unresolved | I3 | 0.9215 | yes | Metal3 | 490.41 | 400 |
| `gate70160` | unresolved | I3 | 0.9215 | yes | Metal4 | 490.41 | 400 |
| `gate70160` | unresolved | I3 | 0.9215 | yes | Metal5 | 490.41 | 400 |
| `gate70212` | unresolved | I3 | 0.9215 | yes | Metal3 | 509.51 | 400 |
| `gate70212` | unresolved | I3 | 0.9215 | yes | Metal4 | 509.51 | 400 |
| `gate70212` | unresolved | I3 | 0.9215 | yes | Metal5 | 509.51 | 400 |
| `gate70460` | unresolved | I3 | 0.9215 | yes | Metal5 | 580.15 | 400 |
| `gate70512` | unresolved | I3 | 0.9215 | yes | Metal5 | 524.52 | 400 |
| `gate70516` | unresolved | I0,Z | 0.5235 | yes | Metal2 | 738.54 | 400 |
| `gate70516` | unresolved | I0,Z | 0.5235 | yes | Metal3 | 1436.55 | 400 |
| `gate70516` | unresolved | I0,Z | 0.5235 | yes | Metal4 | 1573.76 | 400 |
| `gate70516` | unresolved | I0,Z | 0.5235 | yes | Metal5 | 2318.65 | 400 |
| `gate70519` | unresolved | I0,Z | 0.5235 | yes | Metal2 | 846.22 | 400 |
| `gate70519` | unresolved | I0,Z | 0.5235 | yes | Metal3 | 1986.86 | 400 |
| `gate70519` | unresolved | I0,Z | 0.5235 | yes | Metal4 | 2006.51 | 400 |
| `gate70519` | unresolved | I0,Z | 0.5235 | yes | Metal5 | 2044.54 | 400 |
| `gate70529` | unresolved | I0,Z | 0.5235 | yes | Metal2 | 738.43 | 400 |
| `gate70529` | unresolved | I0,Z | 0.5235 | yes | Metal3 | 1896.19 | 400 |
| `gate70529` | unresolved | I0,Z | 0.5235 | yes | Metal4 | 1976.08 | 400 |
| `gate70529` | unresolved | I0,Z | 0.5235 | yes | Metal5 | 1976.08 | 400 |
| `gate70546` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 563.18 | 400 |
| `gate70546` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 563.18 | 400 |
| `gate70546` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 563.18 | 400 |
| `gate71035` | unresolved | I3 | 0.9215 | yes | Metal5 | 723.79 | 400 |
| `gate71052` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 511.92 | 400 |
| `gate71052` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 518.62 | 400 |
| `gate71052` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 518.62 | 400 |
| `gate71053` | unresolved | I3 | 0.9215 | yes | Metal3 | 494.70 | 400 |
| `gate71053` | unresolved | I3 | 0.9215 | yes | Metal4 | 501.37 | 400 |
| `gate71053` | unresolved | I3 | 0.9215 | yes | Metal5 | 533.82 | 400 |
| `gate71068` | unresolved | I3 | 0.9215 | yes | Metal3 | 476.09 | 400 |
| `gate71068` | unresolved | I3 | 0.9215 | yes | Metal4 | 483.88 | 400 |
| `gate71068` | unresolved | I3 | 0.9215 | yes | Metal5 | 507.88 | 400 |
| `gate75559` | `u_fabric/timer_rdata[7]` | A1,I,Q | 0.5200 | yes | Metal3 | 405.73 | 400 |
| `gate75559` | `u_fabric/timer_rdata[7]` | A1,I,Q | 0.5200 | yes | Metal4 | 474.80 | 400 |
| `gate75559` | `u_fabric/timer_rdata[7]` | A1,I,Q | 0.5200 | yes | Metal5 | 474.80 | 400 |
| `gate75596` | `u_fabric/timer_rdata[4]` | A1,I,Q | 0.5200 | yes | Metal3 | 468.00 | 400 |
| `gate75596` | `u_fabric/timer_rdata[4]` | A1,I,Q | 0.5200 | yes | Metal4 | 494.55 | 400 |
| `gate75596` | `u_fabric/timer_rdata[4]` | A1,I,Q | 0.5200 | yes | Metal5 | 494.55 | 400 |
| `gate75935` | `u_fabric/timer_rdata[6]` | A1,Q | 0.5200 | yes | Metal3 | 404.75 | 400 |
| `gate75935` | `u_fabric/timer_rdata[6]` | A1,Q | 0.5200 | yes | Metal4 | 443.26 | 400 |
| `gate75935` | `u_fabric/timer_rdata[6]` | A1,Q | 0.5200 | yes | Metal5 | 443.26 | 400 |
| `gate76208` | `u_fabric/timer_rdata[3]` | A1,Q | 0.5200 | yes | Metal4 | 440.36 | 400 |
| `gate76208` | `u_fabric/timer_rdata[3]` | A1,Q | 0.5200 | yes | Metal5 | 468.68 | 400 |
| `gate76724` | unresolved | I0,Z | 0.5235 | yes | Metal2 | 739.42 | 400 |
| `gate76724` | unresolved | I0,Z | 0.5235 | yes | Metal3 | 1894.43 | 400 |
| `gate76724` | unresolved | I0,Z | 0.5235 | yes | Metal4 | 1989.31 | 400 |
| `gate76724` | unresolved | I0,Z | 0.5235 | yes | Metal5 | 1989.31 | 400 |
| `gate103797` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 676.37 | 400 |
| `gate105276` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 490.99 | 400 |
| `gate105276` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 503.50 | 400 |
| `gate105276` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 503.50 | 400 |
| `gate105922` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 448.26 | 400 |
| `gate105922` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 463.45 | 400 |
| `gate105922` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 522.16 | 400 |
| `gate106459` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 486.79 | 400 |
| `gate106459` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 500.54 | 400 |
| `gate106459` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 504.29 | 400 |
| `gate107928` | unresolved | A1,I0,Z | 2.5195 | yes | Metal4 | 418.68 | 400 |
| `gate107928` | unresolved | A1,I0,Z | 2.5195 | yes | Metal5 | 418.68 | 400 |
| `gate108910` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 494.29 | 400 |
| `gate108910` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 498.89 | 400 |
| `gate108910` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 510.81 | 400 |
| `gate109409` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 468.96 | 400 |
| `gate109409` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 493.73 | 400 |
| `gate109409` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 506.50 | 400 |
| `gate111718` | unresolved | I,I0,Z | 1.9450 | yes | Metal5 | 664.99 | 400 |
| `gate113657` | unresolved | A1,I0,Z | 2.5195 | yes | Metal4 | 406.62 | 400 |
| `gate113657` | unresolved | A1,I0,Z | 2.5195 | yes | Metal5 | 422.58 | 400 |
| `gate113661` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 499.48 | 400 |
| `gate113661` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 500.49 | 400 |
| `gate113661` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 500.49 | 400 |
| `gate114368` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 496.62 | 400 |
| `gate114368` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 504.53 | 400 |
| `gate114368` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 504.53 | 400 |
| `gate114374` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 483.01 | 400 |
| `gate114374` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 485.81 | 400 |
| `gate114374` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 485.81 | 400 |
| `gate114681` | unresolved | A1,I0,Z | 2.5195 | yes | Metal3 | 417.15 | 400 |
| `gate114681` | unresolved | A1,I0,Z | 2.5195 | yes | Metal4 | 418.63 | 400 |
| `gate114681` | unresolved | A1,I0,Z | 2.5195 | yes | Metal5 | 418.63 | 400 |
| `gate115029` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 493.88 | 400 |
| `gate115029` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 497.43 | 400 |
| `gate115029` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 497.43 | 400 |
| `gate115307` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 487.95 | 400 |
| `gate115307` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 491.19 | 400 |
| `gate115307` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 491.19 | 400 |
| `gate115698` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 468.64 | 400 |
| `gate115698` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 472.04 | 400 |
| `gate115698` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 472.04 | 400 |
| `gate115708` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 476.69 | 400 |
| `gate115708` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 487.63 | 400 |
| `gate115708` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 492.54 | 400 |
| `gate115959` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 432.76 | 400 |
| `gate115959` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 442.27 | 400 |
| `gate115959` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 517.67 | 400 |
| `gate116989` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 451.82 | 400 |
| `gate116989` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 454.67 | 400 |
| `gate116989` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 503.24 | 400 |
| `gate117268` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 480.75 | 400 |
| `gate117268` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 481.42 | 400 |
| `gate117268` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 481.42 | 400 |
| `gate117898` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 485.73 | 400 |
| `gate117898` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 485.73 | 400 |
| `gate117898` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 485.73 | 400 |
| `gate117902` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 472.67 | 400 |
| `gate117902` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 477.41 | 400 |
| `gate117902` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 489.51 | 400 |
| `gate118321` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 487.44 | 400 |
| `gate118321` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 487.94 | 400 |
| `gate118321` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 487.94 | 400 |
| `gate120058` | unresolved | I0 | 0.9215 | yes | Metal3 | 523.80 | 400 |
| `gate120058` | unresolved | I0 | 0.9215 | yes | Metal4 | 524.74 | 400 |
| `gate120058` | unresolved | I0 | 0.9215 | yes | Metal5 | 546.34 | 400 |
| `gate120381` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 471.03 | 400 |
| `gate120381` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 472.96 | 400 |
| `gate120381` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 472.96 | 400 |
| `gate120464` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 512.76 | 400 |
| `gate120497` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 520.85 | 400 |
| `gate120497` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 525.97 | 400 |
| `gate120497` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 550.99 | 400 |
| `gate120557` | unresolved | I3 | 0.9215 | yes | Metal5 | 861.38 | 400 |
| `gate120621` | unresolved | I0 | 0.9215 | yes | Metal3 | 400.27 | 400 |
| `gate120621` | unresolved | I0 | 0.9215 | yes | Metal4 | 403.19 | 400 |
| `gate120621` | unresolved | I0 | 0.9215 | yes | Metal5 | 403.19 | 400 |
| `gate120625` | unresolved | I0 | 0.9215 | yes | Metal5 | 427.75 | 400 |
| `gate120667` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 532.73 | 400 |
| `gate120667` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 538.16 | 400 |
| `gate120667` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 538.16 | 400 |
| `gate120675` | unresolved | I3 | 0.9215 | yes | Metal5 | 604.21 | 400 |
| `gate120837` | unresolved | I3 | 0.9215 | yes | Metal3 | 526.93 | 400 |
| `gate120837` | unresolved | I3 | 0.9215 | yes | Metal4 | 526.93 | 400 |
| `gate120837` | unresolved | I3 | 0.9215 | yes | Metal5 | 526.93 | 400 |
| `gate120840` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 467.97 | 400 |
| `gate120842` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 524.02 | 400 |
| `gate120842` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 525.18 | 400 |
| `gate120842` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 525.18 | 400 |
| `gate120845` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 498.75 | 400 |
| `gate120845` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 504.23 | 400 |
| `gate120845` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 515.67 | 400 |
| `gate120856` | unresolved | I0 | 0.9215 | yes | Metal5 | 631.35 | 400 |
| `gate120858` | unresolved | I3 | 0.9215 | yes | Metal3 | 519.82 | 400 |
| `gate120858` | unresolved | I3 | 0.9215 | yes | Metal4 | 520.76 | 400 |
| `gate120858` | unresolved | I3 | 0.9215 | yes | Metal5 | 520.76 | 400 |
| `gate120867` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 444.68 | 400 |
| `gate120873` | unresolved | I,I1 | 0.9215 | yes | Metal5 | 421.74 | 400 |
| `gate120875` | unresolved | I0 | 0.9215 | yes | Metal5 | 795.48 | 400 |
| `gate120877` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 695.31 | 400 |
| `gate120879` | unresolved | I3 | 0.9215 | yes | Metal3 | 405.80 | 400 |
| `gate120879` | unresolved | I3 | 0.9215 | yes | Metal4 | 405.80 | 400 |
| `gate120879` | unresolved | I3 | 0.9215 | yes | Metal5 | 405.80 | 400 |
| `gate120882` | unresolved | I0 | 0.9215 | yes | Metal3 | 449.72 | 400 |
| `gate120882` | unresolved | I0 | 0.9215 | yes | Metal4 | 459.88 | 400 |
| `gate120882` | unresolved | I0 | 0.9215 | yes | Metal5 | 459.88 | 400 |
| `gate120909` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 482.09 | 400 |
| `gate120909` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 483.68 | 400 |
| `gate120909` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 483.68 | 400 |
| `gate120915` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 545.18 | 400 |
| `gate120915` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 548.74 | 400 |
| `gate120915` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 548.74 | 400 |
| `gate120952` | unresolved | I,I2 | 0.9215 | yes | Metal5 | 483.00 | 400 |
| `gate120955` | unresolved | I3 | 0.9215 | yes | Metal5 | 828.54 | 400 |
| `gate120962` | unresolved | I3 | 0.9215 | yes | Metal3 | 539.96 | 400 |
| `gate120962` | unresolved | I3 | 0.9215 | yes | Metal4 | 539.96 | 400 |
| `gate120962` | unresolved | I3 | 0.9215 | yes | Metal5 | 539.96 | 400 |
| `gate120973` | unresolved | I,I1 | 0.9215 | yes | Metal5 | 446.73 | 400 |
| `gate121063` | unresolved | I3 | 0.9215 | yes | Metal5 | 779.54 | 400 |
| `gate121109` | unresolved | I0 | 0.9215 | yes | Metal3 | 462.32 | 400 |
| `gate121109` | unresolved | I0 | 0.9215 | yes | Metal4 | 462.32 | 400 |
| `gate121109` | unresolved | I0 | 0.9215 | yes | Metal5 | 462.32 | 400 |
| `gate121114` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 482.87 | 400 |
| `gate121114` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 507.63 | 400 |
| `gate121114` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 514.17 | 400 |
| `gate121129` | unresolved | I3 | 0.9215 | yes | Metal3 | 400.99 | 400 |
| `gate121129` | unresolved | I3 | 0.9215 | yes | Metal4 | 400.99 | 400 |
| `gate121129` | unresolved | I3 | 0.9215 | yes | Metal5 | 400.99 | 400 |
| `gate121144` | unresolved | I0 | 0.9215 | yes | Metal3 | 449.94 | 400 |
| `gate121144` | unresolved | I0 | 0.9215 | yes | Metal4 | 449.94 | 400 |
| `gate121144` | unresolved | I0 | 0.9215 | yes | Metal5 | 449.94 | 400 |
| `gate121164` | unresolved | I0 | 0.9215 | yes | Metal3 | 546.62 | 400 |
| `gate121164` | unresolved | I0 | 0.9215 | yes | Metal4 | 546.62 | 400 |
| `gate121164` | unresolved | I0 | 0.9215 | yes | Metal5 | 546.62 | 400 |
| `gate121202` | unresolved | I3 | 0.9215 | yes | Metal3 | 505.34 | 400 |
| `gate121202` | unresolved | I3 | 0.9215 | yes | Metal4 | 505.34 | 400 |
| `gate121202` | unresolved | I3 | 0.9215 | yes | Metal5 | 505.34 | 400 |
| `gate121413` | unresolved | I3 | 0.9215 | yes | Metal3 | 490.98 | 400 |
| `gate121413` | unresolved | I3 | 0.9215 | yes | Metal4 | 490.98 | 400 |
| `gate121413` | unresolved | I3 | 0.9215 | yes | Metal5 | 490.98 | 400 |
| `gate121424` | unresolved | I0 | 0.9215 | yes | Metal3 | 519.83 | 400 |
| `gate121424` | unresolved | I0 | 0.9215 | yes | Metal4 | 519.83 | 400 |
| `gate121424` | unresolved | I0 | 0.9215 | yes | Metal5 | 519.83 | 400 |
| `gate121426` | unresolved | I0 | 0.9215 | yes | Metal3 | 471.22 | 400 |
| `gate121426` | unresolved | I0 | 0.9215 | yes | Metal4 | 471.22 | 400 |
| `gate121426` | unresolved | I0 | 0.9215 | yes | Metal5 | 471.22 | 400 |
| `gate121430` | unresolved | I0 | 0.9215 | yes | Metal3 | 541.40 | 400 |
| `gate121430` | unresolved | I0 | 0.9215 | yes | Metal4 | 541.40 | 400 |
| `gate121430` | unresolved | I0 | 0.9215 | yes | Metal5 | 541.40 | 400 |
| `gate121463` | unresolved | I3 | 0.9215 | yes | Metal3 | 493.37 | 400 |
| `gate121463` | unresolved | I3 | 0.9215 | yes | Metal4 | 493.37 | 400 |
| `gate121463` | unresolved | I3 | 0.9215 | yes | Metal5 | 493.37 | 400 |
| `gate121466` | unresolved | I0 | 0.9215 | yes | Metal3 | 525.09 | 400 |
| `gate121466` | unresolved | I0 | 0.9215 | yes | Metal4 | 525.09 | 400 |
| `gate121466` | unresolved | I0 | 0.9215 | yes | Metal5 | 525.09 | 400 |
| `gate121472` | unresolved | I0 | 0.9215 | yes | Metal3 | 517.82 | 400 |
| `gate121472` | unresolved | I0 | 0.9215 | yes | Metal4 | 517.82 | 400 |
| `gate121472` | unresolved | I0 | 0.9215 | yes | Metal5 | 517.82 | 400 |
| `gate121565` | unresolved | I0 | 0.9215 | yes | Metal3 | 497.47 | 400 |
| `gate121565` | unresolved | I0 | 0.9215 | yes | Metal4 | 497.47 | 400 |
| `gate121565` | unresolved | I0 | 0.9215 | yes | Metal5 | 497.47 | 400 |
| `gate121739` | unresolved | I3 | 0.9215 | yes | Metal3 | 540.33 | 400 |
| `gate121739` | unresolved | I3 | 0.9215 | yes | Metal4 | 540.33 | 400 |
| `gate121739` | unresolved | I3 | 0.9215 | yes | Metal5 | 540.33 | 400 |
| `gate121854` | unresolved | I0 | 0.9215 | yes | Metal3 | 478.16 | 400 |
| `gate121854` | unresolved | I0 | 0.9215 | yes | Metal4 | 478.16 | 400 |
| `gate121854` | unresolved | I0 | 0.9215 | yes | Metal5 | 478.16 | 400 |

<!-- END GENERATED ANTENNA GROUPS -->

The klt report gives violating gates a label set, a gate area, and per-layer
areas. All violating gates in this run reach contacted diffusion, and every
one of them violates on Metal5; 83 also violate on a lower layer, which the
table above lists as its own row. The protected-wire control below shows one
way the tools can disagree. Attribution of model differences on the SoC
requires a common net identity. Location data for these klt findings is
tracked in
[klayout-tools#11326](https://github.com/2AMLogic/klayout-tools/issues/11326).

## Router repair

The route is the request with `max_antenna_repair_iterations: 8` (#221),
unchanged, at the `gf180-sram` pin `78d1e25`
([`spec/sram-macro-pin-antenna-decision.md`](../../../spec/sram-macro-pin-antenna-decision.md)).
The [router metrics](../route/soc_top_route_metrics.json) report 56 violating
nets and 58 pins after the first detailed route, where the stream before the
pin move reported 242 and 293. The first `repair_antennas` inserted 58 diodes
and its reroute left 10 nets and 10 pins; the second inserted 10 and left 4
and 4; the third inserted 4 and left none. The five further passes found
nothing to repair: 72 diodes in all, against 336 before, and 0 violating nets
and 0 pins at the end. The [router net list](soc_top.router-antenna.json)
names every flagged net and pin per pass with its layer, the router's
side-area ratio and the limit.

**What the pin move cleared.** The four `ANT.16_i_ANT.3` groups on Metal2 (16
markers) are gone. They were the SRAM clock and address candidates; with
`ANTENNAGATEAREA` on the macro's `CLK` pin the router now sees the gates
behind it, flagged `u_fabric/delaynet_14_clk_i` and its neighbours on the
first pass, and repaired them.

**What it made worse.** The deck reports 38 more groups in all (41 to 79):
`ANT.16_i_ANT.4` on Metal3 gained 10 (29 groups and 223 markers to 39 and
262), `ANT.16_i_ANT.6` on Metal5 gained 32 (5 and 40 to 37 and 210), and the
four Metal2 thin-gate groups above are gone. The Metal3 and Metal5 changes are
not only additions. Comparing the distinct `macro_q` candidate names, supported
and provisional, within each rule across the two committed classifications:

| Rule | Layer | Previous stream only | Both | This stream only |
|---|---|---:|---:|---:|
| `ANT.16_i_ANT.4` | Metal3 | 8 | 21 | 18 |
| `ANT.16_i_ANT.6` | Metal5 | 4 | 1 | 37 |

So some findings of the previous stream are no longer reported under the same
rule and net. For example, its supported Metal5 finding at ratio 522.75 on
`u_fabric/g_isram_1rw.u_isram/u_array/macro_q[1][4]` has no `ANT.16_i_ANT.6` row above.

All 76 thin-gate groups of this stream are on SRAM `macro_q` nets. On 64 of
them no candidate carries an antenna cell, and the deck's only credited
diffusion is the 1.035 µm² of the macro's own output pin. The signal net
carries exactly one cell in the other 12 (1.445 µm² credited in 11 of them).
Two of those 12 are Metal5 groups that also have a provisional `VDD`
candidate listing all 72 cells; that is not a diode count for the signal net,
and the post-route Verilog connects one cell each (`ANTENNA_22` on
`macro_q[2][17]`, `ANTENNA_62` on `macro_q[1][7]` of the instruction SRAM). On
the previous stream all but one of the 34 thin-gate `macro_q` groups had a
candidate with antenna cells. The cause is the two models' weights. The router
credits the pin's new `ANTENNADIFFAREA` at the tech LEF's
`ANTENNAGATEPLUSDIFF 15` (0.420 + 15 × 1.035 = 15.9 µm² of denominator), so a
net such as `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][31]`, with
2,944.74 µm of Metal3 perimeter, passes the router's check and
gets no diode. The deck credits the same area at the thin-oxide `MF` of 2
(0.420 + 2 × 1.035 = 2.49 µm²) and rates that net at 638.62 against
400. Before the pin data the router saw no macro diffusion, flagged the net
and inserted a cell; the deck then failed it by the smaller margins the
previous record lists.

`ANT.16_ii_ANT.3` on Metal2 (thick gate, 3 groups, 7 markers) is unchanged:
two groups have no candidate and are unresolved, and one names
`u_fabric/u_dsram/u_array/macro_q[1][18]` provisionally.

**What was tried, and what is left.** More repair passes are not the answer:
the router's check is clean and passes 4 to 8 found nothing. The pin move was
the flow's own means for the Metal2 groups and it cleared them; on the
`macro_q` groups it worked against the deck. The flow has no means to insert
a diode the router does not ask for, nor to make the repair model weight
diffusion as the deck does. That gap is filed as [2AMLogic/klayout-tools#11366](https://github.com/2AMLogic/klayout-tools/issues/11366).
Going back to the old pin is not available either ("No way back" in
[`spec/sram-macro-pin-decision.md`](../../../spec/sram-macro-pin-decision.md),
which the pin record extends): the old LEF hides real gates from the router.
Each remaining group is therefore an open defect (#221), listed above with
its net, layer, measured ratio and limit.

Cell placement and the diffusion the deck credits at a given layer are
separate measurements. The [post-route Verilog](../route/soc_top.v) connects
72 antenna cells, 264 fewer than the stream before the pin move.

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
