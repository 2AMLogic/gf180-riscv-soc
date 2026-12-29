#!/usr/bin/env bash
# Detailed route on the Spot batch fleet's heavy image, as a `repo-script`
# job (2am#6381): layout/run_pnr.sh with real cores, because this design's
# detailed route runs for well over an hour on the 2 threads a dispatch
# worker may use. layout/submit_route.sh submits it; nothing here runs on a
# dispatch worker.
#
#   layout/fleet_route.sh [THREADS]       THREADS defaults to 16
#
# The heavy image ships no PDK (2am#6548), so the submission carries the deck
# this flow reads under pdk/. An image deck at the pinned revision takes
# precedence.
#
# Writes build/fleet/: env.txt (tool versions and the deck root), klt-version.json,
# image.json and pdk.json (the image manifest and the deck klt resolved), the klt
# response, the request it ran, the routed GDS with its sha256, and the flow's
# Tcl, metrics, DRC reports, DEF, netlist and OpenROAD logs under run/.
# verdict.json records the gate, and the script exits non-zero when the run did
# not reach a clean route with the power grid built, every cell the request
# excludes confirmed, and a legal placement after every stage, so a shard that
# fell short is not collected as a pass.
#
# Needs on PATH what layout/run_pnr.sh needs (klt at the release pinned in
# .github/klt-version, openroad, python3, curl).
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ $# -gt 1 || ( $# -eq 1 && ! "$1" =~ ^[1-9][0-9]*$ ) ]]; then
    echo "usage: layout/fleet_route.sh [THREADS]" >&2
    exit 2
fi
threads="${1:-16}"
out=build/fleet
run=layout/.klt/place-and-route
pdk="${PDK_VARIANT:-gf180mcuD}"
mkdir -p "$out"
cp layout/place_and_route.json "$out/place_and_route.request.json"

{
    echo "source_commit ${RS_COMMIT:-unknown}"
    echo "threads $threads"
    echo "klt $(klt --version 2>&1 | head -1)"
    echo "openroad $(openroad -version 2>&1 | head -1)"
    echo "yosys $(yosys -V 2>&1 | head -1)"
} > "$out/env.txt"
klt version --format json > "$out/klt-version.json" 2>&1 || true
if [[ -r /etc/eda-batch-image.json ]]; then cp /etc/eda-batch-image.json "$out/image.json"; fi

revision=""
[[ -f .github/open-pdks-revision && -r .github/open-pdks-revision ]] && revision="$(tr -d '[:space:]' < .github/open-pdks-revision)"
if [[ -z "$revision" ]]; then
    echo "fleet_route: .github/open-pdks-revision is missing or empty" >&2
    exit 1
fi
find_pdk=(klt pdk find --pdk "$pdk" --expect-version "open_pdks $revision" --format json)
if ! "${find_pdk[@]}" > "$out/pdk.json"; then
    [[ -d "$PWD/pdk/$pdk" ]] || { echo "fleet_route: no $pdk at open_pdks $revision on the image or bundled under pdk/" >&2; exit 1; }
    # The deck travels inside the source tree. It moves out of the job's git
    # root, so the response records it under $PDK_ROOT and not as a repo path.
    export PDK_ROOT="${EDA_JOB_DIR:-/var/tmp/repo-script-job}/pdk"
    [[ ! -e "$PDK_ROOT" ]] || { echo "fleet_route: $PDK_ROOT already exists" >&2; exit 1; }
    mv "$PWD/pdk" "$PDK_ROOT"
    "${find_pdk[@]}" --pdk-root "$PDK_ROOT" > "$out/pdk.json" ||
        { echo "fleet_route: bundled $pdk must be at open_pdks $revision" >&2; exit 1; }
fi
PDK_ROOT="$(python3 -I -c 'import json, sys; print(json.load(sys.stdin)["root"])' < "$out/pdk.json")"
export PDK_ROOT
echo "PDK_ROOT $PDK_ROOT" >> "$out/env.txt"

LAYOUT_THREADS="$threads" layout/run_pnr.sh > "$out/place_and_route.response.json" 2> "$out/run_pnr.stderr.log"

mkdir -p "$out/run"
cp "$run"/*.tcl "$run"/*_metrics.json "$run"/*.commit.json "$run"/*_drc.rpt "$out/run/"
cp -r "$run/openroad-logs" "$out/run/"
cp "$run/soc_top.def" "$run/soc_top.v" "$out/run/"
cp "$run/soc_top.gds" "$out/soc_top.gds"
( cd "$out" && sha256sum soc_top.gds > soc_top.gds.sha256 )

# The gate a collected shard has to pass: a completed route with no
# routing-violation record left, the power grid requested and built, every
# cell the request excludes confirmed by klt, and no unresolved legalization
# violation after placement, CTS or the final route.
python3 -I - "$out/place_and_route.response.json" "$out/verdict.json" "$out/place_and_route.request.json" <<'PY'
import json, sys
from pathlib import Path

sys.path.insert(0, "layout")
from route_status import route_status_ok

report = json.load(open(sys.argv[1]))
request = json.load(open(sys.argv[3]))
checks = {
    "status_ok": route_status_ok(report),
    "route_reached": report.get("stage_reached") == "route",
    "gds_written": bool(report.get("gds_path")),
    "route_drc_clean": report.get("route_drc_violation_count") == 0,
    "power_pdn": report.get("power", {}).get("pdn") is True,
}
exclusions = report.get("cell_exclusions")
exclusions = exclusions if isinstance(exclusions, dict) else {}
effective = exclusions.get("effective")
excluded = request.get("library", {}).get("dont_use", [])
checks["cell_exclusions_validated"] = (
    bool(excluded)
    and isinstance(effective, list)
    and all(isinstance(cell, str) for cell in effective)
    and exclusions.get("validated") is True
    and all(cell in effective for cell in excluded)
)
for stage in ("place", "cts", "route"):
    metrics_path = Path(sys.argv[2]).parent / "run" / f"soc_top_{stage}_metrics.json"
    metrics = json.loads(metrics_path.read_text())
    no_diodes_to_place = stage == "route" and metrics.get("antenna_diodes_count") == 0
    checks[f"{stage}_legalized"] = (
        (no_diodes_to_place or "dpl__instance__displacement__max" in metrics)
        and metrics.get("NL__no__converge__final_violations", 0) == 0
        and metrics.get("flow__warnings__count:DPL-0701", 0) == 0
    )
json.dump({"checks": checks, "pass": all(checks.values())}, open(sys.argv[2], "w"), indent=2)
print("fleet_route:", ", ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in checks.items()))
sys.exit(0 if all(checks.values()) else 1)
PY
