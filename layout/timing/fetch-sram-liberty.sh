#!/usr/bin/env bash
# Fetch the gf180-sram Liberty views pinned in layout/timing/sram-liberty.lock.json
# and verify every digest (issue #263).
#
#   layout/timing/fetch-sram-liberty.sh
#
# Writes build/sram-liberty/ (git-ignored), keeping the upstream layout. The
# same fetch takes the macro LEF and GDS at the Liberty commit, holding them to
# the digests of layout/macro-views.lock.json (what the SoC places), and the
# macro schematic netlist the Liberty headers cite. A mismatch in any of them
# fails the whole fetch: the views would not describe the SoC's macro.
# Overrides: SRAM_VIEWS_BASE_URL, SRAM_LIBERTY_OUT.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
IMPORT="2AMLogic/gf180-sram"
OUT="${SRAM_LIBERTY_OUT:-$ROOT/build/sram-liberty}"

WORK="$(mktemp -d "${TMPDIR:-/tmp}/sram-liberty.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT

python3 -I - "$ROOT/layout/timing/sram-liberty.lock.json" "$ROOT/layout/macro-views.lock.json" \
    "$WORK" "$IMPORT" <<'PY'
import json, os, sys
lock = json.load(open(sys.argv[1]))
placed = json.load(open(sys.argv[2]))
files = [{"upstream": f["upstream"], "sha256": f["sha256"]}
         for group in (lock["corners"], lock["supporting"], lock["macro_identity"], placed["files"])
         for f in group]
descriptor = {"imports": [{"from": sys.argv[4], "commit": lock["commit"], "mode": "fetched", "files": files}]}
with open(os.path.join(sys.argv[3], "import.json"), "w") as fh:
    json.dump(descriptor, fh)
PY

"$ROOT/scripts/fetch-import.sh" --import "$IMPORT" --lock "$WORK/import.json" --out "$OUT" \
    --base-url "${SRAM_VIEWS_BASE_URL:-https://raw.githubusercontent.com/$IMPORT}" \
    --layout tree --label "gf180-sram timing view"
