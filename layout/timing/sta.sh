#!/usr/bin/env bash
# OpenSTA report on a probe's post-clock-tree design (issue #220).
#
#   layout/timing/sta.sh NAME [PATHS]
#
# Runs layout/timing/sta_probe.tcl through the openroad on PATH (klt's docker
# wrapper forwards OPENROAD_* variables) on build/timing/NAME/out/soc_top_cts.odb,
# at the corner and clock period of build/timing/NAME/request.json. The report
# of the PATHS (10) worst register paths and the setup violators goes to
# build/timing/NAME/sta.txt, its summary from parse_sta.py to sta.json.
set -euo pipefail
cd "$(dirname "$0")/../.."

if [[ $# -lt 1 || $# -gt 2 || ! "$1" =~ ^[A-Za-z0-9][A-Za-z0-9_-]*$ ]]; then
    echo "usage: $0 NAME [PATHS]" >&2
    exit 2
fi
name="$1"; count="${2:-10}"
dir=build/timing/"$name"
for t in openroad python3; do
    command -v "$t" >/dev/null || { echo "sta: $t not on PATH" >&2; exit 1; }
done

read -r library corner period < <(python3 -I - "$dir/request.json" <<'PY'
import json, sys
request = json.load(open(sys.argv[1]))
print(request["pdk"]["cell_library"], request["pdk"]["corner"], request["constraints"]["clock_period_ns"])
PY
)
lib="${PDK_ROOT:-$HOME/.ciel}/gf180mcuD/libs.ref/$library/lib/${library}__${corner}.lib"

export OPENROAD_PROBE_ODB="$PWD/$dir/out/soc_top_cts.odb" OPENROAD_PROBE_LIB="$lib" \
    OPENROAD_PROBE_PERIOD="$period" OPENROAD_PROBE_COUNT="$count" \
    OPENROAD_PROBE_TOP=soc_top OPENROAD_PROBE_CLOCK=clk_i
openroad -no_init -exit -threads "${LAYOUT_THREADS:-2}" layout/timing/sta_probe.tcl \
    > "$dir/sta.txt" 2> "$dir/sta.stderr"
python3 -I layout/timing/parse_sta.py "$dir/sta.txt" > "$dir/sta.json"
