#!/usr/bin/env bash
# Failure-path tests for synth/regen.sh: its klt response handling (issue
# #111), its --check comparison (issue #141) and its interim LEF fetch
# (issue #160).
#
# Each case runs regen.sh in a scratch copy of the tree against a stub `klt`
# that replays a scripted stdout/stderr/exit, then asserts regen's exit
# status, output and the files it leaves behind. Stubs (yosys, sv2v,
# sha256sum, gh) neutralise the everything-else the script touches — the
# seeded LEF matches the pinned sha256 only through the sha256sum stub, so no
# real LEF, PDK or network is involved; the real synthesis tools are tripwires
# that fail the test if regen ever calls them, and so is gh unless a case
# gives its stub a log to write: it then only replays a file.
#
# Cases (synth/regen.sh klt block and --check tail):
#   macro-name rejection  klt error message names the interim blackbox
#                         declaration -> the reproducibility-gate break text
#   generic error.message any other klt error JSON -> message echoed to stderr
#   unparseable response  no JSON on either stream -> the raw response and
#                         stderr are dumped; regression for the
#                         `cat ... 2>/dev/null >&2` redirect-order bug that
#                         sent the dump to /dev/null
#   success with stderr   klt succeeds with a warning on stderr -> warning
#                         replayed, netlist copied into place
#   --check klt failure   klt fails under --check -> exit status propagates
#                         and TMPDIR stays empty
#   --check equal         klt's netlist equals the committed netlist -> exit
#                         0, committed netlist unchanged
#   --check differs       klt's netlist differs -> exit 1, diagnostic names
#                         klt's netlist where it still lies, committed
#                         netlist preserved, TMPDIR empty
#
# Cases (synth/regen.sh LEF fetch, issue #160). The scratch tree has no
# reuse.lock.json until a case seeds one, so the cases above also show that a
# cached LEF with the pinned digest needs neither lockfile nor gh:
#   cold-cache fetch       no cached LEF -> gh is asked for the repo and
#                         commit of the scratch lockfile's gf180-sram consumes
#                         edge, and the cached file is what gh returned
#   fetched LEF rejected   a stale cached LEF is refetched, and bytes that
#                         still do not hash to the pin -> exit 1
#   lockfile missing       no reuse.lock.json -> actionable error, gh never
#                         called
#   lockfile not JSON      a truncated lockfile -> same
#   edge absent            no gf180-sram consumes edge -> same
#   edge doubled           two such edges -> same
#   edge without commit    the edge has an empty commit -> same
#   edge of another kind   an edge named gf180-sram whose kind is not
#                         consumes does not count -> same
#   warm cache, no edge    cached LEF matches the pin -> the lockfile is not
#                         consulted and gh is never called
set -euo pipefail
cd "$(dirname "$0")/../.."

# synth/regen.sh; must stay in sync with it.
LEF_SHA256="3cda2519cab4033a7009d5cd665c92035c9e9f2625a6db8222907e352e84b446"
LEF=build/macro/sram_256x32_array.lef

# The gf180-sram consumes edge a case seeds into the scratch lockfile pins
# this repo and commit, which nothing in the tree pins: a fetch URL naming
# them can only have been read from the lockfile.
PIN_REPO="fixture-org/fixture-sram"
PIN_COMMIT="0123456789abcdef0123456789abcdef01234567"
WRONG_SHA256="0000000000000000000000000000000000000000000000000000000000000000"
FETCH_CALL="$(printf '%s\n' api -H "Accept: application/vnd.github.raw" \
    "repos/$PIN_REPO/contents/views/sram_256x32_array.lef?ref=$PIN_COMMIT")"
NEEDS_EDGE="regen: $LEF is absent or does not match the pinned sha256; fetching it needs"
NEEDS_EDGE+=" the repo and commit of the gf180-sram consumes edge in reuse.lock.json"

pass=0
fail=0
scratch=""

cleanup() { [[ -n "$scratch" ]] && rm -rf "$scratch" || :; }
trap cleanup EXIT

# ok NAME — record a passing assertion.
ok() { echo "ok - $1"; pass=$((pass + 1)); }

# bad NAME DETAIL — record a failing assertion.
bad() { echo "FAIL - $1: $2" >&2; fail=$((fail + 1)); }

