#!/usr/bin/env python3
"""Classify report groups and gates without treating unresolved overlap as a pass.

    python3 -I layout/antenna/classify.py <nets.json> <metrics.json> <classification.json> [--markdown]
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROUTER_METRICS = (
    "route_pass:0__antenna__violating__nets", "route_pass:0__antenna__violating__pins",
    "antenna_diodes_count", "antenna__violating__nets", "antenna__violating__pins",
)


def classify(named, metrics):
    deck = named["deck"]
    klt = named["klt"]
    klt_by_net = defaultdict(list)
    for gate in klt:
        if gate["net"]:
            klt_by_net[gate["net"]].append(gate["gate_id"])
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
        supported = {candidate["net"] for candidate in candidates if candidate["association"] == "supported"}
        status = "supported" if supported else "provisional" if candidates else "unresolved"
        group["association"] = status
        group["class"] = "open_defect"
        group["klt_overlapping_gate_ids"] = sorted({gate for name in supported for gate in klt_by_net.get(name, ())})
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
        "router_overlap": "unknown",
    }
    return {"summary": summary, "deck": deck, "klt": klt}


def fmt(value, digits=2):
    return "—" if value is None else f"{value:.{digits}f}"


def markdown(classification):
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
    return "\n".join(lines)


def main():
    args = [arg for arg in sys.argv[1:] if arg != "--markdown"]
    if len(args) != 3:
        sys.exit(__doc__.strip().splitlines()[0])
    named, metrics = (json.loads(Path(path).read_text()) for path in args[:2])
    classification = classify(named, metrics)
    Path(args[2]).write_text(json.dumps(classification, indent=1) + "\n")
    if "--markdown" in sys.argv:
        print(markdown(classification))


if __name__ == "__main__":
    main()
