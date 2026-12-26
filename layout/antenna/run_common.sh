# shellcheck shell=bash
# Shared tool setup and report runners. Call from the repository root with a
# fresh scratch directory so tool errors cannot be masked by a prior output.
antenna_tools() {
    local version revision
    version="$(cat .github/klt-version)"
    revision="$(tr -d '[:space:]' < .github/open-pdks-revision)"
    klt=(uvx --from "klayout-tools==$version" klt)
    klayout_python=(uvx --from "klayout-tools==$version" python)
    root="$( "${klt[@]}" pdk find --pdk gf180mcuD --expect-version "open_pdks $revision" --format json |
        python3 -I -c 'import json, sys; print(json.load(sys.stdin)["root"])')"
}

run_klt_erc() {
    local gds="$1" top="$2" report="$3"
    [[ ! -e "$report" ]] || { echo "report already exists: $report" >&2; return 1; }
    klt_status=0
    "${klt[@]}" erc "$gds" layout/erc-supply-spec.json --top "$top" --deck gf180mcu --pdk gf180mcu \
        --format json -o "$report" > /dev/null || klt_status=$?
    case "$klt_status" in
        0|3) ;;
        *) echo "klt erc failed for $gds (exit $klt_status)" >&2; return 1 ;;
    esac
    [[ -s "$report" ]] || { echo "klt erc did not write $report" >&2; return 1; }
}

run_pdk_deck() {
    local gds="$1" top="$2" report="$3" log="$4" mode="$5" threads="$6"
    [[ ! -e "$report" ]] || { echo "report already exists: $report" >&2; return 1; }
    klayout -b -r "$root/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc" -rd input="$gds" \
        -rd report="$report" -rd topcell="$top" -rd decks=antenna -rd variant=gf180mcuD \
        -rd run_mode="$mode" -rd threads="$threads" > "$log" 2>&1 || { cat "$log" >&2; return 1; }
    "${klayout_python[@]}" layout/antenna/check_deck_report.py "$report" "$log" "$top" "$root" "$PWD"
}
