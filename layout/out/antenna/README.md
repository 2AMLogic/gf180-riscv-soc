# Antenna grading of the committed SoC route (#221)

Both antenna checks report violations on `layout/out/soc_top.gds`, SHA-256
`36e46918549da0bad99a1264f93d8710a5890dec62eb436ad96b41037aad49d0`, the route
with eight antenna repair passes (#221). The router's own check is clean on
this stream; the deck's and `klt erc`'s findings below are the open defects.
The [manifest](manifest.json) binds the reports, classification, the router's
flagged nets and four controls to this stream. The LVS and supply ERC records
cover the same GDS. The stream before #221 (`7da170b8…`, one repair pass) was
graded at 320 markers in 48 groups and 117 `klt erc` gates; its record is at
commit `8b0b08f`.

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

The PDK deck reports **286 markers in 41 groups**.

| Association | Groups | Markers |
|---|---:|---:|
| Supported | 29 | 232 |
| Provisional | 10 | 50 |
| Unresolved | 2 | 4 |

Supported candidates name 29 distinct routed nets. klt reports 116 violating gates, of which 5 have supported net names. Observed overlap covers 0 klt gates. Overlap is unknown where no common identity is established.

| Rule | Groups | Markers |
|---|---:|---:|
| `ANT.16_i_ANT.3` | 4 | 16 |
| `ANT.16_i_ANT.4` | 29 | 223 |
| `ANT.16_i_ANT.6` | 5 | 40 |
| `ANT.16_ii_ANT.3` | 3 | 7 |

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
| `ANT.16_i_ANT.4` | Metal3 | 460.23 | 400 | 0.420 | 1.445 | 2821.74 | 9 | `u_fabric/u_dsram/u_array/macro_q[0][6]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 457.22 | 400 | 0.420 | 1.445 | 2803.26 | 8 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][1]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 454.39 | 400 | 0.420 | 1.445 | 2785.90 | 9 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][16]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 452.38 | 400 | 0.420 | 1.445 | 2773.58 | 8 | `u_fabric/u_dsram/u_array/macro_q[0][2]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 450.88 | 400 | 0.420 | 1.445 | 2764.42 | 8 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][2]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 448.23 | 400 | 0.420 | 1.035 | 2066.86 | 7 | `u_fabric/u_dsram/u_array/macro_q[3][30]` (provisional) | unknown |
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
| `ANT.16_i_ANT.4` | Metal3 | 410.07 | 400 | 0.420 | 1.445 | 2514.20 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][9]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 409.96 | 400 | 0.420 | 1.445 | 2513.54 | 7 | `u_fabric/u_dsram/u_array/macro_q[0][9]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 409.05 | 400 | 0.420 | 1.445 | 2507.94 | 8 | `u_fabric/u_dsram/u_array/macro_q[3][26]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 406.01 | 400 | 0.420 | 1.445 | 2489.30 | 10 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][11]` (supported) | unknown |
| `ANT.16_i_ANT.4` | Metal3 | 403.97 | 400 | 0.420 | 1.445 | 2476.78 | 8 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][10]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 792.96 | 400 | 0.420 | 1.856 | 2753.12 | 10 | `VDD` (provisional), `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][7]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 522.75 | 400 | 0.420 | 1.445 | 1454.40 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[1][4]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 479.28 | 400 | 0.420 | 1.445 | 1333.44 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[2][29]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 449.49 | 400 | 0.420 | 1.445 | 1250.56 | 7 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][30]` (supported) | unknown |
| `ANT.16_i_ANT.6` | Metal5 | 402.45 | 400 | 0.420 | 1.856 | 1397.28 | 9 | `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][8]` (supported) | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 481.49 | 400 | 0.501 | 0.000 | 447.16 | 2 | — | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 478.12 | 400 | 0.501 | 0.000 | 444.03 | 3 | `u_fabric/u_dsram/u_array/macro_q[1][18]` (provisional) | unknown |
| `ANT.16_ii_ANT.3` | Metal2 | 477.46 | 400 | 0.501 | 0.000 | 443.42 | 2 | — | unknown |

The router's own check flagged 242 nets and 293 pins after route pass 0, 16 nets and 25 pins after route pass 1, 0 nets and 0 pins after route pass 2 to 7 (pass 0 is the first route, before any repair; pass k is the reroute after repair pass k), and 0 nets and 0 pins on the final route, with 336 diodes inserted in all. The [router net list](soc_top.router-antenna.json) names each net and pin flagged for repair with the layer, the router's side-area ratio and the limit it exceeded.

klt erc reports **116 violating gates**. Each is an open defect under its model, which gives diffusion no credit. A gate whose net identity is not established is `unresolved`.

| Gate | Net | Pin labels | Gate (µm²) | Contacted diffusion | Layer | Ratio | Limit |
|---|---|---|---:|---|---|---:|---:|
| `gate136` | unresolved | I,I0,I1,Z | 5.0860 | yes | Metal5 | 523.00 | 400 |
| `gate174` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal2 | 425.93 | 400 |
| `gate174` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal3 | 442.78 | 400 |
| `gate174` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal4 | 442.78 | 400 |
| `gate174` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal5 | 442.78 | 400 |
| `gate67335` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 418.80 | 400 |
| `gate67335` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 418.80 | 400 |
| `gate67335` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 418.80 | 400 |
| `gate67340` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 405.66 | 400 |
| `gate67340` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 405.66 | 400 |
| `gate67340` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 405.66 | 400 |
| `gate67355` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 429.71 | 400 |
| `gate67355` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 429.71 | 400 |
| `gate67355` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 429.71 | 400 |
| `gate67719` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 557.15 | 400 |
| `gate67719` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 557.15 | 400 |
| `gate67719` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 557.15 | 400 |
| `gate67732` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 556.20 | 400 |
| `gate67732` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 556.20 | 400 |
| `gate67732` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 556.20 | 400 |
| `gate67737` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 561.16 | 400 |
| `gate67737` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 561.16 | 400 |
| `gate67737` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 561.16 | 400 |
| `gate67750` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 482.50 | 400 |
| `gate67750` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 482.50 | 400 |
| `gate67750` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 482.50 | 400 |
| `gate67763` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 515.86 | 400 |
| `gate67763` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 515.86 | 400 |
| `gate67763` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 515.86 | 400 |
| `gate67768` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 553.15 | 400 |
| `gate67768` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 553.15 | 400 |
| `gate67768` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 553.15 | 400 |
| `gate67773` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 509.31 | 400 |
| `gate67773` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 509.31 | 400 |
| `gate67773` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 509.31 | 400 |
| `gate67786` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 536.56 | 400 |
| `gate67786` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 537.19 | 400 |
| `gate67786` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 537.19 | 400 |
| `gate67790` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 520.39 | 400 |
| `gate67790` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 520.39 | 400 |
| `gate67790` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 520.39 | 400 |
| `gate67792` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 509.26 | 400 |
| `gate67792` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 509.26 | 400 |
| `gate67792` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 509.26 | 400 |
| `gate67794` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 503.81 | 400 |
| `gate67794` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 503.81 | 400 |
| `gate67794` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 503.81 | 400 |
| `gate67796` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 539.00 | 400 |
| `gate67796` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 539.00 | 400 |
| `gate67796` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 539.00 | 400 |
| `gate67798` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 562.51 | 400 |
| `gate67798` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 562.51 | 400 |
| `gate67798` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 562.51 | 400 |
| `gate67800` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 562.78 | 400 |
| `gate67800` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 562.78 | 400 |
| `gate67800` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 562.78 | 400 |
| `gate67802` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 574.70 | 400 |
| `gate67802` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 574.70 | 400 |
| `gate67802` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 574.70 | 400 |
| `gate67804` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 476.37 | 400 |
| `gate67804` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 476.37 | 400 |
| `gate67804` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 476.37 | 400 |
| `gate67806` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 522.95 | 400 |
| `gate67806` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 522.95 | 400 |
| `gate67806` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 522.95 | 400 |
| `gate67808` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 465.53 | 400 |
| `gate67808` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 465.53 | 400 |
| `gate67808` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 465.53 | 400 |
| `gate67810` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 461.10 | 400 |
| `gate67810` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 461.10 | 400 |
| `gate67810` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 461.10 | 400 |
| `gate67814` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 452.83 | 400 |
| `gate67814` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 452.83 | 400 |
| `gate67814` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 452.83 | 400 |
| `gate67816` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 445.83 | 400 |
| `gate67816` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 445.83 | 400 |
| `gate67816` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 445.83 | 400 |
| `gate69150` | unresolved | I,I0,Z | 0.5235 | yes | Metal2 | 881.48 | 400 |
| `gate69150` | unresolved | I,I0,Z | 0.5235 | yes | Metal3 | 2040.64 | 400 |
| `gate69150` | unresolved | I,I0,Z | 0.5235 | yes | Metal4 | 2074.80 | 400 |
| `gate69150` | unresolved | I,I0,Z | 0.5235 | yes | Metal5 | 2074.80 | 400 |
| `gate69152` | unresolved | I,I0,Z | 0.5235 | yes | Metal2 | 665.97 | 400 |
| `gate69152` | unresolved | I,I0,Z | 0.5235 | yes | Metal3 | 1824.00 | 400 |
| `gate69152` | unresolved | I,I0,Z | 0.5235 | yes | Metal4 | 2085.91 | 400 |
| `gate69152` | unresolved | I,I0,Z | 0.5235 | yes | Metal5 | 2085.91 | 400 |
| `gate69154` | unresolved | I,I0,Z | 0.5235 | yes | Metal2 | 777.68 | 400 |
| `gate69154` | unresolved | I,I0,Z | 0.5235 | yes | Metal3 | 1179.44 | 400 |
| `gate69154` | unresolved | I,I0,Z | 0.5235 | yes | Metal4 | 1370.65 | 400 |
| `gate69154` | unresolved | I,I0,Z | 0.5235 | yes | Metal5 | 2566.44 | 400 |
| `gate69209` | unresolved | A1,I0,Z | 2.5195 | yes | Metal3 | 427.19 | 400 |
| `gate69209` | unresolved | A1,I0,Z | 2.5195 | yes | Metal4 | 446.73 | 400 |
| `gate69209` | unresolved | A1,I0,Z | 2.5195 | yes | Metal5 | 707.06 | 400 |
| `gate69213` | unresolved | I,I0,Z | 0.5235 | yes | Metal2 | 853.03 | 400 |
| `gate69213` | unresolved | I,I0,Z | 0.5235 | yes | Metal3 | 2046.15 | 400 |
| `gate69213` | unresolved | I,I0,Z | 0.5235 | yes | Metal4 | 2125.65 | 400 |
| `gate69213` | unresolved | I,I0,Z | 0.5235 | yes | Metal5 | 2125.65 | 400 |
| `gate69280` | unresolved | I,I0,Z | 0.5235 | yes | Metal2 | 978.53 | 400 |
| `gate69280` | unresolved | I,I0,Z | 0.5235 | yes | Metal3 | 1806.20 | 400 |
| `gate69280` | unresolved | I,I0,Z | 0.5235 | yes | Metal4 | 1883.07 | 400 |
| `gate69280` | unresolved | I,I0,Z | 0.5235 | yes | Metal5 | 2485.91 | 400 |
| `gate69282` | unresolved | I,I0,Z | 0.5235 | yes | Metal2 | 804.11 | 400 |
| `gate69282` | unresolved | I,I0,Z | 0.5235 | yes | Metal3 | 1601.00 | 400 |
| `gate69282` | unresolved | I,I0,Z | 0.5235 | yes | Metal4 | 1674.76 | 400 |
| `gate69282` | unresolved | I,I0,Z | 0.5235 | yes | Metal5 | 2276.19 | 400 |
| `gate69812` | unresolved | I,I0,Z | 0.5235 | yes | Metal2 | 881.57 | 400 |
| `gate69812` | unresolved | I,I0,Z | 0.5235 | yes | Metal3 | 1672.91 | 400 |
| `gate69812` | unresolved | I,I0,Z | 0.5235 | yes | Metal4 | 1745.22 | 400 |
| `gate69812` | unresolved | I,I0,Z | 0.5235 | yes | Metal5 | 2348.06 | 400 |
| `gate69816` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 538.77 | 400 |
| `gate69816` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 539.51 | 400 |
| `gate69816` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 553.36 | 400 |
| `gate69836` | unresolved | A2,ZN | 1.0570 | yes | Metal3 | 666.55 | 400 |
| `gate69836` | unresolved | A2,ZN | 1.0570 | yes | Metal4 | 671.10 | 400 |
| `gate69836` | unresolved | A2,ZN | 1.0570 | yes | Metal5 | 937.73 | 400 |
| `gate69860` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 583.93 | 400 |
| `gate69860` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 585.60 | 400 |
| `gate69860` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 599.71 | 400 |
| `gate70111` | unresolved | Z | 1.6800 | yes | Metal5 | 494.03 | 400 |
| `gate70284` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 544.72 | 400 |
| `gate70284` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 545.18 | 400 |
| `gate70284` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 545.18 | 400 |
| `gate70423` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 406.94 | 400 |
| `gate70423` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 409.59 | 400 |
| `gate70423` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 409.59 | 400 |
| `gate70499` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 401.45 | 400 |
| `gate70499` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 401.45 | 400 |
| `gate70499` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 401.45 | 400 |
| `gate70552` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 591.80 | 400 |
| `gate70552` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 592.61 | 400 |
| `gate70552` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 592.61 | 400 |
| `gate70618` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 519.93 | 400 |
| `gate70618` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 535.52 | 400 |
| `gate70618` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 562.03 | 400 |
| `gate70801` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 482.64 | 400 |
| `gate70801` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 493.72 | 400 |
| `gate70801` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 598.94 | 400 |
| `gate70809` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 434.48 | 400 |
| `gate70809` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 437.30 | 400 |
| `gate70809` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 550.17 | 400 |
| `gate70822` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 480.61 | 400 |
| `gate70822` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 493.51 | 400 |
| `gate70822` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 596.97 | 400 |
| `gate71091` | unresolved | I3 | 0.9215 | yes | Metal3 | 499.85 | 400 |
| `gate71091` | unresolved | I3 | 0.9215 | yes | Metal4 | 509.28 | 400 |
| `gate71091` | unresolved | I3 | 0.9215 | yes | Metal5 | 545.95 | 400 |
| `gate71766` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 498.98 | 400 |
| `gate71766` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 500.32 | 400 |
| `gate71766` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 548.07 | 400 |
| `gate72063` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 560.79 | 400 |
| `gate72063` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 566.08 | 400 |
| `gate72063` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 566.08 | 400 |
| `gate75285` | `u_fabric/timer_rdata[7]` | A1,I,Q | 0.5200 | yes | Metal3 | 450.28 | 400 |
| `gate75285` | `u_fabric/timer_rdata[7]` | A1,I,Q | 0.5200 | yes | Metal4 | 482.56 | 400 |
| `gate75285` | `u_fabric/timer_rdata[7]` | A1,I,Q | 0.5200 | yes | Metal5 | 482.56 | 400 |
| `gate75932` | `u_fabric/timer_rdata[6]` | A1,Q | 0.5200 | yes | Metal3 | 404.75 | 400 |
| `gate75932` | `u_fabric/timer_rdata[6]` | A1,Q | 0.5200 | yes | Metal4 | 443.26 | 400 |
| `gate75932` | `u_fabric/timer_rdata[6]` | A1,Q | 0.5200 | yes | Metal5 | 443.26 | 400 |
| `gate76068` | `u_fabric/timer_rdata[4]` | A1,I,Q | 0.5200 | yes | Metal4 | 489.06 | 400 |
| `gate76068` | `u_fabric/timer_rdata[4]` | A1,I,Q | 0.5200 | yes | Metal5 | 489.06 | 400 |
| `gate76201` | `u_fabric/timer_rdata[3]` | A1,Q | 0.5200 | yes | Metal4 | 440.36 | 400 |
| `gate76201` | `u_fabric/timer_rdata[3]` | A1,Q | 0.5200 | yes | Metal5 | 468.68 | 400 |
| `gate102153` | unresolved | I,I0,Z | 2.0940 | yes | Metal3 | 489.39 | 400 |
| `gate102153` | unresolved | I,I0,Z | 2.0940 | yes | Metal4 | 494.65 | 400 |
| `gate102153` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 512.13 | 400 |
| `gate105146` | unresolved | I,I0,Z | 2.0940 | yes | Metal3 | 480.64 | 400 |
| `gate105146` | unresolved | I,I0,Z | 2.0940 | yes | Metal4 | 512.98 | 400 |
| `gate105146` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 521.43 | 400 |
| `gate105277` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 490.99 | 400 |
| `gate105277` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 503.50 | 400 |
| `gate105277` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 503.50 | 400 |
| `gate106488` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 677.28 | 400 |
| `gate107868` | unresolved | A1,I0,Z | 2.5195 | yes | Metal4 | 418.68 | 400 |
| `gate107868` | unresolved | A1,I0,Z | 2.5195 | yes | Metal5 | 418.68 | 400 |
| `gate108904` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 494.29 | 400 |
| `gate108904` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 498.89 | 400 |
| `gate108904` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 510.81 | 400 |
| `gate109412` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 599.93 | 400 |
| `gate111719` | unresolved | I,I0,Z | 1.9450 | yes | Metal5 | 665.11 | 400 |
| `gate112936` | unresolved | A1,I,I0,Z | 2.5195 | yes | Metal3 | 421.99 | 400 |
| `gate112936` | unresolved | A1,I,I0,Z | 2.5195 | yes | Metal4 | 422.34 | 400 |
| `gate112936` | unresolved | A1,I,I0,Z | 2.5195 | yes | Metal5 | 422.34 | 400 |
| `gate113659` | unresolved | A1,I0,Z | 2.5195 | yes | Metal4 | 403.67 | 400 |
| `gate113659` | unresolved | A1,I0,Z | 2.5195 | yes | Metal5 | 424.69 | 400 |
| `gate113663` | unresolved | I,I0,Z | 2.0940 | yes | Metal4 | 415.84 | 400 |
| `gate113663` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 563.80 | 400 |
| `gate113951` | unresolved | I,I0,Z | 2.0940 | yes | Metal3 | 505.81 | 400 |
| `gate113951` | unresolved | I,I0,Z | 2.0940 | yes | Metal4 | 505.81 | 400 |
| `gate113951` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 505.81 | 400 |
| `gate114356` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 553.45 | 400 |
| `gate115310` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 487.95 | 400 |
| `gate115310` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 491.19 | 400 |
| `gate115310` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 491.19 | 400 |
| `gate115703` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 561.97 | 400 |
| `gate115712` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 476.69 | 400 |
| `gate115712` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 487.63 | 400 |
| `gate115712` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 492.54 | 400 |
| `gate115968` | unresolved | I,I0,Z | 2.0940 | yes | Metal3 | 434.82 | 400 |
| `gate115968` | unresolved | I,I0,Z | 2.0940 | yes | Metal4 | 445.85 | 400 |
| `gate115968` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 534.50 | 400 |
| `gate116598` | unresolved | I,I0,Z | 2.0940 | yes | Metal3 | 477.43 | 400 |
| `gate116598` | unresolved | I,I0,Z | 2.0940 | yes | Metal4 | 481.22 | 400 |
| `gate116598` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 500.68 | 400 |
| `gate116983` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 451.82 | 400 |
| `gate116983` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 454.67 | 400 |
| `gate116983` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 503.24 | 400 |
| `gate117269` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 480.75 | 400 |
| `gate117269` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 481.42 | 400 |
| `gate117269` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 481.42 | 400 |
| `gate117892` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 485.73 | 400 |
| `gate117892` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 485.73 | 400 |
| `gate117892` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 485.73 | 400 |
| `gate117896` | unresolved | I,I0,Z | 2.0940 | yes | Metal3 | 474.78 | 400 |
| `gate117896` | unresolved | I,I0,Z | 2.0940 | yes | Metal4 | 479.89 | 400 |
| `gate117896` | unresolved | I,I0,Z | 2.0940 | yes | Metal5 | 489.96 | 400 |
| `gate118325` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 487.81 | 400 |
| `gate118325` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 488.24 | 400 |
| `gate118325` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 488.24 | 400 |
| `gate120141` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 471.34 | 400 |
| `gate120141` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 477.43 | 400 |
| `gate120141` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 477.43 | 400 |
| `gate120153` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 545.00 | 400 |
| `gate120153` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 546.13 | 400 |
| `gate120153` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 546.13 | 400 |
| `gate120155` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 642.54 | 400 |
| `gate120389` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 537.62 | 400 |
| `gate120389` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 545.39 | 400 |
| `gate120389` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 646.98 | 400 |
| `gate120519` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 667.42 | 400 |
| `gate120606` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 400.90 | 400 |
| `gate120606` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 400.90 | 400 |
| `gate120606` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 400.90 | 400 |
| `gate120665` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 500.45 | 400 |
| `gate120665` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 500.45 | 400 |
| `gate120665` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 500.45 | 400 |
| `gate120669` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 538.70 | 400 |
| `gate120669` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 540.91 | 400 |
| `gate120669` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 540.91 | 400 |
| `gate120678` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 440.25 | 400 |
| `gate120678` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 441.38 | 400 |
| `gate120678` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 441.38 | 400 |
| `gate120681` | unresolved | I,I2 | 0.9215 | yes | Metal5 | 422.59 | 400 |
| `gate120704` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 411.69 | 400 |
| `gate120704` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 412.15 | 400 |
| `gate120704` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 412.15 | 400 |
| `gate120845` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 524.30 | 400 |
| `gate120845` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 524.30 | 400 |
| `gate120845` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 524.30 | 400 |
| `gate120849` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 498.31 | 400 |
| `gate120849` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 508.53 | 400 |
| `gate120849` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 560.29 | 400 |
| `gate120857` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 423.47 | 400 |
| `gate120857` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 423.47 | 400 |
| `gate120857` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 423.47 | 400 |
| `gate120859` | unresolved | I3 | 0.9215 | yes | Metal3 | 525.30 | 400 |
| `gate120859` | unresolved | I3 | 0.9215 | yes | Metal4 | 527.35 | 400 |
| `gate120859` | unresolved | I3 | 0.9215 | yes | Metal5 | 527.35 | 400 |
| `gate120869` | unresolved | I,I1 | 0.9215 | yes | Metal5 | 451.19 | 400 |
| `gate120877` | unresolved | I0 | 0.9215 | yes | Metal3 | 448.53 | 400 |
| `gate120877` | unresolved | I0 | 0.9215 | yes | Metal4 | 456.65 | 400 |
| `gate120877` | unresolved | I0 | 0.9215 | yes | Metal5 | 456.65 | 400 |
| `gate120943` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 580.16 | 400 |
| `gate120943` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 593.69 | 400 |
| `gate120943` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 599.52 | 400 |
| `gate120951` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 546.77 | 400 |
| `gate120951` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 551.12 | 400 |
| `gate120951` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 551.12 | 400 |
| `gate120957` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 544.45 | 400 |
| `gate120957` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 550.40 | 400 |
| `gate120957` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 563.65 | 400 |
| `gate121087` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 546.43 | 400 |
| `gate121087` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 548.93 | 400 |
| `gate121087` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 561.44 | 400 |
| `gate121088` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 782.28 | 400 |
| `gate121101` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 485.06 | 400 |
| `gate121101` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 485.06 | 400 |
| `gate121101` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 485.06 | 400 |
| `gate121111` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 546.39 | 400 |
| `gate121111` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 552.60 | 400 |
| `gate121111` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 595.80 | 400 |
| `gate121116` | unresolved | I0,Z | 2.0940 | yes | Metal3 | 482.87 | 400 |
| `gate121116` | unresolved | I0,Z | 2.0940 | yes | Metal4 | 507.63 | 400 |
| `gate121116` | unresolved | I0,Z | 2.0940 | yes | Metal5 | 514.17 | 400 |
| `gate121120` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 411.68 | 400 |
| `gate121121` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 428.11 | 400 |
| `gate121129` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 462.84 | 400 |
| `gate121129` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 465.11 | 400 |
| `gate121129` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 465.11 | 400 |
| `gate121154` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 450.33 | 400 |
| `gate121154` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 450.33 | 400 |
| `gate121154` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 450.33 | 400 |
| `gate121243` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 506.86 | 400 |
| `gate121243` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 507.49 | 400 |
| `gate121243` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 507.49 | 400 |
| `gate121405` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 487.74 | 400 |
| `gate121405` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 487.74 | 400 |
| `gate121405` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 487.74 | 400 |
| `gate121426` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 521.56 | 400 |
| `gate121426` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 521.56 | 400 |
| `gate121426` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 521.56 | 400 |
| `gate121427` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 472.77 | 400 |
| `gate121427` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 472.77 | 400 |
| `gate121427` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 472.77 | 400 |
| `gate121449` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 468.59 | 400 |
| `gate121449` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 468.59 | 400 |
| `gate121449` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 468.59 | 400 |
| `gate121453` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 542.01 | 400 |
| `gate121453` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 542.01 | 400 |
| `gate121453` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 542.01 | 400 |
| `gate121463` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 526.63 | 400 |
| `gate121463` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 526.63 | 400 |
| `gate121463` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 526.63 | 400 |
| `gate121479` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 515.66 | 400 |
| `gate121479` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 515.66 | 400 |
| `gate121479` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 515.66 | 400 |
| `gate121569` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 498.89 | 400 |
| `gate121569` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 498.89 | 400 |
| `gate121569` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 498.89 | 400 |
| `gate121720` | unresolved | I,I3 | 0.9215 | yes | Metal3 | 509.10 | 400 |
| `gate121720` | unresolved | I,I3 | 0.9215 | yes | Metal4 | 509.10 | 400 |
| `gate121720` | unresolved | I,I3 | 0.9215 | yes | Metal5 | 509.10 | 400 |
| `gate121854` | unresolved | I,I0 | 0.9215 | yes | Metal3 | 479.44 | 400 |
| `gate121854` | unresolved | I,I0 | 0.9215 | yes | Metal4 | 479.44 | 400 |
| `gate121854` | unresolved | I,I0 | 0.9215 | yes | Metal5 | 479.44 | 400 |

<!-- END GENERATED ANTENNA GROUPS -->

The klt report gives violating gates a label set, a gate area, and per-layer
areas. All violating gates in this run reach contacted diffusion, and every
one of them violates on Metal5; 102 also violate on a lower layer, which the
table above lists as its own row. The protected-wire control below shows one
way the tools can disagree. Attribution of model differences on the SoC
requires a common net identity. Location data for these klt findings is
tracked in
[klayout-tools#11338](https://github.com/2AMLogic/klayout-tools/issues/11338).

## Router repair

The route is the request with `max_antenna_repair_iterations: 8` (#221). The
[router metrics](../route/soc_top_route_metrics.json) report 242 violating
nets and 293 pins after the first detailed route and 310 inserted diodes after
the first `repair_antennas`; its reroute left 16 nets and 25 pins violating,
where the stream before #221 stopped. The second repair inserted 26 diodes and
its reroute left none, and the six further passes found nothing to repair: 336
diodes in all, 0 violating nets and 0 pins at the end. The
[router net list](soc_top.router-antenna.json) names every flagged net and
pin per pass with its layer, the router's side-area ratio and the limit.

The 16 nets of the second count were `net2044`, `net2045`, `net2148`,
`u_fabric/net2102`, `u_fabric/net2103`, `u_fabric/net2106`,
`u_core/u_cve2_core/cs_registers_i/mtval_d[11]`,
`u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][3]` and `[3][13]`, and
`u_fabric/u_dsram/u_array/macro_q[1][26]`, `[2][19]`, `[2][26]`, `[3][6]`,
`[3][10]`, `[3][22]` and `[3][30]`. The deck had flagged six of them on its
thick-gate rules at the router's own ratios, which both tools compute as wire
perimeter × thickness over the gate area of a net with no diode:
`macro_q[3][10]` (444.23 on Metal3), `macro_q[3][22]` (1662.27),
`macro_q[1][26]` (426.03 on Metal2), `mtval_d[11]` (638.55), `net2045`
(613.22) and `net2148` (439.15).
Those groups are gone from this stream: `ANT.16_ii_ANT.4` reports nothing and
`ANT.16_ii_ANT.3` 7 markers in 3 groups, against 30 and 12 before.

What remains is the deck's thin-gate rules. Every remaining `ANT.16_i` group
of an SRAM `macro_q` net carries one or two antenna cells; the router no
longer flags the net, and the deck still does. The two models share a
numerator (the thick-gate groups above matched ratio for ratio) and differ in
the denominator. The deck credits a thin-oxide gate's diffusion at a
multiplier of 2 (`MF` in `antenna.rb`), so one 0.41 µm² cell moves a ratio
such as 557.49 (gate 0.420 µm², 1.035 µm² credited) only to 419. The router
accepts one cell on a net the deck rates at 491.47, which takes a denominator
of 4.07 µm² against the deck's 3.31; the tech LEF declares
`ANTENNAGATEPLUSDIFF 15` on Metal2 to Metal5 (0.420 + 15 × 0.410 = 6.57), so
`repair_antennas` has nothing left to repair. By the deck's formula, 38 of
the 41 groups clear with one more cell on the net, two groups with two more
and the Metal5 group at 792.96 with five (47 cells in all), if the deck
credited each cell's whole 0.4104 µm². The pinned SRAM LEF omits `ANTENNA*`
pin data, so the router also cannot see the macro's own output diffusion,
which the deck credits as the 1.035 µm², nor the gates behind the macro's
input pins, which the four Metal2 groups of the SRAM clock and address
candidates may turn out to be. Diodes beyond the router's check and a shorter
SRAM-to-mux connection (a placement change) are both outside this flow; the
groups stay open defects (#221).

Cell placement and the diffusion the deck credits at a given layer are
separate measurements. The [post-route Verilog](../route/soc_top.v) connects
336 antenna cells, 26 more than the stream before #221.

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
