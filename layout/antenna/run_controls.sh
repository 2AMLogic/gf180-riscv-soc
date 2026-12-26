#!/usr/bin/env bash
# Build the antenna controls and grade each one with both antenna checks:
# `klt erc` against layout/erc-supply-spec.json with the gf180mcu limit table,
# and the PDK's own antenna deck (antenna.rb, through gf180mcu.drc). A control
# that a tool was expected to flag is a failure when it does not.
#
#   layout/antenna/run_controls.sh [OUT_DIR]       default build/antenna/controls
#
# Needs uvx for the klt release pinned in .github/klt-version, a gf180mcuD at
# the pinned open_pdks revision (klt pdk find) and a standalone klayout.
set -euo pipefail
cd "$(dirname "$0")/../.."
out="${1:-build/antenna/controls}"
mkdir -p "$out"
version="$(cat .github/klt-version)"
revision="$(tr -d '[:space:]' < .github/open-pdks-revision)"
klt=(uvx --from "klayout-tools==$version" klt)
root="$(("${klt[@]}" pdk find --pdk gf180mcuD --expect-version "open_pdks $revision" --format json) | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["root"])')"
deck="$root/gf180mcuD/libs.tech/klayout/tech/drc"
spec=layout/erc-supply-spec.json

uvx --from "klayout-tools==$version" python layout/antenna/make_controls.py \
    "$root/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/gds/gf180mcu_fd_sc_mcu7t5v0.gds" "$out" >&2

# control: the klt erc flag, the deck flag. 1 = the tool must report a violation.
for control in unprotected:1:1 diode:1:0 thin:0:1 no_wire:0:0; do
    name="${control%%:*}"
    want="${control#*:}"
    want_klt="${want%%:*}"
    want_deck="${want#*:}"
    gds="$out/antenna_ctrl_$name.gds"
    echo "== antenna_ctrl_$name: klt erc must flag $want_klt, deck must flag $want_deck"
    klt_status=0
    "${klt[@]}" erc "$gds" "$spec" --top antenna_ctrl --deck gf180mcu --pdk gf180mcu --format json \
        -o "$out/antenna_ctrl_$name.erc.json" > "$out/antenna_ctrl_$name.erc.txt" || klt_status=$?
    klt_violating="$(python3 -I - "$out/antenna_ctrl_$name.erc.json" <<'PY'
import json, sys
report = json.load(open(sys.argv[1]))
rows = [g for g in report["gates"] if g["antenna_verdict"] == "violate"]
worst = max((l["antenna_ratio"] for g in rows for l in g["levels"] if l["verdict"] == "violate"), default=None)
diffusion = sorted({str(g["has_contacted_diffusion"]) for g in rows})
print(len(rows), worst, ",".join(diffusion))
PY
)"
    echo "klt erc: status $(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["status"])' "$out/antenna_ctrl_$name.erc.json"), exit $klt_status: $klt_violating violating gate(s), worst ratio, has_contacted_diffusion"
    klayout -b -r "$deck/gf180mcu.drc" -rd input="$gds" -rd report="$PWD/$out/antenna_ctrl_$name.lyrdb" \
        -rd topcell=antenna_ctrl -rd decks=antenna -rd variant=gf180mcuD -rd run_mode=flat -rd threads=1 > "$out/antenna_ctrl_$name.klayout.txt" 2>&1
    deck_items="$(grep -c '<item>' "$out/antenna_ctrl_$name.lyrdb" || true)"
    echo "deck: $deck_items item(s), $(grep -o "'ANT[^']*'" "$out/antenna_ctrl_$name.lyrdb" | sort | uniq -c | tr '\n' ' ')"
    klt_flagged=0; [[ "${klt_violating%% *}" -gt 0 ]] && klt_flagged=1
    deck_flagged=0; [[ "$deck_items" -gt 0 ]] && deck_flagged=1
    [[ "$klt_flagged" == "$want_klt" ]] || { echo "run_controls: klt erc flagged ${klt_violating%% *} gate(s) of antenna_ctrl_$name, expected $want_klt" >&2; exit 1; }
    [[ "$deck_flagged" == "$want_deck" ]] || { echo "run_controls: the deck gave $deck_items item(s) for antenna_ctrl_$name, expected $want_deck" >&2; exit 1; }
done
echo "run_controls: ok"
