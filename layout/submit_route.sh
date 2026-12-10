#!/usr/bin/env bash
# Submit the detailed route to the Spot batch fleet and collect it:
# layout/fleet_route.sh from the committed tree (the job runs `git archive
# HEAD`, so the flow under test has to be committed first), one shard per
# --repeat on a heavy-image Spot instance, with the pinned klt installed into
# the job whatever klt the image carries.
#
#   layout/submit_route.sh                  one shard at 16 threads
#   layout/submit_route.sh --repeat 2       identical shards, to compare their GDS hashes
#   layout/submit_route.sh --threads 2      the thread count layout/run_pnr.sh defaults to
#   layout/submit_route.sh --collect GROUP  collect a group submitted with --no-wait
#
# Arguments after those go to repo-script-submit.py unchanged (--no-wait,
# --out DIR, --issue N, ...). Outputs land under build/fleet-run/sNN/, the
# route under files/build/fleet/ there.
#
# Needs a 2am checkout for infra/aws/repo-script-submit.py: REPO_SCRIPT_SUBMIT
# names it (default $HOME/GitHub/2am/infra/aws/repo-script-submit.py), and the
# worker's batch submit role. A launch that finds no capacity is waited out
# (--wait-for-capacity 600, the worker host rule), never replaced by a local run.
set -euo pipefail
cd "$(dirname "$0")/.."

threads=16
repeat=1
while [[ $# -gt 0 ]]; do
    case "$1" in
        --threads|--repeat)
            [[ $# -ge 2 && "$2" =~ ^[1-9][0-9]*$ ]] || { echo "submit_route: $1 needs a positive whole number" >&2; exit 2; }
            if [[ "$1" == --threads ]]; then threads="$2"; else repeat="$2"; fi
            shift 2 ;;
        *) break ;;
    esac
done

submit="${REPO_SCRIPT_SUBMIT:-$HOME/GitHub/2am/infra/aws/repo-script-submit.py}"
[[ -f "$submit" ]] || { echo "submit_route: $submit not found; set REPO_SCRIPT_SUBMIT" >&2; exit 1; }

shards=()
for _ in $(seq "$repeat"); do shards+=(--shard "$threads"); done

exec python3 "$submit" --source-dir "$PWD" --script layout/fleet_route.sh \
    --output build/fleet --pip "klayout-tools==$(cat .github/klt-version)" \
    "${shards[@]}" --image-profile heavy --wait-for-capacity 600 --out build/fleet-run "$@"
