# SoC place and route

`layout/run_pnr.sh` runs klt on the committed item 1 netlist,
`synth/soc_top_synth.v`. The revised floorplan passes the VDD and VSS
connectivity checks and reaches CTS. The routed GDS and T1 item 2 grade
are pending.

| File | What |
|---|---|
| `place_and_route.json` | the `klt place-and-route` request (klt 0.10.0, `gf180mcuD`, `gf180mcu_fd_sc_mcu7t5v0` at `ss_125C_3v00`, `target_stage: route`) |
| `run_pnr.sh` | regenerates everything: fetches the macro views, checks the request, runs klt. `LAYOUT_TARGET_STAGE=cts` stops early |
| `fetch-sram-views.sh`, `macro-views.lock.json` | the macro LEF and GDS at the `gf180-sram` commit pinned in `reuse.lock.json`, hash-checked into `build/sram/` by the stamped `scripts/fetch-import.sh`; only those files are replaced |
| `tests/test-fetch-sram-views.sh` | the fetch adapter against a local `file://` mirror: success, a corrupt and a missing view, and what it hands `scripts/fetch-import.sh`; run by `scripts/check.sh harness` |
| `check_layout.py` | toolchain-free check run by `scripts/check.sh harness`: 8 macros, macro-level LEF only, views pinned; with a committed response, `power.pdn: true` |
| `out/stage-evidence.json` | what the stages through CTS reported (append-only evidence) |

## Reproduce the layout

Use klt 0.10.0 (pinned in `.github/klt-version`), KLayout 0.30.14 and OpenROAD
`26Q3-1510-g6cb3f2b704`. The tested OpenROAD engine is available in
`openroad/orfs@sha256:bb7f31697fb8466ab61852fc796376cc16d9df38f762ccb733218b8a5e55824b`.
Set `PDK_ROOT` to the installation containing `gf180mcuD` at open_pdks
`f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7`. The logic and SRAMs share
a nominal 3.3 V supply. The logic library is `gf180mcu_fd_sc_mcu7t5v0`
at `ss_125C_3v00`. Macro Liberty is outside this flow.

From the repository root, on a worker with time for detailed routing:

```sh
mkdir -p build/layout
layout/run_pnr.sh > build/layout/route.response.json
```

The response is JSON on stdout. Diagnostics and the floorplan grid check go
to stderr. A successful full run writes the GDS, DEF and post-route Verilog in
`layout/.klt/place-and-route/`. Keep the response only after the command exits
successfully. `layout/run_pnr.sh --resume` asks klt to reuse validated stage
checkpoints. An interrupted detailed-route stage starts again from CTS.

**These are from the netlist before #178** (`8875b741…`, no UART, GPIO or
timer). The flow has not been rerun on the netlist regenerated for #178, which
is about 8.6 % larger in mapped area (630 944 against 580 837 µm² from
`klt synthesize` at the mapping corner, macros excluded).

Corner `ss_125C_3v00`, klt's in-flow estimate on the post-CTS, pre-route
layout, macro paths unconstrained (no macro Liberty read; see
`spec/macro-layout-views-decision.md`): worst setup slack -26.3 ns at a 40 ns
period, 2292 violating endpoints, 7.8 ns clock skew. The in-flow figure
implies about 15 MHz and is **not** a signoff Fmax and not measured.
Detailed routing reached 7937 violations in its third iteration before the
run's wall-clock cap ended it; whether it converges is not established.

The committed route evidence belongs in `layout/out/` as `soc_top.gds`,
`soc_top.gds.sha256` (from `sha256sum soc_top.gds` in that directory), and
`place_and_route.response.json`. The harness checks these together, including
the response's route stage, power grid and input-netlist hash.

For the short physical check, run `LAYOUT_TARGET_STAGE=floorplan layout/run_pnr.sh`.
This checks the eight SRAMs' supply-pin assignments and runs OpenROAD's
`check_power_grid -floorplanning` on both nets. Early-stage artifacts go under
`build/layout/.klt/`. `python3 -I layout/check_layout.py` checks the committed
request without EDA tools.

## Floorplan and macro views

The die is 2940 × 1960 µm with a 10 µm core inset. Four data SRAMs face up
(`MX`), and four instruction SRAMs face down (`R0`) across the logic channel.
Each SRAM is 669.33 × 611.625 µm with a 2 µm PDN halo and a 10 µm placement
keep-out. Adjacent columns are 716.8 µm apart, or 16 Metal4 strap pitches.
The 47.47 µm gap between macros leaves room for a VDD/VSS strap pair. The
`gf180mcu_7t_6M` preset builds Metal1 rails and Metal4/Metal5 straps.

| OpenROAD floorplan check | Original 2800 × 1740 µm die | Revised die |
| --- | --- | --- |
| VDD | Connected | Connected |
| VSS | 50 disconnected shapes and 24 disconnected instance pins | Connected |
| Post-CTS utilization | 84.00% | 71.46% |

At the revised floorplan, the DEF contains 15 Metal3-to-Metal4 via placements
on each SRAM VDD pin and 15 on each VSS pin. Both grid checks used the same
OpenROAD engine. These results cover the fixed macros and floorplan grid.

`fetch-sram-views.sh` checks the macro LEF and GDS against
`macro-views.lock.json` at the revision in `reuse.lock.json`. All eight
instances name the macro-level LEF. One entry supplies the GDS for the shared
master. Declaring that stream eight times in klt 0.10.0 duplicates geometry
inside the master. [Upstream issue](https://github.com/2AMLogic/klayout-tools/issues/9682)

## Routing evidence

The original 2800 × 1740 µm run is recorded in
[`out/stage-evidence.json`](out/stage-evidence.json). It reached 7,937
violations in detailed-routing iteration 2 before its 50-minute limit.
