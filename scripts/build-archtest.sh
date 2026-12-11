#!/usr/bin/env bash
# Build the ACT4 architecture-test images for the sky130-riscv-soc testbench (issue #49).
#
#   scripts/build-archtest.sh
#
# Fetches riscv-arch-test at the commit pinned in reuse.lock.json, generates
# its tests, builds the self-checking ELFs it selects for the SoC configuration
# in verification/tests/archtest/dut/ (the expected results come from the Sail
# reference model of that same configuration), and writes build/archtest/:
#   upstream/      the verified, unmodified ACT4 import
#   source/        the build copy, with the pinned patch, Python environment and generated tests
#   work/          ACT4's build directory: the ELFs and the Sail signatures
#   images/        each selected test flattened to the bytes the bench loads
#   manifest.json  what verification/tests/archtest/test_archtest.py runs
#   selection.json the selected tests, and for every other candidate why not
#   selection.txt  the same as a listing; it must equal the committed
#                  verification/tests/archtest/selection.txt or the build stops
#   rom/rom.hex    the boot ROM image that jumps to the tests' entry point
# Nothing here is committed; `make -C verification archtest` runs this, then
# the suite through klt. Needs the ACT4 toolchain, which
# scripts/setup-env.sh --check-act4 checks first, and the converted CVE2 core
# (scripts/fetch-cve2.sh and scripts/convert-cve2.sh, run here).
#
# JOBS (default 2) bounds the parallel builds: the suite runs on shared hosts.
# ARCHTEST_LOCK selects the lock for preflight, fetch and manifest. ARCHTEST_OUT
# selects the fetched ACT4 source directory. Relative paths use the caller's cwd.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD="$ROOT/build/archtest"
export ARCHTEST_OUT="${ARCHTEST_OUT:-$BUILD/upstream}"
export ARCHTEST_LOCK="${ARCHTEST_LOCK:-$ROOT/reuse.lock.json}"
SOURCE="$BUILD/source"
WORK="$BUILD/work"
ROM="$BUILD/rom"
DUT="$ROOT/verification/tests/archtest/dut"
REQUEST="$ROOT/verification/tests/archtest/fv_request.json"
PREFIX=riscv64-unknown-elf   # the toolchain test_config.yaml names; ACT4 needs GCC 15 or later
JOBS="${JOBS:-2}"

overlaps() {
    local a="${1%/}/" b="${2%/}/"
    [[ "$a" == "$b"* || "$b" == "$a"* ]]
}

entry_path() {
    # Follow symlinks in the parent, but keep the final entry that rm or mv replaces.
    local parent
    parent="$(realpath -m -- "$(dirname -- "$1")")" || return 1
    realpath -ms -- "$parent/$(basename -- "$1")"
}

# The fetcher replaces ARCHTEST_OUT and later steps write or replace the build
# outputs below. Reject any overlap up front so neither side touches the other.
fetched="$(realpath -m -- "$ARCHTEST_OUT")"
fetch_entry="$(entry_path "$ARCHTEST_OUT")"
for output in \
    "$SOURCE" \
    "$WORK" \
    "$ROM" \
    "$BUILD/images" \
    "$BUILD/manifest.json" \
    "$BUILD/manifest.json.tmp" \
    "$BUILD/selection.json" \
    "$BUILD/selection.txt" \
    "${CVE2_BUILD:-$ROOT/build/cve2}" \
    "${CVE2_OUT:-$ROOT/build/cve2/upstream}"
do
    resolved="$(realpath -m -- "$output")"
    output_entry="$(entry_path "$output")"
    for path in "$resolved" "$output_entry"; do
        if overlaps "$fetched" "$path" || overlaps "$fetch_entry" "$path"; then
            echo "ARCHTEST_OUT ($ARCHTEST_OUT) must not overlap build output $output" >&2
            exit 1
        fi
    done
done

