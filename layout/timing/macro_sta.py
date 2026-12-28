#!/usr/bin/env python3
"""Preliminary five-corner STA including the SRAM macro paths (issue #263).

    layout/timing/macro_sta.py NAME

NAME is a layout/timing/probe.sh run: its post-CTS ODB and request give the
design and clock period. layout/timing/macro_sta.tcl runs once per corner of
layout/timing/sram-liberty.lock.json; the reports, record.json and tables.md go
to build/timing/NAME/macro-sta/. A corner whose views are missing or unusable
is recorded as uncovered, with the reason and no slack. Exit 1 if any corner is
uncovered; negative slack is a result, not a failure.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from checkpoint import read_json, sha256, verified_checkpoint

ROOT = Path(__file__).resolve().parents[2]
CLASSES = {"std": "standard cells only", "enter": "into SRAM",
           "leave": "out of SRAM", "between": "SRAM to SRAM"}
# clock-gate enable checks are in the clk_i group here; "gated clock" stays
# as a probe so that an engine that groups them apart is seen
OTHER = ("ASYNC", "GATING")
Q_TABLE_PF = (0.020, 0.100)  # index_2 of every shipped Q arc
PIN_FAMILIES = ("A", "CEN", "D", "GWEN", "WEN", "Q")


def section(text, name):
    found = re.search(rf"===M263_{name}_BEGIN===\n(.*?)===M263_{name}_END===", text, re.DOTALL)
    if not found:
        raise ValueError(f"report has no {name} section")
    return found.group(1)


def path_result(block):
    """Worst path of one report_checks block, or None when it reports no path."""
    start = re.search(r"^Startpoint: (\S+)", block, re.MULTILINE)
    if not start:
        if block.strip() == "No paths found.":
            return None
        raise ValueError("path report has neither a startpoint nor an explicit no-path result")
    end = re.search(r"^Endpoint: (\S+)", block, re.MULTILINE)
    slack = re.search(r"^\s*(-?\d+\.\d+)\s+slack", block, re.MULTILINE)
    if not end or not slack:
        raise ValueError("path without an endpoint or a slack")
    result = {"slack_ns": float(slack.group(1)), "startpoint": start.group(1),
              "endpoint": end.group(1)}
    # the launch-to-capture data path: every pin line before the arrival time
    data = block.split("data arrival time")[0]
    pins = re.findall(r"[\^v] (\S+/\S+) \(", data)
    launch = [p for p in pins if p.startswith(start.group(1) + "/") and not p.endswith("/CLK")]
    into = [p for p in pins if p.startswith(end.group(1) + "/")]
    if launch:
        result["startpoint_pin"] = launch[0]
    if into:
        result["endpoint_pin"] = into[-1]
    # macro read arc (CLK to Q delay and cells it feeds) and macro input check
    arc = re.search(r"(-?\d+\.\d+)\s+-?\d+\.\d+ [\^v] \S+/Q\[\d+\] \(sram_256x32\)", data)
    if arc:
        result["clk_to_q_ns"] = float(arc.group(1))
        result["cells_after_q"] = len(re.findall(r"/(?:Z|ZN) \(", data[arc.end():]))
    check = re.search(r"(-?\d+\.\d+)\s+-?\d+\.\d+\s+library (?:setup|hold) time", block)
    if check:
        result["library_check_ns"] = float(check.group(1))
    return result


def pin_coverage(block):
    """Count coverage by family and retain the timed pin names for path checks."""
    timed = {"setup": set(), "hold": set()}
    out = {f: {"pins": 0, "setup": 0, "hold": 0} for f in PIN_FAMILIES}
    for line in block.splitlines():
        tag, name, port, setup, hold = line.split()
        family = port.split("[")[0]
        if tag != "pin" or family not in out:
            raise ValueError(f"unexpected pin coverage row: {line}")
        row = out[family]
        row["pins"] += 1
        for check, value in (("setup", setup), ("hold", hold)):
            if abs(float(value)) < 1e6:
                row[check] += 1
                timed[check].add(name)
    return out, timed


def q_loads(block):
    """Range of the Q net loads, and how many fall outside the SRAM table."""
    loads = [float(line.split()[-1]) for line in block.splitlines() if line.startswith("qload ")]
    if not loads:
        raise ValueError("no Q net load reported")
    return {"nets": len(loads), "min_pf": min(loads), "max_pf": max(loads),
            "below_table": sum(v < Q_TABLE_PF[0] for v in loads),
            "above_table": sum(v > Q_TABLE_PF[1] for v in loads)}


def path_gap(cls, path, timed_pins, macros):
    """Evidence needed for one setup or hold path in this design."""
    if path is None:
        return "no timed path"
    if cls in ("enter", "between"):
        if path["endpoint"] not in macros or "library_check_ns" not in path:
            return "missing SRAM input timing check"
        if path.get("endpoint_pin") not in timed_pins:
            return "SRAM endpoint pin has no finite slack"
    if cls in ("leave", "between"):
        if path["startpoint"] not in macros or "clk_to_q_ns" not in path:
            return "missing SRAM read CLK-to-Q arc"
        if path.get("startpoint_pin") not in timed_pins:
            return "SRAM launch pin has no finite slack"
    return None


class MissingPaths(ValueError):
    def __init__(self, missing, gaps):
        super().__init__("missing path evidence: " + ", ".join(missing))
        self.uncovered_paths = gaps


def parse(text, instances_expected):
    """Read the class results and reject any corner missing required timing evidence."""
    errors = re.findall(r"^(?:Error|\[ERROR|.*unknown path group).*", text, re.MULTILINE)
    if errors:
        raise ValueError(errors[0])
    instances = [line.split()[1:] for line in section(text, "INSTANCES").splitlines()
                 if line.startswith("instance ")]
    if len(instances) != instances_expected:
        raise ValueError(f"{len(instances)} SRAM instances, expected {instances_expected}")
    for name, library, cell in instances:
        if cell != "sram_256x32" or not library.startswith("sram_256x32__"):
            raise ValueError(f"instance {name} not resolved to the SRAM Liberty cell: {library} {cell}")
    paths = {c: {k: path_result(section(text, f"PATH_{c}_{k}")) for k in ("setup", "hold")}
             for c in CLASSES}
    pins, timed = pin_coverage(section(text, "PINS"))
    macros = {name for name, _, _ in instances}
    gaps = {}
    missing = []
    for cls, checks in paths.items():
        for check, path in checks.items():
            reason = path_gap(cls, path, timed[check], macros)
            if reason:
                gaps.setdefault(cls, {})[check] = reason
                if cls != "between" or path is not None:
                    missing.append(f"{CLASSES[cls]} {check} ({reason})")
    if missing:
        raise MissingPaths(missing, gaps)
    for check in ("setup", "hold"):
        worst = path_result(section(text, f"PATH_all_{check}"))
        classed = [p[check]["slack_ns"] for p in paths.values() if p[check]]
        if worst is None or not classed or abs(min(classed) - worst["slack_ns"]) > 1e-3:
            raise ValueError(f"worst clk_i {check} path is outside the path classes")
    other = {o: {k: path_result(section(text, f"OTHER_{o}_{k}")) for k in ("setup", "hold")}
             for o in OTHER}
    clocks = [line.split() for line in section(text, "MACRO_CLOCK").splitlines()
              if line.startswith("clk ")]
    if not clocks or any(len(clock) != 5 for clock in clocks):
        raise ValueError("missing macro clock arrival or slew")
    return {"instances": [{"instance": n, "library": lib, "cell": cell} for n, lib, cell in instances],
            "paths": paths, "other_paths": other,
            "pins": pins, "uncovered_paths": gaps,
            "macro_clock_arrival_ns": [min(float(c[3]) for c in clocks), max(float(c[2]) for c in clocks)],
            "macro_clock_slew_max_ns": max(float(c[4]) for c in clocks),
            "q_net_load": q_loads(section(text, "Q_NETS"))}


def fmt(result, field):
    if result is None:
        return ""
    if field == "slack_ns":
        return f"{result[field]:.4f}"
    return f"`{result.get(field + '_pin', result[field])}`"


def tables(record):
    out = ["| Logic corner | SRAM view | Offset (mV) | Path class | Check | Slack (ns) | Startpoint | Endpoint | Coverage |",
           "|---|---|---:|---|---|---:|---|---|---|"]
    for corner in record["corners"]:
        for cls, label in CLASSES.items():
            for check in ("setup", "hold"):
                result = corner["result"]["paths"][cls][check] if corner["covered"] else None
                reason = corner.get("uncovered_paths", {}).get(cls, {}).get(check)
                coverage = "covered" if result else f"uncovered ({reason or corner.get('reason', 'no timed path')})"
                start, end = fmt(result, "startpoint"), fmt(result, "endpoint")
                out.append(f"| `{corner['logic']}` | `{corner['sram']}` | {corner['voltage_offset_mv']:+d} "
                           f"| {label} | {check} | {fmt(result, 'slack_ns')} | {start} | {end} | {coverage} |")
    return "\n".join(out) + "\n"


def main(name):
    run = ROOT / "build/timing" / name
    request = read_json(run / "request.json")
    response = read_json(run / "response.json")
    lock = read_json(ROOT / "layout/timing/sram-liberty.lock.json")
    placed = read_json(ROOT / "layout/macro-views.lock.json")
    proof = verified_checkpoint(run, request, response, placed)
    views = Path(os.environ.get("SRAM_LIBERTY_OUT") or ROOT / "build/sram-liberty").resolve()
    for view in placed["files"] + lock["macro_identity"] + lock["supporting"]:
        if sha256(views / view["upstream"]) != view["sha256"]:
            raise ValueError(f"shared SRAM evidence differs from the lock: {view['upstream']}")
    library = request["pdk"]["cell_library"]
    variant = os.environ.get("PDK_VARIANT", "gf180mcuD")
    pdk = Path(os.environ.get("PDK_ROOT") or Path.home() / ".ciel") / variant
    odb = run / "out/soc_top_cts.odb"
    out = run / "macro-sta"
    out.mkdir(exist_ok=True)
    openroad = shutil.which("openroad")
    if not openroad:
        sys.exit("macro_sta: need openroad on PATH")
    netlist = (run / request["netlist"]).resolve()
    record = {
        "status": "preliminary pre-route STA; not signoff evidence",
        "design": {"netlist": os.path.relpath(netlist, ROOT), "netlist_sha256": proof["netlist_sha256"],
                   "checkpoint": "soc_top_cts.odb (post clock-tree synthesis, unrouted)",
                   "checkpoint_sha256": proof["checkpoint_sha256"], "request_corner": request["pdk"]["corner"],
                   "physical_views": proof["physical_views"], "request_sha256": proof["request_sha256"],
                   "response_sha256": proof["response_sha256"]},
        "tools": {"openroad": subprocess.run([openroad, "-version"], capture_output=True, text=True,
                                             check=True).stdout.strip(),
                  "klt_of_checkpoint": response["provenance"]["klt_version"]},
        "pdk": {"variant": variant, "sources": (pdk / "SOURCES").read_text().strip(),
                "cell_library": library},
        "sram_liberty_commit": lock["commit"],
        "constraints": {"clock": "clk_i", "period_ns": request["constraints"]["clock_period_ns"],
                        "clock_treatment": "propagated through the inserted clock tree; no uncertainty, derate or transition constraint",
                        "io": "no input or output delays; no case analysis; no timing exceptions"},
        "interconnect": "estimate_parasitics -placement, set_wire_rc -layer Metal2, one technology RC at every corner",
        "corners": [],
    }
    expected = len(request["macros"])
    for corner in lock["corners"]:
        std = pdk / "libs.ref" / library / "lib" / f"{library}__{corner['logic']}.lib"
        sram = views / corner["upstream"]
        entry = {k: corner[k] for k in ("logic", "sram", "voltage_offset_mv")}
        record["corners"].append(entry)
        try:
            for path in (std, sram):
                if not path.is_file():
                    raise ValueError(f"missing Liberty view {path.name}")
            entry["std_lib"] = {"file": std.name, "sha256": sha256(std)}
            entry["sram_lib"] = {"file": corner["upstream"], "sha256": sha256(sram)}
            if entry["sram_lib"]["sha256"] != corner["sha256"]:
                raise ValueError("SRAM Liberty digest differs from the lock")
            env = dict(os.environ, OPENROAD_MSTA_ODB=str(odb), OPENROAD_MSTA_STD_LIB=str(std),
                       OPENROAD_MSTA_SRAM_LIB=str(sram),
                       OPENROAD_MSTA_PERIOD=str(record["constraints"]["period_ns"]),
                       KLT_OPENROAD_INPUT_FILES="\n".join(map(str, (odb, std, sram))))
            done = subprocess.run([openroad, "-no_init", "-exit", "-threads",
                                   os.environ.get("LAYOUT_THREADS", "2"), "layout/timing/macro_sta.tcl"],
                                  cwd=ROOT, env=env, capture_output=True, text=True, check=False)
            report = out / f"{corner['logic']}.txt"
            report.write_text(done.stdout.replace(str(ROOT) + "/", "").replace(str(pdk.parent), "$PDK_ROOT"))
            (out / f"{corner['logic']}.stderr").write_text(done.stderr)
            if done.returncode:
                raise ValueError(f"openroad exit {done.returncode}")
            entry["report_sha256"] = sha256(report)
            result = parse(done.stdout, expected)
            entry["uncovered_paths"] = result.pop("uncovered_paths")
            entry.update(covered=True, result=result)
        except (ValueError, OSError) as error:
            entry.update(covered=False, reason=str(error))
            if isinstance(error, MissingPaths):
                entry["uncovered_paths"] = error.uncovered_paths
    (out / "record.json").write_text(json.dumps(record, indent=1) + "\n")
    (out / "tables.md").write_text(tables(record))
    print(tables(record))
    return 0 if all(c["covered"] for c in record["corners"]) else 1


if __name__ == "__main__":
    if len(sys.argv) != 2 or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", sys.argv[1]):
        sys.exit("usage: layout/timing/macro_sta.py NAME")
    try:
        sys.exit(main(sys.argv[1]))
    except (KeyError, OSError, ValueError) as error:
        sys.exit(f"macro_sta: {error}")
