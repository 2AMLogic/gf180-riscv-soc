#!/usr/bin/env bash
# Exercise layout/check_layout.py on the committed-route netlist check: a
# route made from the committed netlist, one made from an earlier netlist with
# and without the record that says so, and the cases that must fail. Local
# fixture; no EDA tool.
set -euo pipefail
repo="$(cd "$(dirname "$0")/../.." && pwd)"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
mkdir -p "$scratch"/{synth,manifests,layout/out}
cp "$repo/layout/check_layout.py" "$repo/layout/place_and_route.json" \
   "$repo/layout/macro-views.lock.json" "$repo/layout/lvs-repair-dont-use.txt" "$scratch/layout/"
cp "$repo/reuse.lock.json" "$scratch/"
printf '%s\n' '{"evidence": {"2": {"file": "manifests/item2.attest.json"}}}' > "$scratch/manifests/gf180-riscv-soc.json"
printf 'module soc_top(); endmodule\n' > "$scratch/synth/soc_top_synth.v"
printf 'gds' > "$scratch/layout/out/soc_top.gds"
sha() { python3 -I -c 'import hashlib, sys; print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest())' "$1"; }
printf '%s  soc_top.gds\n' "$(sha "$scratch/layout/out/soc_top.gds")" > "$scratch/layout/out/soc_top.gds.sha256"

# The response names the netlist it was routed from; ROUTED is its sha256.
routed="$(sha "$scratch/synth/soc_top_synth.v")"
ROUTED="sha256:$routed" python3 -I - "$scratch/layout/out/place_and_route.response.json" <<'PY'
import json, os, sys
json.dump({"status": "ok", "stage_reached": "route", "hdl_toplevel": "soc_top", "gds_path": "x.gds",
           "power": {"pdn": True}, "provenance": {"input": {"content_hash": os.environ["ROUTED"]}}},
          open(sys.argv[1], "w"))
PY
record() {  # record ROUTED_SHA CURRENT_SHA: write the fixture's stage-evidence.json
    python3 -I - "$1" "$2" "$scratch/layout/out/stage-evidence.json" <<'PY'
import json, sys
json.dump({"schema": "fixture", "status": "x", "netlist_staleness": {
    "status": "stale", "routed_netlist_sha256": sys.argv[1], "current_netlist_sha256": sys.argv[2]}},
          open(sys.argv[3], "w"))
PY
}
run() { (cd "$scratch" && python3 -I layout/check_layout.py); }

out="$(run)"
[[ "$out" == *"ok (8 macros, macro-level LEF, pinned views)" && "$out" != *STALE* ]]
echo "ok - a route made from the committed netlist passes and is not stale"

# The floorplan is held to the macro size the lock records: a macro that
# leaves the core area, or two that overlap, fails the request check.
python3 -I - "$scratch/layout/place_and_route.json" <<'PY'
import json, sys
p = json.load(open(sys.argv[1]))
p["macros"][-1]["x_um"] = p["floorplan"]["core_area_um"][2] - 600.0
json.dump(p, open(sys.argv[1], "w"))
PY
if (cd "$scratch" && python3 -I layout/check_layout.py request) > "$scratch/fail.log" 2>&1; then
    echo "FAIL - a macro outside the core area passed" >&2; exit 1; fi
grep -q 'does not fit the core area' "$scratch/fail.log"
echo "ok - a macro that leaves the core area at the locked size fails"
cp "$repo/layout/place_and_route.json" "$scratch/layout/"
python3 -I - "$scratch/layout/macro-views.lock.json" <<'PY'
import json, sys
p = json.load(open(sys.argv[1]))
p["macro_size_um"] = [750.0, 611.625]
json.dump(p, open(sys.argv[1], "w"))
PY
if (cd "$scratch" && python3 -I layout/check_layout.py request) > "$scratch/fail.log" 2>&1; then
    echo "FAIL - overlapping macros passed" >&2; exit 1; fi
grep -q 'overlap at 750.0 um wide' "$scratch/fail.log"
echo "ok - two macros that overlap at the locked size fail"
cp "$repo/layout/macro-views.lock.json" "$scratch/layout/"

printf 'module soc_top(); wire n; endmodule\n' > "$scratch/synth/soc_top_synth.v"
current="$(sha "$scratch/synth/soc_top_synth.v")"
if run > "$scratch/fail.log" 2>&1; then echo "FAIL - stale route passed without a record" >&2; exit 1; fi
grep -q 'does not match the input netlist, and layout/out/stage-evidence.json carries no netlist_staleness record' "$scratch/fail.log"
echo "ok - an earlier netlist's route without the record fails"

record "$routed" "$current" > /dev/null
out="$(run)"
[[ "$out" == *"ok (8 macros, macro-level LEF, pinned views)"* && "$out" == *"the committed route is STALE against the netlist: routed from $routed, the netlist is $current"* ]]
echo "ok - the record that names both netlists passes and reports the route stale"

record "sha256:$routed" "$current" > /dev/null
if run > "$scratch/fail.log" 2>&1; then echo "FAIL - record with a prefixed routed hash passed" >&2; exit 1; fi
grep -q 'does not name this response' "$scratch/fail.log"
echo "ok - a record whose routed hash is not the response's input fails"

record "$routed" "$current" > /dev/null
printf 'module soc_top(); wire m; endmodule\n' > "$scratch/synth/soc_top_synth.v"
if run > "$scratch/fail.log" 2>&1; then echo "FAIL - record accepted a netlist changed since it was written" >&2; exit 1; fi
grep -q 'does not name this response' "$scratch/fail.log"
echo "ok - a netlist changed after the record was written fails"

printf 'module soc_top(); wire n; endmodule\n' > "$scratch/synth/soc_top_synth.v"
rm "$scratch/layout/out/stage-evidence.json"
if run > "$scratch/fail.log" 2>&1; then echo "FAIL - stale route passed with no stage evidence" >&2; exit 1; fi
grep -q 'carries no netlist_staleness record' "$scratch/fail.log"
echo "ok - a stale route with no stage-evidence.json fails"

# Back on the routed netlist, the route is fresh again and the record is not needed.
printf 'module soc_top(); endmodule\n' > "$scratch/synth/soc_top_synth.v"
out="$(run)"
[[ "$out" == *"ok (8 macros, macro-level LEF, pinned views)" && "$out" != *STALE* ]]
echo "ok - the routed netlist back in place is fresh without a record"
