#!/usr/bin/env bash
# Place and route the SoC: layout/place_and_route.json through `klt
# place-and-route` on the committed gate-level netlist (synth/soc_top_sized_read.v),
# with the 8 gf180-sram macros placed from the pinned macro-level LEF.
#
#   layout/run_pnr.sh                      the committed request (target_stage route)
#   layout/run_pnr.sh --resume             reuse completed klt stages after an interruption
#   LAYOUT_TARGET_STAGE=cts layout/run_pnr.sh
#                                          stop earlier; a derived request goes to
#                                          build/layout/ and the committed one is untouched
#   LAYOUT_THREADS=2 (default)             OpenROAD threads; shared host, keep it <= 2
#
# Needs on PATH: klt at the release in .github/klt-version (any other is
# refused) and an openroad; the gf180mcuD PDK (spec/pdk-pin-decision.md).
# Detailed routing of this design runs for well over an hour on 2 threads, so
# run it where that is allowed. Outputs land in the gitignored layout/.klt/.
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ $# -gt 1 || ( $# -eq 1 && $1 != --resume ) ]]; then
    echo "usage: layout/run_pnr.sh [--resume]" >&2
    exit 2
fi

for t in klt openroad python3; do
    command -v "$t" >/dev/null || { echo "run_pnr: $t not on PATH" >&2; exit 1; }
done
pin="$(cat .github/klt-version)"
have="$(klt --version 2>/dev/null || true)"; have="${have%%$'\n'*}"; have="${have##* }"
[[ "$have" == "$pin" ]] || { echo "run_pnr: klt on PATH is '${have:-unknown}', .github/klt-version pins '$pin'" >&2; exit 1; }

layout/fetch-sram-views.sh >&2
python3 -I layout/check_layout.py request >&2

req=layout/place_and_route.json
if [[ -n "${LAYOUT_TARGET_STAGE:-}" ]]; then
    mkdir -p build/layout
    python3 -I - "$req" "$LAYOUT_TARGET_STAGE" build/layout/place_and_route.json <<'PY'
import json
import os
import sys
from pathlib import Path

base, stage, out = sys.argv[1:4]
source_dir = Path(os.path.abspath(base)).parent
out_dir = Path(os.path.abspath(out)).parent
repo = Path.cwd()
repo_from_out = Path(os.path.relpath(repo, out_dir))
sys.path.insert(0, str(source_dir))
from route_netlist import resolve_netlist

def rebase(path):
    # Keep repo-root-relative spellings stable for existing stage checkpoints.
    if os.path.isabs(path):
        return path
    return str(repo_from_out / os.path.relpath(source_dir / path, repo))

r = json.loads(Path(base).read_text())
r["target_stage"] = stage
r["netlist"] = rebase(r["netlist"])
try:
    resolve_netlist(out, r["netlist"])
except ValueError as exc:
    sys.exit(f"run_pnr: {out}: {exc}")
for macro in r["macros"]:
    for key in ("lef", "gds"):
        if key in macro:
            macro[key] = rebase(macro[key])
Path(out).write_text(json.dumps(r, indent=2))
PY
    req=build/layout/place_and_route.json
fi

klt place-and-route "$@" --pdk "${PDK_VARIANT:-gf180mcuD}" --threads "${LAYOUT_THREADS:-2}" "$req" --format json
# OPENROAD_* is the one prefix klt's docker `openroad` wrapper forwards by
# name; a bare openroad sees it too.
OPENROAD_LAYOUT_FLOORPLAN_ODB="$(dirname "$req")/.klt/place-and-route/soc_top_floorplan.odb" \
    openroad -no_init -exit -threads "${LAYOUT_THREADS:-2}" layout/check_macro_grid.tcl >&2
