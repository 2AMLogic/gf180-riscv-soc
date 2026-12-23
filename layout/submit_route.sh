#!/usr/bin/env bash
# Submit the detailed route to the Spot batch fleet and collect it:
# layout/fleet_route.sh from the committed tree, one shard per --repeat on a
# heavy-image Spot instance, with the pinned klt installed into the job
# whatever klt the image carries.
#
#   layout/submit_route.sh                  one shard at 16 threads
#   layout/submit_route.sh --lvs-repair     exclude the cells too wide for the tap gap and check placement
#   layout/submit_route.sh --repeat 2       identical shards, to compare their GDS hashes
#   layout/submit_route.sh --threads 2      the thread count layout/run_pnr.sh defaults to
#
# Arguments after those go to repo-script-submit.py unchanged (--no-wait,
# --out DIR, --issue N, ...). Outputs land under build/fleet-run/sNN/, the
# route under files/build/fleet/ there; --no-wait prints the --collect command.
#
# The heavy image ships no PDK (2am#6548), so the source tarball is cut here
# instead of by the submitter: `git archive HEAD` plus, under pdk/, the deck
# `klt pdk find` verifies on this host, pruned to what the flow reads (SOURCES,
# the request's cell library and corner, its LEF, tech-LEF and GDS views, and
# the KLayout tech files). The flow under test has to be committed first.
#
# Needs a 2am checkout for infra/aws/repo-script-submit.py: REPO_SCRIPT_SUBMIT
# names it (default $HOME/GitHub/2am/infra/aws/repo-script-submit.py), the
# worker's batch submit role and uvx for the pinned klt. A launch that finds no
# capacity is waited out (--wait-for-capacity 600, the worker host rule), never
# replaced by a local run.
set -euo pipefail
cd "$(dirname "$0")/.."

threads=16
repeat=1
lvs_repair=false
while [[ $# -gt 0 ]]; do
    case "$1" in
        --lvs-repair) lvs_repair=true; shift ;;
        --threads|--repeat)
            [[ $# -ge 2 && "$2" =~ ^[1-9][0-9]*$ ]] || { echo "submit_route: $1 needs a positive whole number" >&2; exit 2; }
            if [[ "$1" == --threads ]]; then threads="$2"; else repeat="$2"; fi
            shift 2 ;;
        *) break ;;
    esac
done

submit="${REPO_SCRIPT_SUBMIT:-$HOME/GitHub/2am/infra/aws/repo-script-submit.py}"
[[ -f "$submit" ]] || { echo "submit_route: $submit not found; set REPO_SCRIPT_SUBMIT" >&2; exit 1; }
commit="$(git rev-parse HEAD)"
mkdir -p build
stage="$(mktemp -d "$PWD/build/fleet-stage.XXXXXX")"
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage/src"
git archive --format=tar "$commit" | tar -x -C "$stage/src"

# Every pin below is read from the archived tree, so the working tree cannot
# disagree with the committed request the fleet replays.
klt_version="$(cat "$stage/src/.github/klt-version")"
pin="$stage/src/.github/open-pdks-revision"
revision=""
[[ -f "$pin" && -r "$pin" ]] && revision="$(tr -d '[:space:]' < "$pin")"
if [[ -z "$revision" ]]; then
    echo "submit_route: .github/open-pdks-revision is missing or empty in $commit" >&2
    exit 1
fi
klt=(uvx --from "klayout-tools==$klt_version" klt)
if ! pdk_info="$("${klt[@]}" pdk find --pdk gf180mcuD --expect-version "open_pdks $revision" --format json)"; then
    echo "submit_route: gf180mcuD must be installed at open_pdks $revision" >&2
    printf '%s\n' "$pdk_info" >&2
    exit 1
fi
root="$(python3 -I -c 'import json, sys; print(json.load(sys.stdin)["root"])' <<<"$pdk_info")"

read -r cell corner < <(python3 -I -c '
import json, sys
pdk = json.load(open(sys.argv[1]))["pdk"]
print(pdk["cell_library"], pdk["corner"])' "$stage/src/layout/place_and_route.json")
deck="$stage/src/pdk/gf180mcuD"
src="$root/gf180mcuD"
mkdir -p "$deck/libs.ref/$cell/lib" "$deck/libs.tech/klayout/tech"
cp "$src/SOURCES" "$deck/"
[[ ! -e "$src/.config" ]] || cp -r "$src/.config" "$deck/.config"
cp -r "$src/libs.ref/$cell/lef" "$src/libs.ref/$cell/techlef" "$src/libs.ref/$cell/gds" "$deck/libs.ref/$cell/"
cp "$src/libs.ref/$cell/lib/${cell}__${corner}.lib" "$deck/libs.ref/$cell/lib/"
cp "$src/libs.tech/klayout/tech/gf180mcu.lyt" "$src/libs.tech/klayout/tech/gf180mcu.lyp" "$src/libs.tech/klayout/tech/gf180mcu.map" \
    "$deck/libs.tech/klayout/tech/"
shard_args="$threads"
if [[ "$lvs_repair" == true ]]; then
    # Derive the trial from the archived request. A normal replay still uses
    # the exact request that produced the item 2 GDS and the #188 LVS baseline.
    python3 -I - "$stage/src/layout/place_and_route.json" "$stage/src/layout/lvs-repair-dont-use.txt" <<'PYTHON'
import json
from pathlib import Path
import sys

path = Path(sys.argv[1])
request = json.loads(path.read_text())
excluded = request.setdefault("library", {}).setdefault("dont_use", [])
for cell in Path(sys.argv[2]).read_text().split():
    if cell not in excluded:
        excluded.append(cell)
path.write_text(json.dumps(request, indent=2) + "\n")
PYTHON
    shard_args="$threads --lvs-repair"
fi
tar -czf "$stage/source.tar.gz" -C "$stage/src" .

repo="$(git remote get-url origin | sed -n 's#.*github\.com[:/]\([^/]*/[^/]*\)$#\1#p')"
repo="${repo%.git}"
shards=()
for _ in $(seq "$repeat"); do shards+=(--shard "$shard_args"); done

python3 "$submit" --tarball "$stage/source.tar.gz" --commit "$commit" \
    --repo "$repo" --script layout/fleet_route.sh --output build/fleet \
    --pip "klayout-tools==$klt_version" "${shards[@]}" \
    --image-profile heavy --wait-for-capacity 600 --max-launch-attempts 3 --out build/fleet-run "$@"
