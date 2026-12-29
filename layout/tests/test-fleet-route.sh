#!/usr/bin/env bash
# Exercise the shard's gate with local route artifacts.
set -euo pipefail
repo="$(cd "$(dirname "$0")/../.." && pwd)"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
cd "$scratch"
run=layout/.klt/place-and-route
mkdir -p bin .github "$run/openroad-logs"
cp "$repo/layout/fleet_route.sh" "$repo/layout/route_status.py" "$repo/layout/place_and_route.json" layout/
cp "$repo/.github/open-pdks-revision" .github/
export PATH="$PWD/bin:$PATH"

# Stub the tools and replay a completed P&R response with a validated exclusion.
revision="$(cat "$repo/.github/open-pdks-revision")"
cat > bin/klt <<SH
#!/usr/bin/env bash
if [[ "\$1" == pdk ]]; then
    [[ \$# -eq 8 && "\$2" == find && "\$3" == --pdk && "\$4" == gf180mcuD &&
        "\$5" == --expect-version && "\$6" == "open_pdks $revision" &&
        "\$7" == --format && "\$8" == json ]] || exit 6
fi
echo '{"root":"/fixture/pdk"}'
SH
chmod +x bin/klt
ln -s "$(type -P true)" bin/openroad
ln -s "$(type -P true)" bin/yosys
jq --slurpfile request "$repo/layout/place_and_route.json" \
    '.cell_exclusions = {validated: true, effective: $request[0].library.dont_use}' \
    "$repo/layout/out/place_and_route.response.json" > response.json
printf '%s\n' '#!/usr/bin/env bash' 'cat response.json' > layout/run_pnr.sh
chmod +x layout/run_pnr.sh
touch "$run"/soc_top{.tcl,.commit.json,_drc.rpt,.def,.v,.gds}

# Keep the earlier stages clean so only the final route decides each case.
for stage in place cts; do
    echo '{"dpl__instance__displacement__max":0}' > "$run/soc_top_${stage}_metrics.json"
done
check_route() {
    local expected=$1 metrics=$2 result=0
    echo "$metrics" > "$run/soc_top_route_metrics.json"
    rm -f build/fleet/pdk.json
    bash layout/fleet_route.sh 16 || result=$?
    if [[ "$(cat build/fleet/pdk.json 2>/dev/null)" != '{"root":"/fixture/pdk"}' ]]; then
        echo "fleet_route did not resolve the deck at the pinned open_pdks revision" >&2
        exit 1
    fi
    if ! cmp -s build/fleet/place_and_route.request.json layout/place_and_route.json; then
        echo "fleet_route did not keep the request it ran in its output" >&2
        exit 1
    fi
    if [[ $result != "$expected" ]]; then
        echo "Expected exit $expected, got $result for route metrics $metrics" >&2
        exit 1
    fi
    jq -e --argjson code "$expected" '
        .checks.place_legalized and .checks.cts_legalized and .checks.cell_exclusions_validated and
        (.checks.route_legalized == ($code == 0)) and (.pass == ($code == 0))
    ' build/fleet/verdict.json > /dev/null
}

diodes='{"antenna_diodes_count":1,"dpl__instance__displacement__max":1.12}'
check_route 1 "$(jq '.NL__no__converge__final_violations = 1' <<< "$diodes")"
check_route 1 "$(jq '."flow__warnings__count:DPL-0701" = 1' <<< "$diodes")"
check_route 0 "$diodes"
check_route 1 '{"antenna_diodes_count":1}'
check_route 0 '{"antenna_diodes_count":0}'
check_route 1 '{"antenna_diodes_count":0,"flow__warnings__count:DPL-0701":1}'
echo "ok - the shard always checks the cell exclusions and final legalization, and accepts a clean zero-diode route"

echo '{"antenna_diodes_count":0}' > "$run/soc_top_route_metrics.json"
rm -f build/fleet/env.txt build/fleet/pdk.json
bash layout/fleet_route.sh > default.log 2>&1
grep -q '^threads 16$' build/fleet/env.txt
[[ "$(cat build/fleet/pdk.json)" == '{"root":"/fixture/pdk"}' ]]
jq -e '.pass == true' build/fleet/verdict.json > /dev/null
echo "ok - a shard with no argument runs at 16 threads and passes the same gate"

