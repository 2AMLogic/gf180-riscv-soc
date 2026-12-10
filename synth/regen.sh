#!/usr/bin/env bash
# Regenerate the gate-level netlist synth/soc_top_synth.v from the committed
# RTL and request.
#
#   synth/regen.sh            rewrite the netlist
#   synth/regen.sh --check    regenerate and fail if klt's netlist differs
#                             byte-for-byte from the committed netlist, which
#                             is left untouched (compared where klt wrote it)
#
# Needs on PATH: klt, yosys, sv2v (pinned PIN_SV2V in scripts/setup-env.sh; the
# request selects sv_frontend "sv2v" because the stamped RTL uses constructs the
# native Yosys front end rejects), curl, python3, gh (to fetch one pinned file).
# Installs nothing: a missing tool fails.
#
# INTERIM (spec/macro-views-interim-decision.md): klt synthesize requires a LEF
# for the macro. The only LEF at the pinned gf180-sram commit is the 322-pin
# array core, so it is fetched, hash-checked and used solely to satisfy that
# field of older klt. The request no longer passes it (klt 0.10 does not need it,
# issue #43); the fetch is dropped with #34. No pin-level claim comes from it; the macro pins come from the
# hand-written rtl/sram_256x32_blackbox.v (unratified, gf180-sram#197).
set -euo pipefail
cd "$(dirname "$0")/.."

LEF_SHA256="3cda2519cab4033a7009d5cd665c92035c9e9f2625a6db8222907e352e84b446"
LEF=build/macro/sram_256x32_array.lef
PDK="${PDK_VARIANT:-gf180mcuD}"                          # spec/pdk-pin-decision.md

for t in klt yosys sv2v python3; do
    command -v "$t" >/dev/null || { echo "regen: $t not on PATH" >&2; exit 1; }
done

if [[ ! -r "$LEF" || "$(sha256sum "$LEF" | cut -d' ' -f1)" != "$LEF_SHA256" ]]; then
    # The repo and commit come from the lockfile's consumes edge, read only
    # here: a cached LEF that matches the pin needs no lockfile.
    pin="$(python3 -I - reuse.lock.json gf180-sram consumes <<'PY'
import json, sys
path, name, kind = sys.argv[1:4]
try:
    with open(path) as f:
        lock = json.load(f)
except OSError as e:
    sys.exit(f"regen: cannot read {path}: {e.strerror or e}")
except ValueError as e:
    sys.exit(f"regen: {path} is not valid JSON: {e}")
edges = lock.get("edges") if isinstance(lock, dict) else None
if not isinstance(edges, list):
    sys.exit(f"regen: {path} has no edges list")
hits = [e for e in edges if isinstance(e, dict)
        and e.get("name") == name and e.get("kind") == kind]
if not hits:
    sys.exit(f"regen: {path} has no {kind} edge named {name}")
if len(hits) > 1:
    sys.exit(f"regen: {path} has {len(hits)} {kind} edges named {name}; exactly one is expected")
for field in ("repo", "commit"):
    value = hits[0].get(field)
    if not isinstance(value, str) or not value.strip():
        sys.exit(f"regen: the {kind} edge named {name} in {path} has no {field}")
print(hits[0]["repo"], hits[0]["commit"], sep="\t")
PY
    )" || {
        echo "regen: $LEF is absent or does not match the pinned sha256; fetching it needs" \
             "the repo and commit of the gf180-sram consumes edge in reuse.lock.json" >&2
        exit 1
    }
    IFS=$'\t' read -r SRAM_REPO SRAM_COMMIT <<<"$pin"
    mkdir -p "$(dirname "$LEF")"
    gh api -H "Accept: application/vnd.github.raw" \
        "repos/$SRAM_REPO/contents/views/sram_256x32_array.lef?ref=$SRAM_COMMIT" >"$LEF"
    [[ "$(sha256sum "$LEF" | cut -d' ' -f1)" == "$LEF_SHA256" ]] \
        || { echo "regen: $LEF does not match the pinned sha256" >&2; exit 1; }
fi

[[ -r build/cve2/cve2_top.v ]] || { scripts/fetch-cve2.sh && scripts/convert-cve2.sh; }

