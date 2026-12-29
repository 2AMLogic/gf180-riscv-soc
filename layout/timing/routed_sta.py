#!/usr/bin/env python3
"""Preliminary post-route STA of the adopted SoC with the SRAM views (issue #277).

    layout/timing/routed_sta.py

Restores the adopted shard's routed DEF by digest, extracts RC from its wires at
the three OpenRCX interconnect corners, and times every logic/SRAM pair of
layout/timing/sram-liberty.lock.json at 40 and 80 ns. Needs the views of
layout/fetch-sram-views.sh and layout/timing/fetch-sram-liberty.sh, openroad,
klt (only to restore a missing input) and the pinned PDK. Work files go to
build/timing/routed-sta/, the record to layout/timing/runs/routed-sta/.
A missing or mismatched input stops the run; negative slack is a result.
"""
import csv
import gzip
import io
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from checkpoint import read_json, sha256
from macro_sta import CLASSES, parse, section

ROOT = Path(__file__).resolve().parents[2]
SHARD = "rs-20261229T012839Z-8259ef84/s00"
MANIFEST = ROOT / "layout/out/antenna-trials/artifacts.manifest.json"
BUNDLE = ROOT / "build/fleet-run" / SHARD / "files/build/fleet"
# name: (digest, path in the shard's files/build/fleet, committed copy)
ADOPTED = {
    "def": ("74e1226ecbb55b171af819e98e5283f4625e0438dc411ac774b16cd3617ef35a",
            "run/soc_top.def", None),
    "verilog": ("bd7087e0d9528d3fd53c0823cbba733928ce5e4dee64217daf6548343e377d59",
                "run/soc_top.v", "layout/out/route/soc_top.v"),
    "gds": ("dbbd6465755c1a43abe6f2be9ad95424150d07b2590e9f1c37f98708fbfa4a38",
            "soc_top.gds", "layout/out/soc_top.gds"),
}
PERIODS = (40, 80)
RC_CORNERS = ("nom", "min", "max")
PRE_ROUTE = ROOT / "layout/timing/runs/macro-sta/record.json"
OUT = ROOT / "layout/timing/runs/routed-sta"


def plain(name):
    """One spelling for a DEF, ODB, SPEF or OpenSTA name."""
    return name.replace("\\", "")


def manifest_digest(manifest, name):
    found = [e["sha256"] for e in manifest["entries"] if e.get("name") == name]
    if len(found) != 1:
        raise ValueError(f"manifest lists {name} {len(found)} times, expected once")
    return found[0]


def require_digest(path, digest, what):
    if not path.is_file():
        raise ValueError(f"missing {what}: {path}")
    actual = sha256(path)
    if actual != digest:
        raise ValueError(f"{what} digest mismatch: {path} is {actual}, expected {digest}")


def adopted_inputs(root=ROOT, bundle=BUNDLE, manifest=None, restore=True, adopted=None):
    """Verify the three adopted artifacts against one shard; restore absent ones."""
    manifest = manifest or read_json(MANIFEST)
    paths = {}
    for kind, (digest, member, committed) in (adopted or ADOPTED).items():
        name = f"{SHARD}/files/build/fleet/{member}"
        if manifest_digest(manifest, name) != digest:
            raise ValueError(f"manifest digest of {name} is not the adopted {kind}")
        path = bundle / member
        if restore and not path.is_file():
            path.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["klt", "artifact", "get", digest, "-o", str(path)], check=False,
                           capture_output=True)
        require_digest(path, digest, f"shard {kind}")
        if committed:
            require_digest(root / committed, digest, f"committed {kind}")
        paths[kind] = path
    return paths


def read_nets(path):
    nets = {}
    for line in path.read_text().splitlines():
        name, sigtype, routed, *terms = plain(line).split("\t")
        nets[name] = {"type": sigtype, "routed": routed == "1",
                      "terms": [tuple(t.split("|")) for t in terms if t]}
    return nets


