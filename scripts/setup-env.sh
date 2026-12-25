#!/usr/bin/env bash
# Pin and prove the gf180mcu PDK + open simulation toolchain for this repo.
#
#   scripts/setup-env.sh --check        verify the PDK revision and tool versions
#                                       against the pins below and the open_pdks
#                                       revision in .github/open-pdks-revision;
#                                       exit 1 on mismatch
#   scripts/setup-env.sh --check-act4   verify the ACT4 toolchain of the
#                                       architecture tests, including a zero-time
#                                       cocotb run through ${KLT:-klt}; no PDK needed
#
# Local gf180 variant of the origin's sky130-only scripts/setup-env.sh (see
# spec/stamped-harness-decision.md). This file pins the tools this repo's own
# verification uses and is the source of truth for those only; the origin's
# firmware RISC-V GCC pin (PIN_RISCV_GCC, cited by stamped firmware/boot/build.sh)
# is deliberately not here — boot-ROM regeneration is origin-only, so that
# pointer is unresolved by decision (spec/stamped-harness-decision.md). The
# architecture tests bring their own toolchain, pinned and checked apart from
# the rest (spec/archtest-decision.md).
# docs/environment.md quotes these pins, and CI parses PIN_IVERILOG, PIN_COCOTB
# and PIN_SV2V from this file. It never installs or fetches anything: it only
# checks.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# ---- pins -----------------------------------------------------------------
PIN_PDK_VARIANT="gf180mcuD"                                    # spec/pdk-pin-decision.md
# The open_pdks revision is written in .github/open-pdks-revision, the one
# place it is written, as the klt pin is in .github/klt-version: read from
# there by check_pdk below and, out of the committed tree, by
# layout/submit_route.sh and layout/fleet_route.sh.
PIN_IVERILOG="13.0"
PIN_COCOTB="2.0.1"
PIN_SV2V="v0.0.13"        # SystemVerilog -> Verilog for CVE2; scripts/convert-cve2.sh
# ---------------------------------------------------------------------------
# ---- ACT4 toolchain: the riscv-arch-test suite (scripts/build-archtest.sh) ----
# Checked by --check-act4 only: nothing else in this repo needs these tools,
# and CI does not have them. They are the origin's pins at sky130-riscv-soc
# 92cc92e, the commit the stamped archtest files come from, and reuse.lock.json
# carries the same values in its act4_toolchain block. PIN_KLT is read from
# .github/klt-version, the one place it is written. The two sha256s are
# recorded provenance: digests of the release tarballs, equal to the ones the
# fleet worker spec installs (2AMLogic/2am infra/aws/loom-worker/worker.env);
# no script verifies them.
PIN_KLT="$(tr -d '[:space:]' < "$ROOT/.github/klt-version")"
PIN_SAIL="0.16"           # riscv/sail-riscv release 0.16: ACT4's reference model, `sail_riscv_sim`
PIN_SAIL_SHA256="f9bb8a32b8f3eddbdf69b3a29d96dff4ba1e77f45877165e0478418367da6bee"  # sail-riscv-Linux-x86_64.tar.gz at PIN_SAIL
PIN_ACT_GCC="16.1.0"      # riscv64-unknown-elf-gcc 16.1.0 from riscv-collab/riscv-gnu-toolchain release 2026.08.27; ACT4 needs GCC 15 or later
PIN_ACT_GCC_SHA256="fe7dadf99dfaee59855b4be5f8d491dc66593bec295090e155a3ec51f0d14f56"  # riscv64-elf-ubuntu-24.04-gcc.tar.xz of that release
PIN_ACT_RUBY="3.4.11"     # ACT4's .mise.toml pins this Ruby
PIN_ACT_UDB="0.1.17 0.1.16 0.1.4 0.1.8"  # udb udb-gen udb_helpers idlc: the gem versions ACT4's Gemfile.lock pins
# ---------------------------------------------------------------------------

FAILED=0
ok()   { printf 'ok    %-10s %s\n' "$1" "$2"; }
fail() { printf 'FAIL  %-10s %s\n' "$1" "$2" >&2; FAILED=1; }

