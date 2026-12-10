#!/usr/bin/env bash
# Tests for layout/fetch-sram-views.sh, the layout adapter over
# scripts/fetch-import.sh, against a local file:// mirror. No network: the two
# committed scripts run in a scratch tree whose reuse.lock.json is the
# committed one and whose layout/macro-views.lock.json is the committed one
# with the view digests replaced by the mirror's.
#
#   default output      no SRAM_VIEWS_OUT: the views land in build/sram
#   success             SRAM_VIEWS_OUT: both views replace older copies under
#                       their locked names; an unrelated file is kept
#   corrupt 2nd view    exit 1; the two views already there and the unrelated
#                       file are unchanged (bytes, inode, mtime)
#   missing 2nd view    same
#   descriptor          scripts/fetch-import.sh, stubbed, is handed the edge
#                       commit and each locked path and digest, the default
#                       base URL or SRAM_VIEWS_BASE_URL, and an --out that is
#                       not the destination; the adapter runs no curl itself
#   helper fails        the stub exits 1 having fetched nothing: exit 1, the
#                       destination unchanged
#
# Run by scripts/check.sh harness.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

pass=0
fail=0
scratch=""

cleanup() { [[ -z "$scratch" ]] || { chmod -R u+w "$scratch" 2>/dev/null; rm -rf "$scratch"; } || :; }
trap cleanup EXIT

# ok NAME — record a passing assertion.
ok() { echo "ok - $1"; pass=$((pass + 1)); }

# bad NAME DETAIL — record a failing assertion.
bad() { echo "FAIL - $1: $2" >&2; fail=$((fail + 1)); }

# expect_rc NAME WANT — the last fetch exited with WANT.
expect_rc() {
    if [[ "$rc" == "$2" ]]; then ok "$1 exit status is $2"; else
        bad "$1" "exit $rc, expected $2; output: $log"; fi
}

# expect_eq NAME GOT WANT
expect_eq() {
    if [[ "$2" == "$3" ]]; then ok "$1"; else bad "$1" "got '$2', expected '$3'"; fi
}

# expect_log NAME SUBSTRING — the last fetch's output carries SUBSTRING.
expect_log() {
    if [[ "$log" == *"$2"* ]]; then ok "$1 output names '$2'"; else
        bad "$1" "output missing '$2'; got: $log"; fi
}

# same_bytes NAME FILE OTHER
same_bytes() {
    if cmp -s "$2" "$3"; then ok "$1"; else bad "$1" "$2 differs from $3"; fi
}

# entries NAME DIR NAME... — DIR holds exactly the named entries, nothing else.
entries() {
    local name="$1" dir="$2" got want
    shift 2
    got="$(find "$dir" -mindepth 1 -maxdepth 1 2>/dev/null | sed 's#.*/##' | LC_ALL=C sort | tr '\n' ' ' || true)"
    want="$(printf '%s\n' "$@" | LC_ALL=C sort | tr '\n' ' ')"
    if [[ "$got" == "$want" ]]; then ok "$name"; else
        bad "$name" "$dir holds '$got', expected '$want'"; fi
}

# file_state FILE — sha256, inode and mtime: any of them changes when the
# file is replaced, rewritten or only touched.
file_state() { printf '%s %s\n' "$(sha256sum "$1" | cut -d' ' -f1)" "$(stat -c '%i %y' "$1")"; }

declare -A KEPT=()

# remember_dest — record the destination's files for expect_unchanged.
remember_dest() {
    local f
    KEPT=()
    for f in "$out"/*; do KEPT["$f"]="$(file_state "$f")"; done
}

# expect_unchanged NAME — every remembered file is still there with the same
# bytes, inode and mtime, and the destination holds nothing else.
expect_unchanged() {
    local names=() f
    mapfile -t names < <(printf '%s\n' "${!KEPT[@]}" | LC_ALL=C sort)
    for f in "${names[@]}"; do
        if [[ -f "$f" && "$(file_state "$f")" == "${KEPT[$f]}" ]]; then
            ok "$1 leaves $(basename "$f") unchanged"
        else
            bad "$1" "$(basename "$f") is gone or changed"
        fi
    done
    entries "$1 adds nothing to the destination" "$out" "${names[@]##*/}"
}

