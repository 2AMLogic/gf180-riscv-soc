#!/usr/bin/env python3
"""Print the Markdown tables of layout/timing/README.md from runs/.

    python3 -I layout/timing/summarize.py [RUN ...]

Each argument names layout/timing/runs/<RUN>/, which holds the klt response
of a probe stopped after clock-tree synthesis and the summary of its OpenSTA
report. With no arguments every run is tabled in the order of RUNS. All
figures are logic only, macro paths unconstrained.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = ["baseline", "baseline-rerun", "synth-10ns", "repair-margin", "cts-buffer", "synth-andor"]


def load(run, name):
    with open(os.path.join(HERE, "runs", run, name)) as fh:
        return json.load(fh)


def f(value, digits=2, sign=False):
    if value is None:
        return "—"
    return f"{value:+.{digits}f}" if sign else f"{value:.{digits}f}"


def runs_table(names):
    base = load("baseline", "response.json")
    base_sta = load("baseline", "sta.json")
    print("| Run | Change | Netlist sha256 | Worst slack (ns) | Δ baseline | TNS (ns) | Violating endpoints | Fmax (MHz) | Skew metric (ns) | Hold (ns) | STA worst, ideal / propagated (ns) |")
    print("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|")
    for run in names:
        r, change = load(run, "response.json"), load(run, "change.json")
        if r.get("status") != "ok":
            err = r["error"]
            print(f"| `{run}` | {change['change']} | `{change['netlist_sha256'][:8]}` | failed at `{err['stage']}` | — | — | — | — | — | — | — |")
            continue
        s = load(run, "sta.json")
        change = change["change"]
        print(f"| `{run}` | {change} | `{r['provenance']['input']['content_hash'][7:15]}` | "
              f"{f(r['worst_slack_ns'], 4)} | {f(r['worst_slack_ns'] - base['worst_slack_ns'], 4, True)} | "
              f"{f(r['total_negative_slack_ns'], 1)} | {r['setup_violation_count']} | {f(r['fmax_mhz'], 4)} | "
              f"{f(r['clock_skew_ns'], 4)} | {f(r['nominal_hold_slack_ns'])} | "
              f"{f(s['ideal']['worst_setup_slack_ns'], 4)} / {f(s['propagated']['worst_setup_slack_ns'], 4)} |")


def paths_table(count=10):
    s = load("baseline", "sta.json")
    print("| # | Startpoint | Endpoint | Logic depth | Clock-to-Q (ns) | Cell delay (ns) | Wire delay (ns) | Launch latency (ns) | Capture latency (ns) | Skew (ns) | Setup (ns) | Slack (ns) |")
    print("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for i, p in enumerate(s["paths"][:count], 1):
        start = p["startpoint"].replace("u_core/u_cve2_core/", "")
        end = p["endpoint"].replace("u_core/u_cve2_core/", "")
        print(f"| {i} | `{start}` | `{end}` | {p['logic_depth']} | {f(p['clk_to_q_ns'], 3)} | {f(p['cell_delay_ns'], 2)} | "
              f"{f(p['wire_delay_ns'], 4)} | {f(p['launch_latency_ns'], 4)} | {f(p['capture_latency_ns'], 4)} | "
              f"{f(p['skew_ns'], 4, True)} | {f(p['setup_time_ns'], 4)} | {f(p['slack_ns'], 4)} |")


def blocks_table():
    s = load("baseline", "sta.json")
    total = s["setup_violating_endpoints"]
    print("| Block | Violating endpoints | Share | TNS (ns) |")
    print("|---|---:|---:|---:|")
    for block, n in s["setup_violating_endpoints_by_block"].items():
        print(f"| `{block}` | {n} | {100 * n / total:.1f} % | {f(s['tns_by_block_ns'][block], 1)} |")
    print(f"| all | {total} | 100 % | {f(sum(s['tns_by_block_ns'].values()), 1)} |")


def block_paths_table():
    s = load("baseline", "sta.json")
    print("| Endpoint block | Worst path | Depth | Cell delay (ns) | Wire delay (ns) | Skew (ns) | Slack (ns) |")
    print("|---|---|---:|---:|---:|---:|---:|")
    for p in s["block_worst"]:
        start = p["startpoint"].replace("u_core/u_cve2_core/", "")
        end = p["endpoint"].replace("u_core/u_cve2_core/", "")
        print(f"| `{p['block']}` | `{start}` → `{end}` | {p['logic_depth']} | {f(p['cell_delay_ns'], 2)} | "
              f"{f(p['wire_delay_ns'], 4)} | {f(p['skew_ns'], 4, True)} | {f(p['slack_ns'], 2)} |")


def main():
    names = sys.argv[1:] or [run for run in RUNS if os.path.exists(os.path.join(HERE, "runs", run, "sta.json"))]
    which = os.environ.get("TABLE", "runs")
    {"runs": lambda: runs_table(names), "paths": paths_table, "blocks": blocks_table, "block_paths": block_paths_table}[which]()


if __name__ == "__main__":
    main()