# the constant ROM is generated from the boot image; it must be current.
# Generated into the untracked build tree: it is an input to the run below,
# never a checked-in artifact.
mkdir -p build/synth
python3 -I synth/gen_boot_rom.py firmware/boot/boot_rom.hex build/synth/boot_rom_const.v

# cve2_clock_gate is replaced at synthesis by synth/cve2_clock_gate_icg.v
# (spec/clock-gate-decision.md). sv2v merged the stamped module into
# cve2_top.v, so a copy without it goes to the untracked build tree; the stamped
# sources and build/cve2/cve2_top.v are untouched.
python3 -I - build/cve2/cve2_top.v build/synth/cve2_top_nogate.v <<'PY'
import re, sys
src, dst = sys.argv[1:3]
text = open(src).read()
pat = re.compile(r"^module cve2_clock_gate \(.*?^endmodule[^\n]*\n", re.S | re.M)
text, n = pat.subn("", text)
if n != 1:
    sys.exit(f"regen: expected exactly one cve2_clock_gate module in {src}, found {n}")
open(dst, "w").write(text)
PY

mode="${1:-}"
if [[ -n "$mode" && "$mode" != "--check" ]]; then
    echo "usage: $0 [--check]" >&2; exit 2
fi

# klt writes the netlist and its debug artifacts into the run directory the
# request's run_id names: <request dir>/.klt/synthesize/<run_id>. Read the ID
# once, under klt's own rule for it, so the cleanup below and the netlist
# lookup both follow whatever ID the request carries (issue #161), and an
# invalid or missing ID is refused before anything is removed.
req=synth/soc_top.request.json
run_id="$(python3 -I -c '
import json, re, sys
path = sys.argv[1]
try:
    request = json.load(open(path))
except (OSError, ValueError) as e:
    sys.exit(f"regen: {path}: cannot read the klt request: {e}")
if not isinstance(request, dict):
    sys.exit(f"regen: {path}: the klt request must be a JSON object; got {type(request).__name__}")
run_id = request.get("run_id")
if not isinstance(run_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", run_id):
    sys.exit(f"regen: {path}: run_id must be a safe directory name (1-64 ASCII letters, digits, underscores or hyphens, starting with a letter or digit); got {run_id!r}")
print(run_id)
' "$req")"
run_dir=synth/.klt/synthesize/$run_id

# klt refuses to reuse an existing run directory, so the previous run is
# cleared first. Both the run directory and the JSON response live under the
# gitignored synth/.klt/, so a failed run leaves nothing untracked behind.
mkdir -p synth/.klt
rm -rf "$run_dir"
resp=synth/.klt/soc_top.response.json
err=synth/.klt/soc_top.synthesize.err
if ! klt synthesize --pdk "$PDK" "$req" --format json >"$resp" 2>"$err"; then
    # klt has written the error JSON to the stdout response on some versions
    # and to stderr on others; read it from whichever carries it.
    msg=""
    for f in "$resp" "$err"; do
        [[ -n "$msg" ]] || msg="$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["error"]["message"])' "$f" 2>/dev/null)" || true
    done
    if [[ "$msg" == *"verilog_blackbox declares module(s)"* ]]; then
        # The committed request is the interim declaration spec/macro-views-
        # interim-decision.md ratified; klayout-tools#4459 resolved by rejecting
        # it, so no installable klt runs this request. Not fixable here (#54).
        echo "regen: klt rejects the interim macro declaration: $msg" >&2
        echo "regen: byte-for-byte netlist reproducibility is currently undemonstrable; the gate waits" >&2
        echo "regen: on 2AMLogic/klayout-tools#5612 (blackbox-only macro declaration) - see issue #54." >&2
    elif [[ -n "$msg" ]]; then
        echo "regen: klt synthesize failed: $msg" >&2
    else
        echo "regen: klt synthesize failed" >&2
        cat "$resp" "$err" >&2
    fi
    exit 1
fi
if [[ -s "$err" ]]; then cat "$err" >&2; fi
gen="$run_dir/soc_top_synth.v"
if [[ "$mode" == "--check" ]]; then
    cmp "$gen" synth/soc_top_synth.v
    echo "regen: netlist reproduces byte-for-byte"
else
    cp "$gen" synth/soc_top_synth.v
fi
