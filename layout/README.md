# SoC place and route

`layout/run_pnr.sh` runs klt on the committed item 1 netlist,
`synth/soc_top_synth.v`, with the 8 `gf180-sram` macros placed from the
pinned macro-level LEF and a power grid. The netlist is routed. The routed GDS
is committed under [`out/`](out/) with its sha256 and the `klt place-and-route`
response, and T1 item 2 is attested from it. The route is clean by the
router's own check; the foundry DRC deck has not been run on it (item 3), and its LVS
(item 4) is a recorded `mismatch`, see [`out/lvs/`](out/lvs/README.md), and the in-flow timing estimate is short of the 25 MHz target.

| File | What |
|---|---|
| `place_and_route.json` | the `klt place-and-route` request (klt 0.10.0, `gf180mcuD`, `gf180mcu_fd_sc_mcu7t5v0` at `ss_125C_3v00`, `target_stage: route`) |
| `run_pnr.sh` | the flow: fetches the macro views, checks the request, runs klt, then checks the SRAM supply grids on the floorplan checkpoint. `LAYOUT_TARGET_STAGE=cts` or `floorplan` stops early |
| `fleet_route.sh`, `submit_route.sh` | the route on the Spot batch fleet: the job the fleet runs, and the submitter that carries a PDK deck and collects the result |
| `fetch-sram-views.sh`, `macro-views.lock.json` | the macro LEF and GDS at the `gf180-sram` commit pinned in `reuse.lock.json`, hash-checked into `build/sram/` by the stamped `scripts/fetch-import.sh`; only those files are replaced |
| `tests/test-fetch-sram-views.sh` | the fetch adapter against a local `file://` mirror: success, a corrupt and a missing view, and what it hands `scripts/fetch-import.sh`; run by `scripts/check.sh harness` |
| `tests/test-submit-route.sh` | fresh-checkout staging, fleet repository provenance and PDK revision rejection with local fixtures |
| `check_layout.py` | toolchain-free check run by `scripts/check.sh harness`: 8 macros, macro-level LEF only, views pinned; and, on the committed route, a completed response with `power.pdn: true` and the input netlist's hash, and a GDS that matches `soc_top.gds.sha256` |
| `out/soc_top.gds`, `out/soc_top.gds.sha256` | the committed routed stream, and `sha256sum soc_top.gds` from that directory |
| `out/place_and_route.response.json` | the `klt place-and-route --format json` response of the committed run, with portable paths |
| `out/route/` | that run's stage metrics, its two empty route DRC reports, the shard's gate (`verdict.json`) and the batch job's `run.json` |
| `out/stage-evidence.json` | what every run reported (append-only evidence): the earlier pre-#178 stages and each fleet route |

## The committed route

`layout/submit_route.sh` produced it at commit `4db0656a`: one `repo-script`
shard, job `rs-20261210T213021Z-4db0656a-s00`, on an `m7i.4xlarge` Spot
instance in `us-east-1b`, 1153 s. The job runs `layout/fleet_route.sh 16`,
which is `LAYOUT_THREADS=16 layout/run_pnr.sh` followed by an unchanged copy
of the GDS. `layout/out/` holds what that job wrote.

| | |
|---|---|
| Toolchain | klt 0.10.0 (pinned in `.github/klt-version`), KLayout 0.30.14, OpenROAD `26Q4-1310-g98c6045c72`, heavy image `ami-08688417b66e0c74d` |
| Library, corner, supply | `gf180mcu_fd_sc_mcu7t5v0` at `ss_125C_3v00`; logic and SRAMs on one 3.3 V rail ([`spec/cell-library-decision.md`](../spec/cell-library-decision.md), [`spec/supply-plan-decision.md`](../spec/supply-plan-decision.md)); no macro Liberty is read |
| Netlist | `synth/soc_top_synth.v`, sha256 `f43025bef62a…`, the response's `provenance.input.content_hash` |
| Die | 2940 × 1960 µm, core 2920 × 1940 µm; utilization 72.81 % at route |
| Routing | 2 049 850 µm of wire and 182 158 vias; route DRC 0 |
| Antenna | 20 violating nets and 28 pins after repair (308 diodes added); not antenna-clean |
| Power | `power.pdn: true`; `power.placed.status` `complete` |
| GDS | `out/soc_top.gds`, 51 100 494 bytes, sha256 `fa9eccd7701f7a47…` |

