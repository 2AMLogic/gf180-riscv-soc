#!/usr/bin/env bash
# The verification gate: the commands the workflows under .github/workflows/
# run, written once here — each workflow job installs its tools and then calls
# this script. CI-only setup stays in the workflows (apt installs, the pinned
# sv2v download, the pinned cocotb venv, the CVE2 fetch/convert that the RTL
# lint and the suites need, and the PDK and the pinned iverilog that the
# gate-level run needs); this script installs nothing.
#
#   scripts/check.sh stamped  stamped-file hashes (reuse.lock.json)
#   scripts/check.sh harness  the toolchain-free gate: stamped-file hashes,
#                             record lint, fixture tests (including the ACT4
#                             tools), regen failure-path tests, the synthesis
#                             input tests and layout flow tests, among them
#                             the record of a store-held route on fixtures
#                             (layout/stored_route.py). It runs on
#                             the Python 3.10 pinned by
#                             .github/workflows/signoff.yml. The item-10
#                             attestation runs this group
#                             (manifests/item10-inventory.json).
#   scripts/check.sh lint     antenna connectivity and report tests (with the
#                             KLayout wheel from layout/tests/requirements.txt),
#                             harness, then the RTL lint. Under lint the
#                             harness also runs the KLayout antenna tests in
#                             its checkout without the route's large outputs
#   scripts/check.sh suites   the cocotb suites: the origin's benches on the
#                             stamped RTL with the origin's behavioural SRAM
#                             wrapper (at the gf180 target configuration), then
#                             `make seam` on the gf180 SRAM seam with the
#                             fetched macro model, including the firmware that
#                             reads and writes D-SRAM (seam-fw and its negative
#                             control).
#                             Needs iverilog, cocotb, the converted CVE2 core
#                             and scripts/fetch-sram-model.sh
#   scripts/check.sh gate     the zero-delay gate-level boot run: the boot
#                             bench on synth/soc_top_synth.v with the pinned
#                             gf180mcu cell models and the pinned macro model
#                             (soc-gate-gf180), then its planted-fault control
#                             (soc-gate-gf180-negative), which passes only
#                             when every test fails at its named assertion.
#                             Needs iverilog 13.0, cocotb, the gf180mcuD PDK
#                             and the macro model of scripts/fetch-sram-model.sh;
#                             .github/workflows/gate-boot.yml provides them.
#                             Its pin check, fault check and runner targets
#                             are in the harness group without the simulator.
#                             Not in all: verification.yml, which runs that,
#                             installs no PDK
#   scripts/check.sh stored   the isolated compatibility test of a store-held
#                             route: `klt artifact put`, `verify` and `get`
#                             against a local test store, and `klt signoff` on
#                             a checkout without the route's large outputs.
#                             Needs a klt that grades a store-held layout
#                             offline (2AMLogic/klayout-tools#12465; no
#                             release up to 0.10.18 does) in STORED_ROUTE_KLT
#                             and the klt of .github/klt-version in
#                             STORED_ROUTE_PINNED_KLT, each a command line;
#                             .github/workflows/stored-route.yml installs both.
#                             Not in all, and not the production pin: the
#                             tracked route and the signoff workflow stay the
#                             record (layout/README.md)
#   scripts/check.sh all      lint, then the suites
#
# Not in any group: the architecture tests (make -C verification archtest,
# archtest-negative). They need the ACT4 toolchain, which CI does not have;
# scripts/setup-env.sh --check-act4 and verification/README.md say what they
# need.
#
# Behind `pnpm check:ci|check:all|test|lint`. A missing tool fails the gate; it
# never skips. The script installs nothing and uses .venv when present.
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ -z "${PYTHON_BIN:-}" && -x .venv/bin/python3 ]]; then
    export PYTHON_BIN="$PWD/.venv/bin/python3"
    export PATH="$PWD/.venv/bin:$PATH"
fi
PY="${PYTHON_BIN:-python3}"

step() { echo "==> $*"; }

stamped() {
    step stamped-file-hashes
    "$PY" -I verification/tools/check_stamped.py
}

harness() {
    stamped
    step lint-records
    "$PY" -I verification/tools/lint_records.py
    step lint-records-tests
    "$PY" -I verification/tools/tests/test_lint_records.py
    step lint-rtl-tests
    "$PY" -I verification/tools/tests/test_lint_rtl.py
    step check-stamped-tests
    "$PY" -I verification/tools/tests/test_check_stamped.py
    step archtest-tools-tests
    "$PY" -I verification/tools/tests/test_archtest_manifest.py
    "$PY" -I verification/tools/tests/test_archtest_layer.py
    "$PY" -I verification/tools/tests/test_fetch_arch_test.py
    "$PY" -I verification/tools/tests/test_fetch_import.py
    "$PY" -I verification/tools/tests/test_setup_env_check.py
    step multcarry-netsim-tests
    "$PY" -I verification/tools/tests/test_multcarry_netsim.py
    step runner-layer-tests
    "$PY" -I verification/tools/tests/test_runner_layer.py
    step gate-boot-tests
    "$PY" -I verification/tools/tests/test_gate_boot.py
    step fetch-sram-model-tests
    "$PY" -I verification/tools/tests/test_fetch_sram_model.py
    step regen-failure-paths
    synth/tests/test-regen-failure-paths.sh
    step prepare-inputs
    synth/tests/test-prepare-inputs.sh
    step layout-request
    "$PY" -I layout/check_layout.py
    step layout-route-netlist-check
    layout/tests/test-check-layout.sh
    step layout-verify-sized
    layout/tests/test-verify-sized.sh
    step layout-antenna-record
    "$PY" -I layout/tests/test-antenna.py
    step layout-stored-route
    "$PY" -I layout/stored_route.py check
    "$PY" -I layout/tests/test-stored-route.py
    step layout-macro-sta
    "$PY" -I layout/tests/test-macro-sta.py
    step layout-routed-sta
    "$PY" -I layout/tests/test-routed-sta.py
    step layout-rtl-adder
    "$PY" -I layout/tests/test-rtl-adder.py
    step layout-fetch-sram-views
    layout/tests/test-fetch-sram-views.sh
    step layout-run-pnr
    bash layout/tests/test-run-pnr.sh
    step layout-submit-route
    bash layout/tests/test-submit-route.sh
    step layout-fleet-route
    bash layout/tests/test-fleet-route.sh
}

lint() {
    step layout-antenna-klayout
    "$PY" -I layout/tests/test-antenna-klayout.py -v
    # The harness's checkout without the large outputs runs them too.
    export STORED_ROUTE_KLAYOUT=1
    harness
    step lint-rtl
    verification/tools/lint_rtl.sh
}

suites() {
    step cocotb-suites
    make -C verification xbar periph boot soc soc-negative
    step sram-seam-suites
    make -C verification seam
}

gate() {
    step gate-level-boot-run
    make -C verification soc-gate-gf180 soc-gate-gf180-negative
}

stored() {
    step stored-route-compatibility
    : "${STORED_ROUTE_KLT:?set it to a klt command that grades a store-held layout}"
    : "${STORED_ROUTE_PINNED_KLT:?set it to the klt command of .github/klt-version}"
    "$PY" -I layout/tests/test-stored-route-klt.py -v
}

case "${1:-}" in
    stamped) stamped ;;
    harness) harness ;;
    lint) lint ;;
    suites) suites ;;
    gate) gate ;;
    stored) stored ;;
    all) lint; suites ;;
    *) echo "usage: $0 stamped|harness|lint|suites|gate|stored|all" >&2; exit 2 ;;
esac
