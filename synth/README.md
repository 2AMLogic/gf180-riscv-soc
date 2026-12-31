# synth

Gate-level netlist of `soc_top` against `gf180mcu_fd_sc_mcu7t5v0` with the
`gf180-sram` macro left as a black box.

| File | Role |
|---|---|
| `soc_top.request.json` | `klt synthesize` request: `soc_top` at `ISRAM_1RW=1`, `ISRAM_AW=DSRAM_AW=10`, library `gf180mcu_fd_sc_mcu7t5v0`, PDK `gf180mcuD` |
| `soc_top_synth.v` | the netlist (generated, committed) |
| `soc_top_sized_read.v`, `soc_top_sized_read.source.json` | the netlist that is routed (#221): `soc_top_synth.v` with larger first-stage SRAM read mux cells, and the digests of both. [`layout/antenna/paired-read/verify_sized.sh`](../layout/antenna/paired-read/verify_sized.sh) derives it, proves the changed module equivalent and boots it at gate level; redo both when `soc_top_synth.v` changes |
| `cve2_clock_gate_icg.v` | synthesis-time stand-in for `cve2_clock_gate` (one `icgtp_2`) |
| `gen_boot_rom.py` | generates the boot ROM constants to `build/synth/boot_rom_const.v` (untracked) from `firmware/boot/boot_rom.hex` |
| `prepare_inputs.sh` | rewrites the two generated inputs the request lists under `build/synth/` (untracked) on every run: `boot_rom_const.v` through `gen_boot_rom.py`, and `cve2_top_nogate.v`, the converted core without `cve2_clock_gate`; `regen.sh` and `layout/timing/synth_variant.sh` call it |
| `regen.sh` | regenerates the netlist on the pinned `klt`; `--check` fails if it differs byte-for-byte |
| `compare_netlists.py` | compares two netlists of this design as cell graphs after dropping the cells nothing reads; for the check that a regeneration changed nothing else |
| `records/` | dated records of a netlist change: cell counts before and after, the comparison and its controls |

Run `synth/regen.sh --check` to reproduce. It needs on `PATH`: `klt` at the
release pinned in [`.github/klt-version`](../.github/klt-version) (`0.10.10`;
`regen.sh` refuses any other `klt`, naming both versions), `yosys` and `sv2v`
(the pinned v0.0.13). It installs nothing.

**The gate passes on the pinned `klt`.** The committed netlist was produced
by `klt 0.10.10`, and `regen.sh --check` reproduces it byte-for-byte there
(`netlist_sha256` in the response equals `sha256sum soc_top_synth.v`,
`362202fb9731aabf…`; measured 2026-12-24, #215), on Yosys `0.67+post` (git
sha1 `b8e7da6f`) and `sv2v v0.0.13`. This repo does not pin `yosys`, and the
netlist also depends on its build. `0.10.0` is the first release that runs the
committed request (measured 2026-12-10, before `regen.sh` checked the pin;
such a `klt` is now refused first):

| `klt` | `synth/regen.sh --check` |
|---|---|
| `0.8.0` (the pin until #34) | exit 1: `unknown fields 'macros', 'sv_frontend'` |
| `0.9.1`, `0.9.2` | exit 1: `request.macros[0].lef is required` |
| `0.10.0` (the pin until #215) | with the pin at `0.10.0`, reproduces the previous netlist (`f43025bef62a…`) byte-for-byte; with the pin at `0.10.10`, refused first |
| `0.10.10` (pinned) | reproduces byte-for-byte; with the previous netlist put back it fails: `differ: byte 2893, line 92` |

Tool gap history: the blackbox-only macro declaration was
[2AMLogic/klayout-tools#5612](https://github.com/2AMLogic/klayout-tools/issues/5612)
(closed), tracked here as
[#54](https://github.com/2AMLogic/gf180-riscv-soc/issues/54).

**Tie cells.** The pin moved from `0.10.0` to `0.10.10` in #215 because
`0.10.10` carries [klayout-tools#9251](https://github.com/2AMLogic/klayout-tools/pull/9251),
which runs `clean` after `hilomap`; `0.10.0` left tie cells that drive no
load in the netlist. The record of the change is
[`records/20261224T102600Z-bac8104/`](records/20261224T102600Z-bac8104/README.md):

| | `0.10.0` | `0.10.10` |
|---|---|---|
| Instances in the file, 40 modules | 23 920 | 18 842 |
| `tiel`, in the file | 6 118 | 1 114 |
| `tieh`, in the file | 85 | 11 |
| Flattened instances (`instance_counts_by_type`) | 27 797 | 22 327 |
| `tiel`, flattened | 7 254 | 1 858 |
| `tieh`, flattened | 85 | 11 |
| After `flatten` and `opt_clean -purge` | 20 962 | 20 962 |

Every other cell type has the same count in both, under all three counts.
`synth/compare_netlists.py` flattens both netlists, drops the cells whose
output reaches nothing, and compares the two cell graphs: they are identical,
20 962 cells and 21 221 net bits, the same types and the same connections.
The regeneration changed nothing but the tie cells that drive no load. After
the clean, 546 `tiel` and 9 `tieh` remain in both. The check is structural and
takes the cells by type; it is not an equivalence proof against the RTL.

Probe record of what `klt` 0.9.1 did with the *earlier* request (one that
declared the array-core LEF, since dropped): [`probes/klt-0.9.1.md`](probes/klt-0.9.1.md).
It is history, not a description of the committed request.

## What the netlist is, and is not

- **Mapping corner, not signoff.** Mapped against `ss_125C_3v00` with a 40 ns
  target (`spec/soc.md`: 25 MHz). `klt synthesize` reports no timing for this
  design (`sta` is null); no Fmax and no area figure from here is a signoff
  number. The area `klt` reports excludes the macros.
- **Interim macro declaration** (`spec/macro-views-interim-decision.md`).
  The request declares the macro by its blackbox only
  (`rtl/sram_256x32_blackbox.v`, unratified, `gf180-sram#197`) and passes no
  LEF. The 322-pin array-core LEF, `MACRO sram_256x32_array`, is not used by
  the request, and no pin-level claim comes from it. The response reports
  `macro_instance_count` 8 (`sram_256x32`, 4 per side), with `macros[].lib`
  null (no Liberty view of the macro exists; its excluded area is one of the
  warnings it carries).
  Synthesized alone on the pinned `klt` (measured on `0.10.0` and again on
  `0.10.10`, 2026-12-24), the wrapper (`soc_sram_i` with `USE_PORT1=0`,
  `AW=10`) holds 4 `sram_256x32` (`macro_instance_count` 4) and infers no
  latch.
  Downstream place-and-route must not take this declaration as the macro's
  LEF. Nothing under `synth/` fetches or uses the array LEF.
- **Clock gate is a stand-in.** The stamped `cve2_clock_gate` (a latch klt
  never maps) is replaced at synthesis by `cve2_clock_gate_icg.v`, one
  `icgtp_2` cell ([`spec/clock-gate-decision.md`](../spec/clock-gate-decision.md)).
  The request sets `structural.expected_latches` to 0; the netlist holds only
  library cells and `sram_256x32`. The stamped RTL is untouched;
  `prepare_inputs.sh`, which `regen.sh` runs, strips the module from the
  converted core into `build/synth/`. CTS and STA of the gate are open (#23).
- **What has run on this netlist.** The boot firmware, at zero delay, through
  this netlist's `icgtp_2` and its generated boot ROM:
  [`../verification/records/soc-gate-gf180/20261224T102118Z-bac8104/`](../verification/records/soc-gate-gf180/20261224T102118Z-bac8104/README.md)
  (`make -C verification soc-gate-gf180`, with its planted-fault control; the
  same bench passed on the `0.10.0` netlist,
  [`20261222T143354Z-14bda56`](../verification/records/soc-gate-gf180/20261222T143354Z-14bda56/README.md)).
  It is one firmware test, with the function of the mapped cells and none of
  their timing; it shows the core clock held off after reset through the gate
  and released, and not a sleep and wake, because the image never sleeps the
  core. The origin's other tests have not been rerun on this netlist, and no
  equivalence between the netlist and the RTL is claimed.
- **No layout of this netlist yet.** The committed route and its LVS and
  supply ERC reports were made from the `0.10.0` netlist and are stale
  against this one ([`../layout/README.md`](../layout/README.md);
  `netlist_staleness` in `../layout/out/stage-evidence.json`).
- **Boot ROM.** `boot_rom.sv` is stamped and cannot be read by the Yosys front
  end ( `$readmemh`, plusargs), so the generated `build/synth/boot_rom_const.v`
  replaces it for synthesis:
  same module name and ports, the image from `firmware/boot/boot_rom.hex`,
  checked equal to the original over all 1024 addresses in simulation, and
  checked again on the `e0a4e18` stamp (2026-12-10).
- **`latch_inferred` warnings, no latch in the netlist.** With the `e0a4e18`
  stamp the response carries six `latch_inferred` warnings (15 in all). Each
  is raised by Yosys `proc_dlatch` for the loop variable `b` of `timer`'s
  `merge` function at its two `always_comb` call sites, after sv2v inlines
  the function. None reaches the netlist: `structural.latches` is 0 and no
  latch cell is instantiated, so `expected_latches` 0 still holds.
