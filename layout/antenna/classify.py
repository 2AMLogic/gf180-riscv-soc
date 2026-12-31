#!/usr/bin/env python3
"""Classify report groups and gates without treating unresolved overlap as a pass.

    classify.py NETS_JSON METRICS_JSON CLASSIFICATION_JSON [--route-response RESPONSE] [--markdown]
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

# Make the sibling module available when run with python -I.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from router_nets import router_passes

ROUTER_METRICS = (
    "route_pass:0__antenna__violating__nets", "route_pass:0__antenna__violating__pins",
    "antenna_diodes_count", "antenna__violating__nets", "antenna__violating__pins",
)


def collapse_passes(passes):
    """(nets, pins, "k") per pass, folding consecutive passes with the same counts into "j to k"."""
    folded = []
    for p in passes:
        counts = (p["antenna_violating_nets"], p["antenna_violating_pins"])
        index = p["detailed_route_pass"]
        if folded and (folded[-1][0], folded[-1][1]) == counts:
            folded[-1][2].append(index)
        else:
            folded.append([counts[0], counts[1], [index]])
    return [(nets, pins, str(span[0]) if len(span) == 1 else f"{span[0]} to {span[-1]}")
            for nets, pins, span in folded]


def routed_net_name(name):
    """OpenROAD escapes brackets in hierarchical bus names."""
    return name.replace(r"\[", "[").replace(r"\]", "]")


def supported_nets(group):
    return {candidate["net"] for candidate in group["candidates"] if candidate["association"] == "supported"}


def final_router_overlap(deck, klt_by_net, metrics, response):
    """Join final check entries to supported deck and KLT names, independently of layer."""
    if response is None:
        return {"router_overlap": "unknown"}

    net_count = metrics["antenna__violating__nets"]
    pin_count = metrics["antenna__violating__pins"]
    if response["antenna_violation_count"] != net_count:
        raise ValueError("final response net count disagrees with route metrics")
    entries = response["antenna_violations"]
    if entries is None:
        return {"router_overlap": "unknown"}

    # KLT can cap the inline listing. Keep positive matches from its prefix.
    total = response["antenna_violation_entry_count"]
    complete = len(entries) == total
    by_net = defaultdict(list)
    pins = set()
    for entry in entries:
        net = routed_net_name(entry["net"])
        by_net[net].append({key: entry[key] for key in ("instance", "pin", "layer", "check", "ratio", "limit")})
        pins.add((entry["instance"], entry["pin"]))
    if (len(entries) > total or len(by_net) > net_count or len(pins) > pin_count
            or (complete and (len(by_net), len(pins)) != (net_count, pin_count))):
        raise ValueError("final response violation list disagrees with its entry count or route metrics")

    matches = []
    for group in deck:
        group["final_router_nets"] = sorted(supported_nets(group).intersection(by_net))
        for net in group["final_router_nets"]:
            matches.append({
                "net": net, "deck_rule": group["rule"], "deck_layer": group["layer"], "deck_ratio": group["ratio"],
                "router_violations": by_net[net],
                "klt_gates_on_net": [
                    {"gate_id": gate["gate_id"], "violating_layers": [level["layer"] for level in gate["violating_levels"]]}
                    for gate in klt_by_net.get(net, ())
                ],
            })
    return {
        "router_overlap": "observed" if matches else "none" if net_count == 0 else "unknown",
        "final_router_listing": "complete" if complete else "partial",
        "final_router_matches": matches,
    }


def classify(named, metrics, response=None):
    deck = [group.copy() for group in named["deck"]]
    klt = named["klt"]
    klt_by_net = defaultdict(list)
    for gate in klt:
        if gate["net"]:
            klt_by_net[gate["net"]].append(gate)
    deck_by_rule = defaultdict(lambda: {"groups": 0, "items": 0})
    deck_by_association = {
        status: {"groups": 0, "items": 0} for status in ("supported", "provisional", "unresolved")
    }
    supported_names = set()
    overlaps = set()
    for group in deck:
        candidates = group["candidates"]
        for candidate in candidates:
            candidate["association"] = ("supported" if candidate["net"] and candidate["geometry_matches"]
                                        else "provisional")
        supported = supported_nets(group)
        status = "supported" if supported else "provisional" if candidates else "unresolved"
        group["association"] = status
        group["class"] = "open_defect"
        group["klt_overlapping_gate_ids"] = sorted({gate["gate_id"] for name in supported
                                                    for gate in klt_by_net.get(name, ())})
        group["klt_overlap"] = "observed" if group["klt_overlapping_gate_ids"] else "unknown"
        supported_names.update(supported)
        overlaps.update(group["klt_overlapping_gate_ids"])
        for totals in (deck_by_rule[group["rule"]], deck_by_association[status]):
            totals["groups"] += 1
            totals["items"] += group["items"]

    deck_items = sum(group["items"] for group in deck)
    if deck_items != named["deck_items"]:
        raise ValueError(f"deck groups contain {deck_items} items, expected {named['deck_items']}")
    for gate in klt:
        gate["deck_overlap"] = "observed" if gate["gate_id"] in overlaps else "unknown"
    summary = {
        "deck_groups": len(deck),
        "deck_items": deck_items,
        "deck_rules": dict(sorted(deck_by_rule.items())),
        "deck_associations": deck_by_association,
        "deck_supported_nets": len(supported_names),
        "klt_violating_gates": len(klt),
        "klt_gate_associations": dict(sorted(Counter("supported" if gate["net"] else "unresolved"
                                                    for gate in klt).items())),
        "confirmed_overlapping_klt_gates": len(overlaps),
        "router": {key: metrics[key] for key in ROUTER_METRICS if key in metrics},
        "router_passes": router_passes(metrics),
    }
    summary.update(final_router_overlap(deck, klt_by_net, metrics, response))
    return {"summary": summary, "deck": deck, "klt": klt}


def fmt(value, digits=2):
    return "—" if value is None else f"{value:.{digits}f}"


def repair_table(deck, passes):
    """Match pre-repair router violations to supported nets on the graded stream."""
    supported = {net for group in deck for net in supported_nets(group)}
    rows = []
    for check in passes:
        if check["repair_pass"] is None:
            continue
        for name, pins in check["nets"].items():
            net = routed_net_name(name)
            if net not in supported:
                continue
            for pin in pins:
                for level in pin["violated_levels"]:
                    rows.append(f"| {check['repair_pass']} | `{net}` | `{pin['pin']}` | {level['layer']} | "
                                f"{level['ratio']:.2f} | {level['limit']:g} |")
    if not rows:
        return ["No supported deck net appears in the router's pre-repair violation lists."]
    return ["| Before repair pass | Supported deck net | Router pin | Router layer | Router ratio | Limit |",
            "|---:|---|---|---|---:|---:|", *rows]


def markdown(classification, repair_checks=None):
    s = classification["summary"]
    lines = [
        f"The PDK deck reports **{s['deck_items']} markers in {s['deck_groups']} groups**.",
        "",
        "| Association | Groups | Markers |",
        "|---|---:|---:|",
    ]
    for status, counts in s["deck_associations"].items():
        lines.append(f"| {status.capitalize()} | {counts['groups']} | {counts['items']} |")
    lines.extend([
        "",
        (f"Supported candidates name {s['deck_supported_nets']} distinct routed nets. "
         f"klt reports {s['klt_violating_gates']} violating gates, of which "
         f"{s['klt_gate_associations'].get('supported', 0)} have supported net names. "
         f"Observed overlap covers {s['confirmed_overlapping_klt_gates']} klt gates. "
         "Overlap is unknown where no common identity is established."),
        "",
        "| Rule | Groups | Markers |",
        "|---|---:|---:|",
    ])
    for rule, counts in s["deck_rules"].items():
        lines.append(f"| `{rule}` | {counts['groups']} | {counts['items']} |")
    lines.extend([
        "",
        ("| Rule | Layer | Ratio | Limit | Gate (µm²) | Credited diffusion (µm²) | Perimeter (µm) |"
         " Markers | Candidate names | klt overlap |"),
        "|---|---|---:|---:|---:|---:|---:|---:|---|---|",
    ])
    for group in classification["deck"]:
        candidates = {}
        for candidate in group["candidates"]:
            for name in candidate["net_candidates"]:
                if name not in candidates or candidate["association"] == "supported":
                    candidates[name] = candidate["association"]
        names = ", ".join(f"`{name}` ({status})" for name, status in sorted(candidates.items())) or "—"
        lines.append(f"| `{group['rule']}` | {group['layer'] or '—'} | {fmt(group['ratio'])} | "
                     f"{fmt(group['limit'], 0)} | {fmt(group['gate_area_um2'], 3)} | "
                     f"{fmt(group['diode_area_um2'], 3)} | {fmt(group['perimeter_um'])} | "
                     f"{group['items']} | {names} | {group['klt_overlap']} |")
    router = s["router"]
    passes = s.get("router_passes", [])
    if passes:
        steps = ", ".join(f"{nets} nets and {pins} pins after route pass {span}" for nets, pins, span in
                          collapse_passes(passes))
        lines.extend([
            "",
            (f"The router's own check flagged {steps} (pass 0 is the first route, before any repair; pass k is "
             f"the reroute after repair pass k), and {router.get('antenna__violating__nets', '—')} nets and "
             f"{router.get('antenna__violating__pins', '—')} pins on the final route, with "
             f"{router.get('antenna_diodes_count', '—')} diodes inserted in all. The "
             "[router net list](soc_top.router-antenna.json) names each net and pin flagged for repair with the "
             "layer, the router's side-area ratio and the limit it exceeded."),
        ])
    if repair_checks is not None:
        lines.extend(["", *repair_table(classification["deck"], repair_checks)])
    lines.extend([
        "",
        f"klt erc reports **{len(classification['klt'])} violating gates**. Each is an open defect under its model, "
        "which gives diffusion no credit. A gate whose net identity is not established is `unresolved`.",
        "",
        "| Gate | Net | Pin labels | Gate (µm²) | Contacted diffusion | Layer | Ratio | Limit |",
        "|---|---|---|---:|---|---|---:|---:|",
    ])
    for gate in classification["klt"]:
        net = f"`{gate['net']}`" if gate["net"] else "unresolved"
        for level in gate["violating_levels"]:
            lines.append(f"| `{gate['gate_id']}` | {net} | {gate['pin_labels']} | "
                         f"{fmt(gate['gate_area_um2'], 4)} | "
                         f"{'yes' if gate['has_contacted_diffusion'] else 'no'} | {level['layer']} | "
                         f"{fmt(level['ratio'])} | {fmt(level['limit'], 0)} |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("nets", type=Path)
    parser.add_argument("metrics", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--route-response", type=Path, help="place_and_route.response.json from the graded shard")
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()
    response = json.loads(args.route_response.read_text()) if args.route_response else None
    classification = classify(json.loads(args.nets.read_text()), json.loads(args.metrics.read_text()), response)
    args.output.write_text(json.dumps(classification, indent=1) + "\n")
    if args.markdown:
        print(markdown(classification))


if __name__ == "__main__":
    main()
