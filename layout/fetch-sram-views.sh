#!/usr/bin/env bash
# Fetch the gf180-sram macro-level LEF and GDS at the commit pinned in
# reuse.lock.json and verify each against layout/macro-views.lock.json.
#
#   layout/fetch-sram-views.sh
#
# Writes build/sram/ (git-ignored). Files are staged in a temp dir and moved
# into place only when every hash matches, so a failure leaves no partial tree.
# Overrides (used by tests): SRAM_VIEWS_BASE_URL, SRAM_VIEWS_OUT.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${SRAM_VIEWS_OUT:-$ROOT/build/sram}"

mapfile -t ENTRIES < <(python3 -I - "$ROOT/reuse.lock.json" "$ROOT/layout/macro-views.lock.json" <<'PY'
import json, sys
lock = json.load(open(sys.argv[1]))
views = json.load(open(sys.argv[2]))
edge = next(e for e in lock["edges"] if e["name"] == views["edge"])
print(edge["commit"])
for f in views["files"]:
    print(f["sha256"], f["upstream"], f["dest"])
PY
)
COMMIT="${ENTRIES[0]}"
BASE="${SRAM_VIEWS_BASE_URL:-https://raw.githubusercontent.com/2AMLogic/gf180-sram}/$COMMIT"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

for entry in "${ENTRIES[@]:1}"; do
    read -r want path dest <<<"$entry"
    curl -fsS --retry 2 -o "$STAGE/$dest" "$BASE/$path" \
        || { echo "fetch-sram-views: cannot download $path at $COMMIT" >&2; exit 1; }
    got="$(sha256sum "$STAGE/$dest" | cut -d' ' -f1)"
    [[ "$got" == "$want" ]] \
        || { echo "fetch-sram-views: $path sha256 $got != locked $want" >&2; exit 1; }
done
mkdir -p "$OUT"
for entry in "${ENTRIES[@]:1}"; do
    read -r _ _ dest <<<"$entry"
    mv -f "$STAGE/$dest" "$OUT/$dest"
done
echo "fetch-sram-views: ${#ENTRIES[@]} entries incl. commit; macro views at $COMMIT verified into $OUT"
