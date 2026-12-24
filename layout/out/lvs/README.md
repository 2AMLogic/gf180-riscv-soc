# LVS of the committed route (T1 item 4): `status: match`

`soc_top.lvs.pass.report.json` is the `klt lvs --format json` report of
`layout/out/soc_top.gds` against the as-built post-route Verilog
`layout/out/route/soc_top.v`. **The verdict is `match` for the signal compare
and `match` for `power_connectivity`; item 4 read `met` until #215.** The
report is recorded as-is: no waivers, no `--omit-mismatches`, no edit to
either side.

**Stale against the current netlist (#215).** The GDS this report checked was
routed from `synth/soc_top_synth.v` at sha256 `f43025bef62a…`, before #215
regenerated the netlist on klt 0.10.10; the netlist in the tree is
`362202fb9731…`. The report stands as the record of that layout, but it is
not cited for item 4: `manifests/gf180-riscv-soc.json` carries no
`evidence."4"`, and item 4 is `unmet` until the current netlist is routed
(`netlist_staleness` in [`../stage-evidence.json`](../stage-evidence.json)).

| | |
|---|---|
| Engine | `klayout` 0.30.14, deck `gf180mcu` (content hash `8dcb4331…`); generated and checkable with klt `0.10.2.dev63+gd100886ec386` (`klayout-tools @ git+https://github.com/2AMLogic/klayout-tools@d100886ec3867be8ac409c3d7f915a8e9bc1b8f6`), the revision of the #188 baseline below |
| Layout | `layout/out/soc_top.gds`, sha256 `03cfff9c895f715dd96caea0fd358bd721ae1649c1a3ef02c385597eadb5568b` (= `soc_top.gds.sha256`) |
| Reference | `layout/out/route/soc_top.v` (sha256 `86da57f0…`), `reference.form: gate-level-verilog`, library `gf180mcu_fd_sc_mcu7t5v0` |
| Macro | `sram_256x32` abstracted as a pin-only black box on both sides; pin order from `sram_256x32.pinorder.spice` (`gf180-sram` `design/netlist/sram_256x32.spice` at the `reuse.lock.json` commit; a pin-order source only, no local model) |
| Result | `status: match`; `error_count: 0`; `power_connectivity.status: match` |

The compare pairs 29 512 nets and 816 pins. It records 1 136 entries, all
`topology` warnings (nets paired ambiguously and resolved structurally); the
baseline recorded 1,134 of them beside its 479 errors. The layout side carries
top-level `VDD` and `VSS` pins that the Verilog does not declare; the report
lists them under `pin_set_difference.layout_only_pins`, and they do not affect
the verdict. The power check inspects all 126 760 instances, the eight SRAMs
included: every pin that the instantiated masters declare VDD or VSS must
reach the net every other instance's same-named pin reaches (no expected nets
were declared). It found none amiss. It says nothing about the power grid's
resistance or IR drop, and the compare is KLayout's against the as-built
Verilog, not a commercial-tool LVS.

## How the layout and its reference were produced

`layout/submit_route.sh --lvs-repair` produced both, on the Spot batch fleet's
heavy image, at commit `811974d5`. Its request is `layout/place_and_route.json`
with the nine masters of `layout/lvs-repair-dont-use.txt` added to
`library.dont_use`; the archived copy is
[`out/route/place_and_route.request.json`](../route/place_and_route.request.json).
Those masters are wider than the 28.00 µm gap between tap cells, where the
baseline's repair buffers overlapped taps and shorted signals to the supplies
(below). The routed Verilog instantiates none of the nine. OpenROAD reported
no unresolved legalization violation at placement, CTS or final routing, and
the shards' `verdict.json` read `pass: true`.

| Job | Instance | Zone | Wall (s) | GDS sha256 | |
|---|---|---|---|---|---|
| `rs-20261223T082016Z-811974d5-s00` | `i-0d052c49ec8cbff2e` | `us-east-1b` | 1192 | `03cfff9c…` | committed; its `run/soc_top.v` and `run/soc_top.def` are this compare's reference and pin source |
| `rs-20261223T083914Z-811974d5-s00` | `i-0b8b2e8b69bcf557e` | `us-east-1a` | 1235 | `03cfff9c…` | independent regeneration, the item 2 evidence |

