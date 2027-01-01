#!/usr/bin/env bash
# Exercise early-stage request generation with the real validator and local tool stubs.
set -euo pipefail
repo="$(cd "$(dirname "$0")/../.." && pwd)"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
cd "$scratch"
mkdir -p .github bin layout/antenna synth/runs/r1/results
cp "$repo"/layout/{run_pnr.sh,check_layout.py,macro-views.lock.json,route_macros.py,route_netlist.py,route_status.py,stored_route.py} layout/
cp "$repo/layout/antenna/router_nets.py" layout/antenna/
ln -s "$repo/reuse.lock.json" .
cp "$repo/.github/klt-version" .github/
cp "$repo"/synth/{soc_top_synth.v,soc_top_sized_read.v,soc_top_sized_read.source.json} synth/
ln -s "$(type -P true)" layout/fetch-sram-views.sh
ln -s "$(type -P true)" bin/openroad
cat > bin/klt <<'SH'
#!/usr/bin/env bash
set -euo pipefail
if [[ "$1" == --version ]]; then cat .github/klt-version; exit; fi
[[ "$1" == place-and-route ]]
python3 -I - "${@: -3:1}" <<'PY'
import hashlib
import json
import os
import sys
from pathlib import Path

request = Path(sys.argv[1])
netlist = request.parent / json.loads(request.read_text())["netlist"]
# klt 0.10.14 checks the spelling, then reads the lexically normalized path.
assert netlist.is_file()
selected = Path(os.path.abspath(netlist))
Path("router-netlist.sha256").write_text(hashlib.sha256(selected.read_bytes()).hexdigest())
PY
SH
chmod +x bin/klt
export PATH="$PWD/bin:$PATH"

base=layout/place_and_route.json
derived=build/layout/place_and_route.json
jq '.netlist = "../synth/soc_top_sized_read.v"' "$repo/$base" > "$base"
sha() { sha256sum "$1" | cut -d ' ' -f 1; }
LAYOUT_TARGET_STAGE=floorplan layout/run_pnr.sh
[[ "$(cat router-netlist.sha256)" == "$(sha synth/soc_top_sized_read.v)" ]]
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
jq -n --arg n "$(sha synth/runs/r1/soc_top_synth.v)" --arg s "$(sha synth/soc_top_synth.v)" \
    '{netlist_sha256: $n, source_sha256: $s}' > synth/runs/r1/soc_top_synth.source.json
jq '.netlist = "../synth/current/../soc_top_synth.v"' "$repo/$base" > "$base"
for stage in "" cts; do
    : > router-netlist.sha256
    if LAYOUT_TARGET_STAGE="$stage" layout/run_pnr.sh --resume > fail.log 2>&1; then
        echo "FAIL - an ambiguous netlist passed" >&2; exit 1
    fi
    grep -Fq 'ambiguous request.netlist' fail.log
    [[ ! -s router-netlist.sha256 ]]
done
echo "ok - a symlink followed by '..' that changes the selected netlist fails before routing"

jq '.netlist = "../synth/runs/r1/soc_top_synth.v"' "$repo/$base" > "$base"
LAYOUT_TARGET_STAGE=cts layout/run_pnr.sh --resume
[[ "$(cat router-netlist.sha256)" == "$(sha synth/runs/r1/soc_top_synth.v)" ]]
echo "ok - naming the intended variant directly routes the validated netlist"

jq --arg path "$PWD/synth/soc_top_sized_read.v" '.netlist = $path' "$repo/$base" > "$base"
for stage in "" cts; do
    LAYOUT_TARGET_STAGE="$stage" layout/run_pnr.sh
    [[ "$(cat router-netlist.sha256)" == "$(sha synth/soc_top_sized_read.v)" ]]
done
[[ "$(jq -er .netlist "$derived")" == "$PWD/synth/soc_top_sized_read.v" ]]
echo "ok - an absolute netlist selects the same input with or without a stage override"
