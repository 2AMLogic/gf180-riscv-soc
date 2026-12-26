#!/usr/bin/env python3
"""Associate antenna findings with nets in the route's GDS and Verilog.

    python name_nets.py <gds> <deck items.json> <klt manifest.json> <route.v> <out.json>

KLayout flattens the stream so touching route segments and via stacks join
across cell boundaries. The PDK evaluates connectivity up to each rule's
layer, while this extraction includes the full stack. A deck candidate needs
a marker on the flagged conductor and matching perimeter before its pin name
can support an association. klt candidates must match the gate area, label
set and every reported conductor area.
"""
import json
import math
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from klayout import db

LAYERS = {
    "Poly2": (30, 0), "Contact": (33, 0), "Metal1": (34, 0), "Via1": (35, 0),
    "Metal2": (36, 0), "Via2": (38, 0), "Metal3": (42, 0), "Via3": (40, 0),
    "Metal4": (46, 0), "Via4": (41, 0), "Metal5": (81, 0),
}
LABELS = {"Metal1": (34, 10), "Metal2": (36, 10), "Metal3": (42, 10),
          "Metal4": (46, 10), "Metal5": (81, 10)}
# Pinned gf180mcuD deck, 11K top metal. Remaining categories are still counted.
METALS = {
    2: ("Metal1", 0.54), 3: ("Metal2", 0.54), 4: ("Metal3", 0.54),
    5: ("Metal4", 0.54), 6: ("Metal5", 1.19),
}
INSTANCE_NAME_PROPERTY = 1
KLT_AREA_TOLERANCE_UM2 = 0.02
SRAM_BUS_WIDTH = {"A": 8, "D": 32, "Q": 32, "WEN": 32}


def clean(name):
    return re.sub(r"\s*\[", "[", name.strip().lstrip("\\").strip())


def verilog_nets(text):
    """`instance` -> {pin: net} of a gate-level Verilog netlist. A bus pin
    maps to the list of its bits, in order."""
    nets = {}
    for match in re.finditer(r"^\s*\w+\s+(\\\S+|\w+)\s*\(", text, re.MULTILINE):
        depth, i = 1, match.end()
        while depth and i < len(text):
            depth += (text[i] == "(") - (text[i] == ")")
            i += 1
        body = text[match.end():i - 1]
        pins = {}
        for pin in re.finditer(r"\.(\w+)\s*\(", body):
            j, level = pin.end(), 1
            while level:
                level += (body[j] == "(") - (body[j] == ")")
                j += 1
            names = [clean(n) for n in body[pin.end():j - 1].strip("{} \n").split(",")]
            pins[pin.group(1)] = names[0] if len(names) == 1 else names
        nets[clean(match.group(1))] = pins
    return nets


def pin_net(pins, cell, label):
    # The pinned SRAM declares [width-1:0]. Verilog connects concatenation
    # elements from the most significant bit to the least significant bit.
    if cell == "sram_256x32" and (bit := re.fullmatch(r"(\w+)\[(\d+)\]", label)):
        port, index = bit[1], int(bit[2])
        width = SRAM_BUS_WIDTH.get(port)
        values = pins.get(port)
        if width is not None and isinstance(values, list) and len(values) == width and index < width:
            return values[width - 1 - index]
        return None
    value = pins.get(label)
    return value if isinstance(value, str) and value else None


def extract_connectivity(flat, cell, layers, label_layers):
    extraction = db.LayoutToNetlist(db.RecursiveShapeIterator(flat, cell, []))
    conductors = {name: extraction.make_layer(index, name) for name, index in layers.items()}
    for conductor in conductors.values():
        extraction.connect(conductor)
    for lower, upper in zip(LAYERS, list(LAYERS)[1:]):
        if lower in conductors and upper in conductors:
            extraction.connect(conductors[lower], conductors[upper])
    texts = {name: extraction.make_text_layer(index, name + "_label")
             for name, index in label_layers.items()}
    for name, labels in texts.items():
        extraction.connect(conductors[name], labels)
    extraction.extract_netlist()
    return extraction, conductors