check_pdk() {
    local pin="$ROOT/.github/open-pdks-revision" revision=""
    [[ -f "$pin" && -r "$pin" ]] && revision="$(tr -d '[:space:]' < "$pin")"
    if [[ -z "$revision" ]]; then
        fail pdk ".github/open-pdks-revision is missing or empty; it holds the open_pdks revision of ${PIN_PDK_VARIANT} (spec/pdk-pin-decision.md)"
        return
    fi
    local src="${PDK_ROOT:-$HOME/.ciel}/${PIN_PDK_VARIANT}/SOURCES" got
    if [[ ! -r "$src" ]]; then
        fail pdk "no ${src} (PDK_ROOT=${PDK_ROOT:-$HOME/.ciel}); fetch ${PIN_PDK_VARIANT} at ${revision} with ciel"
        return
    fi
    got="$(awk '/^open_pdks/ {print $2; exit}' "$src")"
    if [[ "$got" == "$revision" ]]; then ok pdk "${PIN_PDK_VARIANT} open_pdks ${got}"
    else fail pdk "open_pdks ${got:-unknown}, pinned ${revision}"; fi
}

check_iverilog() {
    local out
    if ! command -v iverilog >/dev/null 2>&1; then fail iverilog "not on PATH (pinned ${PIN_IVERILOG})"; return; fi
    out="$(iverilog -V 2>&1 | head -n 1)" || true
    if [[ "$out" == *"version ${PIN_IVERILOG} "* ]]; then ok iverilog "$out"
    else fail iverilog "got '${out}', pinned '${PIN_IVERILOG}'"; fi
}

check_cocotb() {
    local got
    got="$(python3 -c 'import cocotb;print(cocotb.__version__)' 2>/dev/null || true)"
    if [[ -z "$got" ]]; then fail cocotb "not importable (pinned ${PIN_COCOTB})"
    elif [[ "$got" == "$PIN_COCOTB" ]]; then ok cocotb "$got"
    else fail cocotb "got ${got}, pinned ${PIN_COCOTB}"; fi
}

check_sv2v() {
    local converter="${SV2V:-sv2v}" out
    if ! command -v "$converter" >/dev/null 2>&1; then
        fail sv2v "'$converter' not on PATH (pinned ${PIN_SV2V})"
    elif out="$("$converter" --version 2>&1)" && [[ "${out%%$'\n'*}" == "sv2v ${PIN_SV2V}" ]]; then
        ok sv2v "${out%%$'\n'*}"
    else
        fail sv2v "'$converter' reported '${out%%$'\n'*}', pinned '${PIN_SV2V}'"
    fi
}

# check_tool NAME EXPECT CMD... : run the version probe, expect EXPECT in line 1.
check_tool() {
    local name="$1" expect="$2"; shift 2
    local out
    if ! command -v "$1" >/dev/null 2>&1; then fail "$name" "'$1' not on PATH (expected '${expect}')"; return; fi
    out="$("$@" 2>&1 | head -n 1)" || true
    if [[ "$out" == *"$expect"* ]]; then ok "$name" "$out"
    else fail "$name" "got '${out}', expected '${expect}'"; fi
}

# need NAME: an unpinned program the architecture-test build runs.
need() {
    if command -v "$1" >/dev/null 2>&1; then ok "$1" "$(command -v "$1")"
    else fail "$1" "not on PATH (scripts/build-archtest.sh runs it; not pinned)"; fi
}

# The ACT4 toolchain of the architecture tests (scripts/build-archtest.sh,
# `make -C verification archtest`): Sail, a newer RISC-V GCC and the Ruby gems
# riscv-arch-test drives, beside klt, Icarus and the cocotb that klt runs.
# `bundle check` against riscv-arch-test's own Gemfile.lock runs in
# scripts/build-archtest.sh, once that tree is fetched.

check_sail() {
    local got
    if ! command -v sail_riscv_sim >/dev/null 2>&1; then fail sail "'sail_riscv_sim' not on PATH (pinned ${PIN_SAIL})"; return; fi
    got="$(sail_riscv_sim --version 2>&1 | head -n 1)" || true
    if [[ "$got" == "$PIN_SAIL" ]]; then ok sail "sail_riscv_sim $got (the ACT4 reference model)"
    else fail sail "got '${got}', pinned ${PIN_SAIL}"; fi
}

check_act_gcc() {
    local got
    if ! command -v riscv64-unknown-elf-gcc >/dev/null 2>&1; then fail act-gcc "'riscv64-unknown-elf-gcc' not on PATH (pinned ${PIN_ACT_GCC})"; return; fi
    got="$(riscv64-unknown-elf-gcc -dumpfullversion 2>&1)" || true
    if [[ "$got" == "$PIN_ACT_GCC" ]]; then ok act-gcc "riscv64-unknown-elf-gcc $got"
    else fail act-gcc "got '${got}', pinned ${PIN_ACT_GCC}"; fi
}

