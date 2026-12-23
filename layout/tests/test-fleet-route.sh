#!/usr/bin/env bash
# Exercise the repair shard verdict with local route artifacts.
set -euo pipefail
repo="$(cd "$(dirname "$0")/../.." && pwd)"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
cd "$scratch"
run=layout/.klt/place-and-route
mkdir -p bin .github "$run/openroad-logs"
cp "$repo/layout/fleet_route.sh" "$repo/layout/place_and_route.json" "$repo/layout/lvs-repair-dont-use.txt" layout/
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
jq --rawfile exclusions "$repo/layout/lvs-repair-dont-use.txt" \
    '.cell_exclusions = {validated: true,
                         effective: ($exclusions | split("\n") | map(select(length > 0)))}' \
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
    bash layout/fleet_route.sh 16 --lvs-repair || result=$?
    if [[ "$(cat build/fleet/pdk.json 2>/dev/null)" != '{"root":"/fixture/pdk"}' ]]; then
        echo "fleet_route did not resolve the deck at the pinned open_pdks revision" >&2
        exit 1
    fi
    if [[ $result != "$expected" ]]; then
        echo "Expected exit $expected, got $result for route metrics $metrics" >&2
        exit 1
    fi
    jq -e --argjson code "$expected" '
        .checks.place_legalized and .checks.cts_legalized and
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
echo "ok - repair shard checks final legalization and accepts a clean zero-diode route"

# The gate requires every excluded master and a validation klt confirmed.
for variant in '.effective = ["gf180mcu_fd_sc_mcu7t5v0__buf_20"]' '.validated = null'; do
    jq ".cell_exclusions$variant" response.json > partial.json
    mv partial.json response.json
    rm -f build/fleet/pdk.json
    if bash layout/fleet_route.sh 16 --lvs-repair > exclusion.log 2>&1; then
        echo "FAIL - the shard accepted cell exclusions with $variant" >&2
        exit 1
    fi
    jq -e '.checks.cell_exclusions_validated == false and .pass == false' build/fleet/verdict.json > /dev/null
    echo "ok - the shard rejected cell exclusions with $variant"
done

# A pin that is missing or empty stops the shard before it asks klt for a deck.
for pin in missing empty blank; do
    case "$pin" in
        missing) rm .github/open-pdks-revision ;;
        empty) : > .github/open-pdks-revision ;;
        blank) printf ' \n' > .github/open-pdks-revision ;;
    esac
    rm -f build/fleet/pdk.json
    if bash layout/fleet_route.sh 16 --lvs-repair > "$pin.log" 2>&1; then
        echo "FAIL - the shard went on with a $pin open_pdks pin" >&2
        exit 1
    fi
    grep -q 'fleet_route: .github/open-pdks-revision is missing or empty' "$pin.log"
    [[ ! -e build/fleet/pdk.json ]]
    echo "ok - a $pin open_pdks pin stopped the shard before the deck lookup"
done
