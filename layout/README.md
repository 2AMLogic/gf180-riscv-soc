# layout

Place and route of the SoC with the 8 `gf180-sram` macros and a power grid
(T1 item 2). **Status: the flow is committed and runs through CTS; detailed
routing has not finished, so there is no routed GDS yet.**

| File | What |
|---|---|
| `place_and_route.json` | the `klt place-and-route` request (klt 0.10.0, `gf180mcuD`, `gf180mcu_fd_sc_mcu7t5v0` at `ss_125C_3v00`, `target_stage: route`) |
| `run_pnr.sh` | regenerates everything: fetches the macro views, checks the request, runs klt. `LAYOUT_TARGET_STAGE=cts` stops early |
| `fetch-sram-views.sh`, `macro-views.lock.json` | the macro LEF and GDS at the `gf180-sram` commit pinned in `reuse.lock.json`, hash-checked into `build/sram/` by the stamped `scripts/fetch-import.sh`; only those files are replaced |
| `tests/test-fetch-sram-views.sh` | the fetch adapter against a local `file://` mirror: success, a corrupt and a missing view, and what it hands `scripts/fetch-import.sh`; run by `scripts/check.sh harness` |
| `check_layout.py` | toolchain-free check run by `scripts/check.sh harness`: 8 macros, macro-level LEF only, views pinned; with a committed response, `power.pdn: true` |
| `out/stage-evidence.json` | what the stages through CTS reported (append-only evidence) |

## Floorplan

Die 2800 × 1740 µm, core 2780 × 1720 µm. Eight macros of 669.33 × 611.625 µm
are placed at fixed locations in two rows of four: the data SRAM row at the
bottom (`MX`, pins facing up) and the instruction SRAM row at the top (`R0`,
pins facing down), with the standard-cell logic in the channel between them.
Macros carry a 2 µm PDN halo and a 10 µm placement keep-out. Power is the
`gf180mcu_7t_6M` preset (Metal1 rails, Metal4/Metal5 straps) with tapcells at
15 µm. The die size is a first choice, not an optimized one.

## Results so far (not signoff)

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

## Open

Item 2 stays `unmet` until a routed GDS, its hash and a response with
`power.pdn: true` are committed by a full `layout/run_pnr.sh` run. That run is
long (hours on 2 threads); it was not completed here.
