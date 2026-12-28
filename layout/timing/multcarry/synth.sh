#!/usr/bin/env bash
# Synthesize the four #267 netlists from the committed synthesis request:
#   mult-baseline   unchanged (must equal synth/soc_top_synth.v)
#   mult-prefix     #261's `prefix` ALU adder (same netlist as #261's)
#   mult-boundary   prefix, plus the multiply-accumulate in its own module
#   mult-both       prefix, plus that module with a prefix final adder
# Output under build/timing/synth-mult-*/; variant inputs under build/multcarry/.
# Needs what layout/timing/synth_variant.sh needs.
set -euo pipefail
cd "$(dirname "$0")/../../.."

synth/prepare_inputs.sh
layout/timing/synth_variant.sh mult-baseline 40
cmp build/timing/synth-mult-baseline/.klt/synthesize/soc-top/soc_top_synth.v synth/soc_top_synth.v
for v in prefix boundary both; do
    mkdir -p build/multcarry/$v
    if [[ $v == prefix ]]; then
        python3 -I layout/timing/adder/gen_variant.py prefix build/synth/cve2_top_nogate.v \
            build/multcarry/$v/cve2_top_variant.v build/multcarry/$v/adder.v
    else
        python3 -I layout/timing/multcarry/gen_variant.py $v build/synth/cve2_top_nogate.v \
            build/multcarry/$v/cve2_top_variant.v build/multcarry/$v/mac.v
    fi
    # The one override: the core source (paths are relative to synth/).
    overrides="$(python3 -I -c '
import json, sys
s = json.load(open("synth/soc_top.request.json"))["sources"]
i = s.index("../build/synth/cve2_top_nogate.v")
s[i] = "../build/multcarry/%s/cve2_top_variant.v" % sys.argv[1]
print(json.dumps({"sources": s}))' $v)"
    layout/timing/synth_variant.sh mult-$v 40 "$overrides"
done
