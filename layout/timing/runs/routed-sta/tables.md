## Worst slack per corner (ns, lowest over the three RC corners)

| Period | Logic corner | Std setup | Std hold | Into setup | Into hold | Out setup | Out hold | SRAM to SRAM |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| 40 | `ss_n40C_3v00` | -12.28 | +1.12 | -16.42 | +4.92 | +7.89 | +6.96 | no path |
| 40 | `ss_125C_3v00` | -36.47 | +1.59 | -41.47 | +7.14 | -5.23 | +10.01 | no path |
| 40 | `tt_025C_3v30` | +2.06 | +0.77 | -1.25 | +3.20 | +15.86 | +5.71 | no path |
| 40 | `ff_n40C_3v60` | +18.19 | +0.43 | +15.84 | +1.52 | +25.05 | +3.67 | no path |
| 40 | `ff_125C_3v60` | +7.87 | +0.61 | +5.50 | +2.35 | +18.92 | +5.32 | no path |
| 80 | `ss_n40C_3v00` | +27.73 | +1.12 | +23.58 | +4.92 | +47.89 | +6.96 | no path |
| 80 | `ss_125C_3v00` | +3.53 | +1.59 | -1.47 | +7.14 | +34.77 | +10.01 | no path |
| 80 | `tt_025C_3v30` | +42.06 | +0.77 | +38.75 | +3.20 | +55.86 | +5.71 | no path |
| 80 | `ff_n40C_3v60` | +58.19 | +0.43 | +55.84 | +1.52 | +65.05 | +3.67 | no path |
| 80 | `ff_125C_3v60` | +47.87 | +0.61 | +45.50 | +2.35 | +58.92 | +5.32 | no path |

## Worst path per class

The RC column names the corner that gives the lowest slack.

