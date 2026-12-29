#!/usr/bin/env bash
# The whole #268 check, from a clean build/timing/: inputs, the two RTL
# syntheses, equivalence, place-and-route to CTS, STA at five corners,
# results/. Needs what run.sh needs (README.md "Reproduce").
set -euo pipefail
cd "$(dirname "$0")/../../.."
results=layout/timing/adder/results
for v in rtl rtl-keep; do
    [[ ! -e build/timing/adder-$v ]] || { echo "rtl_run: build/timing/adder-$v exists; remove it first" >&2; exit 1; }
done
[[ -r build/cve2/cve2_top.v ]] || { scripts/fetch-cve2.sh && scripts/convert-cve2.sh; }
layout/fetch-sram-views.sh

libroot="${PDK_ROOT:-$HOME/.ciel}/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0"
layout/timing/adder/rtl_synth.sh
# The cell-level adder of #261, for the depth check in rtl_analyze.py.
mkdir -p build/adder/prefix
python3 -I layout/timing/adder/gen_variant.py prefix build/synth/cve2_top_nogate.v \
    build/adder/prefix/cve2_top_variant.v build/adder/prefix/adder.v
python3 -I layout/timing/adder/rtl_equiv.py "$libroot/lib/gf180mcu_fd_sc_mcu7t5v0__ss_125C_3v00.lib" \
    > $results/rtl_equivalence.json
for v in rtl rtl-keep; do
    LAYOUT_THREADS=2 layout/timing/probe.sh adder-$v \
        "{\"netlist\": \"build/timing/synth-adder-$v/.klt/synthesize/soc-top/soc_top_synth.v\"}"
done
LAYOUT_THREADS=2 layout/timing/adder/sta_corners.sh adder-rtl adder-rtl-keep
python3 -I layout/timing/adder/rtl_analyze.py
# Inputs specific to #268; the rest are those of results/inputs.sha256.
sha256sum layout/timing/adder/prefix_rtl.v build/adder/rtl/adder.v build/adder/rtl-keep/adder.v \
    > $results/rtl_inputs.sha256
