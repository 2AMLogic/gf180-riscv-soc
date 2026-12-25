#!/usr/bin/env python3
"""Summarise a layout/timing/sta_probe.tcl report (issue #220) as JSON.

    openroad -no_init -exit layout/timing/sta_probe.tcl > sta.txt
    python3 -I layout/timing/parse_sta.py sta.txt

Reads the sections between the report's KLT220 markers: the worst slack,
total negative slack and clock latency with a propagated and with an ideal
clock, the reported paths with their launch and capture clock latency and
their cell and wire delay, and the setup-violating endpoints counted by the
first two levels of their instance path (three under the core).
"""
import json
import re
import sys

NUM = r"-?\d+(?:\.\d+)?"
PIN = re.compile(rf"^\s*((?:{NUM}\s+)*)([\^v]) (\S+) \((\S+)\)\s*$")
CLOCK_EDGE = re.compile(rf"^\s*({NUM})\s+({NUM})\s+clock \S+ \((?:rise|fall) edge\)\s*$")
CLOCK_LINE = re.compile(rf"^\s*(?:{NUM}\s+)+clock ")
SUMMARY_LINE = re.compile(rf"^\s*({NUM})\s+(data arrival time|data required time|slack \((?:VIOLATED|MET)\))\s*$")
VIOLATOR = re.compile(rf"^(\S+) \((\S+)\)\s+({NUM})\s+({NUM})\s+({NUM}) \(VIOLATED\)$")
WORST = re.compile(rf"^worst slack (max|min) ({NUM})$")
TNS = re.compile(rf"^tns (max|min) ({NUM})$")


def sections(text):
    found, current = {}, None
    for line in text.splitlines():
        mark = re.match(r"^===KLT220_([A-Z0-9_]+|BLOCK_[a-z_]+)_(BEGIN|END)===$", line)
        if mark:
            current = mark.group(1) if mark.group(2) == "BEGIN" else None
            found.setdefault(current or mark.group(1), [])
            continue
        if current is not None:
            found[current].append(line)
    return found


def pin_line(line):
    mark = PIN.match(line)
    if not mark:
        return None
    numbers = [float(x) for x in mark.group(1).split()]
    kind = "cell" if len(numbers) == 5 else "wire"
    return {"kind": kind, "delay": numbers[-2], "time": numbers[-1],
            "slew": numbers[-3], "fanout": numbers[0] if kind == "cell" else None,
            "pin": mark.group(3), "master": mark.group(4)}


def named(line, text):
    mark = re.match(rf"^\s*({NUM})\s+({NUM})\s+{re.escape(text)}\s*$", line)
    return (float(mark.group(1)), float(mark.group(2))) if mark else None


def time_of(line, text):
    mark = re.match(rf"^\s*({NUM})\s+{re.escape(text)}\s*$", line)
    return float(mark.group(1)) if mark else None


def block_of(pin):
    parts = pin.rsplit("/", 1)[0].split("/")
    parts = parts[:-1] if len(parts) > 1 else parts
    block = "/".join(parts[:2]) if len(parts) > 1 else parts[0]
    return block, (parts[2] if block == "u_core/u_cve2_core" and len(parts) > 2 else None)