# new_scratch [DIGEST] — fresh scratch tree with stubs on its bin/ PATH; the
# sha256sum stub reports DIGEST for every file (default: the pin).
new_scratch() {
    cleanup
    scratch="$(mktemp -d)"
    mkdir -p "$scratch/synth" "$scratch/firmware/boot" "$scratch/bin" \
        "$scratch/build/macro" "$scratch/build/cve2" "$scratch/tmp"
    cp synth/regen.sh synth/gen_boot_rom.py "$scratch/synth/"
    cp firmware/boot/boot_rom.hex "$scratch/firmware/boot/"
    # The seeded LEF's hash comes from the sha256sum stub below, so regen
    # skips the gh fetch; the seeded CVE2 top skips scripts/fetch-cve2.sh.
    : > "$scratch/$LEF"
    : > "$scratch/build/cve2/cve2_top.v"

    for t in yosys sv2v; do
        printf '#!/usr/bin/env bash\necho "test-regen: %s must not run" >&2\nexit 1\n' "$t" \
            > "$scratch/bin/$t"
    done
    printf '#!/usr/bin/env bash\necho "%s  $*"\n' "${1:-$LEF_SHA256}" > "$scratch/bin/sha256sum"

    cat > "$scratch/bin/gh" <<'EOF'
#!/usr/bin/env bash
# Test stub: a tripwire unless GH_STUB_LOG is set; then it appends its
# arguments, one per line, to that log, replays GH_STUB_STDOUT and exits
# GH_STUB_EXIT. It never reaches the network.
if [[ -z "${GH_STUB_LOG:-}" ]]; then
    echo "test-regen: gh must not run" >&2; exit 1
fi
printf '%s\n' "$@" >>"$GH_STUB_LOG"
[[ -n "${GH_STUB_STDOUT:-}" ]] && cat "$GH_STUB_STDOUT"
exit "${GH_STUB_EXIT:-0}"
EOF

    cat > "$scratch/bin/klt" <<'EOF'
#!/usr/bin/env bash
# Test stub: replays KLT_STUB_STDOUT/KLT_STUB_STDERR (file paths) and exits
# KLT_STUB_EXIT; KLT_STUB_NETLIST=<file> also copies that file into place as
# the run artifact a real successful synthesize leaves behind.
[[ -n "${KLT_STUB_STDOUT:-}" ]] && cat "$KLT_STUB_STDOUT"
[[ -n "${KLT_STUB_STDERR:-}" ]] && cat "$KLT_STUB_STDERR" >&2
if [[ -n "${KLT_STUB_NETLIST:-}" ]]; then
    mkdir -p synth/.klt/synthesize/soc-top
    cp "$KLT_STUB_NETLIST" synth/.klt/synthesize/soc-top/soc_top_synth.v
fi
exit "${KLT_STUB_EXIT:-0}"
EOF
    chmod +x "$scratch/bin"/*

    # Fixture payload files the cases point the stub at.
    cat > "$scratch/macro-rejection.json" <<'EOF'
{"error": {"message": "verilog_blackbox declares module(s) absent from the netlist: sram_256x32_array"}}
EOF
    cat > "$scratch/generic-error.json" <<'EOF'
{"error": {"message": "pdk gf180mcuD timing view missing"}}
EOF
    printf 'klt: internal failure: no json here\n' > "$scratch/raw-stdout.txt"
    printf 'panic: netlist writer crashed\n' > "$scratch/raw-stderr.txt"
    printf 'warn: legacy cell gf180mcu_fd_sc_mcu7t5v0 swapped\n' \
        > "$scratch/success-stderr.txt"
    printf 'MACRO sram_256x32_array\nEND sram_256x32_array\n' > "$scratch/fetched.lef"

    # Netlists the stub writes as klt's artifact: two that differ.
    printf 'module soc_top();\nendmodule\n' > "$scratch/netlist-a.v"
    printf 'module soc_top();\n  wire differs;\nendmodule\n' > "$scratch/netlist-b.v"
}

# seed_lockfile COMMIT REPO COPIES [KIND] — write the scratch tree's
# reuse.lock.json from the real one with its gf180-sram consumes edge replaced
# by COPIES such edges (0 drops it) that pin COMMIT at REPO and are of KIND
# (default: consumes).
seed_lockfile() {
    python3 -I - reuse.lock.json "$scratch/reuse.lock.json" "$@" <<'PY'
import json, sys
src, dst, commit, repo, copies = sys.argv[1:6]
kind = sys.argv[6] if len(sys.argv) > 6 else "consumes"
with open(src) as f:
    lock = json.load(f)
def is_pin(edge):
    return edge["name"] == "gf180-sram" and edge["kind"] == "consumes"
pins = [edge for edge in lock["edges"] if is_pin(edge)]
if len(pins) != 1:
    sys.exit(f"reuse.lock.json: expected one gf180-sram consumes edge, found {len(pins)}")
pin = dict(pins[0], commit=commit, repo=repo, kind=kind)
lock["edges"] = [edge for edge in lock["edges"] if not is_pin(edge)] + [pin] * int(copies)
with open(dst, "w") as f:
    json.dump(lock, f)
PY
}

# allow_fetch — let regen call the gh stub for the current scratch tree: it
# logs its arguments to gh-calls.log and answers with fetched.lef.
allow_fetch() {
    REGEN_ENV=("GH_STUB_LOG=$scratch/gh-calls.log" "GH_STUB_STDOUT=$scratch/fetched.lef")
}

# cold_cache — allow_fetch, after dropping the cached LEF so regen must fetch.
cold_cache() {
    rm "$scratch/$LEF"
    allow_fetch
}

# run_regen ARGS... — run regen.sh in the scratch tree; sets regen_rc,
# regen_stderr and regen_output (stdout and stderr together). REGEN_ENV
# (array of NAME=VALUE) carries the stub control vars through env; PATH puts
# the stubs first, python3 stays the real one.
run_regen() {
    set +e
    ( cd "$scratch" && env PATH="$scratch/bin:$PATH" \
        "${REGEN_ENV[@]}" synth/regen.sh "$@" ) \
        >"$scratch/regen.stdout" 2>"$scratch/regen.stderr"
    regen_rc=$?
    set -e
    regen_stderr="$(cat "$scratch/regen.stderr")"
    regen_output="$(cat "$scratch/regen.stdout" "$scratch/regen.stderr")"
}

# expect_rc NAME EXPECTED ACTUAL
expect_rc() {
    if [[ "$3" == "$2" ]]; then ok "$1 exit status is $2"; else
        bad "$1" "exit $3, expected $2; stderr: $regen_stderr"; fi
}

# expect_stderr NAME SUBSTRING — substring must appear in regen's stderr.
expect_stderr() {
    if [[ "$regen_stderr" == *"$2"* ]]; then ok "$1 stderr has '$2'"; else
        bad "$1" "stderr missing '$2'; got: $regen_stderr"; fi
}

# expect_output NAME SUBSTRING — substring must appear in regen's stdout or
# stderr (for diagnostics whose stream is the tool's choice, e.g. cmp's).
expect_output() {
    if [[ "$regen_output" == *"$2"* ]]; then ok "$1 output has '$2'"; else
        bad "$1" "output missing '$2'; got: $regen_output"; fi
}

# expect_tmp_empty NAME — TMPDIR holds nothing after the run: --check makes
# no scratch copy.
expect_tmp_empty() {
    if [[ -z "$(ls -A "$scratch/tmp")" ]]; then
        ok "$1 leaves TMPDIR empty"
    else
        bad "$1" "left behind in tmp/: $(ls -A "$scratch/tmp")"
    fi
}

# gh_calls — the arguments of every call regen made to the gh stub, one per
# line; empty when it made none.
gh_calls() { cat "$scratch/gh-calls.log" 2>/dev/null || true; }

# expect_gh NAME CALLS — those arguments are exactly CALLS (empty: regen
# never called gh).
expect_gh() {
    local what="not called"
    [[ -n "$2" ]] && what="called as scripted"
    if [[ "$(gh_calls)" == "$2" ]]; then ok "$1 gh $what"
    else bad "$1" "gh calls '$(gh_calls)'; expected '${2:-none}'"; fi
}

# expect_fetch_refused NAME DIAGNOSTIC — regen exits 1, prints DIAGNOSTIC and
# the line naming what the fetch needs from the lockfile, and never calls gh.
expect_fetch_refused() {
    expect_rc "$1" 1 "$regen_rc"
    expect_stderr "$1" "$2"
    expect_stderr "$1" "$NEEDS_EDGE"
    expect_gh "$1" ""
}

# 1. Macro-name rejection: the interim-declaration break is named, not just
#    "klt failed".
new_scratch
REGEN_ENV=("KLT_STUB_STDOUT=$scratch/macro-rejection.json" "KLT_STUB_EXIT=1")
run_regen
expect_rc "macro rejection" 1 "$regen_rc"
expect_stderr "macro rejection" "klt rejects the interim macro declaration"
expect_stderr "macro rejection" "verilog_blackbox declares module(s)"

# 2. Generic error JSON: the message is surfaced.
new_scratch
REGEN_ENV=("KLT_STUB_STDOUT=$scratch/generic-error.json" "KLT_STUB_EXIT=1")
run_regen
expect_rc "generic error" 1 "$regen_rc"
expect_stderr "generic error" "klt synthesize failed: pdk gf180mcuD timing view missing"

# Some klt versions write the error JSON only to stderr.
new_scratch
REGEN_ENV=("KLT_STUB_STDOUT=" "KLT_STUB_STDERR=$scratch/generic-error.json" "KLT_STUB_EXIT=1")
run_regen
expect_rc "generic error on stderr" 1 "$regen_rc"
expect_stderr "generic error on stderr" "regen: klt synthesize failed: pdk gf180mcuD timing view missing"

# 3. Unparseable response on both streams: the raw dump must be visible on
#    regen's stderr (regression for the `2>/dev/null >&2` redirect-order bug
#    that discarded it).
new_scratch
REGEN_ENV=("KLT_STUB_STDOUT=$scratch/raw-stdout.txt"
    "KLT_STUB_STDERR=$scratch/raw-stderr.txt" "KLT_STUB_EXIT=1")
run_regen
expect_rc "unparseable response" 1 "$regen_rc"
expect_stderr "unparseable response" "regen: klt synthesize failed"
expect_stderr "unparseable response" "klt: internal failure: no json here"
expect_stderr "unparseable response" "panic: netlist writer crashed"

# 4. Success with a warning on stderr: warning replayed, netlist copied.
new_scratch
REGEN_ENV=("KLT_STUB_STDERR=$scratch/success-stderr.txt"
    "KLT_STUB_NETLIST=$scratch/netlist-a.v" "KLT_STUB_EXIT=0")
run_regen
expect_rc "success with stderr" 0 "$regen_rc"
expect_stderr "success with stderr" "warn: legacy cell gf180mcu_fd_sc_mcu7t5v0 swapped"
if grep -q '^module soc_top();$' "$scratch/synth/soc_top_synth.v" 2>/dev/null \
    && grep -q '^endmodule$' "$scratch/synth/soc_top_synth.v"; then
    ok "success with stderr netlist copied"
else
    bad "success with stderr" "netlist not copied into synth/"
fi

# 5. klt fails under --check: the exit status propagates and no scratch copy
#    is left in TMPDIR. --check compares klt's netlist where klt wrote it
#    (issue #141); it must not go back to copying through mktemp.
new_scratch
REGEN_ENV=("TMPDIR=$scratch/tmp" "KLT_STUB_STDOUT=$scratch/generic-error.json"
    "KLT_STUB_EXIT=1")
run_regen --check
expect_rc "--check klt failure" 1 "$regen_rc"
expect_tmp_empty "--check klt failure"

# 6. --check with identical bytes: passes, and the committed netlist is
#    left as it was.
new_scratch
cp "$scratch/netlist-a.v" "$scratch/synth/soc_top_synth.v"
REGEN_ENV=("KLT_STUB_NETLIST=$scratch/netlist-a.v" "KLT_STUB_EXIT=0")
run_regen --check
expect_rc "--check equal" 0 "$regen_rc"
expect_output "--check equal" "regen: netlist reproduces byte-for-byte"
if cmp -s "$scratch/synth/soc_top_synth.v" "$scratch/netlist-a.v"; then
    ok "--check equal committed netlist unchanged"
else
    bad "--check equal" "committed netlist changed"
fi

# 7. --check with differing bytes: fails, the diagnostic names klt's netlist
#    by a path that still exists after exit, the committed netlist is
#    preserved, and no scratch copy is left in TMPDIR.
new_scratch
cp "$scratch/netlist-a.v" "$scratch/synth/soc_top_synth.v"
REGEN_ENV=("TMPDIR=$scratch/tmp" "KLT_STUB_NETLIST=$scratch/netlist-b.v"
    "KLT_STUB_EXIT=0")
run_regen --check
expect_rc "--check differs" 1 "$regen_rc"
expect_output "--check differs" \
    "synth/.klt/synthesize/soc-top/soc_top_synth.v synth/soc_top_synth.v differ"
if [[ -f "$scratch/synth/.klt/synthesize/soc-top/soc_top_synth.v" ]]; then
    ok "--check differs klt netlist still present after exit"
else
    bad "--check differs" "klt netlist gone: diagnostic names a dead path"
fi
if cmp -s "$scratch/synth/soc_top_synth.v" "$scratch/netlist-a.v"; then
    ok "--check differs committed netlist preserved"
else
    bad "--check differs" "committed netlist overwritten"
fi
expect_tmp_empty "--check differs"

# 8. Cold cache: with no cached LEF, regen asks gh for the file at the repo
#    and commit of the scratch lockfile's gf180-sram consumes edge — not the
#    real pin — and what gh returned is the cached file afterwards.
new_scratch
seed_lockfile "$PIN_COMMIT" "$PIN_REPO" 1
cold_cache
REGEN_ENV+=("KLT_STUB_NETLIST=$scratch/netlist-a.v")
run_regen
expect_rc "cold-cache fetch" 0 "$regen_rc"
expect_gh "cold-cache fetch" "$FETCH_CALL"
if cmp -s "$scratch/$LEF" "$scratch/fetched.lef"; then
    ok "cold-cache fetch cached LEF is what gh returned"
else
    bad "cold-cache fetch" "cached LEF is not what gh returned"
fi

# 9. A stale cached LEF (wrong digest) is refetched too, and bytes that still
#    do not hash to the pin are rejected before klt runs.
new_scratch "$WRONG_SHA256"
seed_lockfile "$PIN_COMMIT" "$PIN_REPO" 1
allow_fetch
run_regen
expect_rc "fetched LEF rejected" 1 "$regen_rc"
expect_stderr "fetched LEF rejected" "regen: $LEF does not match the pinned sha256"
expect_gh "fetched LEF rejected" "$FETCH_CALL"

# 10-15. A fetch with no usable lockfile edge is refused: the error names the
#     defect and what the fetch needs, and gh is never called.
new_scratch
cold_cache
run_regen
expect_fetch_refused "lockfile missing" \
    "regen: cannot read reuse.lock.json: No such file or directory"

new_scratch
printf '{"version": 1, "edges": [' > "$scratch/reuse.lock.json"
cold_cache
run_regen
expect_fetch_refused "lockfile not JSON" "regen: reuse.lock.json is not valid JSON"

new_scratch
seed_lockfile "$PIN_COMMIT" "$PIN_REPO" 0
cold_cache
run_regen
expect_fetch_refused "edge absent" \
    "regen: reuse.lock.json has no consumes edge named gf180-sram"

new_scratch
seed_lockfile "$PIN_COMMIT" "$PIN_REPO" 2
cold_cache
run_regen
expect_fetch_refused "edge doubled" \
    "regen: reuse.lock.json has 2 consumes edges named gf180-sram; exactly one is expected"

new_scratch
seed_lockfile "" "$PIN_REPO" 1
cold_cache
run_regen
expect_fetch_refused "edge without commit" \
    "regen: the consumes edge named gf180-sram in reuse.lock.json has no commit"

new_scratch
seed_lockfile "$PIN_COMMIT" "$PIN_REPO" 1 ported_from
cold_cache
run_regen
expect_fetch_refused "edge of another kind" \
    "regen: reuse.lock.json has no consumes edge named gf180-sram"

# 16. Warm cache: a cached LEF with the pinned digest is used as is, so a
#     lockfile without the edge is neither consulted nor a reason to fetch.
new_scratch
seed_lockfile "$PIN_COMMIT" "$PIN_REPO" 0
allow_fetch
REGEN_ENV+=("KLT_STUB_NETLIST=$scratch/netlist-a.v")
run_regen
expect_rc "warm cache without the edge" 0 "$regen_rc"
expect_gh "warm cache without the edge" ""

echo "----------------------------------------"
echo "test-regen-failure-paths: $pass passed, $fail failed"
[[ "$fail" == 0 ]]
