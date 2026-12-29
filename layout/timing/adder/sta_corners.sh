#!/usr/bin/env bash
# The five logic corners of spec/soc.md on each #261 post-CTS ODB, with
# layout/timing/sta_probe.tcl (OpenSTA, placement-estimated parasitics), and a
# flat netlist and cell list of each ODB (dump.tcl). Run pnr.sh first.
# Writes build/timing/adder-<v>/{flat.v,cells.tsv,sta/<corner>.{txt,json}}.
# Arguments, if given, are other probe names under build/timing/ (#267).
set -euo pipefail
cd "$(dirname "$0")/../../.."
library=gf180mcu_fd_sc_mcu7t5v0
libdir="${PDK_ROOT:-$HOME/.ciel}/gf180mcuD/libs.ref/$library/lib"
(($#)) || set -- adder-baseline adder-prefix adder-fulladder
for name; do
    dir="$PWD/build/timing/$name"
    mkdir -p "$dir/sta"
    export OPENROAD_DUMP_ODB="$dir/out/soc_top_cts.odb" \
        OPENROAD_DUMP_NETLIST="$dir/flat.v" OPENROAD_DUMP_CELLS="$dir/cells.tsv"
    openroad -no_init -exit layout/timing/adder/dump.tcl > "$dir/dump.log" 2>&1
    for corner in ss_n40C_3v00 ss_125C_3v00 tt_025C_3v30 ff_n40C_3v60 ff_125C_3v60; do
        export OPENROAD_PROBE_ODB="$dir/out/soc_top_cts.odb" \
            OPENROAD_PROBE_LIB="$libdir/${library}__${corner}.lib" \
            OPENROAD_PROBE_PERIOD=40 OPENROAD_PROBE_COUNT=10 \
            OPENROAD_PROBE_TOP=soc_top OPENROAD_PROBE_CLOCK=clk_i
        openroad -no_init -exit -threads "${LAYOUT_THREADS:-2}" layout/timing/sta_probe.tcl \
            > "$dir/sta/$corner.txt" 2> "$dir/sta/$corner.stderr"
        python3 -I layout/timing/parse_sta.py "$dir/sta/$corner.txt" > "$dir/sta/$corner.json"
    done
done