def parse_path(lines):
    head = {}
    for line in lines[:4]:
        key, _, value = line.partition(": ")
        head[key] = value.split(" (")[0].strip()
    clocks = [i for i, line in enumerate(lines) if CLOCK_EDGE.match(line)]
    if len(clocks) != 2:
        return None
    first, second = clocks
    between = [row for row in (pin_line(line) for line in lines[first:second]) if row]
    launch_clk = f"{head['Startpoint']}/CLK"
    clk_index = next((i for i, row in enumerate(between) if row["pin"] == launch_clk), None)
    if clk_index is None:
        return None
    launch, data = between[:clk_index + 1], between[clk_index + 1:]
    capture = []
    for line in lines[second + 1:]:
        row = pin_line(line)
        if row:
            capture.append(row)
        elif line.strip() and not CLOCK_LINE.match(line):
            break
    arrival = required = slack = None
    setup = crpr = None
    for line in lines:
        mark = SUMMARY_LINE.match(line)
        if mark:
            if mark.group(2) == "data arrival time" and arrival is None:
                arrival = float(mark.group(1))
            elif mark.group(2) == "data required time" and required is None:
                required = float(mark.group(1))
            elif mark.group(2).startswith("slack"):
                slack = float(mark.group(1))
        if setup is None:
            setup = named(line, "library setup time")
        if crpr is None:
            crpr = named(line, "clock reconvergence pessimism")
    cells = [row for row in data if row["kind"] == "cell"]
    wires = [row for row in data if row["kind"] == "wire"]
    launch_edge = float(CLOCK_EDGE.match(lines[first]).group(2))
    capture_edge = float(CLOCK_EDGE.match(lines[second]).group(2))
    launch_latency = between[clk_index]["time"] - launch_edge
    capture_latency = capture[-1]["time"] - capture_edge if capture else None
    tree_cells = lambda rows: [row for row in rows[:-1] if row["kind"] == "cell" and row["master"] != "in"]
    launch_cells, capture_cells = tree_cells(launch), tree_cells(capture)
    return {
        "startpoint": head["Startpoint"], "endpoint": head["Endpoint"],
        "path_group": head["Path Group"], "path_type": head["Path Type"],
        "launch_latency_ns": launch_latency,
        "capture_latency_ns": capture_latency,
        "launch_clock_cell_delays_ns": round(sum(r["delay"] for r in launch_cells), 4),
        "capture_clock_cell_delays_ns": round(sum(r["delay"] for r in capture_cells), 4),
        "launch_clock_cells": [r["master"].split("__")[-1] for r in launch_cells],
        "capture_clock_cells": [r["master"].split("__")[-1] for r in capture_cells],
        "clk_to_q_ns": cells[0]["delay"] if cells else None,
        "cell_delay_ns": round(sum(r["delay"] for r in cells), 4),
        "wire_delay_ns": round(sum(r["delay"] for r in wires), 4),
        "logic_depth": max(len(cells) - 1, 0),
        "stages": [{"pin": r["pin"], "master": r["master"], "delay_ns": r["delay"],
                    "fanout": r["fanout"], "kind": r["kind"]} for r in data],
        "setup_time_ns": abs(setup[0]) if setup else None,
        "crpr_ns": crpr[0] if crpr else None,
        "arrival_ns": arrival, "required_ns": required, "slack_ns": slack,
        "skew_ns": None if capture_latency is None else round(capture_latency - launch_latency, 4),
    }


def parse_skew(lines):
    out = {}
    for line in lines:
        mark = re.match(rf"^\s*({NUM}) (source latency|target latency|CRPR|setup skew|hold skew)", line)
        if mark:
            out[mark.group(2)] = float(mark.group(1))
    return out


def parse_latency(lines):
    out, edge = {}, None
    for line in lines:
        mark = re.match(r"^\s*(rise|fall) -> (rise|fall)\s*$", line)
        if mark:
            edge = f"{mark.group(1)}->{mark.group(2)}"
            out[edge] = {}
        mark = re.match(rf"^\s*({NUM})?\s*({NUM})?\s+(latency|skew)\s*$", line)
        if mark and edge and (mark.group(1) or mark.group(2)):
            values = [float(x) for x in (mark.group(1), mark.group(2)) if x]
            out[edge][mark.group(3)] = values[-1]
            if mark.group(3) == "latency":
                out[edge]["latency_min"] = values[0]
    return out


