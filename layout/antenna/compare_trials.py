#!/usr/bin/env python3
"""Compare antenna classifications of routed streams, the first as reference.

    python3 -I layout/antenna/compare_trials.py LABEL=classification.json ...

Markers and groups are the PDK deck's, by rule and layer. Gates and levels are
klt erc's. Deck nets use supported and provisional candidate names. The klt
net comparison uses supported routed names of violating gates. Compare the
worst deck ratio for each supported net under the same rule and layer.
"""
import json
import sys
from collections import Counter
from pathlib import Path

# Thin-gate (nominal oxide) metal rules carry this prefix; the thick-gate ones
# are ANT.16_ii_*.
THIN = "ANT.16_i_"


def figures(classification):
    deck = classification["deck"]
    rules = Counter()
    nets = set()
    thin_nets = set()
    ratios = {}
    for group in deck:
        key = (group["rule"], group["layer"] or "-")
        rules[(*key, "groups")] += 1
        rules[(*key, "markers")] += group["items"]
        ratio = group["ratio"]
        is_thin = group["rule"].startswith(THIN)
        for candidate in group["candidates"]:
            names = candidate["net_candidates"]
            nets.update(names)
            if is_thin:
                thin_nets.update(names)
            if candidate["association"] == "supported" and ratio is not None:
                net_key = (*key, candidate["net"])
                ratios[net_key] = max(ratio, ratios.get(net_key, ratio))
    thin = [group for group in deck if group["rule"].startswith(THIN)]
    levels = Counter(level["layer"] for gate in classification["klt"] for level in gate["violating_levels"])
    return {
        "router": classification["summary"]["router"],
        "groups": len(deck),
        "markers": sum(group["items"] for group in deck),
        "thin_groups": len(thin),
        "thin_markers": sum(group["items"] for group in thin),
        "gates": len(classification["klt"]),
        "klt_nets": {gate["net"] for gate in classification["klt"] if gate["net"]},
        "rules": rules,
        "levels": levels,
        "nets": nets,
        "thin_nets": thin_nets,
        "ratios": ratios,
    }


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|---|" + "---:|" * (len(header) - 1)]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return "\n".join(lines)


def net_rows(title, net_sets):
    reference = net_sets[0]
    return [
        [title, *(len(nets) for nets in net_sets)],
        [f"{title} cleared", *(len(reference - nets) for nets in net_sets)],
        [f"{title} new", *(len(nets - reference) for nets in net_sets)],
    ]


def report(named):
    labels = list(named)
    data = [named[label] for label in labels]
    rows = [[title, *(d["router"].get(key, "-") for d in data)] for title, key in (
        ("Router nets, first route", "route_pass:0__antenna__violating__nets"),
        ("Router pins, first route", "route_pass:0__antenna__violating__pins"),
        ("Router nets, final", "antenna__violating__nets"),
        ("Router pins, final", "antenna__violating__pins"),
        ("Diodes", "antenna_diodes_count"))]
    rows += [[title, *(d[key] for d in data)] for title, key in (
        ("Deck markers", "markers"), ("Deck groups", "groups"), ("Thin-gate markers", "thin_markers"),
        ("Thin-gate groups", "thin_groups"), ("`klt erc` violating gates", "gates"))]
    out = [table(["", *labels], rows)]

    keys = sorted({key[:2] for d in data for key in d["rules"]})
    rows = [[f"`{rule}` {layer}",
             *(f"{d['rules'][(rule, layer, 'markers')]} / {d['rules'][(rule, layer, 'groups')]}" for d in data)]
            for rule, layer in keys]
    out.append(table(["Rule and layer (markers / groups)", *labels], rows))

    layers = sorted({layer for d in data for layer in d["levels"]})
    out.append(table(["`klt erc` violating levels", *labels],
                     [[layer, *(d["levels"][layer] for d in data)] for layer in layers]))

    rows = []
    for title, key in (("Candidate nets", "nets"), ("Thin-gate candidate nets", "thin_nets")):
        rows.extend(net_rows(title, [d[key] for d in data]))
    out.append(table(["Deck nets against the first column", *labels], rows))
    out.append(table(["`klt erc` nets against the first column", *labels],
                     net_rows("Supported nets", [d["klt_nets"] for d in data])))
    ratios = [d["ratios"] for d in data]
    rows = []
    for key, baseline in sorted(ratios[0].items()):
        if any(key in trial and trial[key] > baseline for trial in ratios[1:]):
            rule, layer, net = key
            rows.append([f"`{rule}` {layer} `{net}`",
                         *(f"{trial[key]:.3f}" if key in trial else "—" for trial in ratios)])
    if rows:
        out.append(table(["Retained deck nets with a higher ratio than the first column", *labels], rows))
    return "\n\n".join(out)


def main():
    if len(sys.argv) < 3 or any("=" not in arg for arg in sys.argv[1:]):
        sys.exit("usage: compare_trials.py LABEL=classification.json LABEL=classification.json ...")
    named = {}
    for arg in sys.argv[1:]:
        label, path = arg.split("=", 1)
        named[label] = figures(json.loads(Path(path).read_text()))
    print(report(named))


if __name__ == "__main__":
    main()
