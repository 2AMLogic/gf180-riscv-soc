"""Build Metal2 antenna test layouts from the pinned SRAM and mux GDS cells.

python pin_loads.py sram_256x32.gds gf180mcu_fd_sc_mcu7t5v0.gds OUT
"""

import sys
from pathlib import Path

from klayout import db


def pin(cell, layer, name):
    (label,) = (
        shape.text
        for shape in cell.shapes(layer).each()
        if shape.is_text() and shape.text.string == name
    )
    return db.Point(label.x, label.y)


def main():
    sram_gds, cells_gds, out = map(Path, sys.argv[1:])
    layout = db.Layout()
    layout.read(str(sram_gds))
    layout.read(str(cells_gds))
    if layout.dbu != 0.001:
        raise ValueError("expected the pinned GDS units of 1 nm")
    sram = layout.cell("sram_256x32")
    metal1, via1, metal2 = (layout.layer(layer, 0) for layer in (34, 35, 36))
    out.mkdir(parents=True, exist_ok=True)
    for case, master, extra_nm in (
        ("mux4", "mux4_1", 0),
        ("paired", "mux2_1", 0),
        ("sized", "mux2_2", 0),
        ("sized_long", "mux2_2", 250_000),
    ):
        mux = layout.cell("gf180mcu_fd_sc_mcu7t5v0__" + master)
        top = layout.create_cell("pin_load")
        top.insert(db.CellInstArray(sram.cell_index(), db.Trans()))
        # Straight extensions chosen to reproduce the three margin-92 Metal2
        # perimeters with mux4_1. Bank 2 maps to I0 of high_pair, bank 1 to
        # I1 of low_pair. Keep the external metal identical across cell sizes.
        for bit, bank, extension_nm in (
            (4, 2, 19_740),
            (7, 2, 18_840),
            (18, 1, 18_250),
        ):
            q = pin(sram, layout.layer(36, 10), f"Q[{bit}]")
            (port,) = (
                shape.box
                for shape in sram.shapes(metal2).each_touching(db.Box(q, q))
                if shape.is_box() and shape.box.contains(q)
            )
            data_input = bank if master == "mux4_1" else bank % 2
            data = pin(mux, layout.layer(34, 10), f"I{data_input}")
            x, y = q.x, port.bottom - extension_nm - extra_nm
            offset = db.Vector(x - data.x, y - data.y)
            top.insert(db.CellInstArray(mux.cell_index(), db.Trans(offset)))
            # Via1_VV from the technology LEF, extended on Metal2 to Q.
            top.shapes(metal1).insert(db.Box(x - 130, y - 190, x + 130, y + 190))
            top.shapes(via1).insert(db.Box(x - 130, y - 130, x + 130, y + 130))
            top.shapes(metal2).insert(db.Box(x - 140, y - 190, x + 140, q.y))
        options = db.SaveLayoutOptions()
        options.gds2_write_timestamps = False
        top.write(str(out / f"{case}.gds"), options)
        top.delete()


if __name__ == "__main__":
    main()
