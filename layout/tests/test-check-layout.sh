#!/usr/bin/env bash
# Exercise layout/check_layout.py on the committed-route netlist check: a
# route made from the committed netlist, one made from an earlier netlist with
# and without the record that says so, and the cases that must fail. Local
# fixture; no EDA tool.
set -euo pipefail
repo="$(cd "$(dirname "$0")/../.." && pwd)"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
mkdir -p "$scratch"/{synth,manifests,layout/out/antenna,layout/out/route,layout/antenna}
cp "$repo/layout/check_layout.py" "$repo/layout/route_netlist.py" "$repo/layout/route_status.py" \
   "$repo/layout/route_macros.py" "$repo/layout/stored_route.py" \
   "$repo/layout/macro-views.lock.json" "$scratch/layout/"
cp "$repo/reuse.lock.json" "$scratch/"
# The fixture routes the synthesis netlist; the derived-netlist case is below.
jq '.netlist = "../synth/soc_top_synth.v"' "$repo/layout/place_and_route.json" > "$scratch/request.json"
cp "$scratch/request.json" "$scratch/layout/place_and_route.json"
cp "$repo/layout/antenna/"{evidence-files.json,router_nets.py} "$scratch/layout/antenna/"
cat > "$scratch/layout/out/route/soc_top_route_metrics.json" <<'JSON'
{
  "route_pass:0__antenna__violating__nets": 0,
  "route_pass:0__antenna__violating__pins": 0,
  "antenna__violating__nets": 0,
  "antenna__violating__pins": 0
}
JSON
printf '%s\n' '{"evidence": {"2": {"file": "manifests/item2.attest.json"}}}' > "$scratch/manifests/gf180-riscv-soc.json"
printf 'module soc_top(); endmodule\n' > "$scratch/synth/soc_top_synth.v"
printf 'gds' > "$scratch/layout/out/soc_top.gds"
sha() { python3 -I -c 'import hashlib, sys; print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest())' "$1"; }
printf '%s  soc_top.gds\n' "$(sha "$scratch/layout/out/soc_top.gds")" > "$scratch/layout/out/soc_top.gds.sha256"

# Build lightweight copies of all the published paths around the fixture GDS.
GDS_SHA="$(sha "$scratch/layout/out/soc_top.gds")"
antenna_record() {
    python3 -I - "$1" "$GDS_SHA" "$scratch/layout" "${2:-complete}" <<'PYFIXTURE'
import hashlib
import json
import sys
from pathlib import Path

stream, gds, layout = sys.argv[1], sys.argv[2], Path(sys.argv[3])
out = layout / "out/antenna"
names = json.loads((layout / "antenna/evidence-files.json").read_text())
klt = "soc_top.klt-erc-antenna.manifest.json"
router = "soc_top.router-antenna.json"
counts = {"nets": {}, "net_violations": 0, "pin_violations": 0}
passes = [{"repair_pass": 1, "of": 1, **counts}, {"repair_pass": None, "of": None, **counts}]
if sys.argv[4] == "final-only":
    passes = passes[-1:]
evidence = {
    klt: {"provenance": {"input": {"content_hash": "sha256:" + gds}}},
    router: {"schema": "gf180-riscv-soc.router-antenna-nets/1", "passes": passes},
}
files = {}
for name in names:
    artifact = out / name
    artifact.parent.mkdir(exist_ok=True)
    contents = json.dumps(evidence[name]) if name in evidence else "sample evidence"
    artifact.write_text(contents)
    files[name] = {"sha256": hashlib.sha256(contents.encode()).hexdigest(), "bytes": len(contents)}
(out / "manifest.json").write_text(json.dumps({
    "stream": {"sha256": stream}, "klt_erc": {"manifest": klt}, "files": files,
}))
PYFIXTURE
}
antenna_record "$GDS_SHA"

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

# The tracked stream is compared with its sidecar, byte for byte.
cp "$scratch/layout/out/soc_top.gds.sha256" "$scratch/sidecar"
printf '%s  soc_top.gds\n' "$(printf 'other' | sha /dev/stdin)" > "$scratch/layout/out/soc_top.gds.sha256"
if run > "$scratch/fail.log" 2>&1; then echo "FAIL - a sidecar of another stream passed" >&2; exit 1; fi
grep -q 'soc_top.gds.sha256 does not match soc_top.gds' "$scratch/fail.log"
cp "$scratch/sidecar" "$scratch/layout/out/soc_top.gds.sha256"
printf 'gds!' > "$scratch/layout/out/soc_top.gds"
if run > "$scratch/fail.log" 2>&1; then echo "FAIL - a stream changed by one byte passed" >&2; exit 1; fi
grep -q 'soc_top.gds.sha256 does not match soc_top.gds' "$scratch/fail.log"
printf 'gds' > "$scratch/layout/out/soc_top.gds"
run > /dev/null
echo "ok - a changed sidecar or a stream changed by one byte fails"