| Period | Logic corner | Path class | Check | Slack (ns) | RC | Startpoint | Endpoint |
|---:|---|---|---|---:|---|---|---|
| 40 | `ss_n40C_3v00` | standard cells only | setup | -12.2750 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/u_rom/_482_/D` |
| 40 | `ss_n40C_3v00` | standard cells only | hold | 1.1194 | max | `u_fabric/u_gpio/_247_/Q` | `u_fabric/u_gpio/_255_/D` |
| 40 | `ss_n40C_3v00` | into SRAM | setup | -16.4249 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/A[3]` |
| 40 | `ss_n40C_3v00` | into SRAM | hold | 4.9194 | min | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/_417_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/CEN` |
| 40 | `ss_n40C_3v00` | out of SRAM | setup | 7.8869 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[3].u_macro/Q[13]` | `u_core/u_cve2_core/if_stage_i/_615_/D` |
| 40 | `ss_n40C_3v00` | out of SRAM | hold | 6.9593 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/Q[23]` | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/fifo_i/_842_/D` |
| 40 | `ss_n40C_3v00` | SRAM to SRAM | setup |  |  | uncovered: no timed path |  |
| 40 | `ss_n40C_3v00` | SRAM to SRAM | hold |  |  | uncovered: no timed path |  |
| 40 | `ss_125C_3v00` | standard cells only | setup | -36.4666 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/u_rom/_469_/D` |
| 40 | `ss_125C_3v00` | standard cells only | hold | 1.5911 | max | `u_fabric/u_gpio/_247_/Q` | `u_fabric/u_gpio/_255_/D` |
| 40 | `ss_125C_3v00` | into SRAM | setup | -41.4726 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/A[3]` |
| 40 | `ss_125C_3v00` | into SRAM | hold | 7.1381 | min | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/_417_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/CEN` |
| 40 | `ss_125C_3v00` | out of SRAM | setup | -5.2320 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[3].u_macro/Q[13]` | `u_core/u_cve2_core/if_stage_i/_615_/D` |
| 40 | `ss_125C_3v00` | out of SRAM | hold | 10.0097 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/Q[23]` | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/fifo_i/_842_/D` |
| 40 | `ss_125C_3v00` | SRAM to SRAM | setup |  |  | uncovered: no timed path |  |
| 40 | `ss_125C_3v00` | SRAM to SRAM | hold |  |  | uncovered: no timed path |  |
| 40 | `tt_025C_3v30` | standard cells only | setup | 2.0645 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/u_rom/_482_/D` |
| 40 | `tt_025C_3v30` | standard cells only | hold | 0.7694 | max | `u_fabric/u_gpio/_247_/Q` | `u_fabric/u_gpio/_255_/D` |
| 40 | `tt_025C_3v30` | into SRAM | setup | -1.2545 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/A[3]` |
| 40 | `tt_025C_3v30` | into SRAM | hold | 3.1960 | min | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/_417_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/CEN` |
| 40 | `tt_025C_3v30` | out of SRAM | setup | 15.8639 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[3].u_macro/Q[13]` | `u_core/u_cve2_core/if_stage_i/_615_/D` |
| 40 | `tt_025C_3v30` | out of SRAM | hold | 5.7090 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/Q[23]` | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/fifo_i/_842_/D` |
| 40 | `tt_025C_3v30` | SRAM to SRAM | setup |  |  | uncovered: no timed path |  |
| 40 | `tt_025C_3v30` | SRAM to SRAM | hold |  |  | uncovered: no timed path |  |
| 40 | `ff_n40C_3v60` | standard cells only | setup | 18.1894 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/u_rom/_482_/D` |
| 40 | `ff_n40C_3v60` | standard cells only | hold | 0.4268 | max | `u_fabric/u_gpio/_247_/Q` | `u_fabric/u_gpio/_255_/D` |
| 40 | `ff_n40C_3v60` | into SRAM | setup | 15.8415 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/A[3]` |
| 40 | `ff_n40C_3v60` | into SRAM | hold | 1.5209 | min | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/_417_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/CEN` |
| 40 | `ff_n40C_3v60` | out of SRAM | setup | 25.0521 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[3].u_macro/Q[13]` | `u_core/u_cve2_core/if_stage_i/_622_/D` |
| 40 | `ff_n40C_3v60` | out of SRAM | hold | 3.6730 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/Q[23]` | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/fifo_i/_842_/D` |
| 40 | `ff_n40C_3v60` | SRAM to SRAM | setup |  |  | uncovered: no timed path |  |
| 40 | `ff_n40C_3v60` | SRAM to SRAM | hold |  |  | uncovered: no timed path |  |
| 40 | `ff_125C_3v60` | standard cells only | setup | 7.8689 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/u_rom/_469_/D` |
| 40 | `ff_125C_3v60` | standard cells only | hold | 0.6066 | max | `u_fabric/u_gpio/_247_/Q` | `u_fabric/u_gpio/_255_/D` |
| 40 | `ff_125C_3v60` | into SRAM | setup | 5.4982 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/WEN[24]` |
| 40 | `ff_125C_3v60` | into SRAM | hold | 2.3496 | min | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/_417_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/CEN` |
| 40 | `ff_125C_3v60` | out of SRAM | setup | 18.9234 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[3].u_macro/Q[13]` | `u_core/u_cve2_core/if_stage_i/_622_/D` |
| 40 | `ff_125C_3v60` | out of SRAM | hold | 5.3198 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/Q[23]` | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/fifo_i/_842_/D` |
| 40 | `ff_125C_3v60` | SRAM to SRAM | setup |  |  | uncovered: no timed path |  |
| 40 | `ff_125C_3v60` | SRAM to SRAM | hold |  |  | uncovered: no timed path |  |
| 80 | `ss_n40C_3v00` | standard cells only | setup | 27.7250 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/u_rom/_482_/D` |
| 80 | `ss_n40C_3v00` | standard cells only | hold | 1.1194 | max | `u_fabric/u_gpio/_247_/Q` | `u_fabric/u_gpio/_255_/D` |
| 80 | `ss_n40C_3v00` | into SRAM | setup | 23.5751 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/A[3]` |
| 80 | `ss_n40C_3v00` | into SRAM | hold | 4.9194 | min | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/_417_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/CEN` |
| 80 | `ss_n40C_3v00` | out of SRAM | setup | 47.8869 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[3].u_macro/Q[13]` | `u_core/u_cve2_core/if_stage_i/_615_/D` |
| 80 | `ss_n40C_3v00` | out of SRAM | hold | 6.9593 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/Q[23]` | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/fifo_i/_842_/D` |
| 80 | `ss_n40C_3v00` | SRAM to SRAM | setup |  |  | uncovered: no timed path |  |
| 80 | `ss_n40C_3v00` | SRAM to SRAM | hold |  |  | uncovered: no timed path |  |
| 80 | `ss_125C_3v00` | standard cells only | setup | 3.5334 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/u_rom/_469_/D` |
| 80 | `ss_125C_3v00` | standard cells only | hold | 1.5911 | max | `u_fabric/u_gpio/_247_/Q` | `u_fabric/u_gpio/_255_/D` |
| 80 | `ss_125C_3v00` | into SRAM | setup | -1.4726 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/A[3]` |
| 80 | `ss_125C_3v00` | into SRAM | hold | 7.1381 | min | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/_417_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/CEN` |
| 80 | `ss_125C_3v00` | out of SRAM | setup | 34.7680 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[3].u_macro/Q[13]` | `u_core/u_cve2_core/if_stage_i/_615_/D` |
| 80 | `ss_125C_3v00` | out of SRAM | hold | 10.0097 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/Q[23]` | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/fifo_i/_842_/D` |
| 80 | `ss_125C_3v00` | SRAM to SRAM | setup |  |  | uncovered: no timed path |  |
| 80 | `ss_125C_3v00` | SRAM to SRAM | hold |  |  | uncovered: no timed path |  |
| 80 | `tt_025C_3v30` | standard cells only | setup | 42.0645 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/u_rom/_482_/D` |
| 80 | `tt_025C_3v30` | standard cells only | hold | 0.7694 | max | `u_fabric/u_gpio/_247_/Q` | `u_fabric/u_gpio/_255_/D` |
| 80 | `tt_025C_3v30` | into SRAM | setup | 38.7455 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/A[3]` |
| 80 | `tt_025C_3v30` | into SRAM | hold | 3.1960 | min | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/_417_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/CEN` |
| 80 | `tt_025C_3v30` | out of SRAM | setup | 55.8639 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[3].u_macro/Q[13]` | `u_core/u_cve2_core/if_stage_i/_615_/D` |
| 80 | `tt_025C_3v30` | out of SRAM | hold | 5.7090 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/Q[23]` | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/fifo_i/_842_/D` |
| 80 | `tt_025C_3v30` | SRAM to SRAM | setup |  |  | uncovered: no timed path |  |
| 80 | `tt_025C_3v30` | SRAM to SRAM | hold |  |  | uncovered: no timed path |  |
| 80 | `ff_n40C_3v60` | standard cells only | setup | 58.1894 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/u_rom/_482_/D` |
| 80 | `ff_n40C_3v60` | standard cells only | hold | 0.4268 | max | `u_fabric/u_gpio/_247_/Q` | `u_fabric/u_gpio/_255_/D` |
| 80 | `ff_n40C_3v60` | into SRAM | setup | 55.8415 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/A[3]` |
| 80 | `ff_n40C_3v60` | into SRAM | hold | 1.5209 | min | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/_417_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/CEN` |
| 80 | `ff_n40C_3v60` | out of SRAM | setup | 65.0520 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[3].u_macro/Q[13]` | `u_core/u_cve2_core/if_stage_i/_622_/D` |
| 80 | `ff_n40C_3v60` | out of SRAM | hold | 3.6730 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/Q[23]` | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/fifo_i/_842_/D` |
| 80 | `ff_n40C_3v60` | SRAM to SRAM | setup |  |  | uncovered: no timed path |  |
| 80 | `ff_n40C_3v60` | SRAM to SRAM | hold |  |  | uncovered: no timed path |  |
| 80 | `ff_125C_3v60` | standard cells only | setup | 47.8689 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/u_rom/_469_/D` |
| 80 | `ff_125C_3v60` | standard cells only | hold | 0.6066 | max | `u_fabric/u_gpio/_247_/Q` | `u_fabric/u_gpio/_255_/D` |
| 80 | `ff_125C_3v60` | into SRAM | setup | 45.4982 | max | `u_core/u_cve2_core/if_stage_i/_627_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[0].u_macro/WEN[24]` |
| 80 | `ff_125C_3v60` | into SRAM | hold | 2.3496 | min | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/_417_/Q` | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/CEN` |
| 80 | `ff_125C_3v60` | out of SRAM | setup | 58.9234 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[3].u_macro/Q[13]` | `u_core/u_cve2_core/if_stage_i/_622_/D` |
| 80 | `ff_125C_3v60` | out of SRAM | hold | 5.3198 | max | `u_fabric/g_isram_1rw.u_isram/u_array/g_macro[1].u_macro/Q[23]` | `u_core/u_cve2_core/if_stage_i/prefetch_buffer_i/fifo_i/_842_/D` |
| 80 | `ff_125C_3v60` | SRAM to SRAM | setup |  |  | uncovered: no timed path |  |
| 80 | `ff_125C_3v60` | SRAM to SRAM | hold |  |  | uncovered: no timed path |  |

