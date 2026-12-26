#!/usr/bin/env python3
"""Name the antenna findings of a routed stream through its own connectivity.

    python layout/antenna/name_nets.py <routed.gds> <deck items.json> <klt erc report.json[.gz]>
                                      <route.v> <out.json>

Run it with a Python that carries the KLayout `db` module (`uvx --from
klayout-tools==$(cat .github/klt-version) python`). Needs no PDK.

Neither antenna report names a net: the deck repeats one net's ratio on some
of its shapes, and `klt erc` lists a gate net by the pin labels on it. This
script flattens the stream (OpenROAD's stream keeps every via in a cell of
its own, stacked cells touch each other and nothing else, so a hierarchical
extraction ends a wire at each stack), builds the connectivity of Poly2,
Contact, Metal1 to Metal5 and their vias, and ties every finding to a net:

  deck   the net under each of the rule's small shapes. The instance the
         shape lies in and the cell's pin label on the net give
         `instance.pin`; an SRAM gate is reported as the SRAM pin.
  klt    a violating gate net is matched by its gate area and its area on
         every conductor layer, which the report gives for each gate.

A net's name is read from the post-route Verilog: the net on `instance.pin`
there. A top-level label (a primary pin) is kept beside it. The SRAM is a
black box for names; its gates count, through the flattened connectivity.
"""
import gzip
import json
import re
import sys
from collections import defaultdict

import klayout.db as db

LAYERS = {
    "Poly2": (30, 0), "Comp": (22, 0), "Dualgate": (55, 0), "Contact": (33, 0),
    "Metal1": (34, 0), "Via1": (35, 0), "Metal2": (36, 0), "Via2": (38, 0),
    "Metal3": (42, 0), "Via3": (40, 0), "Metal4": (46, 0), "Via4": (41, 0), "Metal5": (81, 0),
}
LABELS = {"Metal1_label": (34, 10), "Metal2_label": (36, 10)}
CONNECTIONS = [
    ("Poly2", "Contact"), ("Contact", "Metal1"), ("Metal1", "Via1"), ("Via1", "Metal2"),
    ("Metal2", "Via2"), ("Via2", "Metal3"), ("Metal3", "Via3"), ("Via3", "Metal4"),
    ("Metal4", "Via4"), ("Via4", "Metal5"), ("Metal1", "Metal1_label"), ("Metal2", "Metal2_label"),
]
CONDUCTORS = ["Poly2", "Contact", "Metal1", "Via1", "Metal2", "Via2", "Metal3", "Via3", "Metal4", "Via4", "Metal5"]
KLT_LAYERS = ["Poly2", "Metal1", "Metal2", "Metal3", "Metal4", "Metal5"]
INDEXED = ["Poly2", "Metal1"]
# rule -> (layer, thickness in um, gate oxide); the thickness is the deck's (gf180mcuD, 11K top metal)
DECK_RULES = {"ANT.16_i_ANT.2": ("Metal1", 0.54, "thin"), "ANT.16_ii_ANT.2": ("Metal1", 0.54, "thick"),
              "ANT.16_i_ANT.3": ("Metal2", 0.54, "thin"), "ANT.16_ii_ANT.3": ("Metal2", 0.54, "thick"),
              "ANT.16_i_ANT.4": ("Metal3", 0.54, "thin"), "ANT.16_ii_ANT.4": ("Metal3", 0.54, "thick"),
              "ANT.16_i_ANT.5": ("Metal4", 0.54, "thin"), "ANT.16_ii_ANT.5": ("Metal4", 0.54, "thick"),
              "ANT.16_i_ANT.6": ("Metal5", 1.19, "thin"), "ANT.16_ii_ANT.6": ("Metal5", 1.19, "thick")}
INSTANCE_NAME_PROPERTY = 1  # OpenROAD's stream carries each DEF instance name here
SRAM = "sram_256x32"
BUCKET_UM = 20.0
MAX_GATES_LISTED = 24


