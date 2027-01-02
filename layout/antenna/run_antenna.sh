#!/usr/bin/env bash
# Grade the committed route with both tools, associate the findings and
# build and grade the negative controls. Requires the pinned PDK, uvx and
# standalone KLayout. Run from the repository root.
#
#   layout/antenna/run_antenna.sh OUT_DIR ROUTE_LOG [ROUTE_RESPONSE]
#
# ROUTE_LOG is the route stage's OpenROAD stdout.log of the collected route
# shard (run/openroad-logs/<invocation id>/stdout.log); its antenna checks
# name the nets the router flags, pass by pass. ROUTE_RESPONSE is the same
# shard's place_and_route.response.json, which names final router violations.
set -euo pipefail
if [[ $# -lt 2 || $# -gt 3 || -z "$1" || -z "$2" ]]; then
    echo "usage: $0 OUT_DIR ROUTE_LOG [ROUTE_RESPONSE] (route stage OpenROAD stdout.log)" >&2
    exit 2
fi
cd "$(dirname "$0")/../.."
# shellcheck source=layout/antenna/run_common.sh
source layout/antenna/run_common.sh
out="$1"
route_log="$2"
response_args=()
if [[ $# -eq 3 ]]; then
    response_args=(--route-response "$3")
fi
mkdir -p "$out"
out="$(cd "$out" && pwd -P)"
scratch="$(mktemp -d "$out/.grading.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT

metrics=layout/out/route/soc_top_route_metrics.json
python3 -I layout/antenna/router_nets.py "$route_log" "$metrics" "$scratch/soc_top.router-antenna.json"
antenna_tools
gds=layout/out/soc_top.gds
# Keep the report path relative to the repository in klt's --check metadata.
report="$scratch/soc_top.erc-antenna.report.json.gz"
if [[ "$scratch" == "$PWD/"* ]]; then
    report="${report#"$PWD/"}"
fi
check="$scratch/soc_top.erc-antenna.check.json"
klt_manifest="$scratch/soc_top.klt-erc-antenna.manifest.json"
deck="$scratch/soc_top.pdk-antenna.lyrdb"
nets="$scratch/soc_top.antenna-nets.json"

echo "== klt erc, antenna half graded"
run_klt_erc "$gds" soc_top "$report"
"${klt[@]}" erc --check "$report" --format json > "$check"
python3 -I layout/antenna/klt_manifest.py "$report" "$klt_status" "$klt_manifest" "$check"

echo "== the PDK's own antenna deck"
items="$(run_pdk_deck "$gds" soc_top "$deck" "$scratch/soc_top.pdk-antenna.klayout.txt" deep 2)"
echo "PDK deck: $items item(s)"

echo "== names and classes"
"${klayout_python[@]}" layout/antenna/name_nets.py "$gds" "$deck" "$klt_manifest" \
    layout/out/route/soc_top.v "$nets"
python3 -I layout/antenna/classify.py "$nets" "$metrics" "$scratch/soc_top.antenna-classification.json" \
    "${response_args[@]}"

echo "== negative controls"
# The same tools and PDK root as the SoC grade: no second lookup.
mkdir "$scratch/controls"
grade_controls "$scratch/controls"
python3 layout/antenna/record_manifest.py "$scratch"
# Publish the files this run's manifest records, then the manifest. Full reports
# and intermediates stay out of it.
mkdir -p "$out/controls"
python3 -I - "$scratch" "$out" <<'PY'
import json
import shutil
import sys
from pathlib import Path

source, out = map(Path, sys.argv[1:])
files = json.loads((source / "manifest.json").read_text())["files"]
for name in [*files, "manifest.json"]:
    shutil.copyfile(source / name, out / name)
PY
echo "run_antenna: ok; the record is in $out"
