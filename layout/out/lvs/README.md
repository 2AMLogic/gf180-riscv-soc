# LVS of the committed route (T1 item 4): `status: mismatch`

`soc_top.lvs.report.json` is the `klt lvs --format json` report of
`layout/out/soc_top.gds` against the as-built post-route Verilog
`layout/out/route/soc_top.v`. **The verdict is `mismatch`; item 4 stays
`unmet`.** The report is recorded as-is (append-only evidence): no waivers, no
`--omit-mismatches`, no edit to either side.

| | |
|---|---|
| Engine | `klayout` 0.30.14 (klt 0.10.0), deck `gf180mcu` |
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
`klt lvs --check layout/out/lvs/soc_top.lvs.report.json` exits 0: it
re-hashes the GDS, the Verilog, the pin-order file and the deck, and finds
them consistent with the recorded mismatch.

## What the mismatch is

Instances of `gf180mcu_fd_sc_mcu7t5v0__*` in the CVE2 core's `cs_registers_i`
counters (`gen_cntrs[*]_gen_imp_mcounters_variable_i`) have no counterpart, and
20 reference nets collapse into one layout net near (10.5, 12.2) µm (layer
33/0). Not traced: whether this is a real short or instance-naming drift between
the extracted layout and the Verilog; the 1134 `topology` warnings are
structurally resolved ambiguous net pairings. Follow-up is a separate issue.
