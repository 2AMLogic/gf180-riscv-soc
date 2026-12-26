#!/usr/bin/env bash
# Build each antenna control and verify fresh results from both antenna checks.
#
#   layout/antenna/run_controls.sh [OUT_DIR]       default build/antenna/controls
set -euo pipefail
cd "$(dirname "$0")/../.."
# shellcheck source=layout/antenna/run_common.sh
source layout/antenna/run_common.sh
out="${1:-build/antenna/controls}"
mkdir -p "$out"
out="$(cd "$out" && pwd -P)"
scratch="$(mktemp -d "$out/.controls.XXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT

antenna_tools
"${klayout_python[@]}" layout/antenna/make_controls.py \
    "$root/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/gds/gf180mcu_fd_sc_mcu7t5v0.gds" "$scratch" >&2

# 1 means the tool must report at least one antenna violation.
for control in unprotected:1:1 diode:1:0 thin:0:1 no_wire:0:0; do
    name="${control%%:*}"
    want="${control#*:}"
    want_klt="${want%%:*}"
    want_deck="${want#*:}"
    stem="$scratch/antenna_ctrl_$name"
    echo "== antenna_ctrl_$name: klt erc must flag $want_klt, deck must flag $want_deck"
    run_klt_erc "$stem.gds" antenna_ctrl "$stem.erc.json"
    klt_gates="$(python3 -I layout/antenna/klt_manifest.py "$stem.erc.json" "$klt_status")"
    deck_items="$(run_pdk_deck "$stem.gds" antenna_ctrl "$stem.lyrdb" "$stem.klayout.txt" flat 1)"
    echo "klt erc: exit $klt_status, $klt_gates violating gate(s); PDK deck: $deck_items item(s)"
    if (( (klt_gates > 0) != want_klt || (deck_items > 0) != want_deck )); then
        echo "run_controls: unexpected tool verdict for antenna_ctrl_$name" >&2
        exit 1
    fi
done
cp -- "$scratch"/antenna_ctrl_* "$out/"
echo "run_controls: ok"
