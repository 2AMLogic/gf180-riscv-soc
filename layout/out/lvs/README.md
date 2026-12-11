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

## What the mismatch is

Of the 459 error-severity `topology` entries, grouped by `.instance.reference`: **402 are in `REGISTER_FILE_I`**, 47 in `CS_REGISTERS_I` (the performance-counter and `mcycle` flops) and 10 are clone/rebuffer instances. These are instances of `gf180mcu_fd_sc_mcu7t5v0__*` with no counterpart. The 20 `net.merged` entries all report one layout location near (10.5, 12.2) µm (layer 33/0); that is where the merged net is reported, not where the unmatched instances are, so the register file is the first place to look. Not traced: whether this is a real short or instance-naming drift between
the extracted layout and the Verilog; the 1134 `topology` warnings are
structurally resolved ambiguous net pairings. Follow-up is a separate issue.