jq '.library.dont_use = []' layout/place_and_route.json > unexcluded.json
mv unexcluded.json layout/place_and_route.json
rm -f build/fleet/pdk.json
if bash layout/fleet_route.sh 16 > exclusion.log 2>&1; then
    echo "FAIL - the shard passed a request without the exclusion" >&2
    exit 1
fi
jq -e '.checks.cell_exclusions_validated == false and .pass == false' build/fleet/verdict.json > /dev/null
cp "$repo/layout/place_and_route.json" layout/
echo "ok - the shard rejected a request without the exclusion"

# The gate requires every excluded master as an exact member of a JSON array
# of strings, and a validation klt confirmed. Every case starts from the same
# passing response, so each one fails for its own reason alone.
cp response.json passing.json
for variant in '.effective = ["gf180mcu_fd_sc_mcu7t5v0__buf_20"]' '.validated = null' \
               '.effective |= (map(. + "_other") | join(" "))' '.effective += [7]'; do
    jq ".cell_exclusions$variant" passing.json > response.json
    rm -f build/fleet/pdk.json
    if bash layout/fleet_route.sh 16 > exclusion.log 2>&1; then
        echo "FAIL - the shard accepted cell exclusions with $variant" >&2
        exit 1
    fi
    jq -e '.checks.cell_exclusions_validated == false and .pass == false' build/fleet/verdict.json > /dev/null
    echo "ok - the shard rejected cell exclusions with $variant"
done
mv passing.json response.json

# `ok_partial` passes only for the named skipped LEF rules.
skip='{"known": true, "unknown": [], "nothing_checked": false,
       "skipped": [{"id": "lef_rule:[\"Via1\",\"LEF58_EOLENCLOSURE\",\"ODB-0388\"]"}]}'
cp response.json passing.json
for case in "0 ." "1 .lef_rule_coverage.skipped += [{id: \"other\"}]" \
            "1 .lef_rule_coverage.skipped = []" "1 .lef_rule_coverage.unknown = [1]" \
            "1 .lef_rule_coverage.known = false" "1 del(.lef_rule_coverage)"; do
    read -r expected edit <<< "$case"
    jq --argjson skip "$skip" ".status = \"ok_partial\" | .lef_rule_coverage = \$skip | $edit" \
        passing.json > response.json
    result=0
    bash layout/fleet_route.sh 16 > status.log 2>&1 || result=$?
    [[ $result == "$expected" ]] || { echo "FAIL - ok_partial with $edit gave exit $result" >&2; exit 1; }
    echo "ok - the shard gave exit $expected for ok_partial with $edit"
done
mv passing.json response.json

for args in "16 --lvs-repair" "--lvs-repair" "sixteen"; do
    rm -f build/fleet/pdk.json
    if bash layout/fleet_route.sh $args > usage.log 2>&1; then
        echo "FAIL - the shard accepted the arguments '$args'" >&2
        exit 1
    fi
    grep -q 'usage: layout/fleet_route.sh \[THREADS\]' usage.log
    [[ ! -e build/fleet/pdk.json ]]
    echo "ok - the shard stopped before the deck lookup on '$args'"
done

# A pin that is missing or empty stops the shard before it asks klt for a deck.
for pin in missing empty blank; do
    case "$pin" in
        missing) rm .github/open-pdks-revision ;;
        empty) : > .github/open-pdks-revision ;;
        blank) printf ' \n' > .github/open-pdks-revision ;;
    esac
    rm -f build/fleet/pdk.json
    if bash layout/fleet_route.sh 16 > "$pin.log" 2>&1; then
        echo "FAIL - the shard went on with a $pin open_pdks pin" >&2
        exit 1
    fi
    grep -q 'fleet_route: .github/open-pdks-revision is missing or empty' "$pin.log"
    [[ ! -e build/fleet/pdk.json ]]
    echo "ok - a $pin open_pdks pin stopped the shard before the deck lookup"
done