# tmp_empty NAME — TMPDIR holds nothing: the adapter's private directory is gone.
tmp_empty() {
    local got
    got="$(find "$scratch/tmp" -mindepth 1 -maxdepth 1 | sed 's#.*/##' | tr '\n' ' ')"
    if [[ -z "$got" ]]; then ok "$1"; else bad "$1" "$scratch/tmp holds '$got'"; fi
}

# expect_no_leftover NAME — the private directory the fetch verified into is
# gone: TMPDIR is empty and the destination's parent holds nothing but the
# destination.
expect_no_leftover() {
    local parent
    tmp_empty "$1 leaves TMPDIR empty"
    parent="$(dirname "$out")"
    entries "$1 leaves no private directory behind" "$parent" "$(basename "$out")"
}

# run_env [NAME=VALUE...] — run the adapter in the scratch tree with neither
# SRAM_VIEWS_* override set; sets rc and log. NAME=VALUE arguments set them
# and reach the stubbed helper.
run_env() {
    set +e
    ( cd "$tree" && env -u SRAM_VIEWS_OUT -u SRAM_VIEWS_BASE_URL \
        PATH="$scratch/bin:$PATH" TMPDIR="$scratch/tmp" "$@" \
        layout/fetch-sram-views.sh ) >"$scratch/log" 2>&1
    rc=$?
    set -e
    log="$(cat "$scratch/log")"
}

# run_fetch [NAME=VALUE...] — run_env against the mirror.
run_fetch() { run_env "SRAM_VIEWS_BASE_URL=file://$mirror" "$@"; }

# read_stub_args — the stubbed helper's last argument list, one per line;
# empty when the helper was not called.
read_stub_args() { mapfile -t ARGS < <(cat "$scratch/record/args" 2>/dev/null || true); }

# stub_arg OPTION — the value the stubbed scripts/fetch-import.sh got for OPTION.
stub_arg() {
    local i
    for i in "${!ARGS[@]}"; do
        [[ "${ARGS[$i]}" == "$1" ]] && { echo "${ARGS[$((i + 1))]}"; return; }
    done
}

# descriptor_matches — exit 0 when the recorded descriptor is one fetched
# import of the pinned edge commit with the locked paths and digests; print
# the difference otherwise.
descriptor_matches() {
    python3 -I - "$scratch/record/lock" "$ROOT/reuse.lock.json" "$tree/layout/macro-views.lock.json" <<'PY'
import json, sys
imports = json.load(open(sys.argv[1]))["imports"]
lock = json.load(open(sys.argv[2]))
views = json.load(open(sys.argv[3]))
commit = next(e["commit"] for e in lock["edges"] if e["name"] == views["edge"])
want = {"from": "2AMLogic/gf180-sram", "commit": commit, "mode": "fetched",
        "files": [{"upstream": f["upstream"], "sha256": f["sha256"]} for f in views["files"]]}
if imports == [want]:
    sys.exit(0)
sys.exit("the descriptor is %s, expected one import %s" % (json.dumps(imports), json.dumps(want)))
PY
}

scratch="$(mktemp -d)"
mirror="$scratch/mirror"
tree="$scratch/tree"
out="$scratch/dest/sram"

# The committed lock records: the edge commit, then "<upstream path>\t<name
# in the destination>" for each of the two views, in lock order.
mapfile -t VIEWS < <(python3 -I - "$ROOT/reuse.lock.json" "$ROOT/layout/macro-views.lock.json" <<'PY'
import json, sys
lock = json.load(open(sys.argv[1]))
views = json.load(open(sys.argv[2]))
edge = next(e for e in lock["edges"] if e["name"] == views["edge"])
print(edge["commit"])
for f in views["files"]:
    print(f["upstream"], f["dest"], sep="\t")
PY
)
[[ "${#VIEWS[@]}" == 3 ]] || { echo "FAIL - fixture: expected the edge commit and two views, got ${#VIEWS[@]} lines" >&2; exit 1; }
commit="${VIEWS[0]}"
IFS=$'\t' read -r lef lef_dest <<<"${VIEWS[1]}"
IFS=$'\t' read -r gds gds_dest <<<"${VIEWS[2]}"

mkdir -p "$mirror/$commit/$(dirname "$lef")" "$mirror/$commit/$(dirname "$gds")"
printf 'VERSION 5.7 ;\nMACRO fixture\nEND fixture\nEND LIBRARY\n' > "$mirror/$commit/$lef"
printf 'not a layout: GDS stand-in\n' > "$mirror/$commit/$gds"

