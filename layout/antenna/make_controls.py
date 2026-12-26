#!/usr/bin/env python3
"""Build the antenna controls from the pinned cell library (klt python).

    klt python layout/antenna/make_controls.py <cell library.gds> <out dir>

Writes four small layouts, each one `inv_1` whose input drives nothing but
its own gates, an `endcap` beside it for the well and substrate taps, and,
where named, a Metal1 wire on that input. The inverter's input pin is the only
Metal1 of its gate net: the output pin and both rails sit on diffusion, so the
gate net is unprotected until a diode is placed on it. `inv_1` has 1.102 um^2
of gate (Poly2 over Comp), the `antenna` cell 0.41 um^2 of diode.

  antenna_ctrl_unprotected  a 3 000 um, 0.8 um wide wire: over both limits
  antenna_ctrl_diode        a 640 um wire and one `antenna` cell on the net:
                            under the foundry deck's limit with the diode
                            credit, over klt erc's (it gives no credit)
  antenna_ctrl_thin         a 1 500 um, 0.23 um wide wire: over the deck's
                            perimeter limit, under klt erc's area limit
  antenna_ctrl_no_wire      no wire: under both limits

The wire runs left from the input pin between the two rails, where no other
Metal1 is. It touches no diffusion in any layout but `antenna_ctrl_diode`.
"""
import sys
from pathlib import Path

import klayout.db as db

LIB = "gf180mcu_fd_sc_mcu7t5v0__"
M1 = (34, 0)
# Cell coordinates below are the library's, in nm at its 0.001 um dbu.
RAIL_FREE_Y = (1440, 2250)  # between VSS (top 1160) and VDD (bottom 2530), 0.28 um off each
PIN_I = (710, 1035)  # inv_1 input pin, x range; y 1200..2200


def build(library, wire=None, diode=False):
    ly = db.Layout()
    ly.dbu = 0.001
    ly.read(library)
    for name in ("inv_1", "endcap", "antenna"):
        if not ly.cell(LIB + name):
            sys.exit(f"make_controls: {LIB + name} is not in {library}")
    top = ly.create_cell("antenna_ctrl")
    if diode:
        top.insert(db.CellInstArray(ly.cell(LIB + "antenna").cell_index(), db.Trans(db.Vector(-1120, 0))))
    top.insert(db.CellInstArray(ly.cell(LIB + "inv_1").cell_index(), db.Trans()))
    top.insert(db.CellInstArray(ly.cell(LIB + "endcap").cell_index(), db.Trans(db.Vector(2240, 0))))
    if wire:
        # The library is in nm; the wire is given in um.
        length, width = (int(round(v / ly.dbu)) for v in wire)
        bottom = (RAIL_FREE_Y[0] + RAIL_FREE_Y[1] - width) // 2
        top.shapes(ly.layer(*M1)).insert(
            db.Box(PIN_I[1] - length, bottom, PIN_I[1], bottom + width))
    return ly


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__.strip().splitlines()[0])
    library, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for name, wire, diode in (
        ("unprotected", (3000.0, 0.8), False),
        ("diode", (640.0, 0.8), True),
        ("thin", (1500.0, 0.23), False),
        ("no_wire", None, False),
    ):
        ly = build(library, wire, diode)
        keep = {ly.cell("antenna_ctrl").cell_index(), ly.cell(LIB + "inv_1").cell_index(),
                ly.cell(LIB + "endcap").cell_index()}
        if diode:
            keep.add(ly.cell(LIB + "antenna").cell_index())
        ly.delete_cells([ly.cell(i).cell_index() for i in range(ly.cells()) if ly.cell(i).cell_index() not in keep])
        path = out / f"antenna_ctrl_{name}.gds"
        ly.write(str(path))
        print(path)


if __name__ == "__main__":
    main()
