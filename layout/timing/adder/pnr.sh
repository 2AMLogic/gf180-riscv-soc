#!/usr/bin/env bash
# Place-and-route the three #261 netlists to the post-CTS stage, one after the
# other, with layout/timing/probe.sh: the committed physical request, with the
# netlist as the one change. Run synth.sh first. 2 threads, seed 1.
set -euo pipefail
cd "$(dirname "$0")/../../.."
for v in baseline prefix fulladder; do
    layout/timing/probe.sh adder-$v \
        "{\"netlist\": \"build/timing/synth-adder-$v/.klt/synthesize/soc-top/soc_top_synth.v\"}"
done