mkdir -p "$tree/layout" "$tree/scripts" "$scratch/tmp"
cp "$ROOT/reuse.lock.json" "$tree/"
cp "$ROOT/layout/fetch-sram-views.sh" "$tree/layout/"
cp "$ROOT/scripts/fetch-import.sh" "$tree/scripts/"
python3 -I - "$ROOT/layout/macro-views.lock.json" "$mirror/$commit" "$tree/layout/macro-views.lock.json" <<'PY'
import hashlib, json, os, sys
views = json.load(open(sys.argv[1]))
for f in views["files"]:
    with open(os.path.join(sys.argv[2], f["upstream"]), "rb") as fh:
        f["sha256"] = hashlib.sha256(fh.read()).hexdigest()
json.dump(views, open(sys.argv[3], "w"), indent=2)
PY

# 1. No SRAM_VIEWS_OUT: the default destination is build/sram.
run_fetch
expect_rc "default output" 0
same_bytes "default output publishes the first view" "$tree/build/sram/$lef_dest" "$mirror/$commit/$lef"
same_bytes "default output publishes the second view" "$tree/build/sram/$gds_dest" "$mirror/$commit/$gds"
entries "default output holds only the two views" "$tree/build/sram" "$lef_dest" "$gds_dest"
entries "default output leaves no private directory behind" "$tree/build" sram

# 2. SRAM_VIEWS_OUT: both views replace older copies; an unrelated file stays.
mkdir -p "$out"
printf 'stale LEF\n' > "$out/$lef_dest"
printf 'stale GDS\n' > "$out/$gds_dest"
printf 'keep me\n' > "$out/unrelated.txt"
run_fetch "SRAM_VIEWS_OUT=$out"
expect_rc "success" 0
same_bytes "success replaces the first view" "$out/$lef_dest" "$mirror/$commit/$lef"
same_bytes "success replaces the second view" "$out/$gds_dest" "$mirror/$commit/$gds"
expect_eq "success keeps the unrelated file" "$(cat "$out/unrelated.txt")" "keep me"
entries "success holds the two views and the unrelated file" "$out" "$lef_dest" "$gds_dest" unrelated.txt
expect_no_leftover "success"

# 3. The second view's digest no longer matches: the first view verified, yet
#    nothing reaches the destination that already holds good views.
remember_dest
cp "$mirror/$commit/$gds" "$scratch/gds.orig"
printf 'corrupt\n' >> "$mirror/$commit/$gds"
run_fetch "SRAM_VIEWS_OUT=$out"
expect_rc "corrupt second view" 1
expect_log "corrupt second view" "$gds"
expect_unchanged "corrupt second view"
expect_no_leftover "corrupt second view"

# 4. The second view is missing upstream: the same.
cp "$scratch/gds.orig" "$mirror/$commit/$gds"
rm "$mirror/$commit/$gds"
run_fetch "SRAM_VIEWS_OUT=$out"
expect_rc "missing second view" 1
expect_log "missing second view" "$gds"
expect_unchanged "missing second view"
expect_no_leftover "missing second view"
cp "$scratch/gds.orig" "$mirror/$commit/$gds"