def interior_point(polygon):
    for trapezoid in polygon.decompose_trapezoids(db.Polygon.TD_htrapezoids):
        # The mean of a trapezoid's vertices lies inside it.
        vertices = list(trapezoid.each_point())
        return db.Point(round(sum(p.x for p in vertices) / len(vertices)),
                        round(sum(p.y for p in vertices) / len(vertices)))
    return None


def marker_polygon(rings, dbu):
    converted = [[db.Point(round(x / dbu), round(y / dbu)) for x, y in ring] for ring in rings]
    polygon = db.Polygon(converted[0])
    for hole in converted[1:]:
        polygon.insert_hole(hole)
    return polygon


def position_key(layer, text):
    return layer, text.x, text.y, text.string


@dataclass(frozen=True)
class Pin:
    instance: str
    cell: str
    label: str


def pin_positions(top, label_layers):
    """Index actual top-level port and instance label positions using GDS transforms."""
    @lru_cache
    def labels(cell_index):
        cell = top.layout().cell(cell_index)
        return [(layer, shape.text) for layer, index in label_layers.items()
                for shape in cell.shapes(index).each() if shape.is_text()]

    pins = defaultdict(set)
    for inst in top.each_inst():
        name = inst.property(INSTANCE_NAME_PROPERTY)
        if not name:
            continue
        for trans in inst.cell_inst.each_cplx_trans():
            for layer, text in labels(inst.cell_index):
                pins[position_key(layer, text.transformed(trans))].add(Pin(name, inst.cell.name, text.string))
    return pins, {position_key(layer, text) for layer, text in labels(top.cell_index())}


def progress(message):
    print(f"name_nets: {message}", file=sys.stderr, flush=True)


def candidate_nets_by_area(extraction, conductor, areas, dbu):
    """Filter by a merged conductor area in KLayout before fetching net geometry."""
    conditions = " || ".join(
        f"abs(measured - {area:.12g}) <= {KLT_AREA_TOLERANCE_UM2}" for area in sorted(areas)
    )
    expression = (f"var measured = area; copy({conditions}, limit=1, layer=0); "
                  "put('cid', net.cluster_id);")
    matches = extraction.evaluate_nets(conductor, {}, expression, {}, dbu)
    return {polygon.property("cid") for polygon in matches.each()}


