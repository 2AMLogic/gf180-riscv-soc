#!/usr/bin/env python3
"""List the nets the router's own antenna check flags, pass by pass, from the
route stage's OpenROAD log.

    python3 -I layout/antenna/router_nets.py <route stdout.log> <route metrics.json> <out.json>

`check_antennas -verbose` prints one block per violating net, one entry per
violating pin and, per layer, the partial ratio against its required ratio;
the violated line ends in `(VIOLATED)`. klt brackets the report before each
repair with `KLT_ANTENNA_CANDIDATES` markers and the final check with
`KLT_ANTENNA_VIOLATIONS` markers. The final check runs without `-verbose`:
a nonzero summary with no listing is recorded with `"nets": null` to mark
the net and pin details as unavailable. Keep only pins with a violated
level, and check the pass sequence and counts against the route metrics.
"""
import json
import re
import sys
from pathlib import Path

NET_LIST = "soc_top.router-antenna.json"
ROUTE_METRICS = Path("route/soc_top_route_metrics.json")
SCHEMA = "gf180-riscv-soc.router-antenna-nets/1"
REPAIR_BEGIN = "===KLT_ANTENNA_CANDIDATES_BEGIN==="
FINAL_BEGIN = "===KLT_ANTENNA_VIOLATIONS_BEGIN==="
BLOCK_END = {
    REPAIR_BEGIN: "===KLT_ANTENNA_CANDIDATES_END===",
    FINAL_BEGIN: "===KLT_ANTENNA_VIOLATIONS_END===",
}
PASS = re.compile(r"KLT_ANTENNA_REPAIR_PASS pass=(\d+) of (\d+)\s*")
SUMMARY = re.compile(r"\[INFO ANT-000[12]\] Found (\d+) (net|pin) violations")
NET = re.compile(r"^Net: (\S+)")
PIN = re.compile(r"^\s+Pin:\s+(\S+) \((\S+)\)")
LAYER = re.compile(r"^\s+Layer: (\S+)")
LINE = re.compile(r"^\s+(Partial area ratio|Required ratio):\s+([\d.]+)(.*)$")


def router_passes(metrics):
    """The router counts after each detailed route pass, starting at pass 0."""
    passes = sorted({int(m.group(1)) for key in metrics
                     if (m := re.fullmatch(r"route_pass:(\d+)__antenna__violating__nets", key))})
    return [{"detailed_route_pass": index,
             "antenna_violating_nets": metrics[f"route_pass:{index}__antenna__violating__nets"],
             "antenna_violating_pins": metrics.get(f"route_pass:{index}__antenna__violating__pins")}
            for index in passes]


def parse_block(lines, repair):
    state = {"repair_pass": None, "of": None, "nets": {}}
    if repair:
        header = PASS.fullmatch(next(lines, ""))
        if header is None:
            raise ValueError("antenna candidates block is missing its repair pass header")
        state["repair_pass"], state["of"] = map(int, header.groups())

    net = None
    pin = None
    layer = None
    partial = None
    for line in lines:
        found = SUMMARY.match(line)
        if found:
            key = found.group(2) + "_violations"
            if key in state:
                raise ValueError(f"duplicate {key} summary line in antenna block")
            state[key] = int(found.group(1))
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
    # The verbose listing prints every pin of a violating net.
    for name, pins in state["nets"].items():
        state["nets"][name] = [pin for pin in pins if pin["violated_levels"]]
    if not repair and not state["nets"] and (state.get("net_violations") or state.get("pin_violations")):
        state["nets"] = None
    return state


def logical_lines(lines):
    """The lines splitlines() gives for the whole text, read one line at a time.

    File iteration splits on newlines only, so each line read is split again
    for the other separators.
    """
    for line in lines:
        yield from line.splitlines()


def parse(lines):
    passes = []
    block = None
    block_lines = []
    for line in lines:
        if line in BLOCK_END:
            if block is not None:
                raise ValueError(f"unterminated antenna block: {block}")
            block, block_lines = line, []
        elif line in BLOCK_END.values():
            if block is None or line != BLOCK_END[block]:
                raise ValueError(f"unexpected antenna block end: {line}")
            passes.append(parse_block(iter(block_lines), repair=block == REPAIR_BEGIN))
            block = None
        elif block is not None:
            block_lines.append(line)
    if block is not None:
        raise ValueError(f"unterminated antenna block: {block}")
    return passes


def validate_passes(passes, metrics):
    route = router_passes(metrics)
    count = len(route)
    if [step["detailed_route_pass"] for step in route] != list(range(count)):
        raise ValueError("route metrics must list consecutive detailed route passes from pass 0")
    # The log's repair pass k checks the results of detailed route pass k - 1.
    order = [state["repair_pass"] for state in passes]
    if order != [*range(1, count + 1), None]:
        raise ValueError(f"expected {count} ordered repair passes followed by the final block, got {order}")
    expected_counts = [(step["antenna_violating_nets"], step["antenna_violating_pins"]) for step in route]
    expected_counts.append((metrics.get("antenna__violating__nets"), metrics.get("antenna__violating__pins")))
    for state, expected in zip(passes, expected_counts):
        index = state["repair_pass"]
        label = "final block" if index is None else f"repair pass {index}"
        if state["of"] != (None if index is None else count):
            raise ValueError(f"{label} has an inconsistent repair pass total")
        if any(type(value) is not int or value < 0 for value in expected):
            raise ValueError(f"route metrics are missing valid net and pin counts for {label}")
        reported = state.get("net_violations"), state.get("pin_violations")
        if any(type(value) is not int for value in reported) or reported != expected:
            raise ValueError(f"{label} reports {reported} (nets, pins), route metrics say {expected}")
        nets = state["nets"]
        if index is None and nets is None and expected != (0, 0):
            continue
        if not isinstance(nets, dict) or any(not isinstance(pins, list) for pins in nets.values()):
            raise ValueError(f"{label} has an invalid net listing")
        actual = len(nets), sum(len(pins) for pins in nets.values())
        if actual != expected:
            raise ValueError(f"{label} lists {actual} (nets, pins), route metrics say {expected}")
        if any(not pins or any(not pin["violated_levels"] for pin in pins) for pins in nets.values()):
            raise ValueError(f"{label} lists a net or pin without a violated level")


def validate_record(path, metrics_path):
    """The passes of the net list at `path`, checked against the route metrics."""
    record = json.loads(path.read_text())
    if record["schema"] != SCHEMA:
        raise ValueError("unexpected router net list schema")
    validate_passes(record["passes"], json.loads(metrics_path.read_text()))
    return record["passes"]


def main():
    if len(sys.argv) != 4:
        sys.exit("usage: router_nets.py ROUTE_LOG ROUTE_METRICS OUTPUT_JSON")
    log, metrics, out = map(Path, sys.argv[1:])
    try:
        with log.open() as stream:
            passes = parse(logical_lines(stream))
        validate_passes(passes, json.loads(metrics.read_text()))
        out.write_text(json.dumps({
            "schema": SCHEMA,
            "source": "the route stage's OpenROAD log (check_antennas -verbose), kept by the antenna record",
            "passes": passes,
        }, indent=1) + "\n")
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f"router_nets: {error}")
    print(f"router_nets: validated {len(passes) - 1} repair passes and the final block")


if __name__ == "__main__":
    main()
