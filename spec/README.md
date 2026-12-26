# spec

Ratified spec and decision records for this block.

- [`soc.md`](soc.md) — resolves #3: the ratified target spec. Part A lists
  items inherited from `sky130-riscv-soc` (tracked at the origin, not decided
  here); Part B re-derives what the PDK changes, with the STA corner set and
  its mismatch against `gf180-sram`'s corners.
- [`pdk-pin-decision.md`](pdk-pin-decision.md) — `gf180mcuD` at open_pdks
  `f6eeac7`; a recorded divergence from `gf180-sram`'s current pin.
- [`cell-library-decision.md`](cell-library-decision.md) — 7-track
  `gf180mcu_fd_sc_mcu7t5v0`, 9-track as fallback.
- [`supply-plan-decision.md`](supply-plan-decision.md) — single 3.3 V rail
  shared with the macros; no level shifters inside the block.
- [`sram-instance-plan-decision.md`](sram-instance-plan-decision.md) — 8
  `gf180-sram` macros at target; address and byte-write mapping.
- [`row-8-region-sizes-decision.md`](row-8-region-sizes-decision.md) — 4 KB +
  4 KB regions at the origin's bases; needs an origin change.
- [`row-8a-instruction-sram-decision.md`](row-8a-instruction-sram-decision.md) —
  single-port 1RW instruction SRAM, fixed at the origin; fallback rule.
- [`macro-views-interim-decision.md`](macro-views-interim-decision.md) —
  INTERIM: handling of the missing macro Liberty and macro-level LEF.
- [`macro-layout-views-decision.md`](macro-layout-views-decision.md) — the
  macro-level LEF and GDS are pinned for layout (`gf180-sram` `4f336bf`);
  supersedes the LEF half of the interim record. Its pin and macro size are
  superseded by the next record.
- [`sram-macro-pin-decision.md`](sram-macro-pin-decision.md) — the
  `gf180-sram` pin at `eafc1c9`, past the sense-latch fix (gf180-sram#869)
  and the side-edge well margin (#867); the 676.53 × 611.625 µm macro on the
  unchanged floorplan. Its pin and LEF digest are superseded by the next
  record.
- [`sram-macro-pin-antenna-decision.md`](sram-macro-pin-antenna-decision.md) —
  the `gf180-sram` pin at `78d1e25`, past the pin antenna data
  (gf180-sram#1059): same macro, same floorplan, a LEF that tells the router
  what sits behind each pin.
- [`stamped-harness-decision.md`](stamped-harness-decision.md) — the
  PDK-independent cocotb harness and record linter are adopted unmodified as
  stamped copies; defines the `reuse.lock.json` `stamped` entry schema, and
  keeps `scripts/setup-env.sh` as a local gf180 variant.
- [`rtl-stamping-decision.md`](rtl-stamping-decision.md) — what is stamped
  from `sky130-riscv-soc` `e0a4e18` under `rtl/common/`, `firmware/` and
  `scripts/`, and so may not be edited here; CVE2 is fetched rather than
  stamped, and the SRAM seam is not stamped.
- [`testbench-stamping-decision.md`](testbench-stamping-decision.md) — the
  origin's cocotb suites, its behavioural SRAM wrapper and the firmware images
  stamped from `e0a4e18`; the local runner layer that re-points them at this
  repo, and the two SRAM models the benches run against.
- [`archtest-decision.md`](archtest-decision.md) — the `riscv-arch-test`
  (ACT4) suite at the spec's test pin `9929db1c`, stamped from `92cc92e`; the
  testbench-only 512 KB RAM it runs on, the ACT4 toolchain pins, and
  `scripts/fetch-import.sh` as a local variant.
- [`clock-gate-decision.md`](clock-gate-decision.md) — `cve2_clock_gate` is
  replaced at synthesis by an `icgtp_2` ICG stand-in (operator ruling
  2026-12-09); CTS and STA consequences are open items.

Pins to siblings are in [`../reuse.lock.json`](../reuse.lock.json).

Two machine-readable companions to [`soc.md`](soc.md) carry the T1 item 6
(statistical rows) evidence. Both are hash-pinned by
[`../manifests/gf180-riscv-soc.json`](../manifests/gf180-riscv-soc.json) under
`evidence."6"` and mirrored in the verdict of record
[`../manifests/gf180-riscv-soc.signoff.json`](../manifests/gf180-riscv-soc.signoff.json),
so editing either one means regenerating both manifests in the same change:

- [`soc.rows.json`](soc.rows.json) — the ratified row inventory of `soc.md`
  (14 rows across Parts A and B); the `spec` leg of the item 6
  `not_applicable` verdict.
- [`soc.item6-na-statement.json`](soc.item6-na-statement.json) — per row, why
  a statistical treatment does not apply (`deterministic`, `fixed-choice` or
  `corner-bounded`); the `statement` leg of the same verdict.