## Routed minus pre-route at 40 ns (ns; positive is more slack routed)

Each cell is pre-route slack → routed slack at `nom` RC (delta).

| Logic corner | Path class | Check | Pre-route | Routed nom | Delta | Routed min..max RC |
|---|---|---|---:|---:|---:|---|
| `ss_n40C_3v00` | standard cells only | setup | -5.62 | -9.77 | -4.15 | -12.28..-8.02 |
| `ss_n40C_3v00` | standard cells only | hold | +1.21 | +1.13 | -0.08 | +1.12..+1.15 |
| `ss_n40C_3v00` | into SRAM | setup | -0.72 | -13.39 | -12.67 | -16.42..-10.87 |
| `ss_n40C_3v00` | into SRAM | hold | +2.83 | +5.33 | +2.50 | +4.92..+5.83 |
| `ss_n40C_3v00` | out of SRAM | setup | +12.22 | +9.79 | -2.43 | +7.89..+11.40 |
| `ss_n40C_3v00` | out of SRAM | hold | +9.02 | +7.15 | -1.87 | +6.96..+7.31 |
| `ss_125C_3v00` | standard cells only | setup | -26.76 | -32.96 | -6.19 | -36.47..-30.09 |
| `ss_125C_3v00` | standard cells only | hold | +1.71 | +1.61 | -0.10 | +1.59..+1.63 |
| `ss_125C_3v00` | into SRAM | setup | -19.56 | -37.08 | -17.53 | -41.47..-33.31 |
| `ss_125C_3v00` | into SRAM | hold | +4.36 | +7.69 | +3.33 | +7.14..+8.13 |
| `ss_125C_3v00` | out of SRAM | setup | +0.62 | -2.59 | -3.21 | -5.23..-0.39 |
| `ss_125C_3v00` | out of SRAM | hold | +12.72 | +10.26 | -2.46 | +10.01..+10.47 |
| `tt_025C_3v30` | standard cells only | setup | +6.98 | +3.87 | -3.11 | +2.06..+5.33 |
| `tt_025C_3v30` | standard cells only | hold | +0.83 | +0.78 | -0.05 | +0.77..+0.79 |
| `tt_025C_3v30` | into SRAM | setup | +10.43 | +1.06 | -9.37 | -1.25..+2.96 |
| `tt_025C_3v30` | into SRAM | hold | +1.77 | +3.49 | +1.73 | +3.20..+3.85 |
| `tt_025C_3v30` | out of SRAM | setup | +19.22 | +17.29 | -1.93 | +15.86..+18.46 |
| `tt_025C_3v30` | out of SRAM | hold | +7.16 | +5.85 | -1.32 | +5.71..+5.96 |
| `ff_n40C_3v60` | standard cells only | setup | +21.10 | +19.37 | -1.73 | +18.19..+20.16 |
| `ff_n40C_3v60` | standard cells only | hold | +0.46 | +0.43 | -0.03 | +0.43..+0.44 |
| `ff_n40C_3v60` | into SRAM | setup | +23.01 | +17.27 | -5.74 | +15.84..+18.41 |
| `ff_n40C_3v60` | into SRAM | hold | +0.67 | +1.70 | +1.04 | +1.52..+1.92 |
| `ff_n40C_3v60` | out of SRAM | setup | +27.43 | +25.95 | -1.48 | +25.05..+26.68 |
| `ff_n40C_3v60` | out of SRAM | hold | +4.57 | +3.76 | -0.81 | +3.67..+3.83 |
| `ff_125C_3v60` | standard cells only | setup | +12.11 | +9.44 | -2.67 | +7.87..+10.70 |
| `ff_125C_3v60` | standard cells only | hold | +0.66 | +0.61 | -0.04 | +0.61..+0.62 |
| `ff_125C_3v60` | into SRAM | setup | +15.20 | +7.54 | -7.65 | +5.50..+9.20 |
| `ff_125C_3v60` | into SRAM | hold | +1.21 | +2.59 | +1.38 | +2.35..+2.89 |
| `ff_125C_3v60` | out of SRAM | setup | +22.21 | +20.13 | -2.07 | +18.92..+21.04 |
| `ff_125C_3v60` | out of SRAM | hold | +6.46 | +5.43 | -1.03 | +5.32..+5.52 |

