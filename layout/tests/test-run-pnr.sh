#!/usr/bin/env bash
# Exercise early-stage request generation with the real validator and local tool stubs.
set -euo pipefail
repo="$(cd "$(dirname "$0")/../.." && pwd)"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
cd "$scratch"
mkdir -p .github bin layout/antenna synth/runs/r1/results
cp "$repo"/layout/{run_pnr.sh,check_layout.py,place_and_route.json,macro-views.lock.json,route_status.py} layout/
cp "$repo/layout/antenna/router_nets.py" layout/antenna/
ln -s "$repo/reuse.lock.json" .
cp "$repo/.github/klt-version" .github/
cp "$repo"/synth/{soc_top_synth.v,soc_top_sized_read.v,soc_top_sized_read.source.json} synth/
ln -s "$(type -P true)" layout/fetch-sram-views.sh
ln -s "$(type -P true)" bin/openroad
cat > bin/klt <<'SH'
#!/usr/bin/env bash
if [[ "$1" == --version ]]; then cat .github/klt-version; fi
SH
chmod +x bin/klt
export PATH="$PWD/bin:$PATH"

base=layout/place_and_route.json
derived=build/layout/place_and_route.json
LAYOUT_TARGET_STAGE=floorplan layout/run_pnr.sh
python3 -I - "$base" "$derived" <<'PY'
import json
import sys
from pathlib import Path

base, derived = map(Path, sys.argv[1:])
expected = json.loads(base.read_text())
expected["target_stage"] = "floorplan"
expected["netlist"] = "../" + expected["netlist"]
for macro in expected["macros"]:
    macro["lef"] = "../" + macro["lef"]
    if "gds" in macro:
        macro["gds"] = "../" + macro["gds"]
assert derived.read_bytes() == json.dumps(expected, indent=2).encode(), "derived request bytes changed"
PY

# After entering current, '..' refers to runs/r1. Both netlists exist.
ln -s runs/r1/results synth/current
echo 'module soc_top(); endmodule' > synth/runs/r1/soc_top_synth.v
# It is not the synthesis netlist despite its name, so it carries a record.
sha() { python3 -I -c 'import hashlib, sys; print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest())' "$1"; }
jq -n --arg n "$(sha synth/runs/r1/soc_top_synth.v)" --arg s "$(sha synth/soc_top_synth.v)" \
    '{netlist_sha256: $n, source_sha256: $s}' > synth/runs/r1/soc_top_synth.source.json
jq '.netlist = "../synth/current/../soc_top_synth.v"' "$base" > changed.json
mv changed.json "$base"
LAYOUT_TARGET_STAGE=cts layout/run_pnr.sh --resume
source_netlist="layout/$(jq -er .netlist "$base")"
derived_netlist="build/layout/$(jq -er .netlist "$derived")"
[[ "$source_netlist" -ef "$derived_netlist" ]] || {
    echo "FAIL - $derived_netlist selects a different file from $source_netlist" >&2
    exit 1
}
echo "ok - stage overrides preserve the committed path spelling and select the validated netlist"
