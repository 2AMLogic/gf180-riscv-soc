#!/usr/bin/env bash
# The whole #261 comparison, from a clean build/timing/ (about 40 minutes on a
# loaded 16-vCPU host): inputs, synthesis, equivalence, place-and-route to CTS,
# STA at five corners, results/. See README.md for what it needs on PATH.
set -euo pipefail
cd "$(dirname "$0")/../../.."
results=layout/timing/adder/results
for v in baseline prefix fulladder; do
    [[ ! -e build/timing/adder-$v ]] || { echo "run: build/timing/adder-$v exists; remove it first" >&2; exit 1; }
done
[[ -r build/cve2/cve2_top.v ]] || { scripts/fetch-cve2.sh && scripts/convert-cve2.sh; }
layout/fetch-sram-views.sh

libroot="${PDK_ROOT:-$HOME/.ciel}/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0"
layout/timing/adder/synth.sh
mkdir -p $results
python3 -I layout/timing/adder/equiv.py "$libroot/lib/gf180mcu_fd_sc_mcu7t5v0__ss_125C_3v00.lib" \
    prefix=build/timing/synth-adder-prefix/.klt/synthesize/soc-top/soc_top_synth.v \
    fulladder=build/timing/synth-adder-fulladder/.klt/synthesize/soc-top/soc_top_synth.v \
    > $results/equivalence.json
LAYOUT_THREADS=2 layout/timing/adder/pnr.sh
LAYOUT_THREADS=2 layout/timing/adder/sta_corners.sh
python3 -I layout/timing/adder/analyze.py

{
    echo "klt $(klt --version | awk 'NR==1{print $NF}')"
    yosys -V
    echo "openroad $(openroad -version)"
    sv2v --version
    cat "${PDK_ROOT:-$HOME/.ciel}/gf180mcuD/SOURCES"
} > $results/tool_versions.txt
{
    sha256sum reuse.lock.json synth/soc_top.request.json synth/soc_top_synth.v \
        layout/place_and_route.json layout/macro-views.lock.json \
        build/cve2/upstream/rtl/cve2_alu.sv build/cve2/cve2_top.v \
        build/sram/sram_256x32.lef build/sram/sram_256x32.gds \
        build/adder/prefix/adder.v build/adder/fulladder/adder.v
    (cd "${PDK_ROOT:-$HOME/.ciel}" && sha256sum gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/lib/*__{ss_n40C_3v00,ss_125C_3v00,tt_025C_3v30,ff_n40C_3v60,ff_125C_3v60}.lib \
        gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/lef/gf180mcu_fd_sc_mcu7t5v0.lef \
        gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/techlef/gf180mcu_fd_sc_mcu7t5v0__nom.tlef)
} > $results/inputs.sha256