# A bench can only use this output after the entire rebuild succeeds.
rm -f "$BUILD/manifest.json"
"$ROOT/scripts/setup-env.sh" --check-act4

# udb and udb-gen, the Ruby gems ACT4 drives through `bundle exec`, live in the
# Ruby prefix beside `bundle`, and a Ruby prefix puts only ruby and bundle on
# PATH; bundler resolves `bundle exec udb` through PATH, so add that directory.
PATH="$(dirname "$(readlink -f "$(command -v bundle)")"):$PATH"
export PATH

"$ROOT/scripts/fetch-arch-test.sh"
"$ROOT/scripts/fetch-cve2.sh"
"$ROOT/scripts/convert-cve2.sh"

# Start from verified bytes on every build. Patch before either Sail or the
# DUT sees generated assembly (decision record 0008).
mkdir -p "$BUILD"
rm -rf -- "$SOURCE"
cp -a -- "$ARCHTEST_OUT" "$SOURCE"
pin="$(jq -er '.imports[] | select(.from == "riscv-non-isa/riscv-arch-test") | .commit' "$ARCHTEST_LOCK")"
if [[ "$pin" == 9929db1c3a84f90f808f39f21678d9cd98776147 ]]; then
    patch --batch --forward --fuzz=0 -d "$SOURCE" -p1 < "$ROOT/scripts/patches/act4-9929db1c-mtime.patch"
fi
CDPATH='' pushd -- "$SOURCE" >/dev/null

# ACT4 runs `bundle install` into the Ruby prefix when the udb gems do not
# satisfy its Gemfile.lock. Refuse before it can: installing is the host's job.
GEMFILE="$PWD/framework/src/act/data/Gemfile"
if ! BUNDLE_GEMFILE="$GEMFILE" bundle check >/dev/null 2>&1; then
    echo "the udb gems are not installed at the versions $GEMFILE.lock pins (scripts/setup-env.sh --check-act4 names what is missing)" >&2
    exit 1
fi

# ACT4's own environment, from its uv.lock: the act, testgen and covergroupgen
# programs. --frozen never updates the lock, --no-dev leaves out its linters.
UV=(uv run --frozen --no-dev)
uv sync --frozen --no-dev
"${UV[@]}" testgen testplans -o tests --jobs "$JOBS"
"${UV[@]}" act "$DUT/test_config.yaml" --workdir "$WORK" --jobs "$JOBS"
"${UV[@]}" python "$ROOT/verification/tools/archtest_select.py" "$DUT/test_config.yaml" \
    --test-dir tests --workdir "$WORK" > "$BUILD/selection.json"
popd >/dev/null

# The boot ROM jumps to TEST_BASE (dut/link.ld), where every test's entry point is.
rm -rf "$ROM"
mkdir -p "$ROM"
cp "$DUT/archtest_rom.S" "$ROM/"
TEST_BASE="$(sed -n 's/^TEST_BASE = \(0x[0-9A-Fa-f]\+\);.*/\1/p' "$DUT/link.ld")"
[[ -n "$TEST_BASE" ]] || { echo "$DUT/link.ld: no TEST_BASE" >&2; exit 1; }
printf '#define ARCHTEST_ENTRY %s\n' "$TEST_BASE" > "$ROM/entry.h"
RISCV_PREFIX="$PREFIX" "$ROOT/firmware/build-image.sh" "$ROM" archtest_rom.S:rom.hex

python3 -I "$ROOT/verification/tools/archtest_manifest.py" "$BUILD/selection.json" "$WORK" "$BUILD" \
    "$DUT/link.ld" "$REQUEST" "$PREFIX-objcopy" "$ARCHTEST_LOCK" "$ROOT/verification/tests/archtest/selection.txt"

echo "ok    $(python3 -I -c 'import json, sys; print(len(json.load(open(sys.argv[1]))["tests"]))' "$BUILD/manifest.json") ACT4 test images in $BUILD (manifest.json)"
