#!/usr/bin/env python3
"""Classify the antenna findings of a routed stream, net by net.

    python3 -I layout/antenna/classify.py <nets.json> <metrics.json> <classification.json> [--markdown]

`nets.json` is layout/antenna/name_nets.py's reading of the two antenna
reports: the PDK deck's rules with the net under each, and `klt erc`'s
violating gate nets. `metrics.json` is the router's own route metrics. Writes
one record per net and a summary; with `--markdown` also prints the tables of
the record. Toolchain-free.

Classes, by what the foundry deck says (the reference rule set):

  real               the deck flags the net. `macro_gate` when the gate is the
                     SRAM's (thin oxide, reached through a macro pin),
                     `no_diffusion` when the net carries no diffusion the deck
                     credits, `diode_insufficient` otherwise.
  model_difference   only `klt erc` flags the net. `perimeter_model` when the
                     deck's numerator (perimeter x thickness) over the gate
                     area is already under the limit; `diode_credit` when the
                     deck passes the net only through the diffusion it
                     credits and `klt erc` does not.
"""
import json
import sys

THICKNESS_UM = {"Metal1": 0.54, "Metal2": 0.54, "Metal3": 0.54, "Metal4": 0.54, "Metal5": 1.19}
DIFFUSION_FACTOR = {"thick": 15, "thin": 2}
LIMIT = 400.0


def load(path):
    with open(path) as stream:
        return json.load(stream)


def key_of(net):
    if not net:
        return None
    if net.get("net"):
        return net["net"]
    if net.get("net_candidates"):
        return "|".join(net["net_candidates"])
    if net.get("sram_pins"):
        return "sram:" + ",".join(net["sram_pins"])
    if net.get("label"):
        return "label:" + ",".join(net["label"])
    return None