def classify_nets(nets, clock_port="clk_i"):
    """Eligible (timable signal), clock, SRAM-facing and antenna-diode net sets."""
    eligible = {n for n, d in nets.items()
                if d["type"] not in ("POWER", "GROUND") and len(d["terms"]) > 1}
    sram = {n for n in eligible if any(m == "sram_256x32" for _, m, _ in nets[n]["terms"])}
    diode = {n for n in eligible if any(m.endswith("__antenna") for _, m, _ in nets[n]["terms"])}
    outputs = {}
    for name, data in nets.items():
        for term, master, direction in data["terms"]:
            if master and direction == "OUTPUT":
                outputs.setdefault(term.rsplit("/", 1)[0], []).append(name)
    clock, todo = set(), [clock_port]
    while todo:
        net = todo.pop()
        if net in clock or net not in nets:
            continue
        clock.add(net)
        for term, master, direction in nets[net]["terms"]:
            # the tree runs through gates and clock gates and ends at storage
            if master and direction == "INPUT" and not re.search(r"__(s?dff|lat)|sram_|__antenna", master):
                todo.extend(outputs.get(term.rsplit("/", 1)[0], []))
    return {"eligible": eligible, "clock": clock & eligible, "sram_facing": sram, "antenna_diode": diode}


def spef_nets(path):
    """Names of the nets the SPEF gives a resistance network."""
    names, annotated, current = {}, set(), None
    in_map = False
    with path.open() as handle:
        for line in handle:
            if line.startswith("*NAME_MAP"):
                in_map = True
            elif line.startswith(("*PORTS", "*D_NET")):
                in_map = False
            if in_map and re.match(r"\*\d+ ", line):
                key, value = line.split()
                names[key] = value
            elif line.startswith("*D_NET"):
                token = line.split()[1]
                current = plain(names.get(token, token))
            elif line.startswith("*RES") and current:
                annotated.add(current)
    return annotated


def coverage(groups, annotated):
    return {group: {"eligible": len(nets), "annotated": len(nets & annotated),
                    "missing": sorted(nets - annotated)}
            for group, nets in groups.items()}


def pin_index(nets):
    return {term: name for name, data in nets.items() for term, _, _ in data["terms"]}


def path_nets(block, pins):
    """Nets of every pin a path report names, clock path included."""
    found = re.findall(r"[\^v] (\S+) \(", plain(block))
    return {pins[pin] for pin in found if pin in pins}


def violations(block, nets, pins):
    """Rows of report_check_types -violators, joined to net and driver cell."""
    rows, kind = [], None
    for line in block.splitlines():
        heading = re.match(r"\s*max (slew|cap\w*)\s*$", line)
        if heading:
            kind = "max_transition" if heading.group(1) == "slew" else "max_capacitance"
            continue
        row = re.match(r"(\S+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s+\(VIOLATED\)", line)
        if not row:
            if "VIOLATED" in line:
                raise ValueError(f"unparsed violation row: {line}")
            continue
        if not kind:
            raise ValueError("violation row before its table heading")
        pin = plain(row.group(1))
        net = pins.get(pin, "")
        drivers = [(t, m) for t, m, d in nets.get(net, {}).get("terms", [])
                   if d == ("OUTPUT" if m else "INPUT")]
        own = [m for t, m, _ in nets.get(net, {}).get("terms", []) if t == pin]
        rows.append({"check": kind, "pin": pin, "net": net,
                     "driver_cell": (drivers[0][1] or "top-level port") if drivers else "unsupported (no single driver)",
                     "pin_cell": own[0] if own else "",
                     "limit": float(row.group(2)), "value": float(row.group(3)),
                     "slack": float(row.group(4))})
    return rows


def periods(text):
    """Split one report into the text of each clock period."""
    parts = re.split(r"^===PERIOD (\d+)===$", text, flags=re.MULTILINE)
    return parts[0], {int(parts[i]): parts[i + 1] for i in range(1, len(parts), 2)}


def openroad(script, env, inputs, log):
    env = dict(os.environ, **env, KLT_OPENROAD_INPUT_FILES="\n".join(map(str, inputs)))
    done = subprocess.run(["openroad", "-no_init", "-exit", "-threads",
                           os.environ.get("LAYOUT_THREADS", "2"), script],
                          cwd=ROOT, env=env, capture_output=True, text=True, check=False)
    log.write_text(done.stdout + done.stderr)
    errors = re.findall(r"^(?:Error|\[ERROR).*", done.stdout + done.stderr, re.MULTILINE)
    if done.returncode or errors:
        raise ValueError(f"openroad failed ({done.returncode}) {errors[:1]}; see {log}")
    return done.stdout


