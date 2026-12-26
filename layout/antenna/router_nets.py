#!/usr/bin/env python3
"""List the nets the router's own antenna check flags, pass by pass, from the
route stage's OpenROAD log.

    python3 -I layout/antenna/router_nets.py <route stdout.log> <out.json>

`check_antennas -verbose` prints one block per violating net, one entry per
violating pin and, per layer, the partial ratio against its required ratio;
the violated line ends in `(VIOLATED)`. klt scopes each antenna repair pass
between a `KLT_ANTENNA_REPAIR_PASS pass=<k> of <n>` line and its `Found <n>
net violations.` summary, and the final check between the
`KLT_ANTENNA_VIOLATIONS` markers. Only the pins with a line marked VIOLATED
are kept, so the record states, per net and pin, the layer, the router's
model, the measured ratio and the limit it exceeded. Net names are as the log prints them.
"""
import json
import re
import sys
from pathlib import Path

PASS = re.compile(r"KLT_ANTENNA_REPAIR_PASS pass=(\d+) of (\d+)")
FINAL = "===KLT_ANTENNA_VIOLATIONS_BEGIN==="
NET = re.compile(r"^Net: (\S+)")
PIN = re.compile(r"^\s+Pin:\s+(\S+) \((\S+)\)")
LAYER = re.compile(r"^\s+Layer: (\S+)")
LINE = re.compile(r"^\s+(Partial area ratio|Required ratio):\s+([\d.]+)(.*)$")


def parse(text):
    passes = []
    state = None
    net = None
    pin = None
    layer = None
    partial = None
    for line in text.splitlines():
        match = PASS.match(line)
        if match:
            state = {"repair_pass": int(match.group(1)), "of": int(match.group(2)), "nets": {}}
            passes.append(state)
            net = pin = layer = partial = None
            continue
        if line.startswith(FINAL):
            state = {"repair_pass": None, "of": None, "nets": {}}
            passes.append(state)
            net = pin = layer = None
            continue
        if state is None:
            continue
        found = re.match(r"\[INFO ANT-000[12]\] Found (\d+) (net|pin) violations", line)
        if found:
            state[found.group(2) + "_violations"] = int(found.group(1))
            net = pin = layer = None
            continue
        match = NET.match(line)
        if match:
            net = state["nets"].setdefault(match.group(1), [])
            pin = layer = None
            continue
        if net is None:
            continue
        match = PIN.match(line)
        if match:
            pin = {"pin": match.group(1), "master": match.group(2), "violated_levels": []}
            net.append(pin)
            layer = None
            continue
        if pin is None:
            continue
        match = LAYER.match(line)
        if match:
            layer = match.group(1)
            partial = None
            continue
        match = LINE.match(line)
        if match and layer is not None:
            if match.group(1) == "Partial area ratio":
                partial = float(match.group(2))
            elif "(VIOLATED)" in match.group(3) and partial is not None:
                model = re.search(r"\((.+?)\)\s*\(VIOLATED\)", match.group(3)).group(1)
                pin["violated_levels"].append({"layer": layer, "model": model, "ratio": partial,
                                               "limit": float(match.group(2))})
                partial = None
    for state in passes:
        # The verbose listing prints every pin of a violating net; only the
        # pins with a violated level are the pin violations of its summary.
        for name, pins in state["nets"].items():
            state["nets"][name] = [pin for pin in pins if pin["violated_levels"]]
    return passes


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__.strip().splitlines()[0])
    text = Path(sys.argv[1]).read_text()
    passes = parse(text)
    for state in passes:
        pins = sum(len(p) for p in state["nets"].values())
        if "net_violations" not in state:
            sys.exit("router_nets: a pass has no summary line")
        if len(state["nets"]) != state["net_violations"] or pins != state["pin_violations"]:
            sys.exit(f"router_nets: pass {state['repair_pass']} parsed {len(state['nets'])} nets and {pins} pins, "
                     f"the log says {state['net_violations']} and {state['pin_violations']}")
    Path(sys.argv[2]).write_text(json.dumps({
        "schema": "gf180-riscv-soc.router-antenna-nets/1",
        "source": "the route stage's OpenROAD log (check_antennas -verbose), kept by the antenna record",
        "passes": passes,
    }, indent=1) + "\n")
    print("router_nets:", ", ".join(f"pass {s['repair_pass']}: {s['net_violations']} nets, {s['pin_violations']} pins"
                                    for s in passes))


if __name__ == "__main__":
    main()
