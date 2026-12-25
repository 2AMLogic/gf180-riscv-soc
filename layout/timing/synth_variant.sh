#!/usr/bin/env bash
# Synthesize the SoC netlist from synth/soc_top.request.json with one change
# to its synthesis constraints. The committed netlist is left untouched; the
# variant's request, response and netlist go to build/timing/synth-NAME/.
#
#   layout/timing/synth_variant.sh NAME PERIOD_NS ['{"constraints": {...}}']
#
# PERIOD_NS replaces constraints.clock_period_ns; the optional JSON object is
# merged into the request (objects merge one level at a time, other values
# replace). Prints the sha256 of the netlist klt wrote.
#
# Needs what synth/regen.sh needs: klt at the pin in .github/klt-version,
# yosys, sv2v, python3, and build/cve2/cve2_top.v from scripts/fetch-cve2.sh
# and scripts/convert-cve2.sh.
set -euo pipefail
cd "$(dirname "$0")/../.."

if [[ $# -lt 2 || $# -gt 3 || ! "$1" =~ ^[A-Za-z0-9][A-Za-z0-9_-]*$ || ! "$2" =~ ^[0-9]+([.][0-9]+)?$ ]]; then
    echo "usage: $0 NAME PERIOD_NS [OVERRIDES_JSON]" >&2
    exit 2
fi
name="$1"; period="$2"; overrides="${3:-{\}}"
[[ -r build/cve2/cve2_top.v ]] || { echo "synth_variant: build/cve2/cve2_top.v is missing" >&2; exit 1; }

for t in klt yosys sv2v python3; do
    command -v "$t" >/dev/null || { echo "synth_variant: $t not on PATH" >&2; exit 1; }
done
pin="$(cat .github/klt-version)"
have="$(klt --version 2>/dev/null || true)"; have="${have%%$'\n'*}"; have="${have##* }"
[[ "$have" == "$pin" ]] || { echo "synth_variant: klt on PATH is '${have:-unknown}', .github/klt-version pins '$pin'" >&2; exit 1; }

mkdir -p build/synth
[[ -s build/synth/boot_rom_const.v ]] || python3 -I synth/gen_boot_rom.py firmware/boot/boot_rom.hex build/synth/boot_rom_const.v
[[ -s build/synth/cve2_top_nogate.v ]] || python3 -I - build/cve2/cve2_top.v build/synth/cve2_top_nogate.v <<'PY'
import re, sys
src, dst = sys.argv[1:3]
text = open(src).read()
pat = re.compile(r"^module cve2_clock_gate \(.*?^endmodule[^\n]*\n", re.S | re.M)
text, n = pat.subn("", text)
if n != 1:
    sys.exit(f"synth_variant: expected exactly one cve2_clock_gate module in {src}, found {n}")
open(dst, "w").write(text)
PY

dir=build/timing/synth-"$name"
mkdir -p "$dir"
python3 -I - "$period" "$overrides" "$dir/soc_top.request.json" <<'PY'
import json, os, sys
period, overrides, out = sys.argv[1:4]
request = json.load(open("synth/soc_top.request.json"))
extra = json.loads(overrides)
if not isinstance(extra, dict):
    sys.exit("synth_variant: OVERRIDES_JSON must be a JSON object")

def merge(dst, src):
    for key, value in src.items():
        if isinstance(value, dict) and isinstance(dst.get(key), dict):
            merge(dst[key], value)
        else:
            dst[key] = value

def rebase(path):
    if path.startswith(".."):
        return os.path.relpath(os.path.normpath(os.path.join("synth", path)), os.path.dirname(out))
    return os.path.relpath(os.path.join("synth", path), os.path.dirname(out))

merge(request, extra)
request["constraints"]["clock_period_ns"] = float(period) if "." in period else int(period)
request["sources"] = [rebase(s) for s in request["sources"]]
for macro in request.get("macros", []):
    for key, value in macro.items():
        if isinstance(value, str) and value.startswith(".."):
            macro[key] = rebase(value)
open(out, "w").write(json.dumps(request, indent=2) + "\n")
PY

rm -rf "$dir/.klt"
klt synthesize --pdk "${PDK_VARIANT:-gf180mcuD}" "$dir/soc_top.request.json" --format json > "$dir/response.json"
sha256sum "$dir/.klt/synthesize/soc-top/soc_top_synth.v"
