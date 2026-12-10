#!/usr/bin/env bash
# Fetch the gf180-sram macro-level LEF and GDS at the commit pinned in
# reuse.lock.json and verify each against layout/macro-views.lock.json.
#
#   layout/fetch-sram-views.sh
#
# Writes build/sram/ (git-ignored). Only the views named in the lock are
# replaced there; anything else in the directory is left alone. The download
# and the digest checks are scripts/fetch-import.sh's: the pin and the hashes
# are handed to it as a transient fetched-import descriptor and it verifies
# into a private directory, so the views are moved to the destination only
# after every one of them has verified and a failure leaves the destination
# as it was.
# Overrides (used by the shell test): SRAM_VIEWS_BASE_URL, SRAM_VIEWS_OUT.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMPORT="2AMLogic/gf180-sram"
OUT="${SRAM_VIEWS_OUT:-$ROOT/build/sram}"

# Stage under TMPDIR, not next to $OUT: a caller may be able to write an
# existing $OUT but not its parent.
WORK="$(mktemp -d "${TMPDIR:-/tmp}/sram-views.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT

# Writes <WORK>/import.json, the descriptor scripts/fetch-import.sh reads, and
# <WORK>/views: "<commit>", then one "<upstream path>\t<destination name>"
# line per view.
python3 -I - "$ROOT/reuse.lock.json" "$ROOT/layout/macro-views.lock.json" "$WORK" "$IMPORT" <<'PY'
import json, os, sys
lock = json.load(open(sys.argv[1]))
views = json.load(open(sys.argv[2]))
edge = next(e for e in lock["edges"] if e["name"] == views["edge"])
files = [{"upstream": f["upstream"], "sha256": f["sha256"]} for f in views["files"]]
descriptor = {"imports": [{"from": sys.argv[4], "commit": edge["commit"], "mode": "fetched", "files": files}]}
work = sys.argv[3]
with open(os.path.join(work, "import.json"), "w") as fh:
    json.dump(descriptor, fh)
with open(os.path.join(work, "views"), "w") as fh:
    print(edge["commit"], file=fh)
    for f in views["files"]:
        print(f["upstream"], f["dest"], sep="\t", file=fh)
PY
mapfile -t ENTRIES < "$WORK/views"

"$ROOT/scripts/fetch-import.sh" --import "$IMPORT" --lock "$WORK/import.json" --out "$WORK/fetched" \
    --base-url "${SRAM_VIEWS_BASE_URL:-https://raw.githubusercontent.com/$IMPORT}" \
    --layout tree --label "gf180-sram macro view"

mkdir -p "$OUT"
for entry in "${ENTRIES[@]:1}"; do
    IFS=$'\t' read -r upstream dest <<<"$entry"
    mv -f "$WORK/fetched/$upstream" "$OUT/$dest"
done
echo "fetch-sram-views: macro views at ${ENTRIES[0]} verified into $OUT"