def main():
    if not shutil.which("openroad"):
        sys.exit("routed_sta: need openroad on PATH")
    inputs = adopted_inputs()
    lock = read_json(ROOT / "layout/timing/sram-liberty.lock.json")
    placed = read_json(ROOT / "layout/macro-views.lock.json")
    views = Path(os.environ.get("SRAM_LIBERTY_OUT") or ROOT / "build/sram-liberty").resolve()
    for view in placed["files"] + lock["macro_identity"] + lock["supporting"] + lock["corners"]:
        require_digest(views / view["upstream"], view["sha256"], "SRAM view")
    lef = next(f for f in placed["files"] if f["dest"].endswith(".lef"))
    sram_lef = ROOT / "build/sram" / lef["dest"]
    require_digest(sram_lef, lef["sha256"], "placed SRAM LEF")

    variant = os.environ.get("PDK_VARIANT", "gf180mcuD")
    pdk = Path(os.environ.get("PDK_ROOT") or Path.home() / ".ciel") / variant
    os.environ.setdefault("PDK_ROOT", str(pdk.parent))
    library = read_json(ROOT / "layout/place_and_route.json")["pdk"]["cell_library"]
    ref = pdk / "libs.ref" / library
    work = ROOT / "build/timing/routed-sta"
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    rc = {}
    for name in RC_CORNERS:
        tlef = ref / "techlef" / f"{library}__{name}.tlef"
        rules = pdk / "libs.tech/librelane" / f"rules.openrcx.{variant}.{name}"
        cell_lef = ref / "lef" / f"{library}.lef"
        files = {k: work / f"{name}.{k}" for k in ("spef", "odb", "nets", "log")}
        env = {f"OPENROAD_RSTA_{k}": str(v) for k, v in (
            ("TLEF", tlef), ("CELL_LEF", cell_lef), ("SRAM_LEF", sram_lef), ("DEF", inputs["def"]),
            ("RULES", rules), ("RC", name), ("SPEF", files["spef"]), ("ODB", files["odb"]),
            ("NETS", files["nets"]))}
        print(f"extract {name}", flush=True)
        openroad("layout/timing/routed_extract.tcl", env,
                 (tlef, cell_lef, sram_lef, inputs["def"], rules), files["log"])
        nets = read_nets(files["nets"])
        groups = classify_nets(nets)
        annotated = spef_nets(files["spef"])
        rc[name] = {"files": files, "nets": nets, "pins": pin_index(nets), "groups": groups,
                    "annotated": annotated,
                    "record": {"rules": rules.name, "rules_sha256": sha256(rules),
                               "tech_lef": tlef.name, "tech_lef_sha256": sha256(tlef),
                               "spef_nets": len(annotated),
                               "unrouted_eligible_nets": sorted(
                                   n for n in groups["eligible"] if not nets[n]["routed"]),
                               "coverage": coverage(groups, annotated)}}
    record = {
        "status": "preliminary post-route STA; not signoff evidence; outside item 5",
        "source_shard": SHARD,
        "adopted_sha256": {k: v[0] for k, v in ADOPTED.items()},
        "tools": {"openroad": subprocess.run(["openroad", "-version"], capture_output=True,
                                             text=True, check=True).stdout.strip(),
                  "extractor": "OpenRCX (extract_parasitics)"},
        "pdk": {"variant": variant, "sources": (pdk / "SOURCES").read_text().strip(),
                "cell_library": library, "cell_lef_sha256": sha256(ref / "lef" / f"{library}.lef")},
        "scripts_sha256": {p: sha256(ROOT / "layout/timing" / p) for p in
                           ("routed_sta.py", "routed_sta.tcl", "routed_extract.tcl", "macro_sta.py")},
        "sram_liberty_commit": lock["commit"],
        "constraints": {"clock": "clk_i", "periods_ns": list(PERIODS), "duty": "50 %",
                        "clock_treatment": "propagated through the routed clock tree with extracted RC; "
                                           "no uncertainty, derate or transition constraint",
                        "io": "no input or output delays; no case analysis; no timing exceptions"},
        "interconnect": {"method": "OpenRCX on the routed DEF wires and vias, SPEF back-annotated with "
                                   "read_spef; every RC corner is run against every logic corner",
                         "corners": {n: rc[n]["record"] for n in RC_CORNERS}},
        "runs": [],
    }
    rows = []
    for corner in lock["corners"]:
        std = ref / "lib" / f"{library}__{corner['logic']}.lib"
        sram = views / corner["upstream"]
        for name in RC_CORNERS:
            data = rc[name]
            stem = f"{corner['logic']}.{name}"
            env = {"OPENROAD_RSTA_ODB": str(data["files"]["odb"]), "OPENROAD_RSTA_STD_LIB": str(std),
                   "OPENROAD_RSTA_SRAM_LIB": str(sram), "OPENROAD_RSTA_SPEF": str(data["files"]["spef"]),
                   "OPENROAD_RSTA_PERIODS": " ".join(map(str, PERIODS))}
            print(f"sta {stem}", flush=True)
            text = openroad("layout/timing/routed_sta.tcl", env,
                            (data["files"]["odb"], data["files"]["spef"], std, sram),
                            work / f"{stem}.log")
            text = text.replace(str(ROOT) + "/", "").replace(str(pdk.parent), "$PDK_ROOT")
            report = OUT / f"{stem}.txt.gz"
            report.write_bytes(gzip.compress(text.encode(), mtime=0))
            head, by_period = periods(text)
            if sorted(by_period) != list(PERIODS):
                raise ValueError(f"{stem}: report does not hold both periods")
            run = {"logic": corner["logic"], "sram": corner["sram"],
                   "voltage_offset_mv": corner["voltage_offset_mv"], "rc": name,
                   "std_lib_sha256": sha256(std), "sram_lib_sha256": corner["sha256"],
                   "report_sha256": sha256(report),
                   "annotation_report": section(head, "ANNOTATION").strip(), "periods": {}}
            limiting = set()
            for period, block in by_period.items():
                result = parse(block, 8)
                gaps = result.pop("uncovered_paths")
                for cls, checks in result["paths"].items():
                    for check, path in checks.items():
                        if path:
                            used = path_nets(section(block, f"PATH_{cls}_{check}"), data["pins"])
                            limiting |= used
                            path["nets"] = len(used)
                            path["nets_without_rc"] = sorted(used - data["annotated"])
                run["periods"][str(period)] = {"result": result, "uncovered_paths": gaps}
            run["limiting_path_nets"] = {"count": len(limiting),
                                         "without_rc": sorted(limiting - data["annotated"])}
            found = violations(section(head, "LIMITS"), data["nets"], data["pins"])
            summary = {}
            for kind in ("max_transition", "max_capacitance"):
                chosen = [r for r in found if r["check"] == kind]
                on = {r["net"] for r in chosen}
                summary[kind] = {"violating_pins": len(chosen), "violating_nets": len(on),
                                 "nets_on_reported_worst_paths": len(on & limiting),
                                 "nets_with_antenna_diodes": len(on & data["groups"]["antenna_diode"])}
            run["limits"] = summary
            for r in found:
                rows.append({"logic": corner["logic"], "rc": name, **r,
                             "on_worst_path": int(r["net"] in limiting),
                             "antenna_diode_net": int(r["net"] in data["groups"]["antenna_diode"])})
            record["runs"].append(run)
    table = OUT / "violations.csv.gz"
    fields = ["logic", "rc", "check", "pin", "net", "driver_cell", "pin_cell", "limit", "value",
              "slack", "on_worst_path", "antenna_diode_net"]
    with table.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as packed:
        with io.TextIOWrapper(packed, newline="") as handle:
            writer = csv.DictWriter(handle, fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    record["violations_sha256"] = sha256(table)
    record["pre_route_record_sha256"] = sha256(PRE_ROUTE)
    (OUT / "record.json").write_text(json.dumps(record, indent=1) + "\n")
    (OUT / "tables.md").write_text(tables(record, read_json(PRE_ROUTE)))
    return 0


def slack(run, period, cls, check):
    path = run["periods"][str(period)]["result"]["paths"][cls][check]
    return None if path is None else path["slack_ns"]


def worst_over_rc(record, logic, period, cls, check):
    """(slack, run) of the lowest slack across the RC corners, or (None, None)."""
    found = [(slack(r, period, cls, check), r) for r in record["runs"] if r["logic"] == logic]
    found = [f for f in found if f[0] is not None]
    return min(found, key=lambda f: f[0]) if found else (None, None)


def tables(record, pre):
    logics = list(dict.fromkeys(r["logic"] for r in record["runs"]))
    keys = [(c, k) for c in ("std", "enter", "leave", "between") for k in ("setup", "hold")]
    out = ["## Worst slack per corner (ns, lowest over the three RC corners)", "",
           "| Period | Logic corner | Std setup | Std hold | Into setup | Into hold | Out setup | Out hold | SRAM to SRAM |",
           "|---:|---|---:|---:|---:|---:|---:|---:|---|"]
    for period in PERIODS:
        for logic in logics:
            cells = []
            for cls, check in keys[:6]:
                value, _ = worst_over_rc(record, logic, period, cls, check)
                cells.append("" if value is None else f"{value:+.2f}")
            between = [worst_over_rc(record, logic, period, "between", k)[0] for k in ("setup", "hold")]
            cells.append("no path" if between == [None, None] else str(between))
            out.append(f"| {period} | `{logic}` | " + " | ".join(cells) + " |")
    out += ["", "## Worst path per class", "",
            "The RC column names the corner that gives the lowest slack.", "",
            "| Period | Logic corner | Path class | Check | Slack (ns) | RC | Startpoint | Endpoint |",
            "|---:|---|---|---|---:|---|---|---|"]
    for period in PERIODS:
        for logic in logics:
            for cls, check in keys:
                value, run = worst_over_rc(record, logic, period, cls, check)
                if run is None:
                    reason = next(r for r in record["runs"] if r["logic"] == logic)[
                        "periods"][str(period)]["uncovered_paths"].get(cls, {}).get(check, "no timed path")
                    out.append(f"| {period} | `{logic}` | {CLASSES[cls]} | {check} |  |  | uncovered: {reason} |  |")
                    continue
                path = run["periods"][str(period)]["result"]["paths"][cls][check]
                out.append(f"| {period} | `{logic}` | {CLASSES[cls]} | {check} | {value:.4f} | {run['rc']} "
                           f"| `{path.get('startpoint_pin', path['startpoint'])}` "
                           f"| `{path.get('endpoint_pin', path['endpoint'])}` |")
    before = {c["logic"]: c["result"]["paths"] for c in pre["corners"] if c["covered"]}
    out += ["", "## Routed minus pre-route at 40 ns (ns; positive is more slack routed)", "",
            "Each cell is pre-route slack → routed slack at `nom` RC (delta).", "",
            "| Logic corner | Path class | Check | Pre-route | Routed nom | Delta | Routed min..max RC |",
            "|---|---|---|---:|---:|---:|---|"]
    for logic in logics:
        for cls, check in keys[:6]:
            runs = {r["rc"]: slack(r, 40, cls, check) for r in record["runs"] if r["logic"] == logic}
            old = before.get(logic, {}).get(cls, {}).get(check)
            if old is None or runs.get("nom") is None:
                out.append(f"| `{logic}` | {CLASSES[cls]} | {check} |  |  |  |  |")
                continue
            out.append(f"| `{logic}` | {CLASSES[cls]} | {check} | {old['slack_ns']:+.2f} | {runs['nom']:+.2f} "
                       f"| {runs['nom'] - old['slack_ns']:+.2f} | {min(runs.values()):+.2f}..{max(runs.values()):+.2f} |")
    out += ["", "## Electrical limit violations", "",
            "| Logic corner | RC | max-transition pins / nets | on worst paths | with diodes | max-capacitance pins / nets | on worst paths | with diodes |",
            "|---|---|---:|---:|---:|---:|---:|---:|"]
    for run in record["runs"]:
        cells = []
        for kind in ("max_transition", "max_capacitance"):
            s = run["limits"][kind]
            cells += [f"{s['violating_pins']} / {s['violating_nets']}",
                      str(s["nets_on_reported_worst_paths"]), str(s["nets_with_antenna_diodes"])]
        out.append(f"| `{run['logic']}` | {run['rc']} | " + " | ".join(cells) + " |")
    out += ["", "## SRAM clock and output load", "",
            "| Logic corner | RC | Macro CLK arrival (ns) | Max CLK slew (ns) | Q load (pF) | Q nets below / above the table |",
            "|---|---|---|---:|---|---|"]
    for run in record["runs"]:
        result = run["periods"]["40"]["result"]
        q, low_high = result["q_net_load"], result["macro_clock_arrival_ns"]
        out.append(f"| `{run['logic']}` | {run['rc']} | {low_high[0]:.2f} to {low_high[1]:.2f} "
                   f"| {result['macro_clock_slew_max_ns']:.2f} | {q['min_pf']:.4f} to {q['max_pf']:.4f} "
                   f"| {q['below_table']} / {q['above_table']} of {q['nets']} |")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    if len(sys.argv) != 1:
        sys.exit("usage: layout/timing/routed_sta.py")
    try:
        sys.exit(main())
    except (KeyError, OSError, ValueError) as error:
        sys.exit(f"routed_sta: {error}")