# The antenna record is held to the committed stream and to its own digests.
antenna_record 0000000000000000000000000000000000000000000000000000000000000000
if run > "$scratch/fail.log" 2>&1; then echo "FAIL - an antenna record of another stream passed" >&2; exit 1; fi
grep -q 'antenna record names another stream' "$scratch/fail.log"
echo "ok - an antenna record that names another stream fails"

antenna_record "$GDS_SHA" final-only
if run > "$scratch/fail.log" 2>&1; then echo "FAIL - a final-only router net list passed" >&2; exit 1; fi
grep -q 'invalid router antenna evidence: expected 1 ordered repair passes' "$scratch/fail.log"
echo "ok - matching digests cannot hide a missing router repair pass"

antenna_record "$GDS_SHA"
printf 'edited deck report' > "$scratch/layout/out/antenna/soc_top.pdk-antenna.lyrdb"
if run > "$scratch/fail.log" 2>&1; then echo "FAIL - an edited deck report passed" >&2; exit 1; fi
grep -q 'soc_top.pdk-antenna.lyrdb does not match the digest in manifest.json' "$scratch/fail.log"
echo "ok - a deck report edited after the manifest was written fails"

antenna_record "$GDS_SHA"
control="controls/antenna_ctrl_diode.gds"
printf 'tampered' > "$scratch/layout/out/antenna/$control"
if run > "$scratch/fail.log" 2>&1; then echo "FAIL - an edited control passed" >&2; exit 1; fi
grep -Fq "$control does not match the digest" "$scratch/fail.log"
echo "ok - the digest binds control GDS files"

antenna_record "$GDS_SHA"
python3 -I - "$scratch/layout/out/antenna/manifest.json" "$control" <<'PYFIXTURE'
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
manifest = json.loads(path.read_text())
del manifest["files"][sys.argv[2]]
path.write_text(json.dumps(manifest))
PYFIXTURE
if run > "$scratch/fail.log" 2>&1; then echo "FAIL - omitting an item from the manifest passed" >&2; exit 1; fi
grep -Fq "required evidence $control is not listed" "$scratch/fail.log"
echo "ok - a forged manifest with an omitted control fails"

rm "$scratch/layout/out/antenna/$control"
if run > "$scratch/fail.log" 2>&1; then echo "FAIL - omitting required evidence passed" >&2; exit 1; fi
grep -Fq "required evidence $control is missing" "$scratch/fail.log"
if python3 "$repo/layout/antenna/record_manifest.py" "$scratch/layout/out/antenna" > "$scratch/fail.log" 2>&1; then
    echo "FAIL - generated a manifest with missing evidence" >&2
    exit 1
fi
grep -Fq "missing required evidence: $control" "$scratch/fail.log"
echo "ok - missing evidence fails manifest generation and validation"


antenna_record "$GDS_SHA"
printf '{"provenance": {"input": {"content_hash": "sha256:another stream"}}}' \
    > "$scratch/layout/out/antenna/soc_top.klt-erc-antenna.manifest.json"