# 5. What the adapter hands scripts/fetch-import.sh. The curl stub is a
#    tripwire: every download belongs to the helper. The helper stub records
#    the adapter's arguments and descriptor, then copies the mirror's views,
#    in their upstream layout, into --out.
mkdir -p "$scratch/bin" "$scratch/record"
cat > "$scratch/bin/curl" <<'EOF'
#!/usr/bin/env bash
echo "curl ran outside scripts/fetch-import.sh" >> "$(dirname "$0")/../curl.log"
exit 1
EOF
cat > "$tree/scripts/fetch-import.sh" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' "$@" > "$FETCH_STUB_RECORD/args"
while [[ $# -gt 0 ]]; do
    [[ "$1" == --lock ]] && cp "$2" "$FETCH_STUB_RECORD/lock"
    [[ "$1" == --out ]] && fetched="$2"
    shift
done
[[ -z "${FETCH_STUB_EXIT:-}" ]] || exit "$FETCH_STUB_EXIT"
mkdir -p "$fetched"
cp -R "$FETCH_STUB_PAYLOAD/." "$fetched/"
EOF
chmod +x "$scratch/bin/curl" "$tree/scripts/fetch-import.sh"

rm -rf "$out"
mkdir -p "$out"
printf 'keep me\n' > "$out/unrelated.txt"
stub=("FETCH_STUB_RECORD=$scratch/record" "FETCH_STUB_PAYLOAD=$mirror/$commit")
run_env "${stub[@]}" "SRAM_VIEWS_OUT=$out"
expect_rc "descriptor" 0
if [[ -s "$scratch/record/args" ]]; then
    ok "descriptor: scripts/fetch-import.sh is called"
else
    bad "descriptor" "scripts/fetch-import.sh was not called (no recorded arguments)"
fi
read_stub_args
expect_eq "descriptor: --import" "$(stub_arg --import)" "2AMLogic/gf180-sram"
expect_eq "descriptor: --layout" "$(stub_arg --layout)" tree
expect_eq "descriptor: the default --base-url" "$(stub_arg --base-url)" \
    "https://raw.githubusercontent.com/2AMLogic/gf180-sram"
fetched="$(stub_arg --out)"
if [[ -n "$fetched" && "$fetched" != "$out"* && ! -e "$fetched" ]]; then
    ok "descriptor: the helper fetched into a private directory that is gone after the run"
else
    bad "descriptor: private directory" "got '$fetched', which is empty, the destination or still present"
fi
if [[ ! -s "$scratch/record/lock" ]]; then
    bad "descriptor: contents" "the helper was handed no descriptor"
elif detail="$(descriptor_matches)"; then
    ok "descriptor: the edge commit and each locked path and digest are handed over"
else
    bad "descriptor: contents" "$detail"
fi
same_bytes "descriptor: the first view is published from the helper's output" \
    "$out/$lef_dest" "$mirror/$commit/$lef"
same_bytes "descriptor: the second view is published from the helper's output" \
    "$out/$gds_dest" "$mirror/$commit/$gds"
expect_eq "descriptor: the unrelated file is kept" "$(cat "$out/unrelated.txt")" "keep me"
expect_no_leftover "descriptor"
if [[ ! -e "$scratch/curl.log" ]]; then
    ok "descriptor: the adapter runs no curl itself"
else
    bad "descriptor: the adapter runs no curl itself" "$(cat "$scratch/curl.log")"
fi

run_env "${stub[@]}" "SRAM_VIEWS_BASE_URL=file://$scratch/elsewhere" "SRAM_VIEWS_OUT=$out"
expect_rc "descriptor: SRAM_VIEWS_BASE_URL" 0
read_stub_args
expect_eq "descriptor: SRAM_VIEWS_BASE_URL overrides the default base URL" \
    "$(stub_arg --base-url)" "file://$scratch/elsewhere"

# 6. The helper fails having fetched nothing: nothing is published.
remember_dest
run_fetch "${stub[@]}" "FETCH_STUB_EXIT=1" "SRAM_VIEWS_OUT=$out"
expect_rc "helper fails" 1
expect_unchanged "helper fails"
expect_no_leftover "helper fails"

# 7. A writable destination under a read-only parent: the caller can refresh
#    the views although it cannot create anything beside the destination.
cp "$ROOT/scripts/fetch-import.sh" "$tree/scripts/"   # the real helper, not case 5's stub
rm -f "$scratch/bin/curl"                              # and its real curl, not the tripwire
ro="$scratch/ro/sram"
mkdir -p "$ro"
printf 'stale LEF\n' > "$ro/$lef_dest"
printf 'keep me\n' > "$ro/unrelated.txt"
chmod 0555 "$scratch/ro"
if [[ -w "$scratch/ro" ]]; then
    echo "skip - read-only parent (parent still writable; running as root?)"
else
    run_fetch "SRAM_VIEWS_OUT=$ro"
    expect_rc "read-only parent" 0
    same_bytes "read-only parent publishes the first view" "$ro/$lef_dest" "$mirror/$commit/$lef"
    same_bytes "read-only parent publishes the second view" "$ro/$gds_dest" "$mirror/$commit/$gds"
    expect_eq "read-only parent keeps the unrelated file" "$(cat "$ro/unrelated.txt")" "keep me"
    entries "read-only parent holds the two views and the unrelated file" "$ro" "$lef_dest" "$gds_dest" unrelated.txt
    tmp_empty "read-only parent leaves TMPDIR empty"
    entries "read-only parent adds nothing beside the destination" "$scratch/ro" sram
fi
chmod 0755 "$scratch/ro"

echo "----------------------------------------"
echo "test-fetch-sram-views: $pass passed, $fail failed"
[[ "$fail" == 0 ]]
