#!/usr/bin/env bash
# The whole #267 comparison, from a clean build/timing/: inputs, synthesis,
# equivalence, place-and-route of four netlists to CTS, STA at five corners,
# results/. Needs on PATH what layout/timing/adder/run.sh needs.
set -euo pipefail
cd "$(dirname "$0")/../../.."
export PYTHONDONTWRITEBYTECODE=1
results=layout/timing/multcarry/results
variants=(baseline prefix boundary both)
for v in "${variants[@]}"; do
    [[ ! -e build/timing/mult-$v ]] || { echo "run: build/timing/mult-$v exists; remove it first" >&2; exit 1; }
done
[[ -r build/cve2/cve2_top.v ]] || { scripts/fetch-cve2.sh && scripts/convert-cve2.sh; }
layout/fetch-sram-views.sh

pdk="${PDK_ROOT:-$HOME/.ciel}"
liberty="$pdk/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/lib/gf180mcu_fd_sc_mcu7t5v0__ss_125C_3v00.lib"
netlist() { echo "build/timing/synth-mult-$1/.klt/synthesize/soc-top/soc_top_synth.v"; }
layout/timing/multcarry/synth.sh
mkdir -p $results
python3 -I layout/timing/multcarry/equiv.py "$liberty" \
    boundary="$(netlist boundary)" both="$(netlist both)" > $results/equivalence.json
python3 -I layout/timing/adder/equiv.py "$liberty" \
    boundary="$(netlist boundary)" both="$(netlist both)" > $results/equivalence_alu_adder.json
LAYOUT_THREADS=2 layout/timing/multcarry/pnr.sh
LAYOUT_THREADS=2 layout/timing/adder/sta_corners.sh "${variants[@]/#/mult-}"
python3 -I layout/timing/multcarry/analyze.py

{
    echo "klt $(klt --version | awk 'NR==1{print $NF}')"
    yosys -V
    yosys-abc -c "version" | tail -1
    echo "openroad $(openroad -version)"
    sv2v --version
    cat "$pdk/gf180mcuD/SOURCES"
} > $results/tool_versions.txt
{
    sha256sum reuse.lock.json synth/soc_top.request.json synth/soc_top_synth.v \
        layout/place_and_route.json layout/macro-views.lock.json \
        build/cve2/upstream/rtl/cve2_alu.sv build/cve2/upstream/rtl/cve2_multdiv_fast.sv \
        build/cve2/cve2_top.v build/sram/sram_256x32.lef build/sram/sram_256x32.gds \
        build/multcarry/prefix/adder.v build/multcarry/boundary/mac.v build/multcarry/both/mac.v
    (cd "$pdk" && sha256sum gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/lib/*__{ss_n40C_3v00,ss_125C_3v00,tt_025C_3v30,ff_n40C_3v60,ff_125C_3v60}.lib \
        gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/lef/gf180mcu_fd_sc_mcu7t5v0.lef \
        gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/techlef/gf180mcu_fd_sc_mcu7t5v0__nom.tlef)
} > $results/inputs.sha256