Detailed routing converged in two passes. The first went 19 142, 6 892, 6 330,
343, 14, 4, 4, 0 violations over eight iterations. `repair_antennas` then
added 308 diodes and rerouted, and the final pass went 5 598, 690, 516, 35, 0.

The placed power grid, measured from the routed DEF by klt: 126 276
components, of which 20 296 are tapcells, 3 516 endcaps and 73 635 fillers.
VDD carries 875 follow-pin rail segments, 21 332 strap segments and 21 246 PDN
vias; VSS carries 876, 21 641 and 21 554. `run_pnr.sh` also runs OpenROAD's
`check_power_grid -floorplanning` on both nets at the floorplan checkpoint,
after checking that all eight SRAM supply pins sit on their nets: both report
every shape connected.

Corner `ss_125C_3v00`, klt's in-flow estimate on the routed layout, macro
paths unconstrained (no macro Liberty is read; see
[`spec/macro-layout-views-decision.md`](../spec/macro-layout-views-decision.md)):
worst setup slack -24.2 ns at a 40 ns period over 2 578 violating endpoints,
worst hold slack +1.73 ns, clock skew 8.3 ns. The in-flow figure is 15.9 MHz.
That is **below the 25 MHz target** of `spec/soc.md` and above its 12.5 MHz
fallback, and it is **not a signoff Fmax and not measured**: it is an estimate
on logic paths only. Post-route STA with the macro Liberty is item 5.