python3 -I - "$scratch/layout/out/antenna" <<'PY'
import hashlib, json, os, sys
out = sys.argv[1]
path = os.path.join(out, "manifest.json")
manifest = json.load(open(path))
name = "soc_top.klt-erc-antenna.manifest.json"
data = open(os.path.join(out, name), "rb").read()
manifest["files"][name] = {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
json.dump(manifest, open(path, "w"))
PY
if run > "$scratch/fail.log" 2>&1; then echo "FAIL - a klt erc manifest graded on another stream passed" >&2; exit 1; fi
grep -q 'klt erc manifest was not graded on the committed stream' "$scratch/fail.log"
echo "ok - a klt erc manifest graded on another stream fails"

rm "$scratch/layout/out/antenna/manifest.json"
if run > "$scratch/fail.log" 2>&1; then echo "FAIL - a route without an antenna record passed" >&2; exit 1; fi
grep -q 'antenna record missing' "$scratch/fail.log"
echo "ok - a route without an antenna record fails"
antenna_record "$GDS_SHA"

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
cp "$scratch/request.json" "$scratch/layout/place_and_route.json"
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

for variant in 'del(.library)' '.library.dont_use = []' '.library = null'; do
    jq "$variant" "$scratch/request.json" > "$scratch/layout/place_and_route.json"
    if (cd "$scratch" && python3 -I layout/check_layout.py request) > "$scratch/fail.log" 2>&1; then
        echo "FAIL - a request with the cell exclusion removed ($variant) passed" >&2; exit 1; fi
    grep -q 'library.dont_use must list the masters wider than the tap gap: it is missing or empty' "$scratch/fail.log"
done
echo "ok - a request whose cell exclusion is missing or empty fails"
cp "$scratch/request.json" "$scratch/layout/place_and_route.json"

printf '%s\n' 'module soc_top(); gf180mcu_fd_sc_mcu7t5v0__buf_20 u_buf (); endmodule' > "$scratch/synth/soc_top_synth.v"
if (cd "$scratch" && python3 -I layout/check_layout.py request) > "$scratch/fail.log" 2>&1; then
    echo "FAIL - a netlist that uses an excluded master passed" >&2; exit 1; fi
grep -q 'the request excludes cells the input netlist uses: gf180mcu_fd_sc_mcu7t5v0__buf_20' "$scratch/fail.log"
printf '%s\n' 'module soc_top(); endmodule' > "$scratch/synth/soc_top_synth.v"
echo "ok - an excluded master in the input netlist fails"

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

# A routed netlist derived from the synthesis netlist is held to both digests.
printf 'module soc_top(); endmodule\n' > "$scratch/synth/soc_top_sized_read.v"
jq '.netlist = "../synth/soc_top_sized_read.v"' "$scratch/request.json" > "$scratch/layout/place_and_route.json"
request_only() { (cd "$scratch" && python3 -I layout/check_layout.py request); }
derived_record() {
    jq -n --arg n "$(sha "$scratch/synth/soc_top_sized_read.v")" --arg s "$(sha "$scratch/synth/soc_top_synth.v")" \
        '{netlist_sha256: $n, source_sha256: $s}' > "$scratch/synth/soc_top_sized_read.source.json"
}
if request_only > "$scratch/fail.log" 2>&1; then echo "FAIL - a derived netlist without a record passed" >&2; exit 1; fi
grep -q 'has no soc_top_sized_read.source.json record' "$scratch/fail.log"
derived_record
request_only > /dev/null
echo "ok - a derived netlist passes only with its record"
for changed in soc_top_synth soc_top_sized_read; do
    derived_record
    printf 'module soc_top(); wire x; endmodule\n' > "$scratch/synth/$changed.v"
    if request_only > "$scratch/fail.log" 2>&1; then echo "FAIL - a changed $changed.v passed" >&2; exit 1; fi
    grep -q "does not match $changed.v" "$scratch/fail.log"
    printf 'module soc_top(); endmodule\n' > "$scratch/synth/$changed.v"
done
echo "ok - a change to the synthesis or the derived netlist fails"

# The source is the repository's synthesis netlist, not any file of that name:
# a copy elsewhere needs a record, and a stale sibling does not stand in.
mkdir -p "$scratch/build/variant"
cp "$scratch/synth/soc_top_synth.v" "$scratch/build/variant/soc_top_synth.v"
jq '.netlist = "../build/variant/soc_top_synth.v"' "$scratch/request.json" > "$scratch/layout/place_and_route.json"
if request_only > "$scratch/fail.log" 2>&1; then echo "FAIL - a same-named netlist without a record passed" >&2; exit 1; fi
grep -q 'has no soc_top_synth.source.json record' "$scratch/fail.log"
echo "ok - a netlist that only shares the synthesis netlist's name needs a record"
cp "$scratch/synth/soc_top_sized_read.v" "$scratch/build/variant/"
derived_record
cp "$scratch/synth/soc_top_sized_read.source.json" "$scratch/build/variant/"
jq '.netlist = "../build/variant/soc_top_sized_read.v"' "$scratch/request.json" > "$scratch/layout/place_and_route.json"
request_only > /dev/null
printf 'module soc_top(); wire y; endmodule\n' > "$scratch/synth/soc_top_synth.v"
if request_only > "$scratch/fail.log" 2>&1; then echo "FAIL - a stale sibling copy stood in for the synthesis netlist" >&2; exit 1; fi
grep -q 'source_sha256 does not match soc_top_synth.v' "$scratch/fail.log"
echo "ok - the source digest is held to the repository's synthesis netlist"
