# LVS of the committed route (T1 item 4): `status: match`

`soc_top.lvs.pass.report.json` is the `klt lvs --format json` report of
`layout/out/soc_top.gds` against the as-built post-route Verilog
`layout/out/route/soc_top.v`. **The verdict is `match` for the signal compare
and `match` for `power_connectivity`; item 4 is graded `met` from it.** The
report is recorded as-is: no waivers, no `--omit-mismatches`, no edit to
either side.

The GDS this report checked is the route of `synth/soc_top_synth.v` as
committed (sha256 `362202fb9731…`), made on klt 0.10.10 with the `gf180-sram`
macros at `78d1e25` (#221,
[`spec/sram-macro-pin-antenna-decision.md`](../../spec/sram-macro-pin-antenna-decision.md))
and eight antenna repair passes. It replaces the report of the stream before
the pin move (GDS `36e46918…`, the same netlist at `eafc1c9`, at commit
`a037b3f`), which had replaced the report of the stream before #221 (GDS
`7da170b8…`, the same netlist and macro with one repair pass, at commit
`8b0b08f`), which had replaced the previous stream's report
(GDS `03cfff9c…`, netlist `f43025be…`, macro `4f336bf`), which #215 had
withdrawn because that stream was not the layout of the committed netlist; that
one is at commit `75fbc19`.

| | |
|---|---|
| Engine | `klayout` 0.30.14, deck `gf180mcu` (content hash `7c0dac60…`: klt 0.10.10 ships a newer deck than the `8dcb4331…` of the previous report and of the baseline below); generated and checkable with klt `0.10.10` (`klayout-tools==0.10.10`, `.github/klt-version`) |
| Layout | `layout/out/soc_top.gds`, sha256 `5f3112739b55d84eaf1148afb0c521d5fc36628106a5da71562e1beaa08feb6c` (= `soc_top.gds.sha256`) |
| Reference | `layout/out/route/soc_top.v` (sha256 `fea73b23…`), `reference.form: gate-level-verilog`, library `gf180mcu_fd_sc_mcu7t5v0` |
| Macro | `sram_256x32` abstracted as a pin-only black box on both sides; pin order from `sram_256x32.pinorder.spice` (`gf180-sram` `design/netlist/sram_256x32.spice` at the `reuse.lock.json` commit, `78d1e25`; a pin-order source only, no local model. The file is byte-identical at `4f336bf`, `eafc1c9` and `78d1e25`, so the pin moves change no pin order) |
| Result | `status: match`; `error_count: 0`; `power_connectivity.status: match` |

The compare pairs 24 231 nets and 835 pins. It records 640 entries, all
`topology` warnings (nets paired ambiguously and resolved structurally); the
baseline recorded 1,134 of them beside its 479 errors. The layout side carries
top-level `VDD` and `VSS` pins that the Verilog does not declare; the report
lists them under `pin_set_difference.layout_only_pins`, and they do not affect
the verdict. The power check inspects all 115 136 instances, the eight SRAMs
included: every pin that the instantiated masters declare VDD or VSS must
reach the net every other instance's same-named pin reaches (no expected nets
were declared). It found none amiss. It says nothing about the power grid's
resistance or IR drop, and the compare is KLayout's against the as-built
Verilog, not a commercial-tool LVS.

## How the layout and its reference were produced