No metal density fill is inserted and no density rule is evaluated (the
response's `coverage` block). `route_drc_violation_count: 0` is TritonRoute's
own check, not the foundry deck's.

## Reproduce the layout

The detailed route runs for about 20 minutes on 16 cores, so it goes to the
Spot batch fleet's heavy image, from a dispatch worker with the 2am checkout:

```sh
layout/submit_route.sh                     # one shard at 16 threads
layout/submit_route.sh --threads 2         # the thread count run_pnr.sh defaults to
layout/submit_route.sh --repeat 2          # identical shards, to compare their GDS hashes
```

Outputs land under `build/fleet-run/s00/files/build/fleet/`: the response, the
GDS with its sha256, and the flow's Tcl, metrics, DRC reports, DEF, netlist and
OpenROAD logs under `run/`. A shard that does not reach a completed route with
0 route violations and the power grid built exits non-zero
(`verdict.json` records which check failed). `submit_route.sh` passes
`--wait-for-capacity 600` and never falls back to a local run; when the fleet
is full it reports the refusal and the submission is repeated later.

**The deck travels with the job.** The heavy image ships no PDK, so
`submit_route.sh` packages `git archive HEAD` (the pins, cell library and corner are read from that archive, not the working tree) and the `gf180mcuD` deck
resolved on the submission host. It checks the open_pdks `f6eeac7` pin
before packaging the deck. The bundled files are `SOURCES`, the request's
Liberty corner, the cell library's LEF, tech-LEF and GDS views, and the
KLayout tech files. They total 22 MB unpacked. The job checks the same pin
and uses the carried deck when the image has no matching install. With the
bundled deck, the response lists one Liberty corner, `ss_125C_3v00`. Commit
the flow changes before submitting so that `git archive HEAD` includes them.

**The GDS reproduces byte for byte.** Four runs of the committed request on
independent Spot instances in three Availability Zones wrote the same
`soc_top.gds`, sha256 `fa9eccd7701f7a473243b0376d8519617d9cd1759d97ddae231878c5d1764603`:

| Job | Commit | Threads | Zone | Wall (s) | Same GDS |
|---|---|---|---|---|---|
| `rs-20261210T210530Z-6482baf5-s00` | `6482baf5` | 16 | `us-east-1d` | 1259 | yes |
| `rs-20261210T212823Z-6482baf5-s00` | `6482baf5` | 16 | `us-east-1b` | 1171 | yes |
| `rs-20261210T213021Z-4db0656a-s00` | `4db0656a` | 16 | `us-east-1b` | 1153 | yes, committed |
| `rs-20261210T214928Z-4db0656a-s00` | `4db0656a` | 16 | `us-east-1a` | 1125 | yes, the cited regeneration |

The committed GDS is the third run's. The fourth is the regeneration that
`manifests/item2.attest.json` cites. For a new attestation, hash the collected
file `build/fleet-run/s00/files/build/fleet/soc_top.gds`, compare it with
`layout/out/soc_top.gds`, and use the collected file's digest as
`--regenerated-hash` in the [item 2 recipe](../README.md#reproduce).
Between the two commits, `fleet_route.sh` moved the carried deck out of the
job's git root. Both deck locations yielded identical GDS files.
The routed DEF is byte-identical too. The responses differ only in run-scoped
bookkeeping: OpenROAD log ids and the scripts' hashes, which embed those ids.

The runs and their stage entries are recorded in
[`out/stage-evidence.json`](out/stage-evidence.json).

**What is not established.** The committed GDS is defined on OpenROAD
`26Q4-1310-g98c6045c72`, the heavy image's engine, at 16 threads. A different
engine or thread count may route differently. A two-thread shard of the same
flow (`layout/fleet_route.sh 2`, job `rs-20261210T210600Z-6482baf5-s00`) had
written no GDS when its 7200 s job cap was reached, so whether
`layout/run_pnr.sh` at its default thread count gives the same bytes is not
known: reproduce the committed GDS with `layout/submit_route.sh`.

For the short physical check, which runs in under a minute on a dispatch
worker, use klt 0.10.0, an `openroad` (klt's docker wrapper carries OpenROAD
`26Q3-1510-g6cb3f2b704` from `openroad/orfs@sha256:bb7f31697fb8466ab61852fc796376cc16d9df38f762ccb733218b8a5e55824b`)
and `PDK_ROOT` at an installation of `gf180mcuD`, open_pdks `f6eeac7`:

```sh
LAYOUT_TARGET_STAGE=floorplan layout/run_pnr.sh
```

The response is JSON on stdout; diagnostics and the grid check go to stderr.
The derived request and its artifacts go under `build/layout/`. Without
`LAYOUT_TARGET_STAGE`, `run_pnr.sh` runs the same flow to `route` on this host
with 2 threads by default and writes the GDS, DEF and post-route Verilog to
`layout/.klt/place-and-route/`; `--resume` reuses completed stage checkpoints
after an interruption. `python3 -I layout/check_layout.py` checks the
committed request and route without EDA tools.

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

The first two columns of numbers below are from the netlist before #178
(sha256 `8875b741…`), routed on a dispatch worker with 2 threads:

| | Original die | Revised die | Committed route (netlist `f43025be…`) |
| --- | --- | --- | --- |
| Utilization after CTS | 84.00 % | 71.46 % | 72.78 % |
| Detailed routing | 7 937 violations in iteration 2 when a 50-minute cap ended the run | not run there | 0, in 1153 s on the fleet |

At the revised floorplan, the DEF contains 15 Metal3-to-Metal4 via placements
on each SRAM VDD pin and 15 on each VSS pin. The original-die checks used
OpenROAD `26Q3-1510-g6cb3f2b704`; the committed route used
`26Q4-1310-g98c6045c72`.

`fetch-sram-views.sh` checks the macro LEF and GDS against
`macro-views.lock.json` at the revision in `reuse.lock.json`. All eight
instances name the macro-level LEF. One entry supplies the GDS for the shared
master. Declaring that stream eight times in klt 0.10.0 duplicates geometry
inside the master. [Upstream issue](https://github.com/2AMLogic/klayout-tools/issues/9682)
