#!/usr/bin/env bash
# Exercise the repair shard verdict with local route artifacts.
set -euo pipefail
repo="$(cd "$(dirname "$0")/../.." && pwd)"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
cd "$scratch"
run=layout/.klt/place-and-route
mkdir -p bin scripts "$run/openroad-logs"
cp "$repo/layout/fleet_route.sh" "$repo/layout/place_and_route.json" layout/
cp "$repo/scripts/setup-env.sh" scripts/
export PATH="$PWD/bin:$PATH"

# Stub the tools and replay a completed P&R response with a validated exclusion.
cat > bin/klt <<'SH'
#!/usr/bin/env bash
echo '{"root":"/fixture/pdk"}'
SH
chmod +x bin/klt
ln -s "$(type -P true)" bin/openroad
ln -s "$(type -P true)" bin/yosys
jq '.cell_exclusions = {validated: true, effective: ["gf180mcu_fd_sc_mcu7t5v0__buf_20"]}' \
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
    bash layout/fleet_route.sh 16 --lvs-repair || result=$?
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