def main():
    if len(sys.argv) != 6:
        sys.exit(__doc__.strip().splitlines()[0])
    gds, items_path, klt_path, verilog, out = sys.argv[1:]
    items = json.loads(Path(items_path).read_text())
    klt = json.loads(Path(klt_path).read_text())["violating_gates"]
    instance_nets = verilog_nets(Path(verilog).read_text())

    layout = db.Layout()
    layout.read(gds)
    top = layout.top_cell()
    dbu = layout.dbu
    flat = db.Layout()
    flat.dbu = dbu
    cell = flat.create_cell("flat")
    layers = {}
    for name, (layer, datatype) in LAYERS.items():
        source = layout.find_layer(layer, datatype)
        if source is not None:
            layers[name] = flat.layer(layer, datatype)
            cell.shapes(layers[name]).insert(top.begin_shapes_rec(source))
    label_source = {}
    label_layers = {}
    for name, (layer, datatype) in LABELS.items():
        source = layout.find_layer(layer, datatype)
        if source is not None and name in layers:
            label_source[name] = source
            label_layers[name] = flat.layer(layer, datatype)
            cell.shapes(label_layers[name]).insert(db.Texts(top.begin_shapes_rec(source)))
    pins, ports = pin_positions(top, label_source)

    extraction, conductors = extract_connectivity(flat, cell, layers, label_layers)
    circuit = extraction.netlist().circuit_by_name(cell.name)
    progress("extracted flat connectivity")

    # Bound the caches because klt's area filter can visit many nets.
    @lru_cache(maxsize=512)
    def shapes(cid, layer):
        if layer not in conductors:
            return db.Region()
        return extraction.shapes_of_net(circuit.net_by_cluster_id(cid), conductors[layer]).merged()

    @lru_cache(maxsize=512)
    def describe(cid):
        net = circuit.net_by_cluster_id(cid)
        net_pins, top_labels, raw_labels = set(), set(), set()
        for layer in label_layers:
            # The extractor assigns its own layer indices.
            index = extraction.layer_index(layer + "_label")
            for text in extraction.texts_of_net(net, index).each():
                key = position_key(layer, text)
                raw_labels.add(text.string)
                net_pins.update(pins.get(key, ()))
                if key in ports:
                    top_labels.add(text.string)
        names = {name for p in net_pins
                 if (name := pin_net(instance_nets.get(p.instance, {}), p.cell, p.label))}
        names.update(top_labels)
        return {
            "net": next(iter(names)) if len(names) == 1 else None,
            "net_candidates": sorted(names),
            "top_labels": sorted(top_labels),
            "gds_labels": sorted(raw_labels),
            "antenna_cells": sorted({p.instance for p in net_pins if p.cell.endswith("__antenna")}),
            "sram_pins": sorted(f"{p.instance}.{p.label}" for p in net_pins if p.cell == "sram_256x32"
                                and pin_net(instance_nets.get(p.instance, {}), p.cell, p.label)),
        }

    deck = {}
    for index, item in enumerate(items):
        rule = item["category"]
        metal_rule = re.fullmatch(r"ANT\.16_(i|ii)_ANT\.([2-6])", rule)
        ratio = item.get("RATIO")
        perimeter_area = item.get("ANT_PERIMETER")
        # Rules without a measured signature remain separate so their items cannot disappear.
        signature = (rule, ratio, perimeter_area, item.get("ANT_AREA"), item.get("GATE_AREA"),
                     item.get("DIODES_AREA"), index if ratio is None else None)
        layer, thickness = METALS[int(metal_rule[2])] if metal_rule else (None, None)
        entry = deck.setdefault(signature, {
            "rule": rule, "layer": layer, "gate_oxide": ("thin" if metal_rule[1] == "i" else "thick")
            if metal_rule else None,
            "ratio": ratio, "limit": 400.0 if metal_rule else {"ANT.1": 200.0, "ANT.8": 10.0}.get(rule),
            "gate_area_um2": item.get("GATE_AREA"), "diode_area_um2": item.get("DIODES_AREA"),
            "perimeter_um": perimeter_area / thickness if thickness and perimeter_area is not None else None,
            "antenna_area_um2": item.get("ANT_AREA"),
            "items": 0, "item_boxes_um": [], "marker_nets": Counter(),
        })
        entry["items"] += item["multiplicity"]
        hits = set()
        for rings in item["shapes"]:
            marker = marker_polygon(rings, dbu)
            box = marker.bbox()
            entry["item_boxes_um"].append([round(v * dbu, 6) for v in (box.left, box.bottom, box.right, box.top)])
            if item["cell"] != top.name or layer not in conductors:
                continue
            point = interior_point(marker)
            net = extraction.probe_net(conductors[layer], point) if point is not None else None
            if net is not None and (db.Region(marker) - shapes(net.cluster_id, layer)).is_empty():
                hits.add(net.cluster_id)
        for cid in hits:
            entry["marker_nets"][cid] += item["multiplicity"]

    deck_rows = []
    for entry in deck.values():
        hits = entry.pop("marker_nets")
        entry["candidates"] = []
        for cid, marker_count in hits.items():
            identity = describe(cid)
            perimeter = shapes(cid, entry["layer"]).perimeter() * dbu
            # 1 nm covers rounding in the report's printed floating-point value.
            geometry_matches = entry["perimeter_um"] is not None and math.isclose(
                perimeter, entry["perimeter_um"], rel_tol=1e-9, abs_tol=0.001)
            entry["candidates"].append({
                **identity, "marker_count": marker_count, "perimeter_um": round(perimeter, 6),
                "geometry_matches": geometry_matches,
            })
        entry["candidates"].sort(key=lambda row: (
            row["net_candidates"], row["perimeter_um"], row["marker_count"], row["sram_pins"], row["gds_labels"],
        ))
        entry["item_boxes_um"].sort()
        deck_rows.append(entry)
    deck_rows.sort(key=lambda row: (row["rule"], -(row["ratio"] or 0), row["item_boxes_um"]))
    progress(f"associated the markers of {len(deck_rows)} deck groups")

    # The largest reported step area of each gate is a selective first
    # lookup. KLayout evaluates those conductor areas in one pass per layer.
    # Check the gate geometry and labels only for full matches of the areas.
    matches = defaultdict(list)
    wanted = defaultdict(lambda: defaultdict(list))
    for gate in klt:
        levels = gate["levels"]
        if not all(level["layer"] in LAYERS and isinstance(level["step_area_um2"], (int, float))
                   and math.isfinite(level["step_area_um2"]) for level in levels):
            continue
        largest = max(levels, key=lambda level: level["step_area_um2"], default=None)
        if largest and largest["step_area_um2"] > 0:
            wanted[largest["layer"]][largest["step_area_um2"]].append(gate)

    comp = layout.find_layer(22, 0)
    if comp is not None and "Poly2" in conductors:
        for layer, areas in wanted.items():
            if layer not in conductors:
                continue
            for cid in sorted(candidate_nets_by_area(extraction, conductors[layer], areas, dbu)):
                step_area = shapes(cid, layer).area() * dbu**2
                for expected_area, gates in areas.items():
                    if not math.isclose(step_area, expected_area, rel_tol=0, abs_tol=KLT_AREA_TOLERANCE_UM2):
                        continue
                    for gate in gates:
                        if not all(math.isclose(shapes(cid, level["layer"]).area() * dbu**2,
                                                level["step_area_um2"], rel_tol=0,
                                                abs_tol=KLT_AREA_TOLERANCE_UM2) for level in gate["levels"]):
                            continue
                        identity = describe(cid)
                        if not gate.get("net") or identity["gds_labels"] != sorted(set(gate["net"].split(","))):
                            continue
                        poly = shapes(cid, "Poly2")
                        diffusion = db.Region(top.begin_shapes_rec_overlapping(comp, poly.bbox()))
                        gate_area = (poly & diffusion).area() * dbu**2
                        if round(gate_area, 4) == round(gate["gate_area_um2"], 4):
                            matches[gate["gate_id"]].append(identity)

    klt_rows = []
    for gate in klt:
        candidates = matches[gate["gate_id"]]
        identity = candidates[0] if len(candidates) == 1 else None
        klt_rows.append({
            "gate_id": gate["gate_id"], "pin_labels": gate.get("net"),
            "gate_area_um2": gate["gate_area_um2"], "has_contacted_diffusion": gate.get("has_contacted_diffusion"),
            "violating_levels": [
                {"layer": level["layer"], "ratio": level["antenna_ratio"], "limit": level["antenna_ratio_max"]}
                for level in gate["levels"] if level["verdict"] == "violate"],
            "match_count": len(candidates), "net": identity["net"] if identity else None,
        })

    result = {"gds": gds, "deck_items": sum(item["multiplicity"] for item in items),
              "deck": deck_rows, "klt": klt_rows}
    Path(out).write_text(json.dumps(result, indent=1) + "\n")
    progress(f"{len(deck_rows)} deck groups, {len(klt_rows)} violating klt gates, "
             f"{sum(row['net'] is not None for row in klt_rows)} named")


if __name__ == "__main__":
    main()
