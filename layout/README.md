# SoC place and route

`layout/run_pnr.sh` runs klt on the committed item 1 netlist,
`synth/soc_top_synth.v`, with the 8 `gf180-sram` macros placed from the
pinned macro-level LEF and a power grid. The netlist is routed. The routed GDS
is committed under [`out/`](out/) with its sha256 and the `klt place-and-route`
response. The route is clean by the router's own DRC and antenna checks; the
foundry DRC deck has not been run on it (item 3), its LVS (item 4) against its
as-built Verilog is a recorded `match`, see [`out/lvs/`](out/lvs/README.md), its
supply ERC (item 11) is a recorded `clean`, see [`out/erc/`](out/erc/README.md),
its antenna rules are graded in [`out/antenna/`](out/antenna/README.md): the
open defects the PDK antenna deck and `klt erc` still report are listed there
(#221), and the in-flow timing estimate is short of the 25 MHz target.
Why is in [`timing/`](timing/README.md) (#220): the deficit at `ss_125C_3v00`
is cell delay on the core's one-cycle execute path, not clock skew.

**The committed layout is the route of the committed netlist, at the
`gf180-sram` pin past the pin antenna data (#221), with eight antenna repair
passes.** Everything under [`out/`](out/) was made from
`synth/soc_top_synth.v` as committed (sha256 `362202fb9731…`) on klt 0.10.10,
with the 8 macros of the pin `78d1e25`
([`macro-views.lock.json`](macro-views.lock.json),
[`spec/sram-macro-pin-antenna-decision.md`](../spec/sram-macro-pin-antenna-decision.md)).
The response's `provenance.input.content_hash` is that netlist's sha256, and
`python3 -I layout/check_layout.py` prints no `STALE` line. Before the pin
move #221 had routed the same netlist at `eafc1c9` with the same eight passes
(`36e46918…`, at commit `a037b3f`); that LEF carries no pin antenna data, so
the router inserted 336 diodes and the deck flagged fewer SRAM output nets,
which [`out/antenna/`](out/antenna/README.md) compares. Before #221 the
committed GDS was the route of the same netlist with the single default repair
pass (`7da170b8…`, #218), which left 16 nets violating the router's antenna
check. Before #218 the committed GDS was the route of the
previous netlist (`f43025bef62a…`) with the macro at `4f336bf`, whose sense
latch misread a stored 0 (gf180-sram#869); that layout is replaced too, and
the records of both stay in
[`out/stage-evidence.json`](out/stage-evidence.json) (`netlist_staleness`
is `resolved`; the earlier `route_runs` are kept as recorded).

| File | What |
|---|---|
| `place_and_route.json` | the `klt place-and-route` request (`gf180mcuD`, `gf180mcu_fd_sc_mcu7t5v0` at `ss_125C_3v00`, `target_stage: route`, `max_antenna_repair_iterations: 8`, and `library.dont_use` excluding the nine masters wider than the 28.00 µm tap gap); the committed route ran it on klt 0.10.10, the pin, and `out/route/place_and_route.request.json` is this file byte for byte |
| `run_pnr.sh` | the flow: fetches the macro views, checks the request, runs klt, then checks the SRAM supply grids on the floorplan checkpoint. `LAYOUT_TARGET_STAGE=cts` or `floorplan` stops early |
| `fleet_route.sh`, `submit_route.sh` | the route on the Spot batch fleet: the job the fleet runs, and the submitter that carries a PDK deck and collects the result. There is one route path: both read `place_and_route.json` as committed, exclusion included |
| `fetch-sram-views.sh`, `macro-views.lock.json` | the macro LEF and GDS at the `gf180-sram` commit pinned in `reuse.lock.json` (`78d1e25`, 676.53 × 611.625 µm), hash-checked into `build/sram/` by the stamped `scripts/fetch-import.sh`; only those files are replaced |
| `tests/test-fetch-sram-views.sh` | the fetch adapter against a local `file://` mirror: success, a corrupt and a missing view, and what it hands `scripts/fetch-import.sh`; run by `scripts/check.sh harness` |
| `tests/test-submit-route.sh`, `tests/test-fleet-route.sh` | fresh-checkout staging with the committed request untouched, fleet repository provenance and PDK revision rejection; and the shard's gate, which rejects a partial, unvalidated or malformed exclusion (not a JSON array of strings) and a request without one; all with local fixtures |
| `tests/test-check-layout.sh` | `check_layout.py` on a local fixture: a route of the committed netlist, one of an earlier netlist with and without the record that says so, and the cases that must fail |
| `check_layout.py` | toolchain-free check run by `scripts/check.sh harness`: 8 macros, macro-level LEF only, views pinned, every macro inside the core area and no two overlapping at the size `macro-views.lock.json` records (the pinned LEF's `SIZE`, once fetched), the tap-gap exclusion present in `library.dont_use` and none of its masters in the input netlist; and, on the committed route, a completed response with `power.pdn: true` and the hash of the netlist it was made from, and a GDS that matches `soc_top.gds.sha256`. The antenna record of `out/antenna/` must belong to the same stream: its manifest names the GDS's SHA-256 and the digest of each required evidence file. A route made from an earlier netlist passes only through `netlist_staleness` in `out/stage-evidence.json`, which has to name both that netlist and the one in the tree; the run then reports the route stale |
| `out/soc_top.gds`, `out/soc_top.gds.sha256` | the committed routed stream, and `sha256sum soc_top.gds` from that directory |
| `out/place_and_route.response.json` | the `klt place-and-route --format json` response of the committed run, with portable paths |
| `out/route/` | that run's archived request (identical to `place_and_route.json`), stage metrics, its nine empty route DRC reports (one per detailed route pass), the shard's gate (`verdict.json`), the batch job's `run.json` and the flow's stderr (`run_pnr.stderr.txt`: the supply-grid check) |
| `erc-supply-spec.json`, `out/erc/` | the `klt erc` supply spec for `VDD` and `VSS`, and its report on the committed GDS with the negative controls and limits |
| `antenna/`, `out/antenna/` | the antenna grading of the committed GDS (#221): both checks' reports, supported and provisional net associations, open defects, the router's own flagged nets per repair pass, and the negative controls; `layout/antenna/run_antenna.sh` regenerates the record |
| `out/antenna-trials/` | the recovered fleet shards of the #221 `antenna_repair_ratio_margin` trials (60, 75, 85, and the margin-85 fallback under the gate that accepts the four skipped Via `LEF58_EOLENCLOSURE` rules), each with its job metadata, request, response, gate and route metrics in the tree, and its complete bundle (GDS, DEF, netlist, OpenROAD logs) in the fleet artifact store behind `artifacts.manifest.json`; not graded, not adopted (#273) |
| `out/stage-evidence.json` | what every run reported (append-only evidence): the earlier pre-#178 stages and each fleet route, the #218 route of the current netlist and then the two #221 shards last; and `netlist_staleness`, `resolved` by #218 (its `previous` block is the #215 record that the committed route was of the previous netlist) |

## The committed route

The `--lvs-repair` form of `layout/submit_route.sh` produced it at commit
`a1adbc1`: two submissions of that commit, one `repo-script` shard each, jobs
`rs-20261226T145028Z-a1adbc15-s00` (committed) and
`rs-20261226T145456Z-a1adbc15-s00` (its regeneration), on `m6i.4xlarge` Spot
instances in `us-east-1f`, 2121 s and 2171 s. Each runs
`layout/fleet_route.sh 16 --lvs-repair`: `layout/place_and_route.json`, with
`max_antenna_repair_iterations: 8` and the nine masters wider than the tap gap
in `library.dont_use`, through `LAYOUT_THREADS=16 layout/run_pnr.sh`, then the
shard's gate and an unchanged copy of the GDS. `layout/out/` holds what the
first job wrote, and `out/route/place_and_route.request.json` is the request
both ran. Since #222 that exclusion is in `layout/place_and_route.json` itself,
byte for byte, and the flag is gone: `layout/submit_route.sh` at `HEAD` submits
the request the committed route ran.

| | |
|---|---|
| Toolchain | klt 0.10.10 (`.github/klt-version`), KLayout 0.30.14, OpenROAD `26Q4-1310-g98c6045c72`, heavy image `ami-0acb2e711dd62cf72` |
| Macro | `gf180-sram` `78d1e25`, 676.53 × 611.625 µm ([`spec/sram-macro-pin-antenna-decision.md`](../spec/sram-macro-pin-antenna-decision.md)), its LEF carrying `ANTENNAGATEAREA` and `ANTENNADIFFAREA` on the signal pins; klt 0.10.10 records the macro LEF at `scope: external`, the fetched `build/sram/` being outside the job's git root |
| Library, corner, supply | `gf180mcu_fd_sc_mcu7t5v0` at `ss_125C_3v00`; logic and SRAMs on one 3.3 V rail ([`spec/cell-library-decision.md`](../spec/cell-library-decision.md), [`spec/supply-plan-decision.md`](../spec/supply-plan-decision.md)); no macro Liberty is read |
| Excluded cells | `library.dont_use` of the request: the nine masters wider than the 28.00 µm tap gap; none is in the netlist. Without the exclusion the repair buffers overlapped tap cells and shorted signals to the supplies ([LVS](out/lvs/README.md)), which is why no route path can omit it |
| Netlist | `synth/soc_top_synth.v` as committed, sha256 `362202fb9731…`, the response's `provenance.input.content_hash` |
| Die | 2940 × 1960 µm, core 2920 × 1940 µm; utilization 72.87 % at route |
| Routing | 2 073 027 µm of wire and 183 177 vias; route DRC 0; no unresolved legalization violation at placement, CTS or final routing |
| Antenna | The router's own check reports 0 violating nets and 0 pins after three repair passes (72 diodes added). Both antenna checks were graded on this stream in [`out/antenna/`](out/antenna/README.md) (#221): the PDK deck reports 479 markers in 79 open groups, and `klt erc` flags 125 gate nets. Both counts are higher than on the stream before the pin move (286 in 41, and 116): the pin's diffusion credit makes the router insert fewer diodes on the SRAM output nets |
| Power | `power.pdn: true`; `power.placed.status` `complete` |
| GDS | `out/soc_top.gds`, 49 278 876 bytes, sha256 `5f3112739b55d84e…` |

Detailed routing converged in three repair passes. The first route went 19 873,
7 414, 6 479, 221, 9, 6, 6, 0 violations over eight iterations, and the router's
antenna check then flagged 56 nets and 58 pins (242 and 293 before the pin
move: the router now sees the macro's pins). The first `repair_antennas`
added 58 diodes and its reroute went 2 682, 290, 235, 8, 0, leaving 10 nets
and 10 pins violating. The second added 10 and its reroute went 796, 30, 18,
0, leaving 4 and 4. The third added 4 and its reroute went 254, 17, 8, 0,
after which the check reported no violating net or pin. The five remaining
passes found nothing to repair and rerouted with no violation. The route
metrics scope each pass as `route_pass:<i>__`, and the antenna record lists
the flagged nets per pass.

The placed power grid, measured from the routed DEF by klt: 115 136
components, of which 20 138 are tapcells, 3 516 endcaps and 68 235 fillers.
VDD carries 875 follow-pin rail segments, 21 344 strap segments and 21 258 PDN
vias; VSS carries 876, 21 581 and 21 494. `run_pnr.sh` also runs OpenROAD's
`check_power_grid -floorplanning` on both nets at the floorplan checkpoint,
after checking that all eight SRAM supply pins sit on their nets
(`check_macro_grid.tcl`): with the 676.53 µm macro, both report every shape
connected ([`out/route/run_pnr.stderr.txt`](out/route/run_pnr.stderr.txt)).
That is the check of the new size on every macro instance; the strap
arithmetic is in the decision record.

This run used the image's own deck, which carries all 15 Liberty corners of
the library. At `ss_125C_3v00`, klt's in-flow estimate on the routed layout,
macro paths unconstrained (no macro Liberty is read; see
[`spec/macro-layout-views-decision.md`](../spec/macro-layout-views-decision.md)):
worst setup slack -23.9 ns at a 40 ns period, worst hold slack +1.72 ns. Over
all 15 corners the response reports 2 544 setup-violating endpoints, a worst
hold slack of +0.33 ns and a clock skew of 8.1 ns. The in-flow figure is
15.9 MHz. That is **below the 25 MHz target** of `spec/soc.md` and above its
12.5 MHz fallback, and it is **not a signoff Fmax and not measured**: it is an
estimate on logic paths only. Post-route STA with the macro Liberty is item 5.

No metal density fill is inserted and no density rule is evaluated (the
response's `coverage` block). `route_drc_violation_count: 0` is TritonRoute's
own check, not the foundry deck's.

## Reproduce the layout

The detailed route runs for about 37 minutes on 16 cores with eight repair
passes (27 with one), so it goes to the Spot batch fleet's heavy image, from a
dispatch worker with the 2am checkout:

```sh
layout/submit_route.sh                  # the committed route: eight antenna repair passes, the nine too-wide masters excluded
layout/submit_route.sh --threads 2      # the thread count run_pnr.sh defaults to
layout/submit_route.sh --repeat 2       # identical shards, to compare their GDS hashes
```

There is one route path (#222). Until #222 the exclusion was applied only by a
`--lvs-repair` flag that rewrote the archived request, and the plain command
replayed the request without it, the #188 LVS baseline stream, which is
recorded shorting signals to the supplies. That request is no longer in the
tree: to replay it, check out `adf5eed` and run `layout/submit_route.sh`
there.

Outputs land under `build/fleet-run/sNN/files/build/fleet/`: the response, the
request, the GDS with its sha256, and the flow's Tcl, metrics, DRC reports, DEF,
netlist and OpenROAD logs under `run/`. A shard that does not reach a completed
route with 0 route violations and the power grid built exits non-zero
(`verdict.json` records which check failed); it must also carry the validated
cell exclusions and a legal placement after every stage. `submit_route.sh`
passes `--wait-for-capacity 600` and never falls back to a local run; when the
fleet is full it reports the refusal and the submission is repeated later.

**The deck can travel with the job.** The heavy image of the earlier runs
shipped no PDK (2am#6548), so `submit_route.sh` packages `git archive HEAD`
(the pins, cell library and corner are read from that archive, not the working tree) and the `gf180mcuD` deck
resolved on the submission host. It checks the open_pdks `f6eeac7` pin
before packaging the deck. The bundled files are `SOURCES`, the request's
Liberty corner, the cell library's LEF, tech-LEF and GDS views, and the
KLayout tech files. They total 22 MB unpacked. The job checks the same pin
and uses the carried deck when the image has no matching install. With the
bundled deck, the response lists one Liberty corner, `ss_125C_3v00`. An image
deck at the pinned revision takes precedence and brings all of its corners, as
in the committed route: `ami-0acb2e711dd62cf72` ships `gf180mcuD` at `f6eeac7`
under `/opt/pdk`. Commit the flow changes before submitting so that
`git archive HEAD` includes them.

**The GDS reproduces byte for byte.** Two submissions of one commit, on
independent Spot instances (the `--lvs-repair` form, before #222), wrote the
same `soc_top.gds`, sha256
`5f3112739b55d84eaf1148afb0c521d5fc36628106a5da71562e1beaa08feb6c`:

| Job | Commit | Zone | Wall (s) | Same GDS |
|---|---|---|---|---|
| `rs-20261226T145028Z-a1adbc15-s00` | `a1adbc1` | `us-east-1f` | 2121 | yes, committed |
| `rs-20261226T145456Z-a1adbc15-s00` | `a1adbc1` | `us-east-1f` | 2171 | yes, the cited regeneration |

Both shards ran the same commit, so the request, the netlist, the flow scripts
and the `gf180-sram` pin are byte-identical. The routed DEF and the post-route
Verilog are byte-identical between the two runs as well. The committed GDS is
the first run's. The second is the regeneration that
`manifests/item2.attest.json` cites. For a new attestation, hash the collected
file `build/fleet-run/s00/files/build/fleet/soc_top.gds`, compare it with
`layout/out/soc_top.gds`, and use the collected file's digest as
`--regenerated-hash` in the [item 2 recipe](../README.md#reproduce).

The stream before the pin move, `36e46918549da0bad99a1264f93d8710a5890dec62eb436ad96b41037aad49d0`,
was the same netlist and flow at `eafc1c9` with the same eight repair passes.
It reproduced the same way in two shards of one submission at commit
`eaa3fafe` (`rs-20261226T101122Z-eaa3fafe-s00`, 2186 s, and `-s01`, 2202 s).
Its router check flagged 242 nets after the first route and it inserted 336
diodes; the deck flagged 286 markers in 41 groups on it against 479 in 79
here. #221 replaced it when the pin moved.

The previous stream, `7da170b88394c3ded41d658d53d83d8ca654d6d56f0bf15f8992adf6d7af088e`,
was the same netlist, macro and flow with the single default repair pass. It
reproduced the same way in two shards at commits `0cf5c630` and `e966417`
(`rs-20261225T220450Z-0cf5c630-s00`, 1618 s, and
`rs-20261225T221947Z-e9664179-s00`, 1584 s). Its one repair pass and reroute
match `route_pass:1` of this stream in every DRC iteration count and in the 16
nets and 25 pins its check left violating; #221 replaced it.

The stream before that, `03cfff9c895f715dd96caea0fd358bd721ae1649c1a3ef02c385597eadb5568b`,
reproduced the same way in two shards at commit `811974d5`
(`rs-20261223T082016Z-811974d5-s00`, 1192 s, and
`rs-20261223T083914Z-811974d5-s00`, 1235 s). It was the route of the netlist
before #215 with the macro at `4f336bf`, and #218 replaced it.

The earlier request, without the exclusion, wrote `fa9eccd7701f7a473243b0376d8519617d9cd1759d97ddae231878c5d1764603`
in four runs. That stream is the #188 LVS baseline
([`out/lvs/`](out/lvs/README.md)) and is no longer at `layout/out/soc_top.gds`,
and since #222 its request is no longer in the tree either: it is the
`layout/place_and_route.json` of commit `adf5eed`, where a plain
`layout/submit_route.sh` replays it. The runs:

| Job | Commit | Threads | Zone | Wall (s) |
|---|---|---|---|---|
| `rs-20261210T210530Z-6482baf5-s00` | `6482baf5` | 16 | `us-east-1d` | 1259 |
| `rs-20261210T212823Z-6482baf5-s00` | `6482baf5` | 16 | `us-east-1b` | 1171 |
| `rs-20261210T213021Z-4db0656a-s00` | `4db0656a` | 16 | `us-east-1b` | 1153 |
| `rs-20261210T214928Z-4db0656a-s00` | `4db0656a` | 16 | `us-east-1a` | 1125 |

Between the first two commits, `fleet_route.sh` moved the carried deck out of
the job's git root. Both deck locations yielded identical GDS files.
The routed DEF was byte-identical too. The responses differed only in
run-scoped bookkeeping: OpenROAD log ids and the scripts' hashes, which embed
those ids.

The runs and their stage entries are recorded in
[`out/stage-evidence.json`](out/stage-evidence.json).

**What is not established.** Both committed-route runs used klt 0.10.10,
OpenROAD `26Q4-1310-g98c6045c72`, the heavy image's engine, at 16 threads, on
`m6i.4xlarge` instances of the image `ami-0acb2e711dd62cf72`. The previous
stream was routed on klt 0.10.0 and `m7i.4xlarge` instances. A different klt,
engine, image or thread count may route differently. A two-thread shard of the unexcluded flow
(`layout/fleet_route.sh 2`, job `rs-20261210T210600Z-6482baf5-s00`) had
written no GDS when its 7200 s job cap was reached, so whether
`layout/run_pnr.sh` at its default thread count gives the same bytes is not
known: reproduce the committed GDS with `layout/submit_route.sh`.

For the short physical check, which runs in under a minute on a dispatch
worker, use the pinned `klt` (`0.10.10`; `run_pnr.sh` refuses any other), an
`openroad` (klt's docker wrapper carries OpenROAD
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
committed request and route without EDA tools. Its negative controls, run on
a scratch copy of this tree after #218: with one comment line appended to
`synth/soc_top_synth.v` it fails (`does not match the input netlist ...`);
with a digit of `soc_top.gds.sha256` changed, or one byte appended to the GDS,
it fails (`soc_top.gds.sha256 does not match soc_top.gds`). After #222, with
`library` removed from `layout/place_and_route.json`, or its `dont_use`
emptied (the request of the #188 baseline), it fails (`library.dont_use must
list the masters wider than the tap gap: it is missing or empty`), in the
`request` mode `run_pnr.sh` runs as well. Unaltered it
passes and prints no `STALE` line. `layout/tests/test-check-layout.sh` covers
the same on a fixture.

## Floorplan and macro views

The die is 2940 × 1960 µm with a 10 µm core inset. Four data SRAMs face up
(`MX`), and four instruction SRAMs face down (`R0`) across the logic channel.
Each SRAM is 676.53 × 611.625 µm with a 2 µm PDN halo and a 10 µm placement
keep-out. Adjacent columns are 716.8 µm apart, or 16 Metal4 strap pitches.
The 40.27 µm gap between macros leaves room for a VDD/VSS strap pair. The
`gf180mcu_7t_6M` preset builds Metal1 rails and Metal4/Metal5 straps.

The macro was 669.33 µm wide until #218 moved the `gf180-sram` pin past the
side-edge well margin
([`spec/sram-macro-pin-decision.md`](../spec/sram-macro-pin-decision.md));
the pin moved again past the pin antenna data without changing its size
([`spec/sram-macro-pin-antenna-decision.md`](../spec/sram-macro-pin-antenna-decision.md)).
The x origins did not move: the last macro ends at 2886.93 µm, 43.07 µm
inside the core edge, and the gap fell from 47.47 µm to 40.27 µm and still
holds its strap pair. Every signal pin moved +3.60 µm in x, so the pin
access moved with it. `check_layout.py` now holds the floorplan to the size
in `macro-views.lock.json`: every macro inside the core area and no two
overlapping. The floorplan check of the committed route, on the new size,
reports both nets connected on every macro instance
([`out/route/run_pnr.stderr.txt`](out/route/run_pnr.stderr.txt)).

| OpenROAD floorplan check | Original 2800 × 1740 µm die | Revised die |
| --- | --- | --- |
| VDD | Connected | Connected |
| VSS | 50 disconnected shapes and 24 disconnected instance pins | Connected |

The first two columns of numbers below are from the netlist before #178
(sha256 `8875b741…`), routed on a dispatch worker with 2 threads:

| | Original die | Revised die | Previous stream (netlist `f43025be…`) | Committed route (netlist `362202fb…`) |
| --- | --- | --- | --- | --- |
| Utilization after CTS | 84.00 % | 71.46 % | 72.78 % | 72.86 % |
| Detailed routing | 7 937 violations in iteration 2 when a 50-minute cap ended the run | not run there | 0, in 1153 s on the fleet | 0, in 1618 s on the fleet with one antenna repair pass, 2186 s with eight at `eafc1c9` and 2121 s with eight at the pin past the pin antenna data |

The original-die checks used OpenROAD `26Q3-1510-g6cb3f2b704`; the previous
stream and the committed route used `26Q4-1310-g98c6045c72`.

`fetch-sram-views.sh` checks the macro LEF and GDS against
`macro-views.lock.json` at the revision in `reuse.lock.json`. All eight
instances name the macro-level LEF. One entry supplies the GDS for the shared
master. Declaring that stream eight times in klt 0.10.0 duplicated geometry
inside the master; whether klt 0.10.10 still does was not tried, the request
declaring it once. [Upstream issue](https://github.com/2AMLogic/klayout-tools/issues/9682)
