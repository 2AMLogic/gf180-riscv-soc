#!/usr/bin/env bash
# Synthesize the #268 netlists: the SoC with the plain-RTL prefix adder
# (prefix_rtl.v), as written (adder-rtl) and with (* keep *) on the tree's
# wires (adder-rtl-keep). Same flow and one override as synth.sh.
set -euo pipefail
cd "$(dirname "$0")/../../.."

synth/prepare_inputs.sh
for v in rtl rtl-keep; do
    mkdir -p build/adder/$v
    python3 -I layout/timing/adder/gen_variant.py $v build/synth/cve2_top_nogate.v \
        build/adder/$v/cve2_top_variant.v build/adder/$v/adder.v
    overrides="$(python3 -I -c '
import json, sys
s = json.load(open("synth/soc_top.request.json"))["sources"]
i = s.index("../build/synth/cve2_top_nogate.v")
s[i] = "../build/adder/%s/cve2_top_variant.v" % sys.argv[1]
print(json.dumps({"sources": s}))' $v)"
    layout/timing/synth_variant.sh adder-$v 40 "$overrides"
done
