# synth

Gate-level netlist of `soc_top` against `gf180mcu_fd_sc_mcu7t5v0` with the
`gf180-sram` macro left as a black box.

| File | Role |
|---|---|
| `soc_top.request.json` | `klt synthesize` request: `soc_top` at `ISRAM_1RW=1`, `ISRAM_AW=DSRAM_AW=10`, library `gf180mcu_fd_sc_mcu7t5v0`, PDK `gf180mcuD` |
| `soc_top_synth.v` | the netlist (generated, committed) |
| `cve2_clock_gate_icg.v` | synthesis-time stand-in for `cve2_clock_gate` (one `icgtp_2`) |
| `gen_boot_rom.py` | generates the boot ROM constants to `build/synth/boot_rom_const.v` (untracked) from `firmware/boot/boot_rom.hex` |
| `regen.sh` | regenerates the netlist; `--check` fails if it differs byte-for-byte |

Run `synth/regen.sh --check` to reproduce. It needs `klt`, `yosys` and `sv2v`
(the pinned v0.0.13) on `PATH`; it installs nothing.

**The gate currently cannot pass on any installable `klt`.** The CI pin
(`0.8.0`) predates the request schema (`macros`, `sv_frontend` are unknown
fields), and every release that parses it (`0.9.0`, `0.9.1`) rejects the
interim macro declaration at request validation: the blackbox module
`sram_256x32` does not match the macro cell `sram_256x32_array` from the LEF.
`regen.sh` names this break when it hits it. Byte-for-byte netlist
reproducibility is therefore currently undemonstrable, and the gate waits on a
blackbox-only macro declaration in `klt` —
[2AMLogic/klayout-tools#5612](https://github.com/2AMLogic/klayout-tools/issues/5612),
tracked here as [#54](https://github.com/2AMLogic/gf180-riscv-soc/issues/54).

Probe record of what `klt` 0.9.1 does with this request: [`probes/klt-0.9.1.md`](probes/klt-0.9.1.md).

## What the netlist is, and is not

- **Mapping corner, not signoff.** Mapped against `ss_125C_3v00` with a 40 ns
  target (`spec/soc.md`: 25 MHz). `klt synthesize` reports no timing for this
  design (`sta` is null); no Fmax and no area figure from here is a signoff
  number. The area `klt` reports excludes the macros.
- **Interim macro declaration** (`spec/macro-views-interim-decision.md`).
  `klt synthesize` requires a LEF for each macro. The only LEF at the pinned
  `gf180-sram` commit is the 322-pin array core, `MACRO sram_256x32_array`;
  it is fetched at that commit, hash-checked, and used only to satisfy the
  field. No pin-level claim comes from it. The instantiated cell is
  `sram_256x32`, whose pins come from `rtl/sram_256x32_blackbox.v` (unratified,
  `gf180-sram#197`). Because the two names differ, the response's
  `macro_instance_count` is 0 although the netlist holds 8 `sram_256x32`
  instances (4 per side); count them in `instance_counts_by_type`. Downstream
  place-and-route must not take this declaration as the macro's LEF. Tool gap:
  [2AMLogic/klayout-tools#5612](https://github.com/2AMLogic/klayout-tools/issues/5612)
  (blackbox-only macro declaration; [klayout-tools#4459](https://github.com/2AMLogic/klayout-tools/issues/4459) was
  resolved by rejecting the name mismatch, closing the request itself).
- **Clock gate is a stand-in.** The stamped `cve2_clock_gate` (a latch klt
  never maps) is replaced at synthesis by `cve2_clock_gate_icg.v`, one
  `icgtp_2` cell ([`spec/clock-gate-decision.md`](../spec/clock-gate-decision.md)).
  The request sets `structural.expected_latches` to 0; the netlist holds only
  library cells and `sram_256x32`. The stamped RTL is untouched; `regen.sh`
  strips the module from the converted core into `build/synth/`. CTS and STA
  of the gate are open (#23), and the origin's tests have not been rerun on
  this netlist.
- **Boot ROM.** `boot_rom.sv` is stamped and cannot be read by the Yosys front
  end ( `$readmemh`, plusargs), so the generated `build/synth/boot_rom_const.v`
  replaces it for synthesis:
  same module name and ports, the image from `firmware/boot/boot_rom.hex`,
  checked equal to the original over all 1024 addresses in simulation.
