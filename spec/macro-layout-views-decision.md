# Decision record: macro-level views for layout, retiring the interim LEF handling

**Status**: Decided, 2026-12-10. The pin and the macro size below are
superseded by [`sram-macro-pin-decision.md`](sram-macro-pin-decision.md)
(2026-12-25, #218): the `gf180-sram` edge is at `eafc1c9` and the macro is
676.53 × 611.625 µm. The three decisions and "What stays in force" are not.
**Supersedes**: the LEF half of [`macro-views-interim-decision.md`](macro-views-interim-decision.md)
**Resolves**: the pin and views prerequisite of #23

## What changed

`gf180-sram` ships the macro-level LEF (`views/sram_256x32.lef`, `MACRO
sram_256x32`, `CLASS BLOCK`, 669.33 × 611.625 µm, 109 pins) and the macro GDS
(`layout/macro/sram_256x32.gds`), closing the LEF part of `gf180-sram#197`.
The `gf180-sram` edge in `reuse.lock.json` moves from `d0bacc0` to
`4f336bf83c19ea3e927da18601be46c8791a8837`; the sha256 of each view used is
in `layout/macro-views.lock.json`.

## Decision

1. The layout flow places the 8 macros from the macro-level LEF and merges the
   macro GDS. The array-core LEF is not used for layout.
2. Floorplan experiments no longer need the "placeholder bounding box" clause.
3. `rtl/sram_256x32_blackbox.v` is still the hand-written, unratified
   declaration used by `klt synthesize` (`synth/soc_top.request.json`). The
   LEF now exists to check it against; doing that and retiring the blackbox is
   not done here.

## What stays in force

- **Liberty**: the macro Liberty views also exist upstream
  (`views/liberty/`) but this record does not adopt them. Until STA reads
  them (#27), every timing figure from a layout run is **"logic only, macro
  paths unconstrained"** and is not a signoff Fmax. Item 2 of the interim
  record stays in force for that reason.
- Nothing is measured; no silicon exists.
