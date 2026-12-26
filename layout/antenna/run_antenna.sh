#!/usr/bin/env bash
# Grade the antenna rules of the committed route with both tools, name every
# finding and classify it, and build and grade the negative controls. What this
# writes under OUT_DIR is the antenna record of layout/out/antenna/.
#
#   layout/antenna/run_antenna.sh [OUT_DIR]       default build/antenna
#
# Needs uvx (the klt release pinned in .github/klt-version, with its KLayout
# wheel), a gf180mcuD at the pinned open_pdks revision (`klt pdk find`), a
# standalone klayout for the PDK's own Ruby deck, and layout/out/route/soc_top.v
# beside the stream. The klt erc run is single-threaded and took 19 minutes on
# a loaded worker; the PDK deck took 4.
#
# Exit codes: klt erc exits 3 on antenna violations, which is the expected
# verdict on this stream and is not a failure here; anything else fails.
set -euo pipefail
cd "$(dirname "$0")/../.."
out="${1:-build/antenna}"
mkdir -p "$out/controls"
version="$(cat .github/klt-version)"
revision="$(tr -d '[:space:]' < .github/open-pdks-revision)"
klt=(uvx --from "klayout-tools==$version" klt)
python=(uvx --from "klayout-tools==$version" python)
gds=layout/out/soc_top.gds
spec=layout/erc-supply-spec.json
report="$out/soc_top.erc-antenna.report.json.gz"

echo "== klt erc, antenna half graded"
rm -f "$report"
"${klt[@]}" erc "$gds" "$spec" --top soc_top --deck gf180mcu --pdk gf180mcu --format json -o "$report" > /dev/null || status=$?
[[ "${status:-0}" == 3 ]] || { echo "run_antenna: klt erc exited ${status:-0}, expected 3 (antenna violations)" >&2; exit 1; }
"${klt[@]}" erc --check "$report" --format json > "$out/soc_top.erc-antenna.check.json"
python3 -I layout/antenna/klt_manifest.py "$report" "$out/soc_top.klt-erc-antenna.manifest.json" "$out/soc_top.erc-antenna.check.json"

echo "== the PDK's own antenna deck"
root="$(("${klt[@]}" pdk find --pdk gf180mcuD --expect-version "open_pdks $revision" --format json) | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["root"])')"
klayout -b -r "$root/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc" -rd input="$gds" \
    -rd report="$PWD/$out/soc_top.pdk-antenna.lyrdb" -rd topcell=soc_top -rd decks=antenna \
    -rd variant=gf180mcuD -rd run_mode=deep -rd threads=2 > "$out/soc_top.pdk-antenna.klayout.txt" 2>&1
# The two carry host paths (the PDK root and this checkout); neither is part of the result.
sed -i "s#$root#<PDK_ROOT>#g; s#$PWD#<REPO>#g" "$out/soc_top.pdk-antenna.lyrdb" "$out/soc_top.pdk-antenna.klayout.txt"
python3 -I layout/antenna/parse_lyrdb.py "$out/soc_top.pdk-antenna.lyrdb" "$out/pdk_items.json"

echo "== names and classes"
"${python[@]}" layout/antenna/name_nets.py "$gds" "$out/pdk_items.json" "$report" layout/out/route/soc_top.v \
    "$out/soc_top.antenna-nets.json"
python3 -I layout/antenna/classify.py "$out/soc_top.antenna-nets.json" layout/out/route/soc_top_route_metrics.json \
    "$out/soc_top.antenna-classification.json" --markdown > "$out/soc_top.antenna-classification.md"

echo "== negative controls"
layout/antenna/run_controls.sh "$out/controls"
sed -i "s#$root#<PDK_ROOT>#g; s#$PWD#<REPO>#g" "$out"/controls/*

python3 -I layout/antenna/record_manifest.py "$out" layout/out/route/soc_top_route_metrics.json
echo "run_antenna: ok; the record is in $out (copy it to layout/out/antenna/ to commit it)"
