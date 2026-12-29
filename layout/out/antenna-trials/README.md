# Antenna repair margin trials (#221): the recovered fleet shards

The three `antenna_repair_ratio_margin` trials of #221 ran on the Spot batch
fleet on 2026-12-28 and were never collected: the session that submitted them
had no `batch-runner-submit` profile. #273 collected them from the job bucket
unchanged and publishes each shard's complete `build/fleet/` bundle and job
metadata here. **Nothing in this directory is graded or adopted.** Antenna
grading against the PDK deck and `klt erc`, and any route adoption, belong to
#221; the committed stream is still `layout/out/soc_top.gds`
(`5f3112739b55d84eaf1148afb0c521d5fc36628106a5da71562e1beaa08feb6c`).

Every trial routes the committed netlist `synth/soc_top_synth.v`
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
layout/antenna/run_antenna.sh build/antenna \
    build/fleet-run/rs-20261228T215210Z-41c23a7b/s00/files/build/fleet/run/openroad-logs/c1bcc05b7b98457292ef9aa80aee7a27/stdout.log
```

`run_antenna.sh` reads the stream it grades from `layout/out/soc_top.gds`, the
route metrics from `layout/out/route/soc_top_route_metrics.json` and the
post-route Verilog from `layout/out/route/soc_top.v`: a trial stream has to be
placed at those three paths in a scratch checkout first, and the committed
files put back afterwards. It also checks the repair passes and the final
check of the log against the metrics, so the three must come from one shard.

## What is not established

- **No antenna grading was done here.** Whether a margin reduces the PDK
  deck's 479 markers in 79 groups or `klt erc`'s 125 gates on the committed
  stream is for #221 to measure on these bundles. The router's own count is 0
  violating nets and pins on every shard, as it was on the committed route,
  and that model is the one #221 found too optimistic.
- **No LVS, supply ERC or DRC was run on a trial stream.** `route_drc_violation_count: 0`
  is TritonRoute's own check, not the foundry deck's.
- **A different library, engine, image or thread count may route differently.**
  All four shards share klt 0.10.14, the image, the engine and 16 threads, so
  the margin is the only variable among them, but none ran on the klt 0.10.10
  of the committed route: the committed 72-diode route and the margin-60
  361-diode route differ in the klt pin as well as the margin.
- **The never-launched shard's fate is inferred from the bucket**, not from a
  status record: it has none. Whether its launch was refused for the missing
  profile, as the #221 Builder reported of that attempt, is not recorded here.
