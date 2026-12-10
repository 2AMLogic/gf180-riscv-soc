# Decision record: stamped integration RTL, boot firmware and CVE2 scripts

**Status**: Decided, 2026-10-27
**Resolves**: part (b) of #20 (T1 item 1 of #4), via #33

## Decision

The `sky130-riscv-soc` edge is re-pinned to `700b74596f52eccf867f91b30f09d963f4cb9de7`
(origin `main`, 2026-10-27). `git merge-base --is-ancestor befb9d8 700b745` holds in
the origin, so the pin contains the row-8a fix (origin PR #58).

Stamped at that commit, unmodified, entries in `reuse.lock.json` `stamped`:

- `rtl/common/`: `soc_top.sv`, `soc_fabric.sv`, `obi_xbar.sv`, `obi_err_resp.sv`,
  `rst_sync.sv`, `boot_rom.sv`, `boot_rom.hex` (origin `rtl/<same name>`).
- `firmware/boot/`: `boot.S`, `boot_rom.hex`, `build.sh`, `link.ld`. The two
  `boot_rom.hex` files differ at the origin and are stamped separately.
- `scripts/fetch-cve2.sh`, `scripts/convert-cve2.sh`.

CVE2 is fetched, not stamped: the `openhwgroup/cve2` entry of the origin's
`imports` (commit `d7f21568…`, 32 files with sha256) is copied into `imports`.
The origin's sky130 macro and OpenRAM imports are not.

Not stamped: `soc_sram_i.sv`, `soc_sram_d.sv`, `soc_sram_i_1rw.sv` (the SRAM
seam, part c), `rtl/README.md`, the origin `setup-env.sh`, the origin harness
changes after `0bd1c151…` (`verification/Makefile`, smoke test, `check_soc_rows.py`,
`test_fetch_cve2.sh`; testbench stamping is #22).

## Divergence

`verification/tools/lint_rtl.sh` is **no longer stamped**; it is a local variant,
as `scripts/setup-env.sh` is. Reasons, both layout/seam: the origin script
assumes a flat `rtl/` (it skips `rtl/soc_top.sv` by path) while the stamped RTL
is under `rtl/common/`; and the stamped `soc_fabric.sv` instantiates
`soc_sram_i`/`soc_sram_d`, which do not exist here until part c, so Verilator
fails with MODMISSING. The local script skips `soc_fabric.sv` and `soc_top.sv`
with a printed notice while no `soc_sram_d` module is defined, and `soc_top.sv`
while the converted core is absent. `LINT_REQUIRE_SRAM=1` and `LINT_REQUIRE_CORE=1`
make either skip a failure. The origin's alternate-fabric elaboration
(`ISRAM_1RW=1`) is dropped for now. Until part c lands, `soc_fabric`/`soc_top`
are therefore **not lint-checked here**; part c should set `LINT_REQUIRE_SRAM=1` in CI.

**Superseded** (2026-11, #51 / PR #52): part c's lint prescription landed.
`verification/tools/lint_rtl.sh` now lints `soc_fabric.sv` unconditionally — the
`soc_sram_d`-presence guard and the `LINT_REQUIRE_SRAM` knob were both removed,
which is stronger than the `LINT_REQUIRE_SRAM=1` prescribed above, and that knob
name no longer refers to anything in the tree. The script also lints the tops at
the gf180 target configuration `ISRAM_1RW=1` (`lint_rtl.sh:35` and its header,
lines 9-11; `rtl/README.md:19-20` agrees), so the "alternate-fabric elaboration
(`ISRAM_1RW=1`) is dropped for now" note above no longer holds either.
`LINT_REQUIRE_CORE` is unchanged and still live (`lint_rtl.sh:18`, `:41`). The
`PIN_SV2V` paragraph below is unaffected by this change and still accurate.

`scripts/setup-env.sh` gains `PIN_SV2V="v0.0.13"` (the origin's pin); `--check`
did not test for sv2v when this record was written. **Superseded**: `--check`
now runs `check_sv2v` (compares `sv2v --version` to `PIN_SV2V`), so all five
declared pins are verified and `echo "environment matches the pins"` is no
longer wider than its evidence. The deferral closed on this record's own terms
rather than being reversed: `synth/regen.sh` now requires `sv2v` on `PATH` and
compares the netlist it produces byte-for-byte, which it did not do when the
pin landed unchecked.

**Superseded** (2026-11, #65 / PR #76): the `**Superseded** (2026-11, #51 /
PR #52)` note's claim that "`LINT_REQUIRE_CORE` is unchanged and still live
(`lint_rtl.sh:18`, `:41`)" no longer holds — #65 / PR #76 deleted the knob and
the `soc_top.sv` skip it gated outright. `lint_rtl.sh` (now 42 lines, with no
`LINT_REQUIRE_*` reference anywhere in it) lints every `.v`/`.sv` source under
`rtl/`, and a missing converted core is a hard failure (`lint_rtl.sh:29-31`
exits 1), so a passing lint always includes `soc_top.sv`. The CI `lint` job
fetches and converts the core in-job (`verification.yml`, lint-job step "Fetch
and convert the CVE2 core"), making lint coverage 9 of 9 tracked RTL sources.
Nothing in this record's original text is reopened by that change.

**Re-pinned** (2026-12-10, #178): the edge is now
`e0a4e189e3d26ce9c7d640c071e139653820e2ab` (origin `main`, 2026-11-15), for
the UART, GPIO and timer peripherals and the `ISRAM_1RW=1` fabric of row 8a.
Stamped at that commit, unmodified:

- `rtl/common/`: `soc_top.sv`, `soc_fabric.sv`, `obi_xbar.sv`, `rst_sync.sv`,
  `boot_rom.sv`, `uart.sv`, `gpio.sv`, `timer.sv` (origin `rtl/<same name>`).
  `obi_err_resp.sv` and `boot_rom.hex` are no longer stamped: at this commit
  the crossbar and the fabric answer errors themselves, and the boot image is
  `firmware/boot/boot_rom.hex`, which `boot_rom.sv` takes from `INIT_FILE` or
  `+rom_hex=<path>`.
- `firmware/boot/`: `boot.S`, `boot_rom.hex`, `build.sh`, `link.ld`, with
  `firmware/build-image.sh`, which `build.sh` now exec's.
- `scripts/fetch-cve2.sh`, `scripts/convert-cve2.sh`, with
  `scripts/fetch-import.sh`, which `fetch-cve2.sh` now exec's.

The harness files keep `origin_commit` `0bd1c151…` (testbench stamping is
#22). The CVE2 import is unchanged. At this pin the origin has one wrapper,
`soc_sram_i(AW, USE_PORT1)`, and no `soc_sram_d` or `soc_sram_i_1rw`, so the
local seam is `rtl/soc_sram_i.sv` on that interface, with `rtl/soc_sram_d.sv`
as its macro array; both stay unstamped, as before. The RISC-V GCC pointer
that [`stamped-harness-decision.md`](stamped-harness-decision.md) records as
unresolved here now sits in `firmware/build-image.sh`; it stays unresolved, as
that record decides.

**Superseded** (2026-12-10, #22): "The harness files keep `origin_commit`
`0bd1c151…`" no longer holds. The harness is stamped at `e0a4e18` as well,
including `verification/Makefile`, and the smoke test is removed;
`check_soc_rows.py` and `test_fetch_cve2.sh` are still not stamped. The
origin's `rtl/soc_sram_i.sv` is stamped as
`verification/models/soc_sram_i_behavioural.sv`, the behavioural wrapper its
benches read; `rtl/soc_sram_i.sv` and `rtl/soc_sram_d.sv` stay local, as
before. See [`testbench-stamping-decision.md`](testbench-stamping-decision.md).

**Superseded** (2026-12-10, #22): `scripts/fetch-import.sh` is no longer
stamped. It is a local variant, the origin's file at `92cc92e` with two
download guards restored and a digest loop in place of `hashlib.file_digest`,
as `verification/tools/lint_rtl.sh` above is local;
[`archtest-decision.md`](archtest-decision.md) gives the reason.

## Evidence

`scripts/fetch-cve2.sh` verified all 32 files and is idempotent (run twice).
`scripts/convert-cve2.sh` with sv2v v0.0.13 elaborates `cve2_top` in Icarus and
produced the same `cve2_top.v` on two runs (sha256 `f2a58b07…`). This is a
conversion/elaboration check, not a functional result.
