# Decision record: the `gf180-sram` pin past the pin antenna data

**Status**: Decided, 2026-12-26
**Supersedes**: only the pin and the LEF digest of
[`sram-macro-pin-decision.md`](sram-macro-pin-decision.md) (2026-12-25).
Its decisions 2 to 4, its macro size and its "No way back" are unchanged.
**Resolves**: the pin move of #221

## What changed upstream

The pin moves from `eafc1c96a6de508fcfc20ead761a3a61a7c0ea8c` to
`78d1e25515620c9ecfd3c37fdf2df8c3eff56c40`, the merge commit of
[PR 2AMLogic/gf180-sram#1065](https://github.com/2AMLogic/gf180-sram/pull/1065)
(2026-12-26), which closes
[gf180-sram#1059](https://github.com/2AMLogic/gf180-sram/issues/1059). That PR
adds pin antenna data to the macro-level LEF, `views/sram_256x32.lef`.

The macro-level views this SoC places, at the new pin:

| View | Path | sha256 | Changed |
| --- | --- | --- | --- |
| LEF | `views/sram_256x32.lef` | `385e99f2590df8370b7ccbc9a1f7bcc7e2f0659329f8def7f36660c6e8a38787` | yes (was `310bbe85…`) |
| GDS | `layout/macro/sram_256x32.gds` | `ac091fa9c7211ec88c437dda35237fb6898ee71948b0f85f221e1a5c4a27c5fe` | no |

Read from the two LEF files at `eafc1c9` and `78d1e25`:

- **Only antenna lines were added.** The new file has 139 lines more than the
  old one, every one of them `ANTENNAGATEAREA 0.4200 ;` or
  `ANTENNADIFFAREA 1.0350 ;`. No other line differs.
- **Where they sit.** Of the 107 signal pins, `Q[0]` to `Q[31]` carry both a
  gate area (0.4200 µm²) and a diffusion area (1.0350 µm²), `CLK` carries a
  gate area and no diffusion area, and the other 74 (address, chip enable,
  write enable and byte-mask pins) carry a diffusion area only. `VDD` and
  `VSS` carry none.
- **Nothing that placement reads moved.** `SIZE` is still 676.53 × 611.625 µm,
  the pins keep their geometry and the obstructions are the same.

Two views this repo reads do **not** change:

- `views/sram_256x32.v`, the behavioural model the benches and the gate-level
  run simulate, has the same sha256 `6c848fb3…` at both commits, so the
  fetched import's digest in `reuse.lock.json` is unchanged.
- `design/netlist/sram_256x32.spice`, the LVS pin-order source, has the same
  sha256 `3229b739…` at both commits, so the compare is unchanged.

`gf180-sram` main has since moved past `78d1e25` (to `01efd8ea` on
2026-12-26). The 10 commits in between touch `views/antenna.py` (a
measurement script) and nothing else under `views/` or `layout/`; the four
views above have the same digests at both commits.

## Decision

1. **The pin.** The `gf180-sram` edge and the fetched `2AMLogic/gf180-sram`
   import in [`reuse.lock.json`](../reuse.lock.json) are both at
   `78d1e25515620c9ecfd3c37fdf2df8c3eff56c40`.
   [`layout/macro-views.lock.json`](../layout/macro-views.lock.json) takes its
   commit from that edge and records the two digests above.
2. **Everything else stays.** The macro size, the floorplan and the "No way
   back" rule of the 2026-12-25 record hold as written. No antenna limit is
   changed in this repo; the data is the macro owner's statement of what sits
   behind each pin, in the units the router's check already reads.

## Consequences

- **The router's antenna check sees the macro's pins.** The tech LEF credits
  diffusion at 15 and the PDK deck credits thin-oxide diffusion at 2, so a
  route accepted by the router can still be rejected by the deck. With the old
  LEF the router saw neither the gate behind `CLK` nor the diffusion behind the
  other pins; now it does. The route has to be made again and graded by the
  router, `klt erc` and the deck on the new stream (#221); the previous stream
  and its grading stay in [`layout/out/stage-evidence.json`](../layout/out/stage-evidence.json)
  and at commit `a037b3f`.
- **The LEF does not replace the deck.** It accounts for the macro's own pin
  gates and diffusion, not for metal drawn inside the macro. The antenna check
  on the merged GDS stays the check of record.
- **Timing is not affected.** No macro Liberty is read at either pin.
