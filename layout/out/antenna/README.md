# Antenna grading of the committed SoC route (#221)

`klt erc` reports violations on `layout/out/soc_top.gds`, SHA-256
`08649b3d62bafd6d0464afb7344d0608fc551110c38e59a6e1a4286c7ae80c21`: 48 gates,
which are the open defects. The router's own check and the PDK antenna deck
report nothing on this stream. It is the route of the sized read mux netlist
(`synth/soc_top_sized_read.v`) with eight antenna repair passes and
`antenna_repair_ratio_margin: 91` on klt 0.10.14 (#221). The
[manifest](manifest.json) binds the reports, classification, the router's
flagged nets and four controls to this stream. The LVS and supply ERC records
cover the same GDS.

It replaced the margin-92 route of the synthesis netlist (`6749021d…`, 28 deck
markers in 6 groups, 124 `klt erc` gates; its record is at commit `21d0951`).
The deck findings are gone, and `klt erc` fell to 48 gates, 44 of them on net
names the previous record did not flag. The comparison and the regressions are
in the [trial record](../antenna-trials/README.md#margin-91-adopted-221).
Earlier streams: `dd75f661…` (44 markers in 8 groups, record at commit
`94764c0`), `8679da7c…` (72 in 9, at commit `dd19a20`), `dbbd6465…` (121 in
17, at commit `65d2188`), `5f311273…` (479 in 79, at commit `bfeba46`),
`36e46918…` (286 in 41, at commit `a037b3f`) and `7da170b8…` (320 in 48, at
commit `8b0b08f`).

| Tool | Model | Evidence |
|---|---|---|
| `klt erc` 0.10.14 with `--deck gf180mcu --pdk gf180mcu` | Cumulative conductor area divided by gate area, limit 400 for Metal1–Metal5. The report records whether the gate reaches contacted diffusion. The antenna ratio gives diffusion no credit. | [Manifest with the full report digest, all violating gate entries, and `klt erc --check`](soc_top.klt-erc-antenna.manifest.json) |
| OpenROAD `26Q4-1310-g98c6045c72` through klt 0.10.14 (`check_antennas`) | Side area (wire perimeter × thickness) divided by gate area and the diffusion the LEF declares, limit 400 for Metal1–Metal5 | [The router's flagged nets per pass](soc_top.router-antenna.json), from the route stage's log; the [route metrics](../route/soc_top_route_metrics.json) |
| KLayout 0.30.12 and the gf180mcuD antenna deck from open_pdks `f6eeac7` | For metal, perimeter × thickness divided by gate area plus weighted diffusion area. The multiplier is 2 for nominal oxide and 15 for 5 V oxide. The deck also checks Poly2, contact, and via rules. | [Report database](soc_top.pdk-antenna.lyrdb) and [run log](soc_top.pdk-antenna.klayout.txt). Host paths in these text files use `[PDK_ROOT]` and `[REPO]`. |

## Findings

The deck reports no marker on this stream, so it has no group to associate.
Had it any, each would be an open defect: groups collect markers with the same
rule and reported measurements.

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

The PDK deck reports **0 markers in 0 groups**.

| Association | Groups | Markers |
|---|---:|---:|
| Supported | 0 | 0 |
| Provisional | 0 | 0 |
| Unresolved | 0 | 0 |

Supported candidates name 0 distinct routed nets. klt reports 48 violating gates, of which 48 have supported net names. Observed overlap covers 0 klt gates. Overlap is unknown where no common identity is established.

| Rule | Groups | Markers |
|---|---:|---:|

| Rule | Layer | Ratio | Limit | Gate (µm²) | Credited diffusion (µm²) | Perimeter (µm) | Markers | Candidate names | klt overlap |
|---|---|---:|---:|---:|---:|---:|---:|---|---|

The router's own check flagged 37 nets and 40 pins after route pass 0, 9 nets and 9 pins after route pass 1, 2 nets and 2 pins after route pass 2, 1 nets and 1 pins after route pass 3 to 4, 0 nets and 0 pins after route pass 5 to 7 (pass 0 is the first route, before any repair; pass k is the reroute after repair pass k), and 0 nets and 0 pins on the final route, with 7298 diodes inserted in all. The [router net list](soc_top.router-antenna.json) names each net and pin flagged for repair with the layer, the router's side-area ratio and the limit it exceeded.

No supported deck net appears in the router's pre-repair violation lists.

klt erc reports **48 violating gates**. Each is an open defect under its model, which gives diffusion no credit. A gate whose net identity is not established is `unresolved`.

| Gate | Net | Pin labels | Gate (µm²) | Contacted diffusion | Layer | Ratio | Limit |
|---|---|---|---:|---|---|---:|---:|
| `gate69085` | `u_fabric/net2068` | I,I0,Z | 2.6175 | yes | Metal5 | 493.99 | 400 |
| `gate69088` | `u_fabric/net2074` | I,I0,Z | 2.6175 | yes | Metal3 | 421.21 | 400 |
| `gate69088` | `u_fabric/net2074` | I,I0,Z | 2.6175 | yes | Metal4 | 433.74 | 400 |
| `gate69088` | `u_fabric/net2074` | I,I0,Z | 2.6175 | yes | Metal5 | 509.83 | 400 |
| `gate69090` | `u_fabric/net2034` | A1,I,I0,Z | 3.0430 | yes | Metal3 | 403.56 | 400 |
| `gate69090` | `u_fabric/net2034` | A1,I,I0,Z | 3.0430 | yes | Metal4 | 410.81 | 400 |
| `gate69090` | `u_fabric/net2034` | A1,I,I0,Z | 3.0430 | yes | Metal5 | 410.81 | 400 |
| `gate69092` | `u_fabric/net2038` | I,I0,Z | 2.0940 | yes | Metal3 | 513.62 | 400 |
| `gate69092` | `u_fabric/net2038` | I,I0,Z | 2.0940 | yes | Metal4 | 535.33 | 400 |
| `gate69092` | `u_fabric/net2038` | I,I0,Z | 2.0940 | yes | Metal5 | 535.33 | 400 |
| `gate69122` | `u_fabric/net2032` | I,I0,Z | 2.0940 | yes | Metal3 | 613.47 | 400 |
| `gate69122` | `u_fabric/net2032` | I,I0,Z | 2.0940 | yes | Metal4 | 641.21 | 400 |
| `gate69122` | `u_fabric/net2032` | I,I0,Z | 2.0940 | yes | Metal5 | 1237.15 | 400 |
| `gate69126` | `u_fabric/net2035` | A1,I,I0,Z | 2.5195 | yes | Metal3 | 467.95 | 400 |
| `gate69126` | `u_fabric/net2035` | A1,I,I0,Z | 2.5195 | yes | Metal4 | 499.43 | 400 |
| `gate69126` | `u_fabric/net2035` | A1,I,I0,Z | 2.5195 | yes | Metal5 | 1053.41 | 400 |
| `gate69130` | `u_fabric/net2036` | I,I0,Z | 2.0940 | yes | Metal3 | 553.57 | 400 |
| `gate69130` | `u_fabric/net2036` | I,I0,Z | 2.0940 | yes | Metal4 | 581.30 | 400 |
| `gate69130` | `u_fabric/net2036` | I,I0,Z | 2.0940 | yes | Metal5 | 1277.74 | 400 |
| `gate69146` | `u_fabric/net2046` | I,I0,Z | 2.0940 | yes | Metal3 | 536.71 | 400 |
| `gate69146` | `u_fabric/net2046` | I,I0,Z | 2.0940 | yes | Metal4 | 542.05 | 400 |
| `gate69146` | `u_fabric/net2046` | I,I0,Z | 2.0940 | yes | Metal5 | 542.05 | 400 |
| `gate69159` | `u_fabric/net2090` | A1,I,I0,Z | 3.0430 | yes | Metal5 | 407.53 | 400 |
| `gate69161` | `u_fabric/net2023` | I,I0,Z | 2.6175 | yes | Metal3 | 446.19 | 400 |
| `gate69161` | `u_fabric/net2023` | I,I0,Z | 2.6175 | yes | Metal4 | 464.26 | 400 |
| `gate69161` | `u_fabric/net2023` | I,I0,Z | 2.6175 | yes | Metal5 | 464.26 | 400 |
| `gate69170` | `u_fabric/net2091` | I,I0,Z | 2.0940 | yes | Metal3 | 564.86 | 400 |
| `gate69170` | `u_fabric/net2091` | I,I0,Z | 2.0940 | yes | Metal4 | 605.54 | 400 |
| `gate69170` | `u_fabric/net2091` | I,I0,Z | 2.0940 | yes | Metal5 | 1264.37 | 400 |
| `gate69188` | `u_fabric/net2031` | I,I0,Z | 2.0940 | yes | Metal3 | 727.67 | 400 |
| `gate69188` | `u_fabric/net2031` | I,I0,Z | 2.0940 | yes | Metal4 | 805.39 | 400 |
| `gate69188` | `u_fabric/net2031` | I,I0,Z | 2.0940 | yes | Metal5 | 1144.03 | 400 |
| `gate69208` | `u_fabric/net2041` | I,I0,Z | 2.0940 | yes | Metal3 | 557.05 | 400 |
| `gate69208` | `u_fabric/net2041` | I,I0,Z | 2.0940 | yes | Metal4 | 573.92 | 400 |
| `gate69208` | `u_fabric/net2041` | I,I0,Z | 2.0940 | yes | Metal5 | 605.89 | 400 |
| `gate69283` | `u_fabric/net2021` | I,I0,Z | 2.0940 | yes | Metal3 | 538.71 | 400 |
| `gate69283` | `u_fabric/net2021` | I,I0,Z | 2.0940 | yes | Metal4 | 549.29 | 400 |
| `gate69283` | `u_fabric/net2021` | I,I0,Z | 2.0940 | yes | Metal5 | 552.54 | 400 |
| `gate69742` | `u_fabric/net2044` | I,I0,Z | 2.0940 | yes | Metal3 | 525.54 | 400 |
| `gate69742` | `u_fabric/net2044` | I,I0,Z | 2.0940 | yes | Metal4 | 540.06 | 400 |
| `gate69742` | `u_fabric/net2044` | I,I0,Z | 2.0940 | yes | Metal5 | 552.57 | 400 |
| `gate69743` | `u_fabric/net2043` | I,I0,Z | 2.0940 | yes | Metal2 | 433.75 | 400 |
| `gate69743` | `u_fabric/net2043` | I,I0,Z | 2.0940 | yes | Metal3 | 961.18 | 400 |
| `gate69743` | `u_fabric/net2043` | I,I0,Z | 2.0940 | yes | Metal4 | 981.23 | 400 |
| `gate69743` | `u_fabric/net2043` | I,I0,Z | 2.0940 | yes | Metal5 | 1076.18 | 400 |
| `gate69757` | `u_fabric/net2076` | I,I0,Z | 2.4685 | yes | Metal3 | 456.37 | 400 |
| `gate69757` | `u_fabric/net2076` | I,I0,Z | 2.4685 | yes | Metal4 | 470.97 | 400 |
| `gate69757` | `u_fabric/net2076` | I,I0,Z | 2.4685 | yes | Metal5 | 520.37 | 400 |
| `gate69761` | `u_fabric/net2027` | I,I0,Z | 2.0940 | yes | Metal2 | 430.63 | 400 |
| `gate69761` | `u_fabric/net2027` | I,I0,Z | 2.0940 | yes | Metal3 | 731.76 | 400 |
| `gate69761` | `u_fabric/net2027` | I,I0,Z | 2.0940 | yes | Metal4 | 743.46 | 400 |
| `gate69761` | `u_fabric/net2027` | I,I0,Z | 2.0940 | yes | Metal5 | 1201.41 | 400 |
| `gate69763` | `u_fabric/net2030` | I,I0,Z | 2.0940 | yes | Metal2 | 410.66 | 400 |
| `gate69763` | `u_fabric/net2030` | I,I0,Z | 2.0940 | yes | Metal3 | 724.61 | 400 |
| `gate69763` | `u_fabric/net2030` | I,I0,Z | 2.0940 | yes | Metal4 | 760.54 | 400 |
| `gate69763` | `u_fabric/net2030` | I,I0,Z | 2.0940 | yes | Metal5 | 1192.98 | 400 |
| `gate69765` | `u_fabric/net2071` | I,I0,Z | 2.6175 | yes | Metal3 | 445.45 | 400 |
| `gate69765` | `u_fabric/net2071` | I,I0,Z | 2.6175 | yes | Metal4 | 449.66 | 400 |
| `gate69765` | `u_fabric/net2071` | I,I0,Z | 2.6175 | yes | Metal5 | 497.72 | 400 |
| `gate69766` | `u_fabric/net2029` | I,I0,Z | 2.0940 | yes | Metal2 | 404.61 | 400 |
| `gate69766` | `u_fabric/net2029` | I,I0,Z | 2.0940 | yes | Metal3 | 465.78 | 400 |
| `gate69766` | `u_fabric/net2029` | I,I0,Z | 2.0940 | yes | Metal4 | 510.76 | 400 |
| `gate69766` | `u_fabric/net2029` | I,I0,Z | 2.0940 | yes | Metal5 | 1344.67 | 400 |
| `gate69769` | `u_fabric/net2070` | I,I0,Z | 2.6175 | yes | Metal3 | 483.48 | 400 |
| `gate69769` | `u_fabric/net2070` | I,I0,Z | 2.6175 | yes | Metal4 | 508.08 | 400 |
| `gate69769` | `u_fabric/net2070` | I,I0,Z | 2.6175 | yes | Metal5 | 734.84 | 400 |
| `gate69778` | `u_fabric/_003_` | A2,I,ZN | 1.0570 | yes | Metal3 | 478.14 | 400 |
| `gate69778` | `u_fabric/_003_` | A2,I,ZN | 1.0570 | yes | Metal4 | 489.74 | 400 |
| `gate69778` | `u_fabric/_003_` | A2,I,ZN | 1.0570 | yes | Metal5 | 1047.25 | 400 |
| `gate70091` | `u_fabric/delaynet_14_clk_i` | I,Z | 1.6800 | yes | Metal5 | 497.90 | 400 |
| `gate70141` | `u_fabric/u_dsram/u_array/_50_.banks01` | I,I0,Z | 0.5235 | yes | Metal3 | 401.45 | 400 |
| `gate70141` | `u_fabric/u_dsram/u_array/_50_.banks01` | I,I0,Z | 0.5235 | yes | Metal4 | 438.94 | 400 |
| `gate70141` | `u_fabric/u_dsram/u_array/_50_.banks01` | I,I0,Z | 0.5235 | yes | Metal5 | 440.82 | 400 |
| `gate70159` | `u_fabric/u_dsram/u_array/_56_.banks01` | I,I0,Z | 0.5235 | yes | Metal4 | 420.04 | 400 |
| `gate70159` | `u_fabric/u_dsram/u_array/_56_.banks01` | I,I0,Z | 0.5235 | yes | Metal5 | 420.04 | 400 |
| `gate70162` | `u_fabric/u_dsram/u_array/_52_.banks01` | I,I0,Z | 0.5235 | yes | Metal3 | 415.28 | 400 |
| `gate70162` | `u_fabric/u_dsram/u_array/_52_.banks01` | I,I0,Z | 0.5235 | yes | Metal4 | 449.92 | 400 |
| `gate70162` | `u_fabric/u_dsram/u_array/_52_.banks01` | I,I0,Z | 0.5235 | yes | Metal5 | 449.92 | 400 |
| `gate70171` | `u_fabric/u_dsram/u_array/_54_.banks01` | I,I0,Z | 0.5235 | yes | Metal3 | 438.01 | 400 |
| `gate70171` | `u_fabric/u_dsram/u_array/_54_.banks01` | I,I0,Z | 0.5235 | yes | Metal4 | 438.01 | 400 |
| `gate70171` | `u_fabric/u_dsram/u_array/_54_.banks01` | I,I0,Z | 0.5235 | yes | Metal5 | 438.01 | 400 |
| `gate70192` | `u_fabric/u_dsram/u_array/_53_.banks01` | I,I0,Z | 0.5235 | yes | Metal3 | 417.45 | 400 |
| `gate70192` | `u_fabric/u_dsram/u_array/_53_.banks01` | I,I0,Z | 0.5235 | yes | Metal4 | 417.45 | 400 |
| `gate70192` | `u_fabric/u_dsram/u_array/_53_.banks01` | I,I0,Z | 0.5235 | yes | Metal5 | 417.45 | 400 |
| `gate70193` | `u_fabric/u_dsram/u_array/_55_.banks01` | I,I0,Z | 0.5235 | yes | Metal3 | 412.38 | 400 |
| `gate70193` | `u_fabric/u_dsram/u_array/_55_.banks01` | I,I0,Z | 0.5235 | yes | Metal4 | 412.38 | 400 |
| `gate70193` | `u_fabric/u_dsram/u_array/_55_.banks01` | I,I0,Z | 0.5235 | yes | Metal5 | 412.38 | 400 |
| `gate70208` | `u_fabric/u_dsram/u_array/_51_.banks01` | I,I0,Z | 0.5235 | yes | Metal3 | 423.44 | 400 |
| `gate70208` | `u_fabric/u_dsram/u_array/_51_.banks01` | I,I0,Z | 0.5235 | yes | Metal4 | 423.44 | 400 |
| `gate70208` | `u_fabric/u_dsram/u_array/_51_.banks01` | I,I0,Z | 0.5235 | yes | Metal5 | 423.44 | 400 |
| `gate70231` | `u_fabric/u_dsram/u_array/_26_.banks23` | I,I1,Z | 0.5235 | yes | Metal3 | 402.24 | 400 |
| `gate70231` | `u_fabric/u_dsram/u_array/_26_.banks23` | I,I1,Z | 0.5235 | yes | Metal4 | 402.24 | 400 |
| `gate70231` | `u_fabric/u_dsram/u_array/_26_.banks23` | I,I1,Z | 0.5235 | yes | Metal5 | 402.24 | 400 |
| `gate70235` | `u_fabric/u_dsram/u_array/_25_.banks23` | I,I1,Z | 0.5235 | yes | Metal3 | 400.32 | 400 |
| `gate70235` | `u_fabric/u_dsram/u_array/_25_.banks23` | I,I1,Z | 0.5235 | yes | Metal4 | 400.32 | 400 |
| `gate70235` | `u_fabric/u_dsram/u_array/_25_.banks23` | I,I1,Z | 0.5235 | yes | Metal5 | 400.32 | 400 |
| `gate70245` | `u_fabric/u_dsram/u_array/_23_.banks23` | I,I1,Z | 0.5235 | yes | Metal4 | 407.89 | 400 |
| `gate70245` | `u_fabric/u_dsram/u_array/_23_.banks23` | I,I1,Z | 0.5235 | yes | Metal5 | 407.89 | 400 |
| `gate70273` | `u_fabric/u_dsram/u_array/_57_.banks23` | I,I1,Z | 0.5235 | yes | Metal3 | 413.63 | 400 |
| `gate70273` | `u_fabric/u_dsram/u_array/_57_.banks23` | I,I1,Z | 0.5235 | yes | Metal4 | 413.63 | 400 |
| `gate70273` | `u_fabric/u_dsram/u_array/_57_.banks23` | I,I1,Z | 0.5235 | yes | Metal5 | 413.63 | 400 |
| `gate70303` | `u_fabric/u_dsram/u_array/_22_.banks23` | I,I1,Z | 0.5235 | yes | Metal3 | 411.01 | 400 |
| `gate70303` | `u_fabric/u_dsram/u_array/_22_.banks23` | I,I1,Z | 0.5235 | yes | Metal4 | 411.01 | 400 |
| `gate70303` | `u_fabric/u_dsram/u_array/_22_.banks23` | I,I1,Z | 0.5235 | yes | Metal5 | 411.01 | 400 |
| `gate70770` | `u_fabric/u_dsram/u_array/_27_.banks23` | I,I1,Z | 0.5235 | yes | Metal3 | 532.93 | 400 |
| `gate70770` | `u_fabric/u_dsram/u_array/_27_.banks23` | I,I1,Z | 0.5235 | yes | Metal4 | 532.93 | 400 |
| `gate70770` | `u_fabric/u_dsram/u_array/_27_.banks23` | I,I1,Z | 0.5235 | yes | Metal5 | 532.93 | 400 |
| `gate71257` | `u_fabric/u_dsram/u_array/_29_.banks23` | I,I1,Z | 0.5235 | yes | Metal5 | 406.84 | 400 |
| `gate71258` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal2 | 414.24 | 400 |
| `gate71258` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal3 | 451.62 | 400 |
| `gate71258` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal4 | 451.62 | 400 |
| `gate71258` | `u_fabric/u_uart/rxs_q[0]` | D,I,Q | 0.4685 | yes | Metal5 | 451.62 | 400 |
| `gate71338` | `u_fabric/u_dsram/u_array/_49_.banks01` | I,I0,Z | 0.5235 | yes | Metal5 | 453.78 | 400 |
| `gate119954` | `u_fabric/g_isram_1rw.u_isram/u_array/_27_.banks23` | I,I1,Z | 0.5235 | yes | Metal3 | 406.15 | 400 |
| `gate119954` | `u_fabric/g_isram_1rw.u_isram/u_array/_27_.banks23` | I,I1,Z | 0.5235 | yes | Metal4 | 406.15 | 400 |
| `gate119954` | `u_fabric/g_isram_1rw.u_isram/u_array/_27_.banks23` | I,I1,Z | 0.5235 | yes | Metal5 | 406.15 | 400 |
| `gate121335` | `u_fabric/g_isram_1rw.u_isram/u_array/_53_.banks01` | I,I0,Z | 0.5235 | yes | Metal4 | 419.60 | 400 |
| `gate121335` | `u_fabric/g_isram_1rw.u_isram/u_array/_53_.banks01` | I,I0,Z | 0.5235 | yes | Metal5 | 419.60 | 400 |
| `gate121413` | `u_fabric/g_isram_1rw.u_isram/u_array/_51_.banks01` | I,I0,Z | 0.5235 | yes | Metal3 | 411.67 | 400 |
| `gate121413` | `u_fabric/g_isram_1rw.u_isram/u_array/_51_.banks01` | I,I0,Z | 0.5235 | yes | Metal4 | 424.46 | 400 |
| `gate121413` | `u_fabric/g_isram_1rw.u_isram/u_array/_51_.banks01` | I,I0,Z | 0.5235 | yes | Metal5 | 424.46 | 400 |
| `gate121419` | `u_fabric/g_isram_1rw.u_isram/u_array/_54_.banks01` | I,I0,Z | 0.5235 | yes | Metal3 | 409.51 | 400 |
| `gate121419` | `u_fabric/g_isram_1rw.u_isram/u_array/_54_.banks01` | I,I0,Z | 0.5235 | yes | Metal4 | 425.59 | 400 |
| `gate121419` | `u_fabric/g_isram_1rw.u_isram/u_array/_54_.banks01` | I,I0,Z | 0.5235 | yes | Metal5 | 425.59 | 400 |
| `gate121437` | `u_fabric/g_isram_1rw.u_isram/u_array/_55_.banks01` | I,I0,Z | 0.5235 | yes | Metal3 | 419.56 | 400 |
| `gate121437` | `u_fabric/g_isram_1rw.u_isram/u_array/_55_.banks01` | I,I0,Z | 0.5235 | yes | Metal4 | 419.56 | 400 |
| `gate121437` | `u_fabric/g_isram_1rw.u_isram/u_array/_55_.banks01` | I,I0,Z | 0.5235 | yes | Metal5 | 419.56 | 400 |
| `gate121441` | `u_fabric/g_isram_1rw.u_isram/u_array/_23_.banks23` | I,I1,Z | 0.5235 | yes | Metal3 | 411.94 | 400 |
| `gate121441` | `u_fabric/g_isram_1rw.u_isram/u_array/_23_.banks23` | I,I1,Z | 0.5235 | yes | Metal4 | 411.94 | 400 |
| `gate121441` | `u_fabric/g_isram_1rw.u_isram/u_array/_23_.banks23` | I,I1,Z | 0.5235 | yes | Metal5 | 411.94 | 400 |
| `gate121458` | `u_fabric/g_isram_1rw.u_isram/u_array/_52_.banks01` | I,I0,Z | 0.5235 | yes | Metal3 | 410.98 | 400 |
| `gate121458` | `u_fabric/g_isram_1rw.u_isram/u_array/_52_.banks01` | I,I0,Z | 0.5235 | yes | Metal4 | 419.57 | 400 |
| `gate121458` | `u_fabric/g_isram_1rw.u_isram/u_array/_52_.banks01` | I,I0,Z | 0.5235 | yes | Metal5 | 419.57 | 400 |
| `gate121527` | `u_fabric/g_isram_1rw.u_isram/u_array/_22_.banks23` | I,I1,Z | 0.5235 | yes | Metal3 | 403.96 | 400 |
| `gate121527` | `u_fabric/g_isram_1rw.u_isram/u_array/_22_.banks23` | I,I1,Z | 0.5235 | yes | Metal4 | 403.96 | 400 |
| `gate121527` | `u_fabric/g_isram_1rw.u_isram/u_array/_22_.banks23` | I,I1,Z | 0.5235 | yes | Metal5 | 403.96 | 400 |

<!-- END GENERATED ANTENNA GROUPS -->

Klt 0.10.14 reports each violating gate's Poly2 bounding box in raw GDS
database units. Each of the 48 entries matches one extracted net on all
reported layer areas, gate area, box and label set. Klt reads labels on
Metal1, Metal3 and Metal5 in this run. Metal2 SRAM pin labels help name the
routed net but fall outside that label-set comparison. The routed names allow
comparison across streams of one netlist. Gate IDs belong to individual runs,
and the tool-generated names (`netN`, `_N_`) can move between netlists.
[Klt gate manifest](soc_top.klt-erc-antenna.manifest.json)

All 48 violating gates reach contacted diffusion and exceed the limit on
Metal5. Of these, 43 also exceed a lower-layer limit. The deck, which credits
diffusion, flags none of them. In the `diode` control below `klt erc` flags a
net that the deck passes, because `klt erc` gives diffusion no credit, so
added diodes alone may not clear these gates.

## Router repair

The route is `layout/place_and_route.json` with
`max_antenna_repair_iterations: 8` and `antenna_repair_ratio_margin: 91`
(#221). The [router metrics](../route/soc_top_route_metrics.json) report 37
violating nets and 40 pins after the first detailed route, with 7,298 diodes
in all and 0 violating nets and pins at the end. The
[router net list](soc_top.router-antenna.json) names every flagged net and pin
per pass. The margin lowers the limit the repair works to; it does not change
how the router weights diffusion (`ANTENNAGATEPLUSDIFF 15` in the tech LEF,
against the deck's 2 for thin oxide), so a clean router result alone does not
imply a clean deck.

**The netlist changed with this route.** It is `synth/soc_top_synth.v` with
larger first-stage SRAM read mux cells, derived by
[`verify_sized.sh`](../../antenna/paired-read/verify_sized.sh), which also
proves the changed module equivalent and boots it at gate level
([record](../antenna-trials/README.md#sized-netlist-equivalence-and-boot-221)).

**The margin is not a monotonic control.** On this netlist margin 92 left one
deck group and one router violation, and margin 93 cleared both but left 50
`klt erc` gates. See the [trial record](../antenna-trials/README.md).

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

For a route whose GDS and routed Verilog are in the artifact store, fetch
both to their paths before `run_antenna.sh`
([`layout/README.md`](../../README.md#retrieval-and-replaying-the-physical-checks)).
`record_manifest.py` and `check_layout.py` need neither: they take the
stream's sha256 from the selected store manifest.

The [published file list](../../antenna/evidence-files.json) includes the
GDS, reports, and logs of all four controls. The manifest and its validation
use that list. SRAM-internal antenna checking remains outside the scope of
this SoC record.