def load(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt") as stream:
        return json.load(stream)


def clean(name):
    return re.sub(r"\s*\[", "[", name.strip().lstrip("\\").strip())


def verilog_nets(text):
    """`instance` -> {pin: net} of a gate-level Verilog netlist. A bus pin
    maps to the list of its bits, in order."""
    nets = {}
    for match in re.finditer(r"^\s*\w+\s+(\\\S+|\w+)\s*\(", text, re.M):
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


def near(a, b, tol):
    return abs(a - b) <= tol


def progress(message):
    print(f"name_nets: {message}", file=sys.stderr, flush=True)


def main():
    if len(sys.argv) != 6:
        sys.exit(__doc__.strip().splitlines()[0])
    gds, items, klt, verilog, out = sys.argv[1:6]
    items = load(items)
    klt = load(klt)
    with open(verilog) as stream:
        instance_nets = verilog_nets(stream.read())

    ly = db.Layout()
    ly.read(gds)
    top = ly.top_cell()
    dbu2 = ly.dbu * ly.dbu

    # --- the top-level instances, named ---
    spatial = defaultdict(list)
    for inst in top.each_inst():
        if inst.cell.name.startswith("VIA_"):
            continue
        name = dict(ly.properties(inst.prop_id)).get(INSTANCE_NAME_PROPERTY, "") if inst.prop_id else ""
        box = inst.bbox()
        record = (inst.cell.name, name, box)
        for bx in range(int(box.left * ly.dbu // BUCKET_UM), int(box.right * ly.dbu // BUCKET_UM) + 1):
            for by in range(int(box.bottom * ly.dbu // BUCKET_UM), int(box.top * ly.dbu // BUCKET_UM) + 1):
                spatial[(bx, by)].append(record)

    def instance_at(point):
        """(cell, instance) of the cell instance under a point of the top cell."""
        found = []
        for cname, name, box in spatial[(int(point.x * ly.dbu // BUCKET_UM), int(point.y * ly.dbu // BUCKET_UM))]:
            if box.contains(point):
                found.append((cname, name))
        return found

    # --- the flat stream ---
    flat = db.Layout()
    flat.dbu = ly.dbu
    cell = flat.create_cell("flat")
    layers = {}
    for name, (layer, datatype) in {**LAYERS, **LABELS}.items():
        if ly.find_layer(layer, datatype) is None:
            continue
        layers[name] = flat.layer(layer, datatype)
        if name in ("Comp", "Dualgate"):
            cell.shapes(layers[name]).insert(db.Region(top.begin_shapes_rec(ly.layer(layer, datatype))).merged())
        elif name in LABELS:
            cell.shapes(layers[name]).insert(db.Texts(top.begin_shapes_rec(ly.layer(layer, datatype))))
        else:
            cell.shapes(layers[name]).insert(top.begin_shapes_rec(ly.layer(layer, datatype)))
    progress("flattened")
    comp = db.Region(cell.begin_shapes_rec(layers["Comp"])).merged()
    dualgate = db.Region(cell.begin_shapes_rec(layers["Dualgate"])).merged() if "Dualgate" in layers else db.Region()

    l2n = db.LayoutToNetlist(db.RecursiveShapeIterator(flat, cell, []))
    handles = {name: l2n.make_layer(index, name) for name, index in layers.items() if name not in LABELS}
    texts = {name: l2n.make_text_layer(layers[name], name) for name in LABELS if name in layers}
    for a, b in CONNECTIONS:
        if a in handles and b in handles:
            l2n.connect(handles[a], handles[b])
    for name in texts:
        l2n.connect(handles[name.split("_")[0]], texts[name])
    l2n.extract_netlist()
    progress("extracted")
    circuit = l2n.netlist().circuit_by_name(cell.name)

    def bucket(box):
        for bx in range(int(box.left * ly.dbu // BUCKET_UM), int(box.right * ly.dbu // BUCKET_UM) + 1):
            for by in range(int(box.bottom * ly.dbu // BUCKET_UM), int(box.top * ly.dbu // BUCKET_UM) + 1):
                yield bx, by

    def areas(record, net, layers_to_do, poly=None):
        """Merged area and perimeter of a net on the given conductor layers,
        kept in the record under `merged`."""
        done = record.setdefault("merged", {})
        for layer in layers_to_do:
            done[layer] = poly if layer == "Poly2" and poly is not None else l2n.shapes_of_net(net, handles[layer]).merged()
            record["area"][layer] = done[layer].area() * dbu2
            record["perimeter"][layer] = done[layer].perimeter() * ly.dbu

    def pins_of(net):
        """[(instance, cell, pin)] from the pin labels on the net; a label
        outside every instance is a top-level pin, kept apart."""
        pins, top = [], []
        for name in texts:
            for text in l2n.texts_of_net(net, layers[name]).each():
                position = text.position() if callable(text.position) else text.position
                found = instance_at(position)
                if found:
                    pins += [(inst, cname, text.string) for cname, inst in found]
                else:
                    top.append(text.string)
        return pins, sorted(set(top))

    # --- the nets: gates, pins, and a point index on Poly2 and Metal1 ---
    # The gate area of a net is summed from the gate polygons under its Poly2
    # (Poly2 over Comp): a Boolean against every Comp shape costs tens of
    # milliseconds a net, and this stream has a million nets.
    def probe(point):
        return db.Region(db.Box(point.x - 1, point.y - 1, point.x + 1, point.y + 1))

    gates = defaultdict(list)
    for gate in (db.Region(cell.begin_shapes_rec(layers["Poly2"])).merged() & comp).each():
        for key in bucket(gate.bbox()):
            gates[key].append(gate)
    progress(f"{sum(len(g) for g in gates.values())} gate polygons")

    nets = {}
    index = defaultdict(list)
    for net in circuit.each_net():
        if net.cluster_id == 0:
            continue
        pins, top = pins_of(net)
        poly = l2n.shapes_of_net(net, handles["Poly2"]).merged()
        if not pins and poly.is_empty():
            continue
        thick = thin = 0.0
        for shape in poly.each():
            box = shape.bbox()
            for key in bucket(box):
                for gate in gates.get(key, ()):
                    gbox = gate.bbox()
                    if not (box.contains(gbox.p1) and box.contains(gbox.p2)):
                        continue
                    under = probe(gbox.center())
                    if db.Region(shape).interacting(under).is_empty():
                        continue
                    if dualgate.interacting(under).is_empty():
                        thin += gate.area()
                    else:
                        thick += gate.area()
        record = {
            "cluster_id": int(net.cluster_id), "pins": [{"instance": i, "cell": c, "pin": p} for i, c, p in pins],
            "top_labels": top,
            "antenna_cells": sum(1 for _, c, _ in pins if c.endswith("__antenna")),
            "sram_pins": sorted({f"{i}.{p}" for i, c, p in pins if c == SRAM}),
            "gate_thick_um2": thick * dbu2, "gate_thin_um2": thin * dbu2, "area": {}, "perimeter": {},
        }
        nets[net.cluster_id] = record
        areas(record, net, ["Poly2", "Metal1"], poly)
        for layer in INDEXED:
            for polygon in record["merged"][layer].each():
                box = polygon.bbox()
                for key in bucket(box):
                    index[(layer,) + key].append((box, polygon, net.cluster_id))
    progress(f"{len(nets)} nets with a gate or a pin")

    def net_at(x_um, y_um):
        """The nets whose Poly2 or Metal1 lies under a point of the top cell."""
        point = db.Point(int(round(x_um / ly.dbu)), int(round(y_um / ly.dbu)))
        found = set()
        for layer in INDEXED:
            key = (layer, int(point.x * ly.dbu // BUCKET_UM), int(point.y * ly.dbu // BUCKET_UM))
            for box, _, cid in index.get(key, ()):
                if box.contains(point) and not nets[cid]["merged"][layer].interacting(probe(point)).is_empty():
                    found.add(cid)
        return found

    def verilog_name(record):
        """The net names the post-route Verilog gives the net's instance pins;
        an SRAM bus pin takes its bit's name."""
        names = set()
        for pin in record["pins"]:
            verilog_net = instance_nets.get(pin["instance"], {}).get(pin["pin"])
            if isinstance(verilog_net, list):
                m = re.fullmatch(r"(\w+)\[(\d+)\]", pin["pin"])
                verilog_net = verilog_net[int(m.group(2))] if m and int(m.group(2)) < len(verilog_net) else None
            if verilog_net:
                names.add(verilog_net)
        return sorted(names)

    def describe(cid):
        record = nets[cid]
        areas(record, circuit.net_by_cluster_id(cid), ["Metal2", "Metal3", "Metal4", "Metal5"])
        names = verilog_name(record)
        gates = sorted({f"{p['instance']}.{p['pin']} ({p['cell'].split('__')[-1]})"
                        for p in record["pins"] if p["cell"] != SRAM and not p["cell"].endswith("__antenna")})
        return {
            "net": names[0] if len(names) == 1 else None,
            "net_candidates": names,
            "label": record["top_labels"] or None,
            "antenna_cells": record["antenna_cells"],
            "sram_pins": record["sram_pins"],
            "gates": gates[:MAX_GATES_LISTED],
            "gate_count": len(gates),
            "area_um2": {layer: round(record["area"].get(layer, 0.0), 6) for layer in KLT_LAYERS},
            "perimeter_um": {layer: round(record["perimeter"].get(layer, 0.0), 4) for layer in KLT_LAYERS[1:]},
            "gate_thick_um2": record["gate_thick_um2"],
            "gate_thin_um2": record["gate_thin_um2"],
        }

    # --- the deck's items ---
    deck = {}
    for item in items:
        rule = item["category"]
        if rule not in DECK_RULES:
            continue
        signature = (rule, round(item["RATIO"], 6), round(item["ANT_PERIMETER"], 4))
        layer, thickness, oxide = DECK_RULES[rule]
        entry = deck.setdefault(signature, {
            "rule": rule, "layer": layer, "thickness_um": thickness, "gate_oxide": oxide,
            "ratio": item["RATIO"], "limit": 400.0, "gate_area_um2": item["GATE_AREA"],
            "diode_area_um2": item["DIODES_AREA"], "perimeter_area_um2": item["ANT_PERIMETER"],
            "perimeter_um": item["ANT_PERIMETER"] / thickness,
            "items": 0, "item_boxes_um": [], "box_um": [1e9, 1e9, -1e9, -1e9], "nets": set(),
        })
        box = item["bbox"]
        entry["items"] += 1
        entry["item_boxes_um"].append([round(v, 3) for v in box])
        entry["box_um"] = [min(entry["box_um"][0], box[0]), min(entry["box_um"][1], box[1]),
                           max(entry["box_um"][2], box[2]), max(entry["box_um"][3], box[3])]
        if (box[2] - box[0]) * (box[3] - box[1]) <= 4.0:  # a shape inside a cell
            entry["nets"] |= net_at((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
    deck_out = []
    for entry in deck.values():
        cids = sorted(entry.pop("nets"))
        entry["nets"] = [describe(cid) for cid in cids]
        deck_out.append(entry)
    deck_out.sort(key=lambda e: (e["rule"], -e["ratio"]))
    progress("deck items placed")

    # --- klt erc's violating gates ---
    violators = [g for g in klt["gates"] if g["antenna_verdict"] == "violate"]
    wanted = defaultdict(list)
    for gate in violators:
        wanted[round(gate["gate_area_um2"], 4)].append(gate)
    matches = defaultdict(list)
    for cid, record in nets.items():
        total = round(record["gate_thick_um2"] + record["gate_thin_um2"], 4)
        if total not in wanted:
            continue
        areas(record, circuit.net_by_cluster_id(cid), ["Metal2", "Metal3", "Metal4", "Metal5"])
        for gate in wanted[total]:
            step = {lvl["layer"]: lvl["step_area_um2"] for lvl in gate["levels"]}
            if all(near(record["area"].get(layer, 0.0), step.get(layer, 0.0), 0.02) for layer in KLT_LAYERS):
                matches[gate["gate_id"]].append(cid)
    progress("klt gates matched")
    klt_out = []
    for gate in violators:
        cids = matches[gate["gate_id"]]
        record = {
            "gate_id": gate["gate_id"], "pin_labels": gate.get("net"), "gate_area_um2": gate["gate_area_um2"],
            "has_contacted_diffusion": gate.get("has_contacted_diffusion"),
            "violating_levels": [
                {"layer": lvl["layer"], "cumulative_area_um2": lvl["cumulative_area_um2"],
                 "ratio": lvl["antenna_ratio"], "limit": lvl["antenna_ratio_max"]}
                for lvl in gate["levels"] if lvl["verdict"] == "violate"],
            "match_count": len(cids),
        }
        record["net"] = describe(cids[0]) if len(cids) == 1 else None
        klt_out.append(record)

    with open(out, "w") as stream:
        json.dump({"gds": gds, "nets": len(nets), "deck": deck_out, "klt": klt_out}, stream, indent=1)
        stream.write("\n")
    print(f"name_nets: {len(deck_out)} deck net(s), {len(klt_out)} klt gate(s), "
          f"{sum(1 for r in klt_out if r['net'])} named")


if __name__ == "__main__":
    main()
