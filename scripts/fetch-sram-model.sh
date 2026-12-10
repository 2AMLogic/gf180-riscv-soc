#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOCK="${SRAM_MODEL_LOCK:-$ROOT/reuse.lock.json}"
OUT="${SRAM_MODEL_OUT:-$ROOT/build/sram-model}"
BASE_URL="${SRAM_MODEL_BASE_URL:-https://raw.githubusercontent.com/2AMLogic/gf180-sram}"

case "${1:-}" in
    ""|--check) ;;
    *) echo "usage: $0 [--check]" >&2; exit 2 ;;
esac

python3 -I - "$LOCK" <<'PY' || exit 1
import json, sys
lock = json.load(open(sys.argv[1]))
edge = next((e["commit"] for e in lock["edges"] if e["name"] == "gf180-sram"), None)
imp = next((i for i in lock["imports"] if i["from"] == "2AMLogic/gf180-sram"), None)
if edge is None or imp is None:
    sys.exit("fetch-sram-model: reuse.lock.json needs the gf180-sram edge and a 2AMLogic/gf180-sram import")
if imp["commit"] != edge:
    sys.exit(f"fetch-sram-model: the SRAM model import is pinned at {imp['commit']}, "
             f"the gf180-sram edge at {edge}; move them together")
PY

if [[ "${1:-}" == --check ]]; then
    python3 -I - "$LOCK" "$OUT" "$0" <<'PY'
import hashlib, json, os, sys
lock, out, script = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]
files = next(i for i in lock["imports"] if i["from"] == "2AMLogic/gf180-sram")["files"]
bad = 0
for f in files:
    path = os.path.join(out, os.path.basename(f["upstream"]))
    got = hashlib.sha256(open(path, "rb").read()).hexdigest() if os.path.isfile(path) else None
    if got != f["sha256"]:
        print(f"FAIL  {path}: {'missing' if got is None else 'sha256 ' + got}, lock says {f['sha256']}",
              file=sys.stderr)
        bad = 1
if bad:
    sys.exit(f"run {script} to fetch the SRAM model at the gf180-sram commit pinned in reuse.lock.json")
print(f"ok    {len(files)} SRAM model file(s) match reuse.lock.json in {out}")
PY
    exit
fi

exec "$ROOT/scripts/fetch-import.sh" \
    --import "2AMLogic/gf180-sram" \
    --lock "$LOCK" \
    --out "$OUT" \
    --base-url "$BASE_URL" \
    --layout flat \
    --label "SRAM model"
