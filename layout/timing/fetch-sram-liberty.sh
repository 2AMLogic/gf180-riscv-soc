#!/usr/bin/env bash
# Verify the shared macro identity first, then fetch each timing view
# independently. macro_sta.py reports a missing view as an uncovered corner.
# Overrides: SRAM_VIEWS_BASE_URL, SRAM_LIBERTY_OUT.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
exec python3 -I - "$ROOT" <<'PY'
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(sys.argv[1])
lock = json.loads((root / "layout/timing/sram-liberty.lock.json").read_text())
placed = json.loads((root / "layout/macro-views.lock.json").read_text())
repo = lock["from"]
out = Path(os.environ.get("SRAM_LIBERTY_OUT") or root / "build/sram-liberty")
base = os.environ.get("SRAM_VIEWS_BASE_URL") or f"https://raw.githubusercontent.com/{repo}"


def fetch(files, dest, work):
    descriptor = {"imports": [{"from": repo, "commit": lock["commit"], "files": files}]}
    pin = work / "import.json"
    pin.write_text(json.dumps(descriptor))
    return subprocess.run([root / "scripts/fetch-import.sh", "--import", repo, "--lock", pin,
                           "--out", dest, "--base-url", base, "--layout", "tree",
                           "--label", "gf180-sram timing view"], check=False).returncode


out.parent.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
    work = Path(tmp)
    # The shared fetch replaces the output tree only after it verifies. This
    # also clears any timing view left by an earlier fetch.
    if fetch(placed["files"] + lock["macro_identity"] + lock["supporting"], out, work):
        sys.exit("fetch-sram-liberty: shared SRAM evidence failed verification")
    for corner in lock["corners"]:
        path = Path(corner["upstream"])
        if fetch([corner], work / "corner", work):
            print(f"fetch-sram-liberty: {corner['logic']} unavailable ({path})", file=sys.stderr)
            continue
        (out / path.parent).mkdir(parents=True, exist_ok=True)
        (work / "corner" / path).replace(out / path)
PY
