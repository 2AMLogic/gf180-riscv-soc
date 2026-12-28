#!/usr/bin/env bash
# One timing probe of the SoC place-and-route flow, stopped after clock-tree
# synthesis (issue #220). The base request is derived, never rewritten:
# target_stage "cts", the artifacts under build/timing/NAME/out.
#
#   layout/timing/probe.sh NAME ['{"constraints": {"setup_margin_ns": 1.0}}']
#
# NAME is the run's name; the optional JSON object is merged into the derived
# request (objects merge one level at a time, other values replace). A
# relative path in an override resolves against the repo root. The request
# goes to build/timing/NAME/request.json, the `klt place-and-route` response
# to build/timing/NAME/response.json. A successful run writes checkpoint.json
# with the digests of its inputs and ODB. A rerun needs a new NAME.
#
# Needs on PATH: klt at the release in .github/klt-version (any other is
# refused), an openroad, python3, and the macro views in build/sram/
# (layout/fetch-sram-views.sh). LAYOUT_THREADS=2 (default) as in run_pnr.sh.
set -euo pipefail
cd "$(dirname "$0")/../.."

if [[ $# -lt 1 || $# -gt 2 || ! "$1" =~ ^[A-Za-z0-9][A-Za-z0-9_-]*$ ]]; then
    echo "usage: $0 NAME [OVERRIDES_JSON]" >&2
    exit 2
fi
name="$1"; overrides="${2:-{\}}"

for t in klt openroad python3; do
    command -v "$t" >/dev/null || { echo "probe: $t not on PATH" >&2; exit 1; }
done
pin="$(cat .github/klt-version)"
have="$(klt --version 2>/dev/null || true)"; have="${have%%$'\n'*}"; have="${have##* }"
[[ "$have" == "$pin" ]] || { echo "probe: klt on PATH is '${have:-unknown}', .github/klt-version pins '$pin'" >&2; exit 1; }

dir=build/timing/"$name"
mkdir -p build/timing
mkdir "$dir" || { echo "probe: use a new run name" >&2; exit 1; }
python3 -I - layout/place_and_route.json "$overrides" "$dir/request.json" <<'PY'
import json, os, sys
base, overrides, out = sys.argv[1:4]
request = json.load(open(base))
extra = json.loads(overrides)
if not isinstance(extra, dict):
    sys.exit("probe: OVERRIDES_JSON must be a JSON object")

def merge(dst, src):
    for key, value in src.items():
        if isinstance(value, dict) and isinstance(dst.get(key), dict):
            merge(dst[key], value)
        else:
            dst[key] = value

def rebase(path, root):
    if path is not None:
        return os.path.relpath(os.path.normpath(os.path.join(root, path)), os.path.dirname(out))

merge(request, extra)
request["target_stage"] = "cts"
request.setdefault("outputs", {})["dir"] = "out"
request["netlist"] = rebase(request["netlist"], "." if "netlist" in extra else os.path.dirname(base))
for macro in request.get("macros", []):
    for key in ("lef", "gds"):
        macro[key] = rebase(macro.get(key), "." if "macros" in extra else os.path.dirname(base))
open(out, "w").write(json.dumps(request, indent=2) + "\n")
PY

python3 -I layout/timing/checkpoint.py "$dir" klt place-and-route \
    --pdk "${PDK_VARIANT:-gf180mcuD}" --threads "${LAYOUT_THREADS:-2}" \
    "$dir/request.json" --format json
