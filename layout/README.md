# SoC place and route

`layout/run_pnr.sh` runs klt on `synth/soc_top_sized_read.v`, the item 1
netlist `synth/soc_top_synth.v` with larger first-stage SRAM read mux cells
(#221; [`antenna/paired-read/verify_sized.sh`](antenna/paired-read/verify_sized.sh)
derives it, proves it equivalent and boots it, and `check_layout.py` holds both
files to [`soc_top_sized_read.source.json`](../synth/soc_top_sized_read.source.json)), with the 8 `gf180-sram` macros placed from the
pinned macro-level LEF and a power grid. The netlist is routed. The routed GDS
is committed under [`out/`](out/) with its sha256 and the `klt place-and-route`
response. The route is clean by the router's own DRC and antenna checks; the
foundry DRC deck has not been run on it (item 3), its LVS (item 4) against its
as-built Verilog is a recorded `match`, see [`out/lvs/`](out/lvs/README.md), its
supply ERC (item 11) is a recorded `clean`, see [`out/erc/`](out/erc/README.md),
its antenna rules are graded in [`out/antenna/`](out/antenna/README.md): the
router and the PDK antenna deck report nothing, and the open defects `klt erc`
still reports are listed there (#221), and the in-flow timing estimate is short of the 25 MHz target.
Why is in [`timing/`](timing/README.md) (#220): the deficit at `ss_125C_3v00`
is cell delay on the core's one-cycle execute path, not clock skew.

**The committed layout is the route of the committed netlist, at the
`gf180-sram` pin past the pin antenna data, with eight antenna repair passes
and `antenna_repair_ratio_margin: 91` (#221).** Everything under
[`out/`](out/) was made from `synth/soc_top_sized_read.v` as committed (sha256
`f156c4f97124…`) on klt 0.10.14, with the 8 macros of the pin `78d1e25`
([`macro-views.lock.json`](macro-views.lock.json),
[`spec/sram-macro-pin-antenna-decision.md`](../spec/sram-macro-pin-antenna-decision.md)).
The response's `provenance.input.content_hash` is that netlist's sha256, and
`python3 -I layout/check_layout.py` prints no `STALE` line.

Earlier committed streams, all of `soc_top_synth.v`: `6749021d…` (margin 92,
records at commit `21d0951`), `dd75f661…` (margin 88, at commit `94764c0`), `8679da7c…` (margin 90, records at
commit `dd19a20`), `dbbd6465…` (margin 85, at commit `65d2188`), `5f311273…` (the same pin, no
margin, klt 0.10.10; records at commit `bfeba46`), `36e46918…` (pin
`eafc1c9`, at commit `a037b3f`) and `7da170b8…` (one repair pass, #218).
Their runs stay in [`out/stage-evidence.json`](out/stage-evidence.json).

**The route's status is `ok_partial`.** OpenROAD skips `LEF58_EOLENCLOSURE` on
`Via1`–`Via4` (`ODB-0388`), so the router's DRC does not cover those four via
enclosure rules. [`route_status.py`](route_status.py) accepts exactly those
four by name and no other partial result. `klt signoff` 0.10.14 does not: T1
item 11 is `unmet` (`check_failed`) on this route
([klayout-tools#11758](https://github.com/2AMLogic/klayout-tools/issues/11758)).

| File | What |
|---|---|
| `place_and_route.json` | the `klt place-and-route` request (`gf180mcuD`, `gf180mcu_fd_sc_mcu7t5v0` at `ss_125C_3v00`, `target_stage: route`, `max_antenna_repair_iterations: 8`, `antenna_repair_ratio_margin: 91`, and `library.dont_use` excluding the nine masters wider than the 28.00 µm tap gap); the committed route ran it on klt 0.10.14, the pin, and `out/route/place_and_route.request.json` is this file byte for byte |
| `run_pnr.sh` | the flow: fetches the macro views, checks the request, runs klt, then checks the SRAM supply grids on the floorplan checkpoint. `LAYOUT_TARGET_STAGE=cts` or `floorplan` stops early |
| `fleet_route.sh`, `submit_route.sh` | the route on the Spot batch fleet: the job the fleet runs, and the submitter that carries a PDK deck and collects the result. There is one route path: both read `place_and_route.json` as committed, exclusion included |
| `fetch-sram-views.sh`, `macro-views.lock.json` | the macro LEF and GDS at the `gf180-sram` commit pinned in `reuse.lock.json` (`78d1e25`, 676.53 × 611.625 µm), hash-checked into `build/sram/` by the stamped `scripts/fetch-import.sh`; only those files are replaced |
| `tests/test-fetch-sram-views.sh` | the fetch adapter against a local `file://` mirror: success, a corrupt and a missing view, and what it hands `scripts/fetch-import.sh`; run by `scripts/check.sh harness` |
| `tests/test-submit-route.sh`, `tests/test-fleet-route.sh` | fresh-checkout staging with the committed request untouched, fleet repository provenance and PDK revision rejection; and the shard's gate, which rejects a partial, unvalidated or malformed exclusion (not a JSON array of strings) and a request without one; all with local fixtures |
| `tests/test-check-layout.sh` | `check_layout.py` on a local fixture: a route of the committed netlist, one of an earlier netlist with and without the record that says so, and the cases that must fail |
| `stored_route.py`, `route_macros.py` | the record of a route whose large outputs are in the artifact store, and the tracked excerpt of the routed netlist's SRAM instances (`out/route/soc_top.macros.v`) that the antenna tests read; [below](#a-route-held-in-the-artifact-store-prepared-not-adopted). No revision is selected: the committed route is tracked |
| `tests/test-stored-route.py`, `tests/test-stored-route-klt.py`, `tests/store_fixture.py`, `tests/store_broker.py` | that record on fixtures, in the harness: custody, the manifest and summary, regenerated bytes, publication, and the hosted checks in a git checkout of this repository without the three large outputs; and, outside the harness (`scripts/check.sh stored`), `klt artifact` and `klt signoff` against a local test store |
| `tests/test-verify-sized.sh` | `antenna/paired-read/verify_sized.sh` with stubbed tools: it passes when the routed netlist is the regenerated one and fails when the request names a file with other bytes |
| `check_layout.py` | toolchain-free check run by `scripts/check.sh harness`: 8 macros, macro-level LEF only, views pinned, every macro inside the core area and no two overlapping at the size `macro-views.lock.json` records (the pinned LEF's `SIZE`, once fetched), the tap-gap exclusion present in `library.dont_use` and none of its masters in the input netlist; and, on the committed route, a completed response with `power.pdn: true` and the hash of the netlist it was made from, and a GDS that matches `soc_top.gds.sha256`. The antenna record of `out/antenna/` must belong to the same stream: its manifest names the GDS's SHA-256 and the digest of each required evidence file. A route made from an earlier netlist passes only through `netlist_staleness` in `out/stage-evidence.json`, which has to name both that netlist and the one in the tree; the run then reports the route stale. The excerpt `out/route/soc_top.macros.v` must be the `sram_256x32` statements of the routed netlist |
| `out/soc_top.gds`, `out/soc_top.gds.sha256` | the committed routed stream, and `sha256sum soc_top.gds` from that directory |
| `out/place_and_route.response.json` | the `klt place-and-route --format json` response of the committed run, with portable paths |
| `out/route/` | that run's archived request (identical to `place_and_route.json`), stage metrics, its nine empty route DRC reports (one per detailed route pass), the shard's gate (`verdict.json`), the batch job's `run.json` and the flow's stderr (`run_pnr.stderr.txt`: the supply-grid check) |
| `erc-supply-spec.json`, `out/erc/` | the `klt erc` supply spec for `VDD` and `VSS`, and its report on the committed GDS with the negative controls and limits |
| `antenna/`, `out/antenna/` | the antenna grading of the committed GDS (#221): both checks' reports, supported and provisional net associations, open defects, the router's own flagged nets per repair pass, and the negative controls; `layout/antenna/run_antenna.sh` regenerates the record |
| `out/antenna-trials/` | the recovered fleet shards of the #221 `antenna_repair_ratio_margin` trials (60, 75, 85, and the margin-85 fallback under the gate that accepts the four skipped Via `LEF58_EOLENCLOSURE` rules), each with its job metadata, request, response, gate and route metrics in the tree, and its complete bundle (GDS, DEF, netlist, OpenROAD logs) in the fleet artifact store behind `artifacts.manifest.json`; recovered by #273; graded by #221, which adopted margin 85 (the reports are under `grades/`), and the later margin-90 shards, which #221 adopted in its place; the margin-88, margin-92 and then the sized-netlist margin-91 shards it adopted; the margin-93, margin-95 and seed-2 shards it graded and did not adopt, and the margin 93–99 launches that produced no stream |
| `out/stage-evidence.json` | what every run reported (append-only evidence): the earlier pre-#178 stages and each fleet route, the margin-91 route of #221 and its repeat last; and `netlist_staleness`, `resolved` by #218 (its `previous` block is the #215 record that the committed route was of the previous netlist) |

## The committed route

`layout/submit_route.sh` produced it at commit `af99a90`, job
`rs-20261231T022555Z-af99a908-8756e2bdbf91d9c1979c5e79b037e912-s00`
(`m6i.8xlarge` Spot, 4454 s): `layout/place_and_route.json` through
`LAYOUT_THREADS=16 layout/run_pnr.sh`, then the shard's gate and an unchanged
copy of the GDS. `layout/out/` holds what that job wrote, and
`out/route/place_and_route.request.json` is the request it ran, byte for byte.

| | |
|---|---|
| Toolchain | klt 0.10.14 (`.github/klt-version`), KLayout 0.30.14, OpenROAD `26Q4-1310-g98c6045c72`, heavy image `ami-0b9d55da80622d603` |
| Macro | `gf180-sram` `78d1e25`, 676.53 × 611.625 µm ([`spec/sram-macro-pin-antenna-decision.md`](../spec/sram-macro-pin-antenna-decision.md)), its LEF carrying `ANTENNAGATEAREA` and `ANTENNADIFFAREA` on the signal pins |
| Library, corner, supply | `gf180mcu_fd_sc_mcu7t5v0` at `ss_125C_3v00`; logic and SRAMs on one 3.3 V rail ([`spec/cell-library-decision.md`](../spec/cell-library-decision.md), [`spec/supply-plan-decision.md`](../spec/supply-plan-decision.md)); no macro Liberty is read |
| Excluded cells | `library.dont_use` of the request: the nine masters wider than the 28.00 µm tap gap; none is in the netlist. Without the exclusion the repair buffers overlapped tap cells and shorted signals to the supplies ([LVS](out/lvs/README.md)), which is why no route path can omit it |
| Netlist | `synth/soc_top_sized_read.v`, sha256 `f156c4f97124…`, the response's `provenance.input.content_hash`; derived from `synth/soc_top_synth.v` (`362202fb9731…`) |
| Die | 2940 × 1960 µm, core 2920 × 1940 µm; utilization 73.05 % at route |
| Routing | 2 042 891 µm of wire and 202 721 vias; route DRC 0 (four via LEF rules skipped, above); no unresolved legalization violation at placement, CTS or final routing |
| Antenna | The final router check reports 0 violating nets and 0 pins with 7 298 diodes added. The PDK deck reports no marker, down from 28 in 6 groups on the previous stream (margin 92, synthesis netlist), and `klt erc` 48 violating gates, down from 124 ([`out/antenna/`](out/antenna/README.md)); these 48 are open defects |
| Power | `power.pdn: true`; `power.placed.status` `complete` |
| GDS | `out/soc_top.gds`, 54 727 348 bytes, sha256 `08649b3d62bafd6d…`; database unit 0.001 µm (0.0005 µm on klt 0.10.10's streams; the `sram_256x32` cell's geometry is identical on every layer) |

The first route converged 19 771, 7 487, 6 510, 402, 6, 0, and the router's
antenna check then flagged 37 nets and 40 pins. After the eight repair passes
the final result is 0/0, with 7 298 diodes in all; with a margin, a pass
inserts cells even when the check flags nothing. The route metrics scope each
pass as `route_pass:<i>__`, and the antenna record lists the flagged nets per
pass.

The placed power grid, measured from the routed DEF by klt: 129 419
components, of which 20 138 are tapcells, 3 516 endcaps and 75 316 fillers.
VDD carries 875 follow-pin rail segments, 21 344 strap segments and 21 258 PDN
vias; VSS carries 876, 21 581 and 21 494. `run_pnr.sh` also runs OpenROAD's
`check_power_grid -floorplanning` on both nets at the floorplan checkpoint,
after checking that all eight SRAM supply pins sit on their nets
(`check_macro_grid.tcl`)
([`out/route/run_pnr.stderr.txt`](out/route/run_pnr.stderr.txt)).

This run used the image's own deck, which carries all 15 Liberty corners of
the library. At `ss_125C_3v00`, klt's in-flow estimate on the routed layout,
macro paths unconstrained (no macro Liberty is read; see
[`spec/macro-layout-views-decision.md`](../spec/macro-layout-views-decision.md)):
setup slack -23.34 ns at a 40 ns period and hold slack +1.72 ns. The
response's aggregate `worst_slack_ns`, which is a different figure from that
named corner, is -22.4 ns (-22.2 ns on the margin-92 stream). The run also reports 2 544 setup-violating endpoints (a
nominal-corner count) and a clock skew of 8.1 ns. Over all 15 corners the
response reports a worst setup slack of -167.3 ns and a worst hold slack of
+0.33 ns. The in-flow figure from the aggregate slack is 16.0 MHz. That is **below the 25 MHz
target** of `spec/soc.md` and above its 12.5 MHz fallback, and it is **not a
signoff Fmax and not measured**: it is an estimate on logic paths only.
Post-route STA with the macro Liberty is item 5. The [timing study](timing/README.md)
and the [routed STA](timing/ROUTED-STA.md) were made on earlier streams.

No metal density fill is inserted and no density rule is evaluated (the
response's `coverage` block). `route_drc_violation_count: 0` is TritonRoute's
own check, not the foundry deck's.

## Reproduce the layout

The detailed route took 56 to 75 minutes per shard with eight repair
passes at margin 85 and 72 to 87 minutes at margin 90 (37 without the margin; on `m6i.8xlarge`, margin 88 took 60 to 64 minutes and margin 92 89 to 97; margin 91 on the sized netlist took 74 and 74 minutes), so it goes to the Spot batch fleet's heavy image, from a
dispatch worker with the 2am checkout:

```sh
layout/submit_route.sh                  # the committed route: eight antenna repair passes at margin 91, the nine too-wide masters excluded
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
in the committed route: `ami-0b9d55da80622d603` ships `gf180mcuD` at `f6eeac7`
under `/opt/pdk`. Commit the flow changes before submitting so that
`git archive HEAD` includes them.

**The GDS reproduces byte for byte.** Two shards on independent instances,
the first Spot and the repeat on-demand, wrote the same `soc_top.gds`, sha256
`08649b3d62bafd6d0464afb7344d0608fc551110c38e59a6e1a4286c7ae80c21`:

| Job | Commit | Zone | Wall (s) | Same GDS |
|---|---|---|---|---|
| `rs-20261231T022555Z-af99a908-8756e2bdbf91d9c1979c5e79b037e912-s00` | `af99a90` | `us-east-1d` | 4454 | yes, committed |
| `rs-20261231T082334Z-af99a908-9e9f4666af00d32e491ba30d982daadf-s00` | `af99a90` | `us-east-1c` | 4424 | yes, the cited regeneration |

Both ran the same commit and request, and wrote the same routed DEF (sha256
`1efa82b0…`) and post-route Verilog (`5e8c4856…`). The second shard is the regeneration that
`manifests/item2.attest.json` cites. For a new attestation, hash the collected
file `build/fleet-run/s00/files/build/fleet/soc_top.gds`, compare it with
`layout/out/soc_top.gds`, and use the collected file's digest as
`--regenerated-hash` in the [item 2 recipe](../README.md#reproduce).

The margin-92 stream (`6749021d…`) reproduced the same way in
`rs-20261230T162714Z-75241539-8b2b497a3d916eafd3cb1f7030eac14d-s00` and
`rs-20261230T182325Z-75241539-d9fa0fd69658bc121b7f0d0332c00687-s00`;
margin 91 on the sized netlist replaced it (#221).

The margin-85 stream (`dbbd6465…`) reproduced the same way in
`rs-20261229T012839Z-8259ef84-s00` and `rs-20261228T215210Z-41c23a7b-s00`;
margin 90 replaced it (#221). So did the margin-90 stream (`8679da7c…`), in
`rs-20261229T234558Z-a27fd9d9-s00` and `rs-20261230T053858Z-a27fd9d9-s00`;
margin 88 replaced that. So did the margin-88 stream (`dd75f661…`), in
`rs-20261230T162714Z-48a7950f-54b765b28d5ffee3ae005c4642253a17-s00` and
`rs-20261230T175154Z-48a7950f-f8bf1b2bbcc765cf5447cfac99eb578b-s00`;
margin 92 replaced that.

The stream `5f3112739b55d84eaf1148afb0c521d5fc36628106a5da71562e1beaa08feb6c`
(the same netlist and pin without the margin, on klt 0.10.10) reproduced the
same way in two shards at commit `a1adbc1`
(`rs-20261226T145028Z-a1adbc15-s00` and `rs-20261226T145456Z-a1adbc15-s00`).

The stream before the pin move, `36e46918549da0bad99a1264f93d8710a5890dec62eb436ad96b41037aad49d0`,
was the same netlist and flow at `eafc1c9` with the same eight repair passes.
It reproduced the same way in two shards of one submission at commit
`eaa3fafe` (`rs-20261226T101122Z-eaa3fafe-s00`, 2186 s, and `-s01`, 2202 s).
Its router check flagged 242 nets after the first route and it inserted 336
diodes; the deck flagged 286 markers in 41 groups on it against 479 in 79
on `5f311273…`. #221 replaced it when the pin moved.

The previous stream, `7da170b88394c3ded41d658d53d83d8ca654d6d56f0bf15f8992adf6d7af088e`,
was the same netlist, macro and flow with the single default repair pass. It
reproduced the same way in two shards at commits `0cf5c630` and `e966417`
(`rs-20261225T220450Z-0cf5c630-s00`, 1618 s, and
`rs-20261225T221947Z-e9664179-s00`, 1584 s). Its one repair pass and reroute
match `route_pass:1` of `5f311273…` in every DRC iteration count and in the 16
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

**What is not established.** Both committed-route runs used klt 0.10.14,
OpenROAD `26Q4-1310-g98c6045c72`, the heavy image's engine, at 16 threads, on
the image `ami-0b9d55da80622d603`. A different klt,
engine, image or thread count may route differently. A two-thread shard of the unexcluded flow
(`layout/fleet_route.sh 2`, job `rs-20261210T210600Z-6482baf5-s00`) had
written no GDS when its 7200 s job cap was reached, so whether
`layout/run_pnr.sh` at its default thread count gives the same bytes is not
known: reproduce the committed GDS with `layout/submit_route.sh`.

For the short physical check, which runs in under a minute on a dispatch
worker, use the pinned `klt` (`0.10.14`; `run_pnr.sh` refuses any other), an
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

## A route held in the artifact store (prepared, not adopted)

**The committed route is tracked, and it stays the record.** `out/soc_top.gds`
(54 727 348 bytes), `out/route/soc_top.v` (8 562 882) and
`out/lvs/soc_top.lvs.pass.report.json` (16 962 367) are in the tree, and the
`klt signoff` workflow grades them at the pinned klt. A later route cannot add
files like these: since 2027-01-01 a generated file over 5 MB goes to the
fleet artifact store instead of git (read here as 5 000 000 bytes, as
produced, before compression or splitting; Git LFS is not an alternative).
#320 prepared the record of such a route and its checks **on fixtures**. No
revision is recorded or selected, nothing of the current route was put in the
fleet store, and no custody of it is claimed.

### The record

One directory per route, `out/store/<revision>/`, added once and not edited:

| File | Written by | Holds |
|---|---|---|
| `artifacts.manifest.json` | `klt artifact put` | one entry per stored output: `name`, the repository path the file has when it is restored; `uri`; `size`; the raw-byte `sha256`; `media_type` |
| `artifacts.verify.json` | `klt artifact verify MANIFEST --format json`, run against the broker | `mode: "store"` and one row per entry |
| `summary.json` | the recording change | schema `gf180-riscv-soc.stored-route/1`: `revision`, `design_revision` (commit, routed netlist and its sha256), `tools` and `pdk` pins, per output its sha256 and `producing_command`, the `checks`, and from adoption on the `publication` |

A route's outputs are named by the same path in every revision, so a manifest
that names one path twice is refused: a new route gets a new directory, and
the earlier records, the tracked files and the history stay as they are.

The block manifest selects a revision by naming its manifest and verification
under `evidence."2"` (`artifact_manifest`, `artifact_verification`). Until it
does, `python3 -I layout/stored_route.py check` says the route is tracked, and
nothing below applies to the committed route.

**Custody is the verification's word and nothing else's.** An entry is held
by the store when the committed verification is a completed store run with
exactly one `ok` row of that entry's name, full URI, size and sha256.
`stored_route.py` requires that of every entry and refuses a missing report, a
failed, absent, repeated or differing row, an aborted run, and a `--local`
report. A `--local` run reads the checkout and never asks the store: on a
manifest that also lists the sidecar it exits 0 with the sidecar `ok` and the
GDS `absent`. A manifest that validates, the summary, regenerated bytes and a
published copy do not show custody either. `klt signoff` binds the layout
only: with the LVS report's object recorded `missing` it grades as before, so
this check is what rejects that record.

### Recording a route

From the repository root, on a host that reaches the broker
(`KLT_ARTIFACT_BROKER`), with the outputs at their repository paths and
untracked. `put` does not create the directory.

```sh
record=layout/out/store/<revision>
mkdir -p "$record"
klt artifact put layout/out/soc_top.gds --name layout/out/soc_top.gds \
    --media-type application/x-gdsii --manifest "$record/artifacts.manifest.json"
klt artifact put layout/out/route/soc_top.v --name layout/out/route/soc_top.v \
    --media-type text/x-verilog --manifest "$record/artifacts.manifest.json"
klt artifact put layout/out/lvs/soc_top.lvs.pass.report.json \
    --name layout/out/lvs/soc_top.lvs.pass.report.json \
    --media-type application/json --manifest "$record/artifacts.manifest.json"
klt artifact verify "$record/artifacts.manifest.json" --format json \
    > "$record/artifacts.verify.json"
python3 -I layout/route_macros.py          # the tracked excerpt of the new netlist
# write "$record/summary.json", then:
python3 -I layout/stored_route.py check --revision "$record"
```

Regenerated bytes are compared with the record offline, byte for byte:

```sh
python3 -I layout/stored_route.py compare layout/out/soc_top.gds \
    build/fleet-run/s00/files/build/fleet/soc_top.gds --revision "$record"
```

### What the hosted checks do without the bytes

| Check | With a selected revision and the file absent |
|---|---|
| `check_layout.py` | takes the stream's sha256 from the selected manifest, after the record, its custody and the adoption rules below hold. `soc_top.gds.sha256` and the antenna record must name that digest. A copy of a stored output in the checkout must be the stored bytes, and one over 5 MB must not be tracked |
| `antenna/record_manifest.py` | binds the stream by the manifest's sha256 and size |
| `tests/test-antenna-klayout.py` | reads `out/route/soc_top.macros.v`, the eight `sram_256x32` statements cut from the routed netlist byte for byte; `check_layout.py` holds its record to the netlist's sha256 and, when the netlist is in the checkout, cuts it again and compares |

`tests/test-stored-route.py` runs these in a git checkout of this repository
without the three outputs and with a fixture record of their digests: the
layout check passes and says no layout was read, both antenna test files run
every test, and a stale antenna binding, a changed sidecar, a copy with other
bytes, a missing LVS custody row and the current production pin each fail it.
The fixture's verification is made up by the test and shows nothing about the
fleet store.

### Adopting a stored route

A separate change, not made here. It does all of this at once:

1. **Pin a release that grades a store-held layout.** The offline grading of
   item 2 from a committed store verification
   ([klayout-tools#12465](https://github.com/2AMLogic/klayout-tools/pull/12465))
   is in no release up to 0.10.18: on the fixture checkout 0.10.14 and 0.10.18
   both grade item 2 `unmet` (`unverifiable_provenance`), and the merge commit
   grades it `met` with `layout_read: false` and both `input_verified` fields
   null. `check_layout.py` refuses a selected revision while
   `.github/klt-version` is below 0.10.19. That build needs Python 3.11 or
   later, so the signoff workflow's Python 3.10, which the harness also runs
   on, moves in the same change. Run `scripts/check.sh stored` on the release
   first, then drop `.github/klt-stored-route-commit`.
2. **Publish the stream.** Attach the GDS to a GitHub release of this
   repository, record `publication` in `summary.json` (`asset_url`,
   `compression` `none` or `gzip`, and the `sha256` of the uncompressed
   bytes), state that sha256 where the release is described, point the
   README's GDS link at the asset, and have any preview that reads the layout
   read the asset. Then download it and confirm the bytes:
   `python3 -I layout/stored_route.py publication <downloaded asset>`
   decompresses it if needed and compares it with the published and the
   manifest digest. `check_layout.py` refuses a selected revision without the
   record or with the README still linking `layout/out/soc_top.gds`. Until
   adoption the current links stay. The Bronze release as a whole is #319.
3. **Move the evidence together.** Remove the three files from the index
   (history keeps the current route), select the revision, and refresh the
   item 2 attestation (made with the bytes restored at
   `layout/out/soc_top.gds`: the envelope keeps that repository path), the
   block manifest's pins, the item 10 attestation, which covers the README,
   and the verdict of record.

**Not settled: how the hosted signoff reads the LVS report.** Items 4 and 11
cite `out/lvs/soc_top.lvs.pass.report.json`, which is over 5 MB. With it
absent the merged grader renders both `unreadable_evidence`; with it fetched
to its path, untracked, it renders item 4 `met` and item 11 `unmet`
(`check_failed`), the tracked route's grades. A GitHub-hosted runner does not
reach the store, so the adopting change has to decide how that job gets a
readable report before the committed verdict can keep item 4.

### Retrieval, and replaying the physical checks

`scripts/check.sh stored` exercises this against a local test store
(`tests/store_broker.py`, filled from the tracked route) with the merge
commit of klayout-tools#12465: each of the three objects is verified and
fetched on its own, a removed or altered object fails `verify` and `get`
writes nothing, and the fetched LVS report reproduces the grades above. It
runs in `.github/workflows/stored-route.yml`, apart from the production pin.

With a stored route, fetch the outputs to their paths first; `get` writes a
file only when its sha256 matches the manifest and the key:

```sh
manifest=layout/out/store/<revision>/artifacts.manifest.json
for name in layout/out/soc_top.gds layout/out/route/soc_top.v \
    layout/out/lvs/soc_top.lvs.pass.report.json; do
  klt artifact get "$manifest#$name" -o "$name"
done
```

The recorded commands then run unchanged, because every path is the tracked
route's:

| Check | Needs | Command of record |
|---|---|---|
| DRC (item 3) | the GDS | [`measurements/drc/README.md`](../measurements/drc/README.md): the request reads `layout/out/soc_top.gds`, and `--batch-include` uploads the fetched file |
| LVS (item 4) | the GDS, the routed Verilog, and for a rerun the route's DEF at `build/lvs/soc_top.def` | [`out/lvs/README.md`](out/lvs/README.md): `klt lvs --check` re-hashes the GDS and the Verilog; the DEF is not one of the three stored outputs, so a rerun takes it from the route's shard, or the route's manifest gains it as a fourth entry |
| Supply ERC (item 11) | the GDS | [`out/erc/README.md`](out/erc/README.md): `klt erc` and `klt erc --check` |
| Antenna | the GDS and the routed Verilog | [`out/antenna/README.md`](out/antenna/README.md): `layout/antenna/run_antenna.sh`, then `record_manifest.py`, which needs neither |

An earlier route is replayed in a scratch checkout of its commit, as the
[margin-92 example](out/antenna-trials/grades/m92/README.md#check-the-saved-reports)
does from the trial manifest.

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
