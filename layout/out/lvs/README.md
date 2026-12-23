# LVS of the committed route (T1 item 4): `status: mismatch`

`soc_top.lvs.report.json` is the `klt lvs --format json` report of
`layout/out/soc_top.gds` against the as-built post-route Verilog
`layout/out/route/soc_top.v`. **The verdict is `mismatch`; item 4 stays
`unmet`.** The report is recorded as-is (append-only evidence): no waivers, no
`--omit-mismatches`, no edit to either side.

| | |
|---|---|
| Engine | `klayout` 0.30.14, deck `gf180mcu`; generated and checkable with klt `0.10.2.dev63+gd100886ec386` (`klayout-tools @ git+https://github.com/2AMLogic/klayout-tools@d100886ec3867be8ac409c3d7f915a8e9bc1b8f6`). klt 0.10.0 has a different deck hash (`09232d1d…`) and exits 3 |
| Layout | `layout/out/soc_top.gds`, sha256 `fa9eccd7701f7a47…` (= `soc_top.gds.sha256`) |
| Reference | `layout/out/route/soc_top.v`, `reference.form: gate-level-verilog`, library `gf180mcu_fd_sc_mcu7t5v0` |
| Macro | `sram_256x32` abstracted as a pin-only black box on both sides; pin order from `sram_256x32.pinorder.spice` (`gf180-sram` `design/netlist/sram_256x32.spice` at the `reuse.lock.json` commit; a pin-order source only, no local model) |
| Result | `status: mismatch`; 479 errors (459 `topology` instance mismatches, 20 `net.merged`); `power_connectivity.status: match` |

## How the reference was recovered

`layout/submit_route.sh` was re-run at `8cdfc3c` (job
`rs-20261211T004747Z-8cdfc3cc-s00`, `m7i.4xlarge`, 1230 s). Its `soc_top.gds`
hashes to `fa9eccd7701f7a473243b0376d8519617d9cd1759d97ddae231878c5d1764603`,
the committed `soc_top.gds.sha256`; its `run/soc_top.v` is
`layout/out/route/soc_top.v`. Its `run/soc_top.def` (45 MB, not committed)
supplied `layout.def_pins` / `def_net_names`; the request names it at
`build/lvs/soc_top.def`, so a rerun needs the same route replay.

To verify from a fresh checkout (pinned PDK installed):

```
uvx --from "klayout-tools @ git+https://github.com/2AMLogic/klayout-tools@d100886ec3867be8ac409c3d7f915a8e9bc1b8f6" \
    klt lvs --check layout/out/lvs/soc_top.lvs.report.json
```

It exits 0: it re-hashes the GDS, the Verilog, the pin-order files and the deck, and finds them consistent with the recorded mismatch. The report records the SRAM pin-order source as the repo-relative path `layout/out/lvs/sram_256x32.pinorder.spice`. klt wrote it as the generating worktree's absolute path; that one field was rewritten to the repo-relative path so the check works elsewhere. No hash, count or mismatch entry was touched (the sha256 `a70bcdf1…` is unchanged). The klt gap (pin-order files outside the PDK are recorded absolute) is filed on `2AMLogic/klayout-tools` (#9778).

## Physical cause of the signal mismatch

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
| --- | ---: | --- |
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

Run this from the repository root to read the archived placement and CTS counts.

```sh
jq '{remaining: .NL__no__converge__final_violations,
     warnings: ."flow__warnings__count:DPL-0701"}' \
  layout/out/route/soc_top_{place,cts}_metrics.json
```

## Reroute for item 4

On a worker with the batch submit profile, use a separate directory for the
repaired route.

```sh
layout/submit_route.sh --lvs-repair --out build/lvs-repair
```

The repair adds to `library.dont_use` in the archived route request the nine
masters wider than the 28.00 µm tap gap (`layout/lvs-repair-dont-use.txt`;
`buf_20` is one of them). The synthesis netlist contains none of them, which
`layout/check_layout.py` checks. The job retains the exact request in
`s00/files/build/fleet/place_and_route.request.json`. Its verdict checks the
cell exclusions and rejects unresolved placement violations or `DPL-0701`
warnings during placement, CTS, or final routing. When antenna repair
inserts diodes, the route metrics must also record detailed-placement
displacement. A route reporting zero inserted diodes can pass without it.
A plain `layout/submit_route.sh` replays the item 2 baseline.

A passing replacement LVS report is still due. Use the repaired shard's
GDS, `run/soc_top.v` and `run/soc_top.def` together with the same KLayout
deck, pin-order source and macro abstraction as the baseline. Keep the
baseline inputs available for its hash check when adopting the new pair.
Register item 4 evidence only after the new signal and power results both
read `match`.
