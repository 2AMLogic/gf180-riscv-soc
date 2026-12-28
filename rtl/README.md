# rtl

`common/` is the stamped integration RTL (see `../spec/rtl-stamping-decision.md`);
do not edit it. The files directly under `rtl/` are local, gf180-specific, and
are the SRAM seam that the origin leaves per-PDK.

| File | Role |
|---|---|
| `soc_sram_i.sv` | `soc_sram_i(AW, USE_PORT1)`, the wrapper the stamped fabric instantiates for both SRAMs. `USE_PORT1=0`, which the fabric selects at `ISRAM_1RW=1` for the instruction SRAM and the data SRAM, is the single-port array; `USE_PORT1=1`, the origin's 1rw1r shape, errors on elaboration because the macro has one port (`spec/row-8a-instruction-sram-decision.md`) |
| `soc_sram_d.sv` | the single-port macro array behind `soc_sram_i`: 2**(AW-8) `sram_256x32` macros (default AW=10, 4 KB), `addr[7:0]` to the macro, `addr[AW-1:8]` selects one through `CEN` |
| `sram_256x32_blackbox.v` | hand-written `(* blackbox *)` declaration of the macro, for lint and `klt synthesize` |

**INTERIM.** The macro pin list, polarity and read latency are the ones in
`gf180-sram` `spec/macro-interface-decision.md`, which is proposed, not
ratified (`gf180-sram#197`). Everything that depends on them is marked
PROVISIONAL, and the wrappers are governed by
`../spec/macro-views-interim-decision.md`. There is no behavioural model of the
macro here (CLAUDE.md), so these wrappers do not simulate on their own; the
SoC must be built with `ISRAM_1RW=1` and 1024-word sides (`ISRAM_AW=DSRAM_AW=10`),
and `verification/tools/lint_rtl.sh` lints at that configuration.

**Amended** (2026-12-10, #22): `gf180-sram` ships a behavioural Verilog model
of the macro at the pinned commit (`views/sram_256x32.v`, functional only), so
the wrappers simulate with that model in place of the blackbox:
`make -C verification seam` runs the origin's fabric and UART benches over
them (`spec/testbench-stamping-decision.md`), and firmware that reads and
writes the D-SRAM through the core (`seam-fw`, `verification/README.md`). Nothing above changes: the pin
list, polarity and read latency stay PROVISIONAL, and the model carries no
timing.