The `--lvs-repair` form of `layout/submit_route.sh` produced both, on the Spot
batch fleet's heavy image (#222 has since moved the exclusion into the request
and removed the flag). Its request is `layout/place_and_route.json` with the
nine masters wider than the tap gap in `library.dont_use`; the archived copy
is [`out/route/place_and_route.request.json`](../route/place_and_route.request.json),
which since #222 is `layout/place_and_route.json` byte for byte.
Those masters are wider than the 28.00 µm gap between tap cells, where the
baseline's repair buffers overlapped taps and shorted signals to the supplies
(below). The request also sets `max_antenna_repair_iterations: 8` (#221), so
the routed Verilog instantiates 72 antenna cells where the stream before the
pin move had 336: the macro LEF's pin antenna data lets the router accept the
SRAM output nets with fewer diodes. It instantiates none of the nine. OpenROAD
reported no unresolved legalization violation at placement, CTS or final
routing, and both shards' `verdict.json` read `pass: true`.

| Job | Commit | Instance | Zone | Wall (s) | GDS sha256 | |
|---|---|---|---|---|---|---|
| `rs-20261226T145028Z-a1adbc15-s00` | `a1adbc1` | `i-091525cd26b3ff0b0` | `us-east-1f` | 2121 | `5f311273…` | committed; its `run/soc_top.v` and `run/soc_top.def` are this compare's reference and pin source |
| `rs-20261226T145456Z-a1adbc15-s00` | `a1adbc1` | `i-0543613e1935698ed` | `us-east-1f` | 2171 | `5f311273…` | independent regeneration, the item 2 evidence |

The two shards ran as two submissions of the same commit and wrote the same
GDS, DEF and post-route Verilog byte for byte. The stream before the pin move
(`36e46918…`, jobs `rs-20261226T101122Z-eaa3fafe-s00` and `-s01`, two shards
of one `--repeat 2` submission at commit `eaa3fafe`) was compared the same
way, with the same verdict; its report is at commit `a037b3f`. The stream
before that (`7da170b8…`, at commits `0cf5c630` and `e9664179`, jobs
`rs-20261225T220450Z-0cf5c630-s00` and `rs-20261225T221947Z-e9664179-s00`)
was compared the same way, with the same verdict; its report is at commit
`8b0b08f`.

The DEF (45 MB, not committed) supplied `layout.def_pins` / `def_net_names`.
The request names it at `build/lvs/soc_top.def`, so a rerun needs the route
replay `layout/submit_route.sh` and a copy of the shard's
`run/soc_top.def` to that path. LVS itself is a local run of about six minutes:

```sh
uvx --from "klayout-tools==0.10.10" \
    klt lvs layout/out/lvs/soc_top.lvs.request.json --progress \
    --format json -o build/lvs/soc_top.lvs.report.json
```

Run from the repository root. The committed report is that output, untouched:
klt 0.10.10 records the SRAM pin-order source at
`provenance.pin_order_sources[1].path` and
`reference_conversion.pin_order_files[0]` as the repo-relative
`layout/out/lvs/sram_256x32.pinorder.spice`. The previous report and the
baseline below, from earlier builds, recorded both as the generating
worktree's absolute path and had them rewritten by hand
([2AMLogic/klayout-tools#9778](https://github.com/2AMLogic/klayout-tools/issues/9778));
no hash, count or entry was touched there.

## Verify from a fresh checkout

With the pinned PDK installed (`gf180mcuD`, open_pdks `f6eeac7`):

```
uvx --from "klayout-tools==0.10.10" \
    klt lvs --check layout/out/lvs/soc_top.lvs.pass.report.json
```

It exits 0: it re-hashes the GDS, the Verilog, the pin-order files and the deck
and finds them consistent with the recorded `match`. `klt signoff` (the pinned
release) grades item 4 from this report with the GDS sha256 as its
`content_hash` (`manifests/gf180-riscv-soc.json`, `evidence."4"`).

## The #188 mismatch baseline

`soc_top.lvs.report.json` is unchanged: the first LVS of the first committed
route, `status: mismatch`, 479 errors (459 `topology` instance mismatches, 20
`net.merged`) and `power_connectivity.status: match`. It names
`layout/out/soc_top.gds` and `layout/out/route/soc_top.v`, which now hold the
#221 route at the pin past the pin antenna data, so at `HEAD` its `--check`
exits 3 (`drifted`). Its inputs are
still at commit `adf5eed`, where the same command on
`layout/out/lvs/soc_top.lvs.report.json` exits 0 from a checkout of that
commit. Its route DEF is not committed. Replaying that route takes the same
checkout: the unexcluded request is `layout/place_and_route.json` at
`adf5eed`, and the `layout/submit_route.sh` of that commit, run plain, replays
it. Since #222 the request at `HEAD` carries the exclusion and
`layout/submit_route.sh` replays only the `match` stream above.

## Physical cause of the baseline's signal mismatch

The baseline records 20 merged-net errors and 459 instance errors. Of the
instance errors, 402 are in the register file, 47 are in the CSR block and 10
are clone or rebuffer instances. The comparer resolved 1,134 ambiguous net
pairings as warnings. OpenROAD recorded 21 unresolved placement violations in
both the place and CTS metrics. All 21 instances of
`gf180mcu_fd_sc_mcu7t5v0__buf_20` in the routed Verilog were added during
place-and-route. Each is 34.72 µm wide (62 sites). Comparing the placed
standard-cell footprints against the pinned library's LEF sizes in each row
of the GDS gives 26 buffer–tap overlaps and one buffer–buffer overlap.

One of the 20 nets is `u_core/u_cve2_core/register_file_i/net2793`. The
routed Verilog connects the Z pin of `register_file_i/place2793` to that net
and the S0 pin of mux `register_file_i/_3398_` (both under
`u_core/u_cve2_core/`). In the GDS, the Metal2 wire carrying that DEF net
name reaches the buffer through Via1 at (2010.40, 1043.84) µm. The buffer's
Z metal intersects both supply pins of `TAP_TAPCELL_ROW_263_14620` on
Metal1 (34/0). These are intersections of the placed polygons carrying
the cell pin labels on 34/10.

| Tap pin | Intersection with Z (µm²) | Intersection bounds (µm) |
| --- |---:| ---|
| VDD | 0.2482 | (2019.750, 1043.640) to (2020.090, 1044.370) |
| VSS | 0.1088 | (2019.750, 1045.455) to (2020.090, 1045.775) |

A second example is `net3023`, which reaches the I pin of
`cs_registers_i/rebuffer3049` through Via1 at (721.28, 844.76) µm.
Its input metal intersects the VDD pin of `TAP_TAPCELL_ROW_212_9476`
over 0.0748 µm². A KLayout connectivity trace through Metal1–Metal5 and
Via1–Via4 puts all 20 reported signal nets on the same conductor as VDD
and VSS. The contact near (10.5, 12.2) µm reported by LVS is in a row
endcap on that conductor. The baseline's separate power-pin check records
`match` even though the stream contains these shorts.

This is read from the archived placement and CTS counts at `adf5eed`:

```sh
git show adf5eed:layout/out/route/soc_top_place_metrics.json | \
    jq '{remaining: .NL__no__converge__final_violations,
         warnings: ."flow__warnings__count:DPL-0701"}'
```

## The repair

The tap gap is 28.00 µm at most (29.12 µm pitch less the 1.12 µm tap), and
`buf_16` at exactly 28.00 µm fits. Nine non-fill masters of the pinned library
are wider than the gap and cannot be placed legally there: `buf_20`,
`bufz_16`, `clkbuf_20`, `invz_12`, `invz_16`, `oai222_4`, `oai33_4`,
`sdffrsnq_4` and `sdffsnq_4`. `library.dont_use` of
`layout/place_and_route.json` lists them, and every route path runs that
request: `layout/run_pnr.sh` checks it through `layout/check_layout.py`, which
fails a request without the list and one whose netlist uses a listed master.
klt 0.10.0 has no default exclusion for this library.

To route again, from a commit with the flow, on a worker with the batch submit
profile:

```sh
layout/submit_route.sh --repeat 2
```

The job retains the exact request in
`files/build/fleet/place_and_route.request.json`. Its verdict requires the
validated cell exclusions and rejects unresolved placement violations or
`DPL-0701` warnings during placement, CTS or final routing. When antenna
repair inserts diodes, the route metrics must also record detailed-placement
displacement. A route reporting zero inserted diodes can pass without it. On a
saturated fleet the submitter waits
`--wait-for-capacity 600` per shard and then exits non-zero without launching;
repeat it.
