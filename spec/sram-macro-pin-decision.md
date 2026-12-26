# Decision record: the `gf180-sram` pin past the sense-latch fix

**Status**: Decided, 2026-12-25. The pin and the LEF digest below are
superseded by [`sram-macro-pin-antenna-decision.md`](sram-macro-pin-antenna-decision.md)
(2026-12-26, #221): the `gf180-sram` edge is at `78d1e25` and the LEF carries
pin antenna data. The macro size and decisions 2 to 4 are not.
**Supersedes**: the pin and the macro size stated in
[`macro-layout-views-decision.md`](macro-layout-views-decision.md) (2026-12-10).
Decisions 1 to 3 of that record and its "What stays in force" are unchanged.
**Resolves**: the pin move and the floorplan recheck of #218

## What changed upstream

The pin moves from `4f336bf83c19ea3e927da18601be46c8791a8837` to
`eafc1c96a6de508fcfc20ead761a3a61a7c0ea8c`, the `gf180-sram` main of
2026-12-24. It contains both fixes the layout was waiting for:

| Change | Commits | What it means here |
| --- | --- | --- |
| Side-edge well margin ([gf180-sram#867](https://github.com/2AMLogic/gf180-sram/issues/867)) | `0f512ee5` | The macro is wider: LEF `SIZE` 676.53 × 611.625 µm (was 669.33 × 611.625 µm) |
| Sense-latch pull-up gating ([gf180-sram#869](https://github.com/2AMLogic/gf180-sram/issues/869)) | `70515821`, merge `219b7cee` (PR #938) | Before the fix the macro netlist read a stored 0 as 1 at the layout-derived bit-line load, in all 27 corners |

`0f512ee5`, `70515821` and `219b7cee` are all ancestors of `eafc1c9`; none is
an ancestor of `4f336bf`.

The macro-level views this SoC places, at the new pin:

| View | Path | sha256 |
| --- | --- | --- |
| LEF | `views/sram_256x32.lef` | `310bbe855e7a0e55b5f7e93e7094b0dd34b208f64abbfdc3133934118e71ec70` |
| GDS | `layout/macro/sram_256x32.gds` | `ac091fa9c7211ec88c437dda35237fb6898ee71948b0f85f221e1a5c4a27c5fe` |

What the wider macro changes in the LEF, read from the two files:

- **Pins.** The same 109 pins. Every signal pin (107, on Metal2) moves
  +3.60 µm in x and not in y; `VDD` and `VSS` (Metal3, along the top edge)
  keep their left edge and stretch 7.20 µm to the new right edge. The pin
  order of the `.subckt` is unchanged.
- **Obstructions.** Metal1, Metal2 and Metal3 only, as before. Metal4 and
  Metal5 stay free above the macro, so the power straps cross it as before.

Two views this repo reads do **not** change:

- `views/sram_256x32.v`, the behavioural model the benches and the gate-level
  run simulate, has the same sha256 `6c848fb3…` at both commits. The
  verification records that name the old commit keep it as provenance.
- `spec/sram.md`'s ratified interface, which this SoC consumes, is untouched.

## Decision

1. **The pin.** The `gf180-sram` edge and the fetched `2AMLogic/gf180-sram`
   import in [`reuse.lock.json`](../reuse.lock.json) are both at
   `eafc1c96a6de508fcfc20ead761a3a61a7c0ea8c`.
   [`layout/macro-views.lock.json`](../layout/macro-views.lock.json) takes its
   commit from that edge and records the two digests above.
2. **Macro size.** 676.53 × 611.625 µm. Every number in this repo that
   describes the placed macro uses it.
3. **Floorplan.** The four macro columns keep their x origins, 60.0, 776.8,
   1493.6 and 2210.4 µm, on the 716.8 µm pitch (16 Metal4 strap pitches of
   44.8 µm). At the new width the last macro ends at 2886.93 µm, 43.07 µm
   inside the 2930 µm core edge; the first starts 50.00 µm inside the left
   one. The gap between adjacent macros falls from 47.47 µm to 40.27 µm and
   still holds the VDD/VSS strap pair that sits in it (747.04 to 756.56 µm in
   the first gap: 10.51 µm clear of the left macro, 20.24 µm of the right,
   outside both 2 µm halos). Fifteen straps cross each macro's supply pins,
   as before. That is arithmetic on the request and the LEF; the supply grid
   itself is checked on the floorplan checkpoint by
   `layout/check_macro_grid.tcl`, which `layout/run_pnr.sh` runs on every
   route, and the result is recorded in [`layout/README.md`](../layout/README.md).
4. **No way back.** A check that fails at this pin is committed as failing,
   with what must change. The old pin is not restored to obtain a pass.

## Consequences

- **A route of the old pin is a route of a macro that misreads its stored
  0.** `layout/out/` was such a route, and also of the previous netlist
  (`netlist_staleness` in `layout/out/stage-evidence.json`). It is replaced
  by a route of the current netlist at this pin (#218); the earlier run
  records stay in `stage-evidence.json`.
- **The LVS pin-order source** (`design/netlist/sram_256x32.spice`) is taken
  at the new commit, as before from the `reuse.lock.json` pin. Its
  `.subckt` line is identical to the old one's, so the compare is unchanged.
- **Timing is not affected.** No macro Liberty is read at either pin, so
  every layout timing figure is still "logic only, macro paths
  unconstrained" and not a signoff Fmax (#27).

`gf180-sram` main has since moved past `eafc1c9` (to `7fbc7a34` on
2026-12-25); the 51 commits in between touch no design file, and the four
views above have the same git blob ids at both. Moving to that commit later
is a pin bump with nothing to re-route.