check_udb() {
    local got want
    read -r udb udb_gen helpers idlc <<<"$PIN_ACT_UDB"
    want="udb $udb;udb-gen $udb_gen;udb_helpers $helpers;idlc $idlc;"
    # `require "udb"` loads the gem and the Z3 library it needs (2am#8028).
    got="$(ruby -e 'require "udb"; %w[udb udb-gen udb_helpers idlc].each { |g| puts "#{g} #{Gem::Specification.find_by_name(g).version}" }' 2>&1 | tail -n 4 | tr '\n' ';')" || true
    if [[ "$got" == "$want" ]]; then ok udb "$(printf '%s' "${got%;}" | tr ';' ' ')"
    else fail udb "got '${got:-not installed}', pinned $(printf '%s' "${want%;}" | tr ';' ' ')"; fi
}

# The lock carries the ACT4 pins beside the test pin (reuse.lock.json,
# act4_toolchain): the two must not drift apart.
check_act4_lock() {
    local lock="${ARCHTEST_LOCK:-$ROOT/reuse.lock.json}"
    if python3 -I - "$lock" "$PIN_SAIL" "$PIN_SAIL_SHA256" "$PIN_ACT_GCC" "$PIN_ACT_GCC_SHA256" "$PIN_ACT_RUBY" "$PIN_ACT_UDB" <<'PYLOCK'
import json, sys
from pathlib import Path

lock, sail, sail_sha, gcc, gcc_sha, ruby, gem_versions = sys.argv[1:]
gems = dict(zip(("udb", "udb-gen", "udb_helpers", "idlc"), gem_versions.split(), strict=True))
expected = {
    "sail": {"version": sail, "sha256": sail_sha},
    "gcc": {"version": gcc, "sha256": gcc_sha},
    "ruby": {"version": ruby, "gems": gems},
}
sys.exit(0 if json.loads(Path(lock).read_text()).get("act4_toolchain") == expected else 1)
PYLOCK
    then ok act4-lock "$lock matches the ACT4 pins"
    else fail act4-lock "$lock differs from the ACT4 pins"; fi
}

# The cocotb the architecture tests run with is the one the selected klt's own
# Python imports, read from klt itself through a zero-time test.
check_cocotb_of() {
    local got
    if ! got="$(python3 -I "$ROOT/verification/tools/klt_cocotb_version.py" "$1")"; then
        fail cocotb "could not read a cocotb version from '$1 functional-verification'"
        return
    fi
    if [[ "$got" == "$PIN_COCOTB" ]]; then ok cocotb "$got (the one $1 runs)"
    else fail cocotb "got '${got:-none}' through $1, pinned ${PIN_COCOTB}"; fi
}

check_klt() {
    local version
    if ! command -v "$1" >/dev/null 2>&1; then
        fail klt "'$1' not on PATH (pinned klt ${PIN_KLT}): put the pinned klt first on PATH, or set KLT="
        return 1
    fi
    if version="$("$1" --version 2>&1)" && [[ "$version" == "klt ${PIN_KLT}" ]]; then ok klt "$version"; return 0; fi
    fail klt "'$1' reported '${version:-nothing}', pinned 'klt ${PIN_KLT}'"
    return 1
}

run_check_act4() {
    local klt="${KLT:-klt}"
    check_act4_lock
    check_sail
    check_act_gcc
    check_tool ruby "ruby ${PIN_ACT_RUBY} " ruby --version
    check_udb
    check_tool uv "uv " uv --version
    if check_klt "$klt"; then check_cocotb_of "$klt"; fi
    need jq
    need patch
    check_iverilog
    check_sv2v
    if [[ "$FAILED" -ne 0 ]]; then echo "environment does not match the ACT4 pins" >&2; exit 1; fi
    echo "environment matches the ACT4 pins"
}

case "${1:-}" in
    --check)
        check_pdk
        check_iverilog
        check_cocotb
        check_sv2v
        if [[ "$FAILED" -ne 0 ]]; then echo "environment does not match the pins" >&2; exit 1; fi
        echo "environment matches the pins"
        ;;
    --check-act4) run_check_act4 ;;
    *) echo "usage: $0 --check | --check-act4" >&2; exit 2 ;;
esac