## Electrical limit violations

| Logic corner | RC | max-transition pins / nets | on worst paths | with diodes | max-capacitance pins / nets | on worst paths | with diodes |
|---|---|---:|---:|---:|---:|---:|---:|
| `ss_n40C_3v00` | nom | 32 / 19 | 1 | 2 | 19 / 19 | 1 | 2 |
| `ss_n40C_3v00` | min | 32 / 19 | 1 | 2 | 19 / 19 | 1 | 2 |
| `ss_n40C_3v00` | max | 102 / 21 | 1 | 3 | 23 / 23 | 2 | 4 |
| `ss_125C_3v00` | nom | 41 / 20 | 2 | 2 | 22 / 22 | 2 | 3 |
| `ss_125C_3v00` | min | 32 / 19 | 1 | 2 | 19 / 19 | 1 | 2 |
| `ss_125C_3v00` | max | 147 / 24 | 2 | 4 | 26 / 26 | 2 | 5 |
| `tt_025C_3v30` | nom | 32 / 19 | 1 | 2 | 19 / 19 | 1 | 2 |
| `tt_025C_3v30` | min | 32 / 19 | 1 | 2 | 19 / 19 | 1 | 2 |
| `tt_025C_3v30` | max | 102 / 21 | 1 | 3 | 25 / 25 | 2 | 5 |
| `ff_n40C_3v60` | nom | 32 / 19 | 1 | 2 | 19 / 19 | 1 | 2 |
| `ff_n40C_3v60` | min | 20 / 18 | 1 | 1 | 19 / 19 | 1 | 2 |
| `ff_n40C_3v60` | max | 102 / 21 | 1 | 3 | 22 / 22 | 1 | 4 |
| `ff_125C_3v60` | nom | 32 / 19 | 1 | 2 | 19 / 19 | 1 | 2 |
| `ff_125C_3v60` | min | 32 / 19 | 1 | 2 | 19 / 19 | 1 | 2 |
| `ff_125C_3v60` | max | 131 / 23 | 2 | 4 | 25 / 25 | 2 | 5 |

