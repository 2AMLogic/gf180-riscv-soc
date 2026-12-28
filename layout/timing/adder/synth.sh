#!/usr/bin/env bash
# Synthesize the three #261 netlists from the committed synthesis request:
#   adder-baseline   unchanged (must equal synth/soc_top_synth.v)
#   adder-prefix     sources: the core copy with the Kogge-Stone adder
#   adder-fulladder  sources: the core copy with the addf_1 adder
# Output under build/timing/synth-adder-*/; variant inputs under build/adder/.
# Needs what layout/timing/synth_variant.sh needs.
set -euo pipefail
cd "$(dirname "$0")/../../.."

synth/prepare_inputs.sh
layout/timing/synth_variant.sh adder-baseline 40
cmp build/timing/synth-adder-baseline/.klt/synthesize/soc-top/soc_top_synth.v synth/soc_top_synth.v
for v in prefix fulladder; do
    mkdir -p build/adder/$v
    python3 -I layout/timing/adder/gen_variant.py $v build/synth/cve2_top_nogate.v \
        build/adder/$v/cve2_top_variant.v build/adder/$v/adder.v
    # The one override: the core source (paths are relative to synth/).
    overrides="$(python3 -I -c '
import json, sys
s = json.load(open("synth/soc_top.request.json"))["sources"]
i = s.index("../build/synth/cve2_top_nogate.v")
s[i] = "../build/adder/%s/cve2_top_variant.v" % sys.argv[1]
print(json.dumps({"sources": s}))' $v)"
    echo "$overrides" > build/adder/$v/synth_overrides.json
    layout/timing/synth_variant.sh adder-$v 40 "$overrides"
done