The regeneration shard went as its own job: the fleet's shared Spot budget was
saturated for most of this run. Two earlier submissions launched nothing, and
the committed shard's own submission had its second shard refused for capacity
(`batch_no_capacity`) after its 600 s wait.

The DEF (45 MB, not committed) supplied `layout.def_pins` / `def_net_names`.
The request names it at `build/lvs/soc_top.def`, so a rerun needs the route
replay `layout/submit_route.sh --lvs-repair` and a copy of the shard's
`run/soc_top.def` to that path. LVS itself is a local run of about nine
minutes:

```sh
uvx --from "klayout-tools @ git+https://github.com/2AMLogic/klayout-tools@d100886ec3867be8ac409c3d7f915a8e9bc1b8f6" \
    klt lvs layout/out/lvs/soc_top.lvs.request.json --progress \
    --format json -o build/lvs/soc_top.lvs.report.json
```

Run from the repository root. The committed report is that output after two
path fields were made repo-relative, as the baseline's was: klt records the
SRAM pin-order source at `provenance.pin_order_sources[1].path` and
`reference_conversion.pin_order_files[0]` as the generating worktree's absolute
path. Both were rewritten to `layout/out/lvs/sram_256x32.pinorder.spice` so
the check works elsewhere; no hash, count or entry was touched. The klt gap is
[2AMLogic/klayout-tools#9778](https://github.com/2AMLogic/klayout-tools/issues/9778).

## Verify from a fresh checkout

With the pinned PDK installed (`gf180mcuD`, open_pdks `f6eeac7`):

```
uvx --from "klayout-tools @ git+https://github.com/2AMLogic/klayout-tools@d100886ec3867be8ac409c3d7f915a8e9bc1b8f6" \
    klt lvs --check layout/out/lvs/soc_top.lvs.pass.report.json
```

It exits 0: it re-hashes the GDS, the Verilog, the pin-order files and the deck
and finds them consistent with the recorded `match`. Until #215, `klt signoff`
graded item 4 from this report with the GDS sha256 as its `content_hash`
(`manifests/gf180-riscv-soc.json`, `evidence."4"`); that entry is withdrawn
because the GDS is not the layout of the current netlist.

## The #188 mismatch baseline

`soc_top.lvs.report.json` is unchanged: the first LVS of the first committed
route, `status: mismatch`, 479 errors (459 `topology` instance mismatches, 20
`net.merged`) and `power_connectivity.status: match`. It names
`layout/out/soc_top.gds` and `layout/out/route/soc_top.v`, which now hold the
repaired route, so at `HEAD` its `--check` exits 3 (`drifted`). Its inputs are
still at commit `adf5eed`, where the same command on
`layout/out/lvs/soc_top.lvs.report.json` exits 0 from a checkout of that
commit. Its route DEF is not committed; replaying the unexcluded request
(`layout/submit_route.sh`) recovers it.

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
`sdffrsnq_4` and `sdffsnq_4`. `layout/lvs-repair-dont-use.txt` lists them, and
`--lvs-repair` adds them to `library.dont_use` of the archived route request.
None is in `synth/soc_top_synth.v`, which `layout/check_layout.py` checks. klt
0.10.0 has no default exclusion for this library.

To route again, from a commit with the flow, on a worker with the batch submit
profile:

```sh
layout/submit_route.sh --lvs-repair --repeat 2 --out build/lvs-repair
```

The job retains the exact request in
`files/build/fleet/place_and_route.request.json`. Its verdict requires the
validated cell exclusions and rejects unresolved placement violations or
`DPL-0701` warnings during placement, CTS or final routing. When antenna
repair inserts diodes, the route metrics must also record detailed-placement
displacement. A route reporting zero inserted diodes can pass without it. A
plain `layout/submit_route.sh` replays the unexcluded request that wrote the
baseline stream. On a saturated fleet the submitter waits
`--wait-for-capacity 600` per shard and then exits non-zero without launching;
repeat it.
