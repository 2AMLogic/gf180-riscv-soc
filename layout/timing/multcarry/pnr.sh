#!/usr/bin/env bash
# Place-and-route the four #267 netlists to the post-CTS stage, one after the
# other, exactly as layout/timing/adder/pnr.sh does: the committed physical
# request, with the netlist as the one change. Run synth.sh first.
set -euo pipefail
cd "$(dirname "$0")/../../.."
for v in baseline prefix boundary both; do
    layout/timing/probe.sh mult-$v \
        "{\"netlist\": \"build/timing/synth-mult-$v/.klt/synthesize/soc-top/soc_top_synth.v\"}"
done