## SRAM clock and output load

| Logic corner | RC | Macro CLK arrival (ns) | Max CLK slew (ns) | Q load (pF) | Q nets below / above the table |
|---|---|---|---:|---|---|
| `ss_n40C_3v00` | nom | 7.84 to 8.85 | 4.29 | 0.0053 to 0.3781 | 33 / 156 of 256 |
| `ss_n40C_3v00` | min | 7.57 to 8.42 | 3.84 | 0.0050 to 0.3316 | 34 / 145 of 256 |
| `ss_n40C_3v00` | max | 8.21 to 9.39 | 4.84 | 0.0057 to 0.4321 | 26 / 167 of 256 |
| `ss_125C_3v00` | nom | 10.87 to 12.28 | 6.16 | 0.0053 to 0.3792 | 33 / 156 of 256 |
| `ss_125C_3v00` | min | 10.50 to 11.71 | 5.48 | 0.0050 to 0.3327 | 34 / 145 of 256 |
| `ss_125C_3v00` | max | 11.34 to 12.99 | 6.92 | 0.0057 to 0.4331 | 26 / 167 of 256 |
| `tt_025C_3v30` | nom | 5.76 to 6.54 | 3.32 | 0.0053 to 0.3779 | 33 / 156 of 256 |
| `tt_025C_3v30` | min | 5.56 to 6.22 | 2.96 | 0.0050 to 0.3314 | 34 / 145 of 256 |
| `tt_025C_3v30` | max | 6.05 to 6.96 | 3.76 | 0.0057 to 0.4319 | 26 / 167 of 256 |
| `ff_n40C_3v60` | nom | 3.52 to 4.01 | 2.04 | 0.0054 to 0.3769 | 33 / 156 of 256 |
| `ff_n40C_3v60` | min | 3.39 to 3.80 | 1.81 | 0.0051 to 0.3304 | 34 / 145 of 256 |
| `ff_n40C_3v60` | max | 3.71 to 4.29 | 2.30 | 0.0058 to 0.4309 | 26 / 167 of 256 |
| `ff_125C_3v60` | nom | 4.84 to 5.50 | 2.84 | 0.0054 to 0.3777 | 33 / 156 of 256 |
| `ff_125C_3v60` | min | 4.67 to 5.24 | 2.53 | 0.0051 to 0.3313 | 34 / 145 of 256 |
| `ff_125C_3v60` | max | 5.08 to 5.85 | 3.20 | 0.0058 to 0.4317 | 26 / 167 of 256 |
