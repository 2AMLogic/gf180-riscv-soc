# shellcheck shell=bash
# Shared tool setup and report runners. Call from the repository root with a
# fresh scratch directory so tool errors cannot be masked by a prior output.
#
# Call antenna_tools once per invocation. Every grade that follows uses the
# klt pin and the PDK root that one lookup resolved.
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

# Build the four negative controls in the fresh directory DIR and require each
# tool's verdict on every one, with the tools antenna_tools resolved.
grade_controls() {
    local dir="$1" lib=gf180mcu_fd_sc_mcu7t5v0
    local control name want want_klt want_deck stem klt_gates deck_items
    "${klayout_python[@]}" layout/antenna/make_controls.py \
        "$root/gf180mcuD/libs.ref/$lib/gds/$lib.gds" "$dir" >&2 || return 1

    # 1 means the tool must report at least one antenna violation.
    for control in unprotected:1:1 diode:1:0 thin:0:1 no_wire:0:0; do
        name="${control%%:*}"
        want="${control#*:}"
        want_klt="${want%%:*}"
        want_deck="${want#*:}"
        stem="$dir/antenna_ctrl_$name"
        echo "== antenna_ctrl_$name: klt erc must flag $want_klt, deck must flag $want_deck"
        run_klt_erc "$stem.gds" antenna_ctrl "$stem.erc.json" || return 1
        klt_gates="$(python3 -I layout/antenna/klt_manifest.py "$stem.erc.json" "$klt_status")" || return 1
        deck_items="$(run_pdk_deck "$stem.gds" antenna_ctrl "$stem.lyrdb" "$stem.klayout.txt" flat 1)" || return 1
        echo "klt erc: exit $klt_status, $klt_gates violating gate(s); PDK deck: $deck_items item(s)"
        if (( (klt_gates > 0) != want_klt || (deck_items > 0) != want_deck )); then
            echo "antenna controls: unexpected tool verdict for antenna_ctrl_$name" >&2
            return 1
        fi
    done
}
