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

**The gate does not pass on the pinned `klt`.** The CI pin (`0.8.0`) predates
the request schema (`macros`, `sv_frontend` are unknown fields), so
`regen.sh --check` cannot run on it. The committed netlist was produced by
`klt 0.10.1.dev1532+g8aabbacf11c3`, a development build, which accepts the
request as committed: the macro is declared by its blackbox only, with no LEF.
That is the one build on which the byte-for-byte reproduction is demonstrated
(`netlist_sha256` in its response equals `sha256sum soc_top_synth.v`). `0.9.x`
has not been tested against this request, and no installable release is known
to carry the build above, so reproducibility on a released `klt` is not
demonstrated. `regen.sh` names the break when it hits it. Tool gap history:
[2AMLogic/klayout-tools#5612](https://github.com/2AMLogic/klayout-tools/issues/5612),
tracked here as [#54](https://github.com/2AMLogic/gf180-riscv-soc/issues/54).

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
  null (no Liberty view of the macro exists; that is the warning it carries).
  Downstream place-and-route must not take this declaration as the macro's
  LEF. `regen.sh` still fetches and hash-checks the array LEF; that is removed
  with #34.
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
