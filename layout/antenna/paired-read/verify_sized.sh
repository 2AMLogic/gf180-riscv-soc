#!/usr/bin/env bash
# Regenerate the sized SRAM read mux netlist from synth/soc_top_synth.v and
# check it: its digest, that it is byte for byte the netlist
# layout/place_and_route.json routes, its equivalence to the synthesis netlist,
# a planted fault the proof has to reject, and the three gate-level boot tests
# (#221).
#
#   layout/antenna/paired-read/verify_sized.sh
#
# Needs jq, yosys, the pinned PDK under PDK_ROOT (default ~/.ciel), the fetched
# SRAM model (scripts/fetch-sram-model.sh), iverilog and cocotb. PYTHON_BIN
# names the python with cocotb (default python3). Writes only under build/.
set -euo pipefail
cd "$(dirname "$0")/../../.."

want=f156c4f97124dbcd64877393b6a03f609630ede5d822656990900375163223f6
out=build/sized
lib="${PDK_ROOT:-$HOME/.ciel}/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/lib/gf180mcu_fd_sc_mcu7t5v0__ss_125C_3v00.lib"
mkdir -p "$out"

# The two committed Yosys scripts, with their netlists redirected under build/.
sed "s#write_verilog -noattr synth/soc_top_paired_read.v#write_verilog -noattr $out/paired.v#" \
    layout/antenna/paired-read/prepare.ys > "$out/prepare.ys"
sed -e "s#read_verilog synth/soc_top_paired_read.v#read_verilog $out/paired.v#" \
    -e "s#write_verilog -noattr synth/soc_top_sized_read.v#write_verilog -noattr $out/sized.v#" \
    layout/antenna/paired-read/size_receivers.ys > "$out/size.ys"
yosys -q -s "$out/prepare.ys"
yosys -q -s "$out/size.ys"
echo "$want  $out/sized.v" | sha256sum --check --strict
# Everything below is run on the regenerated file; it speaks for the route only
# if the committed netlist the request names holds the same bytes.
routed="layout/$(jq -er .netlist layout/place_and_route.json)"
cmp -s "$out/sized.v" "$routed" || {
    echo "verify_sized: the routed netlist $routed differs from the regenerated $out/sized.v" >&2
    exit 1
}

python3 -I layout/antenna/paired-read/seam_module.py synth/soc_top_synth.v "$out/sized.v" "$out"

prove() { # $1: the module to compare with gold.v
    local side
    {
        for side in gold "$1"; do
            echo "read_liberty -ignore_miss_func $lib"
            echo "read_verilog $out/$side.v"
            echo "read_verilog -lib rtl/sram_256x32_blackbox.v"
            echo "hierarchy -top seam_d"
            echo "proc; flatten; async2sync; opt_clean"
            echo "rename seam_d $side"
            echo "design -stash $side"
        done
        echo "design -copy-from gold -as gold gold"
        echo "design -copy-from $1 -as gate $1"
        # Again here: only the two modules were copied in, and without the
        # macro's port directions Q reads as undriven and a swapped bank
        # input still proves.
        echo "read_verilog -lib rtl/sram_256x32_blackbox.v"
        echo "equiv_make gold gate equiv"
        echo "hierarchy -top equiv"
        echo "equiv_struct"
        echo "equiv_simple -undef"
        echo "equiv_status -assert"
    } > "$out/eq-$1.ys"
    yosys -s "$out/eq-$1.ys" > "$out/eq-$1.log" 2>&1
}

prove gate
grep -E "Of those cells|Equivalence successfully proven" "$out/eq-gate.log"
if prove fault; then
    echo "verify_sized: the proof accepted the planted fault" >&2
    exit 1
fi
grep -E 'Unproven \$equiv .*dout0' "$out/eq-fault.log" || {
    echo "verify_sized: the faulted proof failed for another reason; see $out/eq-fault.log" >&2
    exit 1
}
echo "verify_sized: the planted fault was rejected"

# The gate bench with this netlist in place of the inventory's. The target is
# the one that takes an explicit netlist digest; no fault is planted here.
make -C verification _soc-gate-gf180-faulted GATE_NETLIST="$PWD/$out/sized.v" \
    GATE_NETLIST_SHA256="$want" GATE_SIM_BUILD="$PWD/$out/gate"
echo "verify_sized: ok"
