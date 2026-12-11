#!/usr/bin/env bash
# Exercise submission from a fresh checkout with a minimal PDK and no fleet access.
set -euo pipefail
repo="$(cd "$(dirname "$0")/../.." && pwd)"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
mkdir -p "$scratch/bin" "$scratch/repo"/{.github,layout,scripts}
export TEST_PDK_ROOT="$scratch/pdk"
export TEST_SUBMITTED="$scratch/submitted"
export TEST_UVX_LOG="$scratch/uvx.log"
export REPO_SCRIPT_SUBMIT="$scratch/submit.py"
export PATH="$scratch/bin:$PATH"
deck="$TEST_PDK_ROOT/gf180mcuD"
mkdir -p "$deck/libs.ref/cells"/{lef,techlef,gds,lib} "$deck/libs.tech/klayout/tech"
touch "$deck/libs.ref/cells/lib"/cells__{slow,dirty}.lib "$deck/libs.tech/klayout/tech"/gf180mcu.{lyt,lyp,map}

cat > "$scratch/bin/uvx" <<'PY'
#!/usr/bin/env python3
import json
import os
from pathlib import Path
import sys

root = Path(os.environ["TEST_PDK_ROOT"])
with open(os.environ["TEST_UVX_LOG"], "a") as log:
    log.write(sys.argv[sys.argv.index("--from") + 1] + "\n")
variant = sys.argv[sys.argv.index("--pdk") + 1]
version = (root / variant / "SOURCES").read_text().strip()
print(json.dumps({"root": str(root), "version": version}))
sys.exit(0 if sys.argv[sys.argv.index("--expect-version") + 1] == version else 6)
PY
chmod +x "$scratch/bin/uvx"

cat > "$REPO_SCRIPT_SUBMIT" <<'PY'
import json
import os
from pathlib import Path
import sys
import tarfile

assert sys.argv[sys.argv.index("--repo") + 1] == "2AMLogic/gf180-riscv-soc"
repair = os.environ.get("TEST_LVS_REPAIR") == "1"
assert sys.argv[sys.argv.index("--shard") + 1] == ("16 --lvs-repair" if repair else "16")
assert "--dry-run" in sys.argv
with tarfile.open(sys.argv[sys.argv.index("--tarball") + 1]) as archive:
    request = json.load(archive.extractfile("./layout/place_and_route.json"))
    assert request.get("library", {}).get("dont_use") == (
        ["gf180mcu_fd_sc_mcu7t5v0__buf_20"] if repair else None
    )
    sources = archive.extractfile("./pdk/gf180mcuD/SOURCES").read()
    assert sources == b"open_pdks test-revision\n"
    assert archive.getmember("./layout/submit_route.sh").isfile()
    libs = sorted(n for n in archive.getnames() if n.endswith(".lib"))
Path(os.environ["TEST_SUBMITTED"]).write_text(
    "\n".join(libs) + "\n" + sys.argv[sys.argv.index("--pip") + 1] + "\n"
    + sys.argv[sys.argv.index("--commit") + 1] + "\n")
PY

cd "$scratch/repo"
cp "$repo/layout/submit_route.sh" layout/
cp "$repo/.github/klt-version" .github/
printf '%s\n' 'PIN_OPEN_PDKS_REV="test-revision"' > scripts/setup-env.sh
printf '%s\n' '{"pdk":{"cell_library":"cells","corner":"slow"}}' > layout/place_and_route.json
git init -q
git remote add origin https://github.com/2AMLogic/gf180-riscv-soc
git add .github layout scripts
git -c user.name=Fixture -c user.email=fixture@example.invalid -c commit.gpgsign=false commit -qm fixture

[[ ! -e build ]]
printf '%s\n' 'open_pdks test-revision' > "$deck/SOURCES"
bash layout/submit_route.sh --dry-run
[[ -f "$TEST_SUBMITTED" ]]
echo "ok - fresh checkout staged the pinned PDK and recorded a suffixless origin"

export TEST_SUBMITTED="$scratch/submitted-with-wrong-pdk"
printf '%s\n' 'open_pdks wrong-revision' > "$deck/SOURCES"
if bash layout/submit_route.sh --dry-run > "$scratch/mismatch.log" 2>&1; then
    echo "FAIL - submission accepted a different PDK revision" >&2
    exit 1
fi
grep -q 'must be installed at open_pdks test-revision' "$scratch/mismatch.log"
[[ ! -e "$TEST_SUBMITTED" ]]
echo "ok - a different PDK revision stopped submission"

# Uncommitted edits to the pins and the request must not reach the payload.
export TEST_SUBMITTED="$scratch/submitted-dirty"
: > "$TEST_UVX_LOG"
printf '%s\n' 'open_pdks test-revision' > "$deck/SOURCES"
committed_klt="$(cat .github/klt-version)"
printf '%s\n' '0.0.0-dirty' > .github/klt-version
printf '%s\n' 'PIN_OPEN_PDKS_REV="dirty-revision"' > scripts/setup-env.sh
printf '%s\n' '{"pdk":{"cell_library":"cells","corner":"dirty"}}' > layout/place_and_route.json
bash layout/submit_route.sh --dry-run
[[ "$(sed -n 1p "$TEST_SUBMITTED")" == ./pdk/gf180mcuD/libs.ref/cells/lib/cells__slow.lib ]]
[[ "$(wc -l < "$TEST_SUBMITTED")" -eq 3 ]]
[[ "$(sed -n 2p "$TEST_SUBMITTED")" == "klayout-tools==$committed_klt" ]]
[[ "$(sed -n 3p "$TEST_SUBMITTED")" == "$(git rev-parse HEAD)" ]]
[[ "$(sort -u "$TEST_UVX_LOG")" == "klayout-tools==$committed_klt" ]]
echo "ok - a dirty working tree did not change the archived corner, pins or klt version"

TEST_LVS_REPAIR=1 bash layout/submit_route.sh --lvs-repair --dry-run
echo "ok - LVS repair staged the buffer exclusion and requested the placement check"

# An installed deck at the wrong archived revision still fails with dirty pins.
export TEST_SUBMITTED="$scratch/submitted-dirty-wrong"
printf '%s\n' 'open_pdks wrong-revision' > "$deck/SOURCES"
if bash layout/submit_route.sh --dry-run > "$scratch/dirty-mismatch.log" 2>&1; then
    echo "FAIL - submission accepted a wrong deck beside dirty pins" >&2
    exit 1
fi
grep -q 'must be installed at open_pdks test-revision' "$scratch/dirty-mismatch.log"
[[ ! -e "$TEST_SUBMITTED" ]]
echo "ok - the archived revision still rejects a wrong deck beside dirty pins"