def fmt(value, digits=1):
    return "-" if value is None else f"{value:.{digits}f}"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 3:
        sys.exit(__doc__.strip().splitlines()[0])
    named, metrics = load(args[0]), load(args[1])
    nets = {}

    def record(key, net):
        if key not in nets:
            nets[key] = {
                "net": net.get("net"), "net_candidates": net.get("net_candidates", net.get("sram_pins", [])),
                "label": net.get("label"), "sram_pins": net.get("sram_pins", []),
                "antenna_cells": net.get("antenna_cells", 0), "gates": net.get("gates", []),
                "gate_count": net.get("gate_count"), "gate_thick_um2": net.get("gate_thick_um2"),
                "gate_thin_um2": net.get("gate_thin_um2"), "perimeter_um": net.get("perimeter_um", {}),
                "deck": [], "klt": [],
            }
        return nets[key]

    unresolved = []
    for entry in named["deck"]:
        # The shapes under a rule's items lie on the deck's net and, where it
        # overlaps another, on that one too. A record without a name, a
        # candidate or a label is a piece of the net this stream's flat
        # connectivity did not join (the SRAM's side of a pin, mostly): it
        # names nothing and is dropped when a named net was found.
        nets_of_entry = [n for n in entry["nets"] if key_of(n) is not None]
        if not nets_of_entry:
            unresolved.append({"tool": "deck", "rule": entry["rule"], "ratio": entry["ratio"],
                               "gate_oxide": entry["gate_oxide"], "gate_area_um2": entry["gate_area_um2"],
                               "perimeter_um": entry["perimeter_um"], "items": entry["items"],
                               "box_um": [round(v, 1) for v in entry["box_um"]]})
        for net in nets_of_entry:
            key = key_of(net)
            if key is None:
                unresolved.append({"tool": "deck", "rule": entry["rule"], "ratio": entry["ratio"]})
                continue
            found = record(key, net)
            found.setdefault("sram_pins", net.get("sram_pins", []))
            found.setdefault("antenna_cells", net.get("antenna_cells", 0))
            found.setdefault("gates", net.get("gates", []))
            found.setdefault("gate_thick_um2", net.get("gate_thick_um2"))
            found.setdefault("gate_thin_um2", net.get("gate_thin_um2"))
            found.setdefault("perimeter_um", net.get("perimeter_um", {}))
            found["deck"].append({
                "rule": entry["rule"], "layer": entry["layer"], "gate_oxide": entry["gate_oxide"],
                "ratio": entry["ratio"], "limit": entry["limit"], "gate_area_um2": entry["gate_area_um2"],
                "diode_area_um2": entry["diode_area_um2"], "perimeter_um": entry["perimeter_um"],
                "items": entry["items"], "box_um": [round(v, 1) for v in entry["box_um"]]})
    for gate in named["klt"]:
        if not gate.get("net") or key_of(gate["net"]) is None:
            unresolved.append({"tool": "klt erc", "gate_id": gate["gate_id"], "pin_labels": gate.get("pin_labels"),
                               "match_count": gate["match_count"], "levels": gate["violating_levels"]})
            continue
        found = record(key_of(gate["net"]), gate["net"])
        found.setdefault("klt_pin_labels", gate.get("pin_labels"))
        for level in gate["violating_levels"]:
            found["klt"].append({"gate_id": gate["gate_id"], "gate_area_um2": gate["gate_area_um2"],
                                 "has_contacted_diffusion": gate["has_contacted_diffusion"], **level})

    for key, net in nets.items():
        net["class"] = "real" if net["deck"] else "model_difference"
        if net["deck"]:
            thin = [f for f in net["deck"] if f["gate_oxide"] == "thin"]
            net["kind"] = ("macro_gate" if thin else
                           "no_diffusion" if all(f["diode_area_um2"] == 0 for f in net["deck"]) else "diode_insufficient")
        else:
            kinds = []
            for level in net["klt"]:
                oxide = "thin" if net["gate_thin_um2"] and not net["gate_thick_um2"] else "thick"
                gate_area = net["gate_thin_um2"] if oxide == "thin" else net["gate_thick_um2"]
                perimeter = net["perimeter_um"].get(level["layer"])
                without_credit = (perimeter * THICKNESS_UM[level["layer"]] / gate_area) if perimeter and gate_area else None
                level["gate_oxide"] = oxide
                level["deck_ratio_without_diffusion"] = without_credit
                level["deck_diffusion_needed_um2"] = (
                    (perimeter * THICKNESS_UM[level["layer"]] / LIMIT - gate_area) / DIFFUSION_FACTOR[oxide]
                    if without_credit is not None and without_credit >= LIMIT else 0.0)
                kinds.append("perimeter_model" if without_credit is not None and without_credit < LIMIT else "diode_credit")
            net["kind"] = "perimeter_model" if all(k == "perimeter_model" for k in kinds) else (
                "diode_credit" if all(k == "diode_credit" for k in kinds) else "mixed")
        net["worst_ratio"] = max([f["ratio"] for f in net["deck"]] + [l["ratio"] for l in net["klt"]])

    ordered = sorted(nets.values(), key=lambda n: (n["class"] != "real", n["kind"], -n["worst_ratio"]))
    classes = lambda rows, field: {k: sum(1 for r in rows if r[field] == k) for k in sorted({r[field] for r in rows})}
    deck_nets = [n for n in ordered if n["deck"]]
    klt_nets = [n for n in ordered if n["klt"]]
    cross_check = [
        {"net": n["net"] or n["sram_pins"], "rule": f["rule"], "deck_perimeter_um": f["perimeter_um"],
         "recomputed_perimeter_um": n["perimeter_um"].get(f["layer"]),
         "relative_difference": (n["perimeter_um"][f["layer"]] / f["perimeter_um"] - 1.0)
         if n["perimeter_um"].get(f["layer"]) else None}
        for n in deck_nets for f in n["deck"]]
    summary = {
        "nets": len(ordered),
        "real": len(deck_nets), "real_by_kind": classes(deck_nets, "kind"),
        "deck_findings": sum(len(n["deck"]) for n in deck_nets),
        "deck_items": sum(f["items"] for n in deck_nets for f in n["deck"]),
        "deck_rules": classes([f for n in deck_nets for f in n["deck"]], "rule"),
        "model_difference": len([n for n in klt_nets if not n["deck"]]),
        "model_difference_by_kind": classes([n for n in klt_nets if not n["deck"]], "kind"),
        "klt_violating_gates": len(named["klt"]),
        "klt_gates_on_real_nets": sum(len(n["klt"]) for n in deck_nets),
        "klt_gates_unnamed": sum(1 for u in unresolved if u["tool"] == "klt erc"),
        "flagged_by_both": len([n for n in ordered if n["deck"] and n["klt"]]),
        "unresolved": len(unresolved),
        "router": {k: metrics.get(k) for k in ("route_pass:0__antenna__violating__nets",
                                               "route_pass:0__antenna__violating__pins", "antenna_diodes_count",
                                               "antenna__violating__nets", "antenna__violating__pins")},
    }
    with open(args[2], "w") as stream:
        json.dump({"summary": summary, "cross_check": cross_check, "unresolved": unresolved, "nets": ordered},
                  stream, indent=1)
        stream.write("\n")
    print(json.dumps(summary, indent=1))

    if "--markdown" in sys.argv:
        print("\n| Net | Rule | Layer | Ratio | Limit | Gate (µm²) | Diffusion (µm²) | Perimeter (µm) | klt erc |")
        print("|---|---|---|---|---|---|---|---|---|")
        for n in deck_nets:
            for f in n["deck"]:
                klt = ", ".join(f"{l['layer']} {l['ratio']:.0f}" for l in n["klt"]) or "passes"
                who = n["net"] or " or ".join(n["net_candidates"]) or ", ".join(n["sram_pins"])
                print(f"| `{who}` | {f['rule']} | {f['layer']} ({f['gate_oxide']}) | {f['ratio']:.0f} | {f['limit']:.0f} | "
                      f"{f['gate_area_um2']:.3g} | {f['diode_area_um2']:.3g} | {f['perimeter_um']:.0f} | {klt} |")
        print("\n| Net | klt erc layer, ratio (limit 400) | Deck, no diffusion credit | Diffusion the deck credits (µm²) | Antenna cells |")
        print("|---|---|---|---|---|")
        for n in [n for n in klt_nets if not n["deck"]]:
            for l in n["klt"]:
                who = n["net"] or (n.get("label") or ["|".join(n["net_candidates"])])[0]
                print(f"| `{who}` | {l['layer']} {l['ratio']:.0f} | {fmt(l['deck_ratio_without_diffusion'])} | "
                      f"{fmt(l['deck_diffusion_needed_um2'], 2)} | {n['antenna_cells']} |")


if __name__ == "__main__":
    main()
