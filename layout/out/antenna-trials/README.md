# Antenna repair margin trials (#221): the recovered fleet shards

The three `antenna_repair_ratio_margin` trials of #221 ran on the Spot batch
fleet on 2026-12-28 and were never collected: the session that submitted them
had no `batch-runner-submit` profile. #273 collected them from the job bucket
unchanged and publishes each shard's complete `build/fleet/` bundle and job
metadata here. #221 then graded them ([below](#grading-221)) and adopted the
margin-85 route (`dbbd6465755c1a43abe6f2be9ad95424150d07b2590e9f1c37f98708fbfa4a38`).
The committed stream is now the later
[margin-91 route of the sized netlist](#margin-91-adopted-221), which followed
the [margin-92 route](#margin-92-adopted-221). After margin 92, the
[paired SRAM read mux trial](paired-read/README.md) shortened the placed
pin spans on all six residual deck nets. Two shards were submitted for that
trial. A [pin-load experiment](paired-read/pin-loads/README.md) reproduced
the three Metal2 ratios and cleared them in the test layout by increasing
the receiving mux gate area. The paired route is
[graded and not adopted](#paired-sram-read-mux-route-graded-not-adopted-221).
The larger-receiver route is
[graded and not adopted](#larger-receiver-route-graded-not-adopted-221): one
deck group remains, on a net the router also flags. Two further margins of
that netlist, [91 and 93](#sized-netlist-margins-91-and-93-graded-221), clear
the router and the PDK deck. Margin 91 is
[adopted](#margin-91-adopted-221) as the committed route.

The margin trials route the synthesis netlist `synth/soc_top_synth.v`
(sha256 `362202fb9731…`, the response's `provenance.input.content_hash`) with
`layout/place_and_route.json` as committed at its source commit, through
`layout/fleet_route.sh 16` on klt 0.10.14 (`.github/klt-version` there),
KLayout 0.30.14 and OpenROAD `26Q4-1310-g98c6045c72` on the heavy image
`ami-0acb2e711dd62cf72`. The deck is the image's own `gf180mcuD` at open_pdks
`f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` (`pdk.json`), the same revision
`main` pins. Each source commit differs from its predecessor only in the
request's margin (and the klt pin from 0.10.10 to 0.10.14); the margin is the
only flow change under test.

## The shards

| Margin | Source commit | Group, job | Job state | Gate | Instance, zone | Wall (s) | GDS sha256 |
|---|---|---|---|---|---|---|---|
| 60 | `8a65ab7a6d51ab81ca133513c2360f26f1f7f35f` | `rs-20261228T215025Z-8a65ab7a`, `-s00` | `failed`, exit 1 | `pass: false` | `m7i.4xlarge`, `us-east-1d` | 2273 | `70d74ec6b86992b21fe21ff6362f7f43bad5e66704e8f43e981ab2a94ef20f40` |
| 75 | `56e3fd3510de21d8f207e6c354d0f9baf673ec58` | `rs-20261228T215109Z-56e3fd35`, `-s00` | `failed`, exit 1 | `pass: false` | `m6i.4xlarge`, `us-east-1a` | 3061 | `b9be5a9ccd978643c582cb0234fb1685402b69584df6fed1e3a4599aa38fdee6` |
| 85 | `41c23a7b377de2f42632216b42ce9b0633038eb3` | `rs-20261228T215210Z-41c23a7b`, `-s00` | `failed`, exit 1 | `pass: false` | `m7i.4xlarge`, `us-east-1c` | 3371 | `dbbd6465755c1a43abe6f2be9ad95424150d07b2590e9f1c37f98708fbfa4a38` |
| 85, fallback gate | `8259ef842149035a4da06c1ef1b04f0aab4e99f8` | `rs-20261229T012839Z-8259ef84`, `-s00` | `done`, exit 0 | `pass: true` | `m6i.4xlarge`, `us-east-1d` | 4520 | `dbbd6465755c1a43abe6f2be9ad95424150d07b2590e9f1c37f98708fbfa4a38` |
| 85, fallback gate | `8259ef842149035a4da06c1ef1b04f0aab4e99f8` | `rs-20261229T011703Z-8259ef84`, `-s00` | never launched | — | — | — | — |

All four launched shards ran once on Spot (`retry_count` 0, no reclaim) and
each reached `stage_reached: route` with a GDS written, `route_drc_violation_count: 0`
and `power.pdn: true`. The three trials are `failed` for one reason only:
their responses say `status: ok_partial`, not `ok`, so the shard gate of
`fleet_route.sh` at those commits fails its `status_ok` check while every
other check passes (`verdict.json`: `route_reached`, `gds_written`,
`route_drc_clean`, `power_pdn`, `cell_exclusions_validated`, `place_legalized`,
`cts_legalized` and `route_legalized` all true). The partial status comes from
the four technology-LEF rules OpenROAD skips (below). `8259ef84` keeps the
margin-85 request byte for byte and changes only that gate to accept
`ok_partial` for exactly those four rules; its shard is the same route under
the relaxed gate, and it is `done`.

The fallback commit was staged twice. `rs-20261229T011703Z-8259ef84-s00`
carries `inputs/` and `job.json` uploaded at 01:17:05Z and nothing else: no
`harness.log`, no `status.json`, no `outputs/`, so it never launched. That is
consistent with the attempt the #221 Builder reported as stopping at its
first upload for the missing `batch-runner-submit` profile, though the bucket
shows that shard's inputs did land (`job.json` is kept here for the record).
`rs-20261229T012839Z-8259ef84-s00` was staged 11.5 minutes later and ran to
`done`; it is the fallback bundle.

**The margin-85 route reproduces byte for byte.** The 85 trial and the
fallback wrote the same `soc_top.gds` (52 050 314 bytes), the same routed DEF
(`74e1226ecbb55b171af819e98e5283f4625e0438dc411ac774b16cd3617ef35a`) and the
same post-route Verilog (`bd7087e0d9528d3fd53c0823cbba733928ce5e4dee64217daf6548343e377d59`)
on independent Spot instances in different zones. Their responses differ only
in run-scoped bookkeeping (OpenROAD invocation ids and the script hashes that
embed them). The two margin-85 bundles therefore share every stored object
except those bookkeeping files.

## What each shard reported

The router's own antenna figures, from `run/soc_top_route_metrics.json`; the
diode count is the final `antenna_diodes_count`. These are the router's model
at the trial margin, not the PDK deck's verdict: #221 grades that.

| Margin | Flagged nets/pins after the first route | After each repair pass | Diodes | Utilization | Wire (µm) |
|---|---|---|---|---|---|
| 60 | 54 / 55 | 18/20, 2/2, 1/1, 0/0, 0/0, 0/0, 0/0 | 361 | 72.89 % | 2 079 737 |
| 75 | 54 / 55 | 15/16, 6/6, 2/2, 1/1, 0/0, 1/1, 0/0 | 966 | 72.94 % | 2 082 443 |
| 85 (= fallback) | 54 / 55 | 18/19, 5/5, 2/2, 0/0, 1/1, 0/0, 0/0 | 2 925 | 73.09 % | 2 091 865 |

The committed route, for comparison, inserted 72 diodes with the bare
`repair_antennas` of klt 0.10.10. The route Tcl of each shard
(`pnr_soc_top_route.tcl`, in the bundle) carries `repair_antennas
gf180mcu_fd_sc_mcu7t5v0__antenna -ratio_margin <N>` at every pass.

**Coverage, as reported.** `lef_rule_coverage` is `known: true` with four
`skipped` rules and an empty `unknown` list, the same in all four responses:
`Via1`, `Via2`, `Via3` and `Via4` `LEF58_EOLENCLOSURE` (`ODB-0388`,
`engine_unsupported_rule`), checked at `cts`, `floorplan`, `place` and
`route`. The `coverage` block lists `metal_density_fill` and
`density_compliance` as `unsupported`, as on the committed route. Each
response carries the same three warnings: tap cells inside the macro keep-out
(klt issue #10925), the macro P/G pin wiring not measured (klt issue #11122),
and the four skipped LEF rules.

| Margin | Request sha256 | GDS bytes | Route log invocation |
|---|---|---|---|
| 60 | `8d4a111d47a4c2934198ffcc6bcdfc2cf2bc916b412a595e8862e8dd52e1b7fe` | 50 003 562 | `7ca562b15af6461e8a9e7c899f3f9cae` |
| 75 | `88a5998cc8f14734ff1eeb6ae1912f3207477c8fd20d25429efd0fa2900e33da` | 50 476 710 | `b7162db88b6b43c9b77fc9d7d0c61fe4` |
| 85 | `f9c460a9fd08344cc312c169244329554367d84ff83f7aa9cf810ad5e56fc634` | 52 050 314 | `c1bcc05b7b98457292ef9aa80aee7a27` |
| 85, fallback | `f9c460a9fd08344cc312c169244329554367d84ff83f7aa9cf810ad5e56fc634` | 52 050 314 | `33366acfaf654ac392d9f040e3918d0e` |

Each collected request was re-hashed and equals `git show <commit>:layout/place_and_route.json`
at its source commit. Each GDS was re-hashed after collection and equals the
shard's own `soc_top.gds.sha256`.

## What is here, and what is in the store

**In git**, per shard under `<group>/s00/`: the collected job metadata
(`job.json`, `group.json`, `status.json`, `run.json`, `harness.txt`) and the
small files of the shard's `files/build/fleet/`: the request, the response,
`verdict.json`, `soc_top.gds.sha256`, `env.txt`, `pdk.json`, the flow's stderr
(`run_pnr.stderr.txt`) and `run/soc_top_route_metrics.json`. The `.txt` files
are the shard's `harness.log` and `run_pnr.stderr.log`; the tree ignores
`*.log`, as for `layout/out/route/`. The shard trees mirror the collected
layout, so the directory's [`.gitignore`](.gitignore) re-includes their
`files/build/` component, which the root `build/` rule would otherwise take
as generated output.

**In the fleet artifact store**, [`artifacts.manifest.json`](artifacts.manifest.json):
every file of each launched shard, 105 per shard under `<group>/s00/`, with
the GDS (50–52 MB), the routed DEF (45–46 MB), the post-route Verilog
(8 MB), the flow's Tcl and metrics, and all 21 OpenROAD invocations' logs
under `files/build/fleet/run/openroad-logs/`. Objects are named by sha256
and stored once, so the shared margin-85 files appear twice in the manifest
and once in the store. The uploader was klt `0.10.15.dev961`; each entry's
`producer` records what made the bytes: klt 0.10.14 at the shard's source
commit.

Thirty files per shard were written with zero bytes and are not stored (the
store takes one byte or more): the 21 OpenROAD `stderr.log` files, empty
because no invocation wrote to stderr, and the nine route DRC reports, empty
because the route had no violation to list. Each shard's `empty-files.json`
names them; it is stored and in git.

## Fetch a bundle

From a checkout with `klt` and `KLT_ARTIFACT_BROKER` set (the worker default
`http://loom-fleet-captain:14351`; pass it as `--broker` otherwise):

```sh
# one shard, restored under build/fleet-run/<group>/s00/ with every file verified by sha256
klt artifact get --all --prefix rs-20261228T215210Z-41c23a7b/ \
    layout/out/antenna-trials/artifacts.manifest.json -o build/fleet-run
# recreate the zero-byte files the store cannot hold
(cd build/fleet-run/rs-20261228T215210Z-41c23a7b/s00 && python3 -I -c \
    'import json, pathlib; [pathlib.Path(p).touch() for p in json.load(open("empty-files.json"))["files"]]')
# every entry of the manifest, against the store
klt artifact verify layout/out/antenna-trials/artifacts.manifest.json
```

Without the manifest, any one object restores by its digest, the GDS above
for example:

```sh
klt artifact get dbbd6465755c1a43abe6f2be9ad95424150d07b2590e9f1c37f98708fbfa4a38 \
    -o build/fleet-run/rs-20261228T215210Z-41c23a7b/s00/files/build/fleet/soc_top.gds
```

The layout is the one `layout/submit_route.sh` collects into, so the #221
grading takes it the same way (`layout/out/antenna/README.md`, Reproduce):

```sh
fleet=build/fleet-run/rs-20261228T215210Z-41c23a7b/s00/files/build/fleet
layout/antenna/run_antenna.sh build/antenna \
    "$fleet/run/openroad-logs/c1bcc05b7b98457292ef9aa80aee7a27/stdout.log" \
    "$fleet/place_and_route.response.json"
```

`run_antenna.sh` reads the stream it grades from `layout/out/soc_top.gds`, the
route metrics from `layout/out/route/soc_top_route_metrics.json` and the
post-route Verilog from `layout/out/route/soc_top.v`: a trial stream has to be
placed at those three paths in a scratch checkout first, and the committed
files put back afterwards. It also checks the repair passes and the final
check of the log against the metrics. Supply the same shard's route response
to match its final violating nets and pins to the supported deck names.

## Grading (#221)

Each margin's stream was restored with `klt artifact get` and its GDS and
request digests matched the tables above (both margin-85 shards, whose router
net lists are also equal). Each was graded with its own route log, metrics and
post-route Verilog in an isolated copy of the tree (its own git root, so that
`klt` records repository-relative paths), with `klt` 0.10.14, KLayout 0.30.12
and the deck of open_pdks `f6eeac7`, at the deck's and `klt erc`'s unchanged
limits. The reports are under [`grades/`](grades/). The four controls gave
their expected outcomes in each of the three trial runs.

The baseline is the previous committed stream (`5f311273…`, routed on klt
0.10.10), regraded here on 0.10.14: its deck groups and `klt erc` gates are
identical to the 0.10.10 record at commit `bfeba46`, so the grading version
accounts for none of the difference. The *route* versions differ too (0.10.10
baseline, 0.10.14 trials), so the margin is isolated only among the three
trials.

| Column | Stream sha256 |
|---|---|
| baseline | `5f3112739b55d84eaf1148afb0c521d5fc36628106a5da71562e1beaa08feb6c` |
| margin 60 | `70d74ec6b86992b21fe21ff6362f7f43bad5e66704e8f43e981ab2a94ef20f40` |
| margin 75 | `b9be5a9ccd978643c582cb0234fb1685402b69584df6fed1e3a4599aa38fdee6` |
| margin 85 | `dbbd6465755c1a43abe6f2be9ad95424150d07b2590e9f1c37f98708fbfa4a38` |

|  | baseline | margin 60 | margin 75 | margin 85 |
|---|---:|---:|---:|---:|
| Router nets, first route | 56 | 54 | 54 | 54 |
| Router pins, first route | 58 | 55 | 55 | 55 |
| Router nets, final | 0 | 0 | 0 | 0 |
| Router pins, final | 0 | 0 | 0 | 0 |
| Diodes | 72 | 361 | 966 | 2925 |
| Deck markers | 479 | 389 | 349 | 121 |
| Deck groups | 79 | 61 | 51 | 17 |
| Thin-gate markers | 472 | 382 | 342 | 114 |
| Thin-gate groups | 76 | 58 | 48 | 14 |
| `klt erc` violating gates | 125 | 122 | 120 | 120 |

| Rule and layer (markers / groups) | baseline | margin 60 | margin 75 | margin 85 |
|---|---:|---:|---:|---:|
| `ANT.16_i_ANT.4` Metal3 | 262 / 39 | 281 / 40 | 246 / 37 | 114 / 14 |
| `ANT.16_i_ANT.6` Metal5 | 210 / 37 | 101 / 18 | 96 / 11 | 0 / 0 |
| `ANT.16_ii_ANT.3` Metal2 | 7 / 3 | 7 / 3 | 7 / 3 | 7 / 3 |

| `klt erc` violating levels | baseline | margin 60 | margin 75 | margin 85 |
|---|---:|---:|---:|---:|
| Metal2 | 8 | 8 | 8 | 8 |
| Metal3 | 79 | 92 | 91 | 101 |
| Metal4 | 83 | 97 | 98 | 103 |
| Metal5 | 125 | 122 | 120 | 120 |

| Deck nets against the first column | baseline | margin 60 | margin 75 | margin 85 |
|---|---:|---:|---:|---:|
| Candidate nets | 79 | 58 | 49 | 15 |
| Candidate nets cleared | 0 | 25 | 35 | 66 |
| Candidate nets new | 0 | 4 | 5 | 2 |
| Thin-gate candidate nets | 78 | 57 | 48 | 14 |
| Thin-gate candidate nets cleared | 0 | 25 | 35 | 66 |
| Thin-gate candidate nets new | 0 | 4 | 5 | 2 |

Net names are the deck candidates, supported or provisional. Reproduce the
tables with
`python3 -I layout/antenna/compare_trials.py LABEL=<classification.json> ...`.

**Decision.** Margin 85 is adopted: it has the fewest deck markers and groups,
the router is clean, and its two shards wrote the same GDS. No trial clears the
antenna checks. The residual findings are in the
[antenna record](../antenna/README.md#router-repair). The committed shard is
`rs-20261229T012839Z-8259ef84-s00`, whose gate accepts `ok_partial` for the
four via rules ([`layout/route_status.py`](../../route_status.py)); the
`41c23a7b` shard is its byte-identical regeneration.

**Costs of adoption.** `klt signoff` 0.10.14 grades T1 item 11 `unmet`
(`check_failed`) for any `ok_partial` route, so item 11 is no longer met. The
stream's database unit is 0.001 µm, where the previous one was 0.0005 µm; the
`sram_256x32` cell's geometry is identical on every layer (empty XOR).

## Margins above 85

The higher-margin requests differ from the adopted request only in
`antenna_repair_ratio_margin`. All use klt 0.10.14. Only the margin-90
submission of #283 ([below](#margin-90-collected-283)) produced a GDS.
Margins 93 and 95 first ran into the 7200 s cap. Both finished with a longer
cap and were [graded](#margins-93-and-95-graded-not-adopted-221). Margin
[97 has no stream](#margins-93-and-97-first-launches-221).
The margin-99 result comes from the collection recorded in [issue #221](https://github.com/2AMLogic/gf180-riscv-soc/issues/221).

| Margin | Source commit | Request sha256 | Job group | Outcome |
|---|---|---|---|---|
| 90 | `a27fd9d90dc668fb904315efec101099412f6bf1` | `a7f8577748008158b203ec110d04bb99a3ff580fc70f41cdd4f920c66ff226ba` | `rs-20261229T171016Z-a27fd9d9`, `rs-20261229T172153Z-a27fd9d9` | Not launched: first attempt waited 600 s for the shared vCPU budget; second was refused by the full heavy slice (`BATCH_HEAVY_MAX_VCPU=64`), which is not waited out |
| 95 | `483338435ad470e73d1cc2f54aab18e5a88c6633` | `b5c40b530340a2e63464da3dca17ecf6f6f2d239739ec444fb96aaa0d67bc7fe` | `rs-20261229T172246Z-48333843` | Not launched: waited 2400 s for capacity |
| 99 | `8d9feab951258d55becb1429dddf2152f629d748` | `b6818613538cfc64a886087d632613301531d609b7d2b9aa59e8616fb5f8057b` | `rs-20261229T172337Z-8d9feab9` | Timed out on `m6i.4xlarge` after 7,181 s at the 7,200 s job cap (exit 124). Empty route response, no GDS |

A later margin-90 submission used the same committed request at `a27fd9d9`.
The submitter assigned group `rs-20261229T205317Z-a27fd9d9`, then the first
shard upload failed because the worker had no `batch-runner-submit` profile.
No shard launched. The margin-90 route collected [below](#margin-90-collected-283)
was graded against the margin-85 stream (`dbbd6465…`), using its regraded
classification
[at commit `65d2188`](https://github.com/2AMLogic/gf180-riscv-soc/blob/65d2188/layout/out/antenna/soc_top.antenna-classification.json)
([comparison and command](#margin-90-graded-and-adopted-221)).
The `grades/` directories preserve the classifications used for the historical
tables above.
[Current net associations](../antenna/README.md#findings)

### Margin 90, collected (#283)

Group `rs-20261229T234558Z-a27fd9d9`, shard `s00`, source commit
`a27fd9d90dc668fb904315efec101099412f6bf1`, request sha256
`a7f8577748008158b203ec110d04bb99a3ff580fc70f41cdd4f920c66ff226ba`. Two
earlier submissions the same day were refused for capacity and did not launch
(`rs-20261229T224228Z-a27fd9d9`, `rs-20261229T230031Z-a27fd9d9`).

The shard ran once on a Spot `m7i.4xlarge` in `us-east-1c`: state `done`, exit
0, 4329 s, `verdict.json` `pass: true` on all nine checks. The response is
`status: ok_partial` for the four via rules above, with
`route_drc_violation_count: 0` and `power.pdn: true`. klt 0.10.14, OpenROAD
`26Q4-1310-g98c6045c72`, 16 threads.

| Item | Value |
|---|---|
| GDS sha256 | `8679da7c80d6ca5676f8dace2cd2604481b86812b10d44eab8bf25d196e83af1` |
| GDS bytes | 53 988 938 |
| Routed DEF sha256 | `fd16fbc2a493a8927bd44a8ab643860845b3b888b9459a5713de7cc503aea36c` |
| Post-route Verilog sha256 | `04755b21e990b112dfe57b8831dba5a9785f464998f261b71e64d312e3658faf` |
| Flagged nets/pins after the first route | 54 / 55 |
| After repair passes 1–7; final, after pass 8 | 11/11, 7/7, 2/2, 1/1, 0/0, 0/0, 0/0; 0/0 |
| Diodes | 6213 |
| Utilization | 73.34 % |
| Wire (µm) | 2 109 515 |
| Route log invocation | `90b5c5c8a11142488ae928281e749bb1` |

The antenna figures are the router's own, not the PDK deck's verdict. #283 ran
no grading, LVS, ERC or DRC on this stream; #221 then
[graded and adopted it](#margin-90-graded-and-adopted-221).

The bundle is in git and in the store like the shards above (107 stored files,
30 zero-byte files in `empty-files.json`):

```sh
klt artifact get --all --prefix rs-20261229T234558Z-a27fd9d9/ \
    layout/out/antenna-trials/artifacts.manifest.json -o build/fleet-run
```

## Margin 90, graded and adopted (#221)

The collected margin-90 stream was restored with `klt artifact get` (107 files,
none failed; GDS and Verilog digests as above) and graded in an isolated copy
of the tree with its own route log, metrics and post-route Verilog: klt
0.10.14, KLayout 0.30.12, the deck of open_pdks `f6eeac7`, unchanged limits.
The four controls gave their expected outcomes. Its record was the committed
antenna record until margin 88 replaced it; it is at commit `dd19a20`. The margin-85 record it is compared
with is the regraded classification
[at commit `65d2188`](https://github.com/2AMLogic/gf180-riscv-soc/blob/65d2188/layout/out/antenna/soc_top.antenna-classification.json),
not the one under [`grades/m85/`](grades/m85/): that older file leaves two
Metal2 groups unresolved, so comparing against it reports 6 new nets, not 4.
From the repository root:

```sh
git show 65d2188:layout/out/antenna/soc_top.antenna-classification.json > /tmp/m85-regraded.json
git show dd19a20:layout/out/antenna/soc_top.antenna-classification.json > /tmp/m90.json
python3 -I layout/antenna/compare_trials.py \
    m85=/tmp/m85-regraded.json \
    m90=/tmp/m90.json
```

|  | margin 85 | margin 90 |
|---|---:|---:|
| Stream sha256 | `dbbd6465…` | `8679da7c…` |
| Router nets / pins, first route | 54 / 55 | 54 / 55 |
| Router nets / pins, final | 0 / 0 | 0 / 0 |
| Diodes | 2925 | 6213 |
| Deck markers | 121 | 72 |
| Deck groups | 17 | 9 |
| Thin-gate markers | 114 | 65 |
| Thin-gate groups | 14 | 6 |
| `klt erc` violating gates | 120 | 121 |

| Rule and layer (markers / groups) | margin 85 | margin 90 |
|---|---:|---:|
| `ANT.16_i_ANT.4` Metal3 | 114 / 14 | 65 / 6 |
| `ANT.16_ii_ANT.3` Metal2 | 7 / 3 | 7 / 3 |

| `klt erc` violating levels | margin 85 | margin 90 |
|---|---:|---:|
| Metal2 | 8 | 8 |
| Metal3 | 101 | 98 |
| Metal4 | 103 | 106 |
| Metal5 | 120 | 121 |

| Deck nets against margin 85 | margin 85 | margin 90 |
|---|---:|---:|
| Candidate nets (all / thin-gate) | 17 / 14 | 9 / 6 |
| Cleared (all / thin-gate) | | 12 / 12 |
| New (all / thin-gate) | | 4 / 4 |

A repeat shard, `rs-20261230T053858Z-a27fd9d9-s00` (same commit and request,
`m6i.4xlarge`, `us-east-1d`, state `done`, gate `pass: true`), wrote the same
GDS byte for byte. The DEF and post-route Verilog were recorded as identical
too, but the shard publishes only its GDS checksum, so that cannot be checked
from the tree. Its metadata is in the tree; its large files are not stored
again.

**Decision.** Margin 90 replaces margin 85: fewer deck markers and groups with
the router clean. **Regressions:** `klt erc` violating gates rose by one (6
gate nets cleared, 7 new), its Metal4 and Metal5 levels rose, and 4 deck nets
are new. It does not clear the antenna checks. Margins 93 and 95 were graded
later and [did not replace it](#margins-93-and-95-graded-not-adopted-221).

## Margin 95, timed out at the 7200 s cap (#221)

Both shards used the committed request at
`483338435ad470e73d1cc2f54aab18e5a88c6633` (sha256
`b5c40b530340a2e63464da3dca17ecf6f6f2d239739ec444fb96aaa0d67bc7fe`), which
differs from the margin-90 request only in the margin, on the heavy image with
klt 0.10.14 and 16 threads.

| Job group (shard `s00`) | Instance, zone | Launched (UTC) | Outcome |
|---|---|---|---|
| `rs-20261230T102658Z-48333843-f7764e9637b3fb2dfb68bbfbebe1a940` | `m7i.4xlarge`, `us-east-1c` | 2026-12-30 10:28 | `timeout`, exit 124, 7212 s. Empty route response, no GDS |
| `rs-20261230T105011Z-48333843-abb15abf5d73ed8251df880203e43f75` | `m6i.4xlarge`, `us-east-1d` | 2026-12-30 10:51 | `interrupted` (Spot) at 6953 s. Empty route response |

Neither shard produced a stream. The collected
files of the first shard are under
[its group directory](rs-20261230T102658Z-48333843-f7764e9637b3fb2dfb68bbfbebe1a940/s00/);
it wrote no route log or metrics, so how far the route got is not established.
The same request then ran to completion with a longer cap
([below](#margins-93-and-95-graded-not-adopted-221)).

## Margins 93 and 97, first launches (#221)

These two were launched on 2026-12-29 and not recorded then. Their state was
read from the job bucket on 2026-12-30. Each request differs from the margin-95
request only in `antenna_repair_ratio_margin`, on klt 0.10.14, the heavy image,
`m6i.4xlarge` and the 7200 s cap.

| Margin | Source commit | Request sha256 | Job group (shard `s00`) | Outcome |
|---|---|---|---|---|
| 93 | `8233127ec5d6b18855ae6eb070fc4d8f26dca5c0` | `f0267636c99601779849df061f01c285a7a9e4c978077a8fc2b3fd5eee0426a1` | `rs-20261229T135233Z-8233127e` | `timeout`, exit 124, at the 7200 s cap. Empty route response, no GDS |
| 97 | `2e2ad4742069947d431d9f01de552f93e7745362` | `6ecba38c70252e07c295734b81ecfec9a2380d2dc77bd6a5d695a8a46d6aa209` | `rs-20261229T143413Z-2e2ad474` | `interrupted` (Spot) on both attempts: 3641 s on 2026-12-29, then a relaunch at 4184 s on 2026-12-30. Empty route response, no GDS |

The margin-97 group was then launched a third time. Its `status.json`, read on
2026-12-30, says `failed`, `launch_attempts_exhausted` (3 of 3), last attempt
4195 s on `m6i.4xlarge`. It will not run again, and margin 97 has no stream.

## Margins 93 and 95, graded, not adopted (#221)

Both ran on the `heavylong` profile (`m6i.8xlarge`, `--timeout 21600`, klt
0.10.14, 16 threads), from the source commits and requests listed above. Both
ended `done` on the first attempt with `verdict.json` `pass: true`, response
`status: ok_partial` for the four via rules.

| | margin 93 | margin 95 |
|---|---|---|
| Job group (shard `s00`) | `rs-20261230T131833Z-8233127e-9a929ac98caeea4182b5c1dd60c1d60d` | `rs-20261230T123406Z-48333843-fe5f5c4a06dd6804d8771766ce107f6e` |
| Zone, wall (s) | `us-east-1b`, 5662 | `us-east-1f`, 9264 |
| GDS sha256 | `f544531f1ae7a42dfc6cbf092e4b105ac3c8d0c81cd8cd2f6b1755d3ab9055a6` | `0daacefa3368333c0627359640c6296d782ab93432021228736082c91051fa21` |
| GDS bytes | 57 336 464 | 63 048 026 |
| Routed DEF sha256 | `2926dcdddfb8654f13b95d70463f7a68ec58ebd5a07f11887bff14f1b29d1b20` | `9e36fd49b6c21b0522127a96e77a33e4aa9e9cb894af1756c85d481ee3417b95` |
| Post-route Verilog sha256 | `d9afcd6904838c2d3604db37c35554f3dbc8373ed283d1269efd768f500290d0` | `599f55ff7ef635363b2fda79d9ffa718fd5cfa7c82c024fc4630582f3aca16f3` |

**Decision.** Keep the margin-90 route (`8679da7c…`). With zero final router
violations on all three streams, the PDK deck found 72 markers in 9 groups at
margin 90, 80 in 12 at margin 93 and 108 in 15 at margin 95. All additional
groups were on Metal3. Each grade covers one completed route. LVS, supply ERC
and full-chip DRC remain unmeasured for both trials.

Each trial was graded in an isolated copy of the tree with its own route log,
metrics and post-route Verilog, using klt 0.10.14, KLayout 0.30.12 and the
open_pdks `f6eeac7` deck. The original manifests at `c1c4f2e5` recorded the
four controls' digests, but the control files were missing. The counts below
for the routed streams come from those original grades.

For publication, `layout/antenna/run_controls.sh` was rerun separately for
each grade with the same tools and limits. Each manifest binds the 16 control
files from its rerun and six original SoC reports by byte count and SHA-256.
The two runs gave the same outcomes. See the [margin-93 grade](grades/m93/)
and [margin-95 grade](grades/m95/).

| Control | `klt erc` violating gates | PDK deck markers |
|---|---:|---:|
| Unprotected | 1 | 3 |
| Diode | 1 | 0 |
| Thin | 0 | 3 |
| No wire | 0 | 0 |

Verify all 22 entries in each published grade and each ERC report's input
GDS digest from the checkout.

```sh
python3 -I layout/tests/test-antenna.py RecordTest.test_published_trial_evidence
```

The issue's margin-85 reference is the regraded stream (`dbbd6465…`) at
`65d2188`. The margin-90 antenna record (at commit `dd19a20`) was the
adoption baseline for these two. Run both comparisons from the repository root.

```sh
classification=soc_top.antenna-classification.json
grades=layout/out/antenna-trials/grades
mkdir -p build/antenna
git show "65d2188:layout/out/antenna/$classification" > build/antenna/m85-regraded.json
git show "dd19a20:layout/out/antenna/$classification" > build/antenna/m90.json
for reference in m85=build/antenna/m85-regraded.json m90=build/antenna/m90.json; do
    python3 -I layout/antenna/compare_trials.py "$reference" \
        "m93=$grades/m93/$classification" "m95=$grades/m95/$classification"
done
```

|  | margin 85 | margin 90 | margin 93 | margin 95 |
|---|---:|---:|---:|---:|
| Router nets / pins, first route | 54 / 55 | 54 / 55 | 54 / 55 | 54 / 55 |
| Router nets / pins, final | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Diodes | 2925 | 6213 | 11623 | 20741 |
| Deck markers / groups | 121 / 17 | 72 / 9 | 80 / 12 | 108 / 15 |
| `ANT.16_i_ANT.4` Metal3 thin-gate markers / groups | 114 / 14 | 65 / 6 | 73 / 9 | 101 / 12 |
| `ANT.16_ii_ANT.3` Metal2 thick-gate markers / groups | 7 / 3 | 7 / 3 | 7 / 3 | 7 / 3 |
| `klt erc` violating gates | 120 | 121 | 119 | 121 |

| `klt erc` violating levels | margin 85 | margin 90 | margin 93 | margin 95 |
|---|---:|---:|---:|---:|
| Metal2 | 8 | 8 | 8 | 8 |
| Metal3 | 101 | 98 | 99 | 98 |
| Metal4 | 103 | 106 | 105 | 104 |
| Metal5 | 120 | 121 | 119 | 121 |

| Reference | Violating routed nets (new / cleared) | margin 93 | margin 95 |
|---|---|---:|---:|
| Margin 85 | Deck | 6 / 11 | 9 / 11 |
| Margin 85 | `klt erc` | 3 / 4 | 5 / 4 |
| Margin 90 | Deck | 9 / 6 | 10 / 4 |
| Margin 90 | `klt erc` | 2 / 4 | 3 / 3 |

All these classifications have supported net names. Against margin 90,
`klt erc` newly flags D-SRAM `macro_q[3][5]` and `macro_q[3][10]` in both
trials, plus D-SRAM `macro_q[0][13]` at margin 95. I-SRAM `macro_q[1][6]`,
`macro_q[3][8]` and `macro_q[3][11]` clear in both. D-SRAM `macro_q[0][29]`
also clears at margin 93.

The same three Metal2 nets account for seven markers across all four streams,
but the ratio on D-SRAM `macro_q[2][7]` rose in both trials. The table lists
each retained deck net whose ratio worsened against either reference. All
limits are 400. A dash means the deck reported no group for that net on that
layer in that stream.

| Layer | Routed net | margin 85 | margin 90 | margin 93 | margin 95 |
|---|---|---:|---:|---:|---:|
| Metal2 | D-SRAM `macro_q[2][7]` | 477.461 | 476.255 | 479.442 | 478.560 |
| Metal3 | I-SRAM `macro_q[0][4]` | — | 415.887 | — | 585.312 |
| Metal3 | I-SRAM `macro_q[0][6]` | 400.739 | — | — | 540.776 |
| Metal3 | I-SRAM `macro_q[3][23]` | 404.844 | — | — | 606.001 |
| Metal3 | I-SRAM `macro_q[3][29]` | 549.364 | — | 588.669 | — |

The bundles are in git and in the store like the shards above (103 stored files
and 30 zero-byte files each):

```sh
klt artifact get --all --prefix rs-20261230T131833Z-8233127e-9a929ac98caeea4182b5c1dd60c1d60d/ \
    layout/out/antenna-trials/artifacts.manifest.json -o build/fleet-run
klt artifact get --all --prefix rs-20261230T123406Z-48333843-fe5f5c4a06dd6804d8771766ce107f6e/ \
    layout/out/antenna-trials/artifacts.manifest.json -o build/fleet-run
```

## Margin 88, graded and adopted (#221)

Three routes were launched together on 2026-12-30: margins 88 and 92 with the
request's seed 1, and margin 90 with seed 2. Each request differs from the
margin-90 request only in those fields. All ran on `heavylong` (`m6i.8xlarge`,
klt 0.10.14, 16 threads), ended `done` with `verdict.json` `pass: true` and
response `status: ok_partial` for the four via rules.

| | margin 88 | margin 92 | margin 90, seed 2 |
|---|---|---|---|
| Source commit | `48a7950f` | `75241539` | `a11b2077` |
| Request sha256 | `336f5fe87bab4df836f97413948c331267b917903f8dd484a5e2a5f3177d2edf` | `3001d633d96fea0b235b001a2c82ef1500e4dafb5734929eea7d08a92baf43c4` | `ebcd33cb3fa2f1e8cddc0fcaf3fef89a946769b80b05bd48c5079815943add8e` |
| Job group (shard `s00`) | `rs-20261230T162714Z-48a7950f-54b765b28d5ffee3ae005c4642253a17` | `rs-20261230T162714Z-75241539-8b2b497a3d916eafd3cb1f7030eac14d` | `rs-20261230T162713Z-a11b2077-41d0c2be4835ef853e31b7556167eaf1` |
| Zone, wall (s) | `us-east-1c`, 3824 | `us-east-1c`, 5794 | `us-east-1d`, 3993 |
| GDS sha256 | `dd75f661496c5334a7e0a1e2f791704424d414273da8f4ab198335053ee1257d` | `6749021dda37a6479fcc7e0cd5c83d5a5a6f8029e5a02cbb3fec0da2867f0326` | `7c4e02f9b89caa6191acad5f3998d15fc27bc27a7fe37fdf717d9df168208b79` |
| Routed DEF sha256 | `6b3db56643dda8fc3a1f2b017fe6c3157159ac64ac4749716fa93b6dcd4bb2a7` | `d824fad1f4aebb70213cb01c2cfe0dacd5c056e29315b0479208523473b73711` | `88944a740718fa0572c372fbc92fe5baf4c70f5d10760b7b7bbcdd05f8bd8e8f` |
| Post-route Verilog sha256 | `1800823d1d0d3eae803721446a122baaf549ea1d19c1d9d10546cf6be0748d02` | `cd0e9c5992eb07c7c9008979b3d3692a7114b790bcfb091c7e107321c84d9c12` | `55a6b3c0970aeb262ad6c8f9fa79c1cce5123c9aba61c18ac029d0440c290b81` |

Each was graded as before, in an isolated copy of the tree, with klt 0.10.14,
the open_pdks `f6eeac7` deck and unchanged limits. The four controls gave
their expected outcomes in each run. Reports: [margin 88](grades/m88/),
[margin 92](grades/m92/), [seed 2](grades/m90-seed2/). Every deck group of
each stream is listed, with rule, layer, ratio, limit and routed name, in its
`soc_top.antenna-classification.json`; all names are supported.

Run the comparisons against the margin-90 predecessor (`8679da7c…`) and the
regraded margin-85 reference (`dbbd6465…`) from the repository root. The
ratio tables compare the worst ratio for each supported net under the same
deck rule and layer.
Each row has an increase in at least one trial. A dash means that stream has
no group for the net under that rule. All listed limits are 400.

```sh
mkdir -p build/antenna
c=soc_top.antenna-classification.json
g=layout/out/antenna-trials/grades
git show dd19a20:layout/out/antenna/$c > build/antenna/m90.json
git show 65d2188:layout/out/antenna/$c > build/antenna/m85-regraded.json
for ref in m90=build/antenna/m90.json m85=build/antenna/m85-regraded.json; do
    python3 -I layout/antenna/compare_trials.py "$ref" \
        "m88=$g/m88/$c" "m92=$g/m92/$c" "m90s2=$g/m90-seed2/$c"
done
```

|  | m90 | m88 | m92 | m90s2 |
|---|---:|---:|---:|---:|
| Router nets, first route | 54 | 54 | 54 | 55 |
| Router pins, first route | 55 | 55 | 55 | 58 |
| Router nets, final | 0 | 0 | 0 | 2 |
| Router pins, final | 0 | 0 | 0 | 2 |
| Diodes | 6213 | 4623 | 9405 | 6323 |
| Deck markers | 72 | 44 | 28 | 46 |
| Deck groups | 9 | 8 | 6 | 11 |
| Thin-gate markers | 65 | 37 | 21 | 30 |
| Thin-gate groups | 6 | 5 | 3 | 4 |
| `klt erc` violating gates | 121 | 122 | 124 | 113 |

| Rule and layer (markers / groups) | m90 | m88 | m92 | m90s2 |
|---|---:|---:|---:|---:|
| `ANT.16_i_ANT.4` Metal3 | 65 / 6 | 37 / 5 | 21 / 3 | 30 / 4 |
| `ANT.16_ii_ANT.3` Metal2 | 7 / 3 | 7 / 3 | 7 / 3 | 16 / 7 |

| `klt erc` violating levels | m90 | m88 | m92 | m90s2 |
|---|---:|---:|---:|---:|
| Metal2 | 8 | 8 | 8 | 8 |
| Metal3 | 98 | 93 | 104 | 93 |
| Metal4 | 106 | 100 | 109 | 97 |
| Metal5 | 121 | 122 | 124 | 113 |

| Deck nets against the first column | m90 | m88 | m92 | m90s2 |
|---|---:|---:|---:|---:|
| Candidate nets | 9 | 8 | 6 | 11 |
| Candidate nets cleared | 0 | 5 | 6 | 7 |
| Candidate nets new | 0 | 4 | 3 | 9 |
| Thin-gate candidate nets | 6 | 5 | 3 | 4 |
| Thin-gate candidate nets cleared | 0 | 5 | 6 | 4 |
| Thin-gate candidate nets new | 0 | 4 | 3 | 2 |

| `klt erc` nets against the first column | m90 | m88 | m92 | m90s2 |
|---|---:|---:|---:|---:|
| Supported nets | 121 | 122 | 124 | 113 |
| Supported nets cleared | 0 | 6 | 4 | 35 |
| Supported nets new | 0 | 7 | 7 | 27 |

| Retained deck nets with a higher ratio than the first column | m90 | m88 | m92 | m90s2 |
|---|---:|---:|---:|---:|
| `ANT.16_i_ANT.4` Metal3 `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][7]` | 449.484 | 549.720 | — | — |
| `ANT.16_ii_ANT.3` Metal2 `u_fabric/u_dsram/u_array/macro_q[2][7]` | 476.255 | 477.461 | 479.550 | — |

Against margin 85 (`dbbd6465…`, the regraded classification at `65d2188`):

|  | m85 | m88 | m92 | m90s2 |
|---|---:|---:|---:|---:|
| Router nets, first route | 54 | 54 | 54 | 55 |
| Router pins, first route | 55 | 55 | 55 | 58 |
| Router nets, final | 0 | 0 | 0 | 2 |
| Router pins, final | 0 | 0 | 0 | 2 |
| Diodes | 2925 | 4623 | 9405 | 6323 |
| Deck markers | 121 | 44 | 28 | 46 |
| Deck groups | 17 | 8 | 6 | 11 |
| Thin-gate markers | 114 | 37 | 21 | 30 |
| Thin-gate groups | 14 | 5 | 3 | 4 |
| `klt erc` violating gates | 120 | 122 | 124 | 113 |

| Rule and layer (markers / groups) | m85 | m88 | m92 | m90s2 |
|---|---:|---:|---:|---:|
| `ANT.16_i_ANT.4` Metal3 | 114 / 14 | 37 / 5 | 21 / 3 | 30 / 4 |
| `ANT.16_ii_ANT.3` Metal2 | 7 / 3 | 7 / 3 | 7 / 3 | 16 / 7 |

| `klt erc` violating levels | m85 | m88 | m92 | m90s2 |
|---|---:|---:|---:|---:|
| Metal2 | 8 | 8 | 8 | 8 |
| Metal3 | 101 | 93 | 104 | 93 |
| Metal4 | 103 | 100 | 109 | 97 |
| Metal5 | 120 | 122 | 124 | 113 |

| Deck nets against the first column | m85 | m88 | m92 | m90s2 |
|---|---:|---:|---:|---:|
| Candidate nets | 17 | 8 | 6 | 11 |
| Candidate nets cleared | 0 | 10 | 13 | 16 |
| Candidate nets new | 0 | 1 | 2 | 10 |
| Thin-gate candidate nets | 14 | 5 | 3 | 4 |
| Thin-gate candidate nets cleared | 0 | 10 | 13 | 13 |
| Thin-gate candidate nets new | 0 | 1 | 2 | 3 |

| `klt erc` nets against the first column | m85 | m88 | m92 | m90s2 |
|---|---:|---:|---:|---:|
| Supported nets | 120 | 122 | 124 | 113 |
| Supported nets cleared | 0 | 3 | 4 | 33 |
| Supported nets new | 0 | 5 | 8 | 26 |

| Retained deck nets with a higher ratio than the first column | m85 | m88 | m92 | m90s2 |
|---|---:|---:|---:|---:|
| `ANT.16_i_ANT.4` Metal3 `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][6]` | 400.739 | 412.816 | — | — |
| `ANT.16_i_ANT.4` Metal3 `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[0][7]` | 402.571 | 549.720 | — | — |
| `ANT.16_i_ANT.4` Metal3 `u_fabric/g_isram_1rw.u_isram/u_array/macro_q[3][23]` | 404.844 | — | 519.202 | — |
| `ANT.16_ii_ANT.3` Metal2 `u_fabric/u_dsram/u_array/macro_q[2][7]` | 477.461 | 477.461 | 479.550 | — |

**Decision.** Margin 88 replaces margin 90: 44 deck markers in 8 groups
against 72 in 9, router clean. Its LVS is `match` with 0 errors and matching
power, its supply ERC is `clean`, and a repeat shard
(`rs-20261230T175154Z-48a7950f-f8bf1b2bbcc765cf5447cfac99eb578b-s00`, same commit and request) wrote the same GDS, DEF and post-route Verilog.

**Regressions at margin 88.** Against margin 90, five deck nets cleared and four
are new. Two retained nets worsened. I-SRAM `macro_q[0][7]` rose from 449.484
to 549.720 on Metal3, and D-SRAM `macro_q[2][7]` rose from 476.255 to 477.461
on Metal2. `klt erc` rose from 121 violating gates to 122 (six cleared, seven
new), and its Metal5 count also rose from 121 to 122.

Margin 92 was [adopted later](#margin-92-adopted-221).

**Seed 2 does not qualify.** It leaves 2 violating nets in the router's own
check and has 11 deck groups. The deck ratios fell on both nets retained from
margin 90 and on the one retained from margin 85.

The bundles are in git and in the store as above; fetch one with
`klt artifact get --all --prefix <group>/ layout/out/antenna-trials/artifacts.manifest.json -o build/fleet-run`.
The repeat shard's large files are not stored again.

## Margin 92, adopted (#221)

Margin 92 replaces margin 88: 28 deck markers in 6 groups against 44 in 8,
router clean (0 violating nets and pins after 9,405 diodes). The repeat shard
`rs-20261230T182325Z-75241539-d9fa0fd69658bc121b7f0d0332c00687-s00` (same commit and request,
`us-east-1b`, 5334 s, `done`, `verdict.json` `pass: true`) has the same
request as the first shard and wrote the same GDS (`6749021d…`), routed DEF
(`d824fad1…`) and post-route Verilog (`cd0e9c59…`). Its small files are in
the tree; its large files are not stored again. The LVS and supply ERC reports
of the first shard are now the committed ones ([`../lvs/`](../lvs/README.md),
[`../erc/`](../erc/README.md)), and the antenna record was regenerated on the
committed stream ([`../antenna/`](../antenna/README.md)). The regressions
against margin 88 are in the [margin-92 record](grades/m92/README.md): two new
deck nets, two retained nets with higher ratios, and `klt erc` up from 122
violating gates to 124. Six deck groups remain open, so the antenna checks
do not pass.

## What is not established

- **No LVS, supply ERC or DRC was run on the margin-60 or margin-75 streams.**
  LVS and supply ERC of the adopted stream are in [`../lvs/`](../lvs/README.md)
  and [`../erc/`](../erc/README.md). No DRC was run on any of them;
  `route_drc_violation_count: 0` is TritonRoute's own check.
- **A different library, engine, image or thread count may route differently.**
  All four shards share klt 0.10.14, the image, the engine and 16 threads.
- **The never-launched shard's fate is inferred from the bucket**, not from a
  status record: it has none.

## Paired SRAM read mux route, graded, not adopted (#221)

Group `rs-20261230T221552Z-f73c1f03-2c047dfa985b53202e7e04d9f9a1a2e5`, two `heavylong` shards from `f73c1f03b0395c8b4a9338742a483797f0184e69`
(request sha256 `e9459246422d68deb72c1db8380d31adf5d1bd0d45b72ea38abc2096ecbb7972`,
margin 92, seed 1, klt 0.10.14, 16 threads). Both ended `done` on the first
attempt with `verdict.json` `pass: true` and response `status: ok_partial`,
after 4899 s and 4912 s. The two shards agree byte for byte:

| Output | SHA-256 |
|---|---|
| GDS | `7c266014a3945d9f7ffd91bdba484e8ae5e5e0294b7211fc8facf5fd4737cb84` |
| Routed DEF | `4da6ed7c6ca2800c247a99bd5a83e401c29740322265257ace16c47cf6746142` |
| Post-route Verilog | `13f37f39562d1d51d9a350bb17cf2a1394f6f452ac48c80bb497e2a6a59363db` |

`s00` was graded in an isolated copy of the tree ([grade](grades/paired-read/)).

| | margin 85 (`dbbd6465…`) | margin 92 (`6749021d…`, adopted) | paired (`7c266014…`) |
|---|---:|---:|---:|
| Router nets / pins, first route | 54 / 55 | 54 / 55 | 41 / 42 |
| Router nets / pins, final | 0 / 0 | 0 / 0 | **3 / 3** |
| Diodes | 2925 | 9405 | 8930 |
| Deck markers / groups | 121 / 17 | 28 / 6 | **136 / 48** |
| `ANT.16_i_ANT.4` Metal3 markers / groups | 114 / 14 | 21 / 3 | **0 / 0** |
| `ANT.16_ii_ANT.3` Metal2 markers / groups | 7 / 3 | 7 / 3 | **136 / 48** |
| `klt erc` violating gates | 120 | 124 | **66** |
| `klt erc` violating levels, Metal2 / 3 / 4 / 5 | 8 / 101 / 103 / 120 | 8 / 104 / 109 / 124 | 3 / 43 / 57 / 66 |
| Setup slack at `ss_125C_3v00`, in-flow estimate (ns) | — | -23.19 | -23.68 |
| klt in-flow Fmax estimate (MHz) | — | 16.1 | 16.0 |

This is the first graded stream with no Metal3 thin-gate group, and it has
about half the `klt erc` gates of the adopted route. It is not adopted: it has
more deck markers and groups, and the router is not clean. Against margin 92,
46 deck candidate nets are new and 4 cleared; 48 `klt erc` nets are new and
106 cleared. The Metal2 groups are what the
[pin-load experiment](paired-read/pin-loads/README.md) predicts for a `mux2_1`
receiver on the SRAM Q pin's Metal2 rectangle. The timing figures are klt's
in-flow estimates on the routed layout, not signoff Fmax and not measured.
Both miss the 25 MHz target.

All three final router nets match supported Metal2 deck groups. KLT flags
those three nets on higher layers. The combined KLT run also found one
island each for VDD and VSS, with zero supply ERC findings.
[Matched nets and layer ratios](grades/paired-read/README.md)

Compare from the repository root:

```sh
c=soc_top.antenna-classification.json
mkdir -p build/antenna
git show "65d2188:layout/out/antenna/$c" > build/antenna/m85-regraded.json
for ref in m85=build/antenna/m85-regraded.json m92=layout/out/antenna-trials/grades/m92/$c; do
    python3 -I layout/antenna/compare_trials.py "$ref" \
        "paired=layout/out/antenna-trials/grades/paired-read/$c"
done
```

Both bundles are in the store (103 stored files and 30 zero-byte files per
shard), and the `s00` summaries are in git:

```sh
klt artifact get --all --prefix rs-20261230T221552Z-f73c1f03-2c047dfa985b53202e7e04d9f9a1a2e5/ \
    layout/out/antenna-trials/artifacts.manifest.json -o build/fleet-run
```

## Larger-receiver route, graded, not adopted (#221)

Group `rs-20261231T000841Z-56178b27-4f071792f53c281b54d0930220185a02`,
two `heavylong` shards of the [sized candidate](paired-read/pin-loads/README.md#full-soc-candidate)
from `56178b276a7b8c31f13c42cda0fa24f15da4e8cf` (request sha256 `d5c17ed7…`,
margin 92, seed 1, klt 0.10.14, 16 threads). Both ended `done` on the first
attempt with `verdict.json` `pass: true` and response `status: ok_partial`,
after 5797 s and 4995 s. The two shards agree byte for byte:

| Output | SHA-256 |
|---|---|
| GDS | `98506395ff41963fd01b7a75b773c4853c68ca71c96ca70e48e14a4e00108206` |
| Routed DEF | `4c42931126d4ecf3ab512af0ae2260fd69c78b0c2cb755066fa0e601d5508b18` |
| Post-route Verilog | `e64a7f6994b6d8936be0d3b22259e7c3a8db893ab10b984f211769c0bec36e94` |

`s00` was graded in an isolated copy of the tree ([grade](grades/sized-read/)).

| | margin 85 (`dbbd6465…`) | margin 92 (`6749021d…`, adopted) | paired (`7c266014…`) | sized (`98506395…`) |
|---|---:|---:|---:|---:|
| Router nets / pins, first route | 54 / 55 | 54 / 55 | 41 / 42 | 37 / 40 |
| Router nets / pins, final | 0 / 0 | 0 / 0 | 3 / 3 | **1 / 1** |
| Diodes | 2925 | 9405 | 8930 | 8942 |
| Deck markers / groups | 121 / 17 | 28 / 6 | 136 / 48 | **2 / 1** |
| `ANT.16_i_ANT.4` Metal3 markers / groups | 114 / 14 | 21 / 3 | 0 / 0 | **0 / 0** |
| `ANT.16_ii_ANT.3` Metal2 markers / groups | 7 / 3 | 7 / 3 | 136 / 48 | **2 / 1** |
| `klt erc` violating gates | 120 | 124 | 66 | **48** |
| `klt erc` violating levels, Metal2 / 3 / 4 / 5 | 8 / 101 / 103 / 120 | 8 / 104 / 109 / 124 | 3 / 43 / 57 / 66 | 5 / 45 / 46 / 48 |
| Setup slack at `ss_125C_3v00`, in-flow estimate (ns) | — | -23.19 | -23.68 | -23.25 |
| klt in-flow Fmax estimate (MHz) | — | 16.1 | 16.0 | 16.0 |

The setup slack row uses `setup_slack_ns` from the named corner in each route
response. At that corner, sizing reduced slack by 0.066 ns relative to the
adopted route (−23.1857 ns to −23.2517 ns).

The one remaining deck group:

| Rule | Layer | Ratio | Limit | Routed name | Confidence |
|---|---|---:|---:|---|---|
| `ANT.16_ii_ANT.3` | Metal2 | 457.91 | 400 | `u_fabric/net2065` | supported |

The router's final check names the same net, at `u_fabric/u_timer/_0639_/I0`
(a `mux2_1`), with the same ratio. The net also reaches `D[7]` of D-SRAM banks
0 and 1. It is not one of the SRAM read nets that the sizing changed. KLT does
not flag it.

It is not adopted because the router is not clean, although the deck counts
are far below those of the adopted route. Against margin 92, all 6 deck
candidate nets cleared and 1 is new; 120 `klt erc` nets cleared and 44 are
new. The new `klt erc` names mean that 48 remaining gates are not a subset of
the adopted route's 124. The combined KLT run found one island each for VDD
and VSS, with zero supply ERC findings. No standalone supply signoff report or
LVS was run on this stream. The timing figures are klt's in-flow estimates on
the routed layout, not signoff Fmax and not measured. Both miss the 25 MHz
target.

Compare from the repository root:

```sh
c=soc_top.antenna-classification.json
g=layout/out/antenna-trials/grades
mkdir -p build/antenna
git show "65d2188:layout/out/antenna/$c" > build/antenna/m85-regraded.json
for ref in m85=build/antenna/m85-regraded.json m92=$g/m92/$c paired=$g/paired-read/$c; do
    python3 -I layout/antenna/compare_trials.py "$ref" sized=$g/sized-read/$c
done
```

Both bundles are in the store (103 stored files and 30 zero-byte files per
shard), and the `s00` summaries are in git:

```sh
klt artifact get --all --prefix rs-20261231T000841Z-56178b27-4f071792f53c281b54d0930220185a02/ \
    layout/out/antenna-trials/artifacts.manifest.json -o build/fleet-run
```

## Sized netlist, margins 91 and 93, graded (#221)

The one deck group left at margin 92 was on a net outside the sized cells, so
these trials keep the sized netlist (`synth/soc_top_sized_read.v`, sha256
`f156c4f9…`) and change only `antenna_repair_ratio_margin`. One `heavylong`
shard each (klt 0.10.14, seed 1, 16 threads). Both ended `done` on the first
attempt with `verdict.json` `pass: true` and response `status: ok_partial`.

| Margin | Source commit | Request sha256 | Job group | Wall (s) | GDS SHA-256 |
|---|---|---|---|---:|---|
| 91 | `af99a908341ef85a0b551f6d1306a6bf138b9f1f` | `adaec9f5…` | `rs-20261231T022555Z-af99a908-8756e2bdbf91d9c1979c5e79b037e912` | 4454 | `08649b3d62bafd6d0464afb7344d0608fc551110c38e59a6e1a4286c7ae80c21` |
| 93 | `68fee8df2fcb1f9b39172cce5ca72e1af52dabc3` | `1c813ebf…` | `rs-20261231T022442Z-68fee8df-b23215aa9d296719aa1803a22dcaf221` | 5773 | `2698a6dae81712f825dda7bbe3a31aacd2844906b21cf0d7a2e72f8282b4ffac` |

Each was graded in an isolated copy of the tree (grades:
[91](grades/m91-sized/), [93](grades/m93-sized/)), with the same deck and
limits. The four controls gave their expected outcomes in both runs.

| | margin 85 (`dbbd6465…`) | margin 92 (`6749021d…`, adopted) | sized 92 (`98506395…`) | sized 91 (`08649b3d…`) | sized 93 (`2698a6da…`) |
|---|---:|---:|---:|---:|---:|
| Router nets / pins, first route | 54 / 55 | 54 / 55 | 37 / 40 | 37 / 40 | 37 / 40 |
| Router nets / pins, final | 0 / 0 | 0 / 0 | 1 / 1 | **0 / 0** | **0 / 0** |
| Diodes | 2925 | 9405 | 8942 | 7298 | 11395 |
| Deck markers / groups | 121 / 17 | 28 / 6 | 2 / 1 | **0 / 0** | **0 / 0** |
| `ANT.16_i_ANT.4` Metal3 markers / groups | 114 / 14 | 21 / 3 | 0 / 0 | 0 / 0 | 0 / 0 |
| `ANT.16_ii_ANT.3` Metal2 markers / groups | 7 / 3 | 7 / 3 | 2 / 1 | 0 / 0 | 0 / 0 |
| `klt erc` violating gates | 120 | 124 | 48 | **48** | **50** |
| `klt erc` violating levels, Metal2 / 3 / 4 / 5 | 8 / 101 / 103 / 120 | 8 / 104 / 109 / 124 | 5 / 45 / 46 / 48 | 5 / 40 / 43 / 48 | 6 / 43 / 45 / 50 |
| Setup slack at `ss_125C_3v00`, in-flow estimate (ns) | — | -23.19 | -23.25 | -23.34 | -23.75 |
| klt in-flow Fmax estimate (MHz) | — | 16.1 | 16.0 | 16.0 | 15.8 |

All 17 deck groups of the margin-85 record and all 6 of margin 92 are absent
from both gradings, and neither has a new deck group. These are the first
streams to clear both the router and the PDK deck. `klt erc` still flags 48
and 50 gates, so the antenna checks are not all clear.

`klt erc` regressions, by supported net name:

| Against | margin 91 cleared / new | margin 93 cleared / new |
|---|---:|---:|
| margin 85 | 116 / 44 | 116 / 46 |
| margin 92 (adopted) | 120 / 44 | 120 / 46 |
| sized 92 | 3 / 3 | 0 / 2 |

The netlists of margins 85 and 92 differ from the sized one, so a "new" name
against them can be a renamed or re-placed connection. Every gate is in each
grade's classification. The timing figures are klt's in-flow estimates on the
routed layout, not signoff Fmax and not measured. All miss the 25 MHz target.

**LVS and supply ERC, margin 91.** LVS of the stream against its post-route
Verilog is `match` with 0 errors and power match over 129,419 instances (640
warnings, all `topology*`). Supply ERC is `erc_status: clean` with 0 findings.
Both reports pass `--check` and are in the store
([manifest](grades/m91-sized/physical-checks.manifest.json)); they are now the
committed reports under `../lvs/` and `../erc/`. Neither check was run on
margin 93.

Compare from the repository root:

```sh
c=soc_top.antenna-classification.json
g=layout/out/antenna-trials/grades
mkdir -p build/antenna
git show "65d2188:layout/out/antenna/$c" > build/antenna/m85-regraded.json
for ref in m85=build/antenna/m85-regraded.json m92=$g/m92/$c sized92=$g/sized-read/$c; do
    python3 -I layout/antenna/compare_trials.py "$ref" sized91=$g/m91-sized/$c sized93=$g/m93-sized/$c
done
```

Both bundles are in the store, and their summaries are in git. To restore one:

```sh
klt artifact get --all --prefix rs-20261231T022555Z-af99a908-8756e2bdbf91d9c1979c5e79b037e912/ \
    layout/out/antenna-trials/artifacts.manifest.json -o build/fleet-run
```

Margin 91 has since replaced the baseline; see
[below](#margin-91-adopted-221).

## Sized netlist, equivalence and boot (#221)

[`verify_sized.sh`](../../antenna/paired-read/verify_sized.sh) regenerates the
sized netlist from `synth/soc_top_synth.v` with the two committed Yosys
scripts and checks it. Run on 2026-12-31 with Yosys `0.67+post`
(`b8e7da6f`), Icarus 13.0, cocotb 2.0.1 and open_pdks `f6eeac7`:

| Check | Result |
|---|---|
| Regenerated netlist | sha256 `f156c4f9…`, the netlist routed at margins 91 and 93 (`git show af99a908:synth/soc_top_sized_read.v`) |
| Modules that differ from `soc_top_synth.v` | 1 of 40, `soc_sram_d`; the text of the other 39 is identical |
| Equivalence of `soc_sram_d`, macros as black boxes | 185 of 185 `$equiv` cells proven |
| Planted fault: the data inputs of one `mux2_2` swapped | rejected, 1 cell unproven (`dout0[30]`) |
| Zero-delay gate boot on the sized netlist, SRAM behavioural model | 3 of 3 tests pass |

The boot run has no delays and no SDF, so it says nothing about timing. The
planted fault of the gate boot (`soc-gate-gf180-negative`) was not run on this
netlist. To replay, with cocotb importable:

```sh
scripts/fetch-sram-model.sh
layout/antenna/paired-read/verify_sized.sh
```

## Margin 91, adopted (#221)

The margin-91 stream of the sized netlist (`08649b3d…`) replaced the margin-92
stream of the synthesis netlist (`6749021d…`) as the committed route. It has
fewer deck markers and groups (0 against 28 in 6) with the router clean.

**Repeat.** Two Spot repeats were reclaimed, and neither had been relaunched
when last checked at 08:22 UTC:

| Group | Submitted (UTC) | Reclaimed (UTC) | After (s) |
|---|---|---|---:|
| `rs-20261231T041324Z-af99a908-1d61734031314236d900a4b339e60066` | 04:13 | 05:47 | 5517 |
| `rs-20261231T070756Z-af99a908-34dc7ab68ddd085dd4fea992d7a18708` | 07:08 | 08:09 | 3617 |

A third was submitted at 08:25 UTC on **on-demand** capacity under `heavylong`:
`rs-20261231T082334Z-af99a908-9e9f4666af00d32e491ba30d982daadf`. It ran 4424 s
on an `m6i.8xlarge` and wrote the same GDS (`08649b3d…`), DEF (`1efa82b0…`)
and post-route Verilog (`5e8c4856…`) as the first shard, from the same request.

**What is bound to the stream.** The netlist
(`synth/soc_top_sized_read.v`), request, route outputs, the antenna record in
[`../antenna/`](../antenna/README.md) (regraded on the committed stream, four
controls as expected), the margin-91 LVS (`match`, 0 errors, power match) and
supply ERC (`clean`) reports restored from the store and passing `--check`,
stage evidence and the item 2 and 10 attestations. The routed STA still
describes an earlier stream.

**Against margin 92.** All 6 deck groups and candidate nets cleared, none new.
`klt erc` gates fell from 124 to 48, and violating levels from 8 / 104 / 109 /
124 to 5 / 40 / 43 / 48 (Metal2 to Metal5). By supported net name, 120 gates
cleared and **44 are new**; the netlist differs, so a new name can be a renamed
or re-placed connection. The in-flow setup slack at `ss_125C_3v00` moved from
-23.19 to -23.34 ns, and klt's in-flow estimate from the aggregate slack from
16.1 to 16.0 MHz (not a signoff Fmax and not measured).

Compare from the repository root:

```sh
c=soc_top.antenna-classification.json
python3 -I layout/antenna/compare_trials.py m92=layout/out/antenna-trials/grades/m92/$c m91=layout/out/antenna/$c
```

**What remains.** The 48 `klt erc` gates. All reach contacted diffusion, which
`klt erc` does not credit, and the router and the deck pass them.