def main():
    text = sys.stdin.read() if len(sys.argv) < 2 else open(sys.argv[1]).read()
    found = sections(text)
    header = {}
    for line in text.splitlines():
        mark = re.match(r"^(engine|odb|liberty|clock|top|cells|registers|clocks) (.*)$", line)
        if mark and not (mark.group(1) == "engine" and not mark.group(2).strip()):
            header[mark.group(1)] = mark.group(2)
        mark = re.match(r"^OpenROAD (\S+)\s*$", line)
        if mark and not header.get("engine"):
            header["engine"] = mark.group(1)

    def slack_of(name):
        for line in found.get(name, []):
            mark = WORST.match(line) or TNS.match(line)
            if mark:
                return float(mark.group(2))
        return None

    paths = [parse_path(chunk) for chunk in split_paths(found.get("PROP_PATHS", []))]
    violators = []
    for line in found.get("SETUP_VIOLATORS", []):
        mark = VIOLATOR.match(line)
        if mark:
            violators.append({"endpoint": mark.group(1), "required_ns": float(mark.group(3)),
                              "arrival_ns": float(mark.group(4)), "slack_ns": float(mark.group(5))})
    by_block, tns_block, by_sub = {}, {}, {}
    for v in violators:
        block, sub = block_of(v["endpoint"])
        by_block[block] = by_block.get(block, 0) + 1
        tns_block[block] = round(tns_block.get(block, 0.0) + v["slack_ns"], 4)
        if sub:
            key = f"{block}/{sub}"
            by_sub[key] = by_sub.get(key, 0) + 1
    def count(name):
        return sum(1 for line in found.get(name, []) if VIOLATOR.match(line))
    worst = paths[0] if paths else None
    block_worst = []
    for name in found:
        if name.startswith("BLOCK_"):
            for chunk in split_paths(found[name]):
                path = parse_path(chunk)
                if path:
                    path["block"] = name[len("BLOCK_"):]
                    block_worst.append({k: v for k, v in path.items() if k != "stages"})
    block_worst.sort(key=lambda p: p["slack_ns"])
    result = {
        "header": header,
        "propagated": {
            "worst_setup_slack_ns": slack_of("PROP_WORST"), "tns_ns": slack_of("PROP_TNS"),
            "worst_hold_slack_ns": slack_of("PROP_HOLD"), "skew_report": parse_skew(found.get("PROP_SKEW", [])),
            "latency_report": parse_latency(found.get("PROP_LATENCY", [])),
        },
        "ideal": {"worst_setup_slack_ns": slack_of("IDEAL_WORST"), "tns_ns": slack_of("IDEAL_TNS"),
                  "worst_hold_slack_ns": slack_of("IDEAL_HOLD")},
        "setup_violating_endpoints": len(violators),
        "setup_violating_endpoints_by_block": dict(sorted(by_block.items(), key=lambda kv: -kv[1])),
        "tns_by_block_ns": dict(sorted(tns_block.items(), key=lambda kv: kv[1])),
        "core_violating_endpoints_by_subblock": dict(sorted(by_sub.items(), key=lambda kv: -kv[1])),
        "recovery_violating_endpoints": count("RECOVERY_VIOLATORS"),
        "clock_gating_violating_endpoints": count("GATING_VIOLATORS"),
        "worst_path_skew_share": None if not worst or worst["skew_ns"] is None else {
            "slack_ns": worst["slack_ns"], "skew_ns": worst["skew_ns"],
            "slack_at_zero_skew_ns": round(worst["slack_ns"] - worst["skew_ns"], 4)},
        "paths": [{k: v for k, v in p.items() if k != "stages"} for p in paths if p],
        "block_worst": block_worst,
    }
    json.dump(result, sys.stdout, indent=1)
    sys.stdout.write("\n")


def split_paths(lines):
    chunk = []
    for line in lines:
        if line.startswith("Startpoint:") and chunk:
            yield chunk
            chunk = []
        chunk.append(line)
    if chunk:
        yield chunk


if __name__ == "__main__":
    main()
