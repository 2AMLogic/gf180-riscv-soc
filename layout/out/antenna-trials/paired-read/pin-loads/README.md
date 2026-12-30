# SRAM read mux input sizing on Metal2

On the margin-92 SoC, each of the three `ANT.16_ii_ANT.3` marker groups
covers the entire Metal2 pin rectangle of its named SRAM Q output. All 32 Q
pins of the pinned SRAM master have the same 0.350 × 195.025 µm rectangle.
Its 390.75 µm perimeter puts a lower bound on any connected rectilinear
Metal2 polygon containing it. [Routed groups and pin identities](../../../antenna/soc_top.antenna-classification.json)

For these groups the deck credits one mux data input and zero diffusion.
It flags a ratio of 400 or higher, using perimeter × 0.54 µm divided by
thick-gate area. With that connectivity, the Q rectangle alone gives a
ratio of at least **420.75** for `mux4_1` (0.5015 µm² of gate) and
**403.07** for the paired trial's `mux2_1` (0.5235 µm²). Moving either mux
closer can shorten the extension. Clearing this rule also requires different
layer connectivity, more connected gate area, or credited diffusion.

## PDK deck measurements

Each test layout places one complete pinned SRAM master and connects three
of its Q pins to real mux data inputs with Metal2 and Via1. The straight
extensions were chosen to match the three measured SoC perimeters. The first
three layouts use identical external metal and vias. Only the receiver master
and its placement to align the data pin change. The last layout adds 250 µm
of Metal2 to each connection to check that the deck can flag the larger
receiver. [Layout generator](../../../../antenna/paired-read/pin_loads.py)

| Report / receiver | Markers / groups | Q[4] ratio | Q[7] ratio | Q[18] ratio |
|---|---:|---:|---:|---:|
| Margin-92 SoC, three Metal2 groups | 7 / 3 | 481.488 | 479.550 | 478.280 |
| [Test layout, mux4_1](mux4.lyrdb) | 7 / 3 | 481.488 | 479.550 | 478.280 |
| [Paired first stage, mux2_1](paired.lyrdb) | 6 / 3 | 461.254 | 459.397 | 458.180 |
| [Larger first stage, mux2_2](sized.lyrdb) | 0 / 0 | pass | pass | pass |
| [Long-wire control, mux2_2](sized_long.lyrdb) | 6 / 3 | 464.126 | 463.244 | 462.665 |

Q[4] represents I-SRAM bank 2, Q[7] D-SRAM bank 2 and Q[18] D-SRAM bank 1.
Their short-connection perimeters are 447.16, 445.36 and 444.18 µm.
The long-wire control confirms 1.102 µm² of thick gate and zero diffusion
for `mux2_2`. At the three short perimeters this gives calculated ratios
of 219.117, 218.234 and 217.656. The deck reports measurements only for
violations. KLayout 0.30.12 ran the complete gf180mcuD antenna deck at
open_pdks `f6eeac7`.

KLT 0.10.14 reported zero antenna-violating gates in all four test layouts.
Its cumulative area check passed even on the long-wire control. Each layout
also returned five supply findings (three missing ties and disconnected VDD
and VSS) and exit 3. The fixtures have isolated mux supplies and no power
grid. The input GDS and full KLT report digests are in [SHA256SUMS](SHA256SUMS).

## Full-SoC candidate

The [committed routing input](https://github.com/2AMLogic/gf180-riscv-soc/commit/56178b276a7b8c31f13c42cda0fa24f15da4e8cf)
changes the low- and high-pair receivers across all 32 bits, since every Q
pin has this geometry. The shared array module changes 64 cell types, giving
128 larger muxes across both SRAMs. Every other byte of the paired netlist
matches the submitted input. The final mux in each tree still uses `mux2_1`.
The additional cell area is 561.97 µm². At the slow routing corner, data
input capacitance rises from 3.182 to 4.681 fF on I0 and from 2.922 to
4.689 fF on I1. The select input rises from 6.248 to 10.110 fF.

The two cells passed a Yosys SAT equivalence check using the slow-corner
Liberty functions. The sized SoC netlist passed the result-block, clock-gate
and mid-run reset boot tests with the pinned SRAM model. Both dry-run shard
archives contained the request and netlist below.

| Input at `56178b27` | SHA-256 |
|---|---|
| `layout/place_and_route.json` | `d5c17ed79d6aed47e1ac1bff5f5cefa28242b4d627ad5c974babef28e6b28de5` |
| `synth/soc_top_sized_read.v` | `f156c4f97124dbcd64877393b6a03f609630ede5d822656990900375163223f6` |

The sized candidate is staged for a future route. Collect and grade the
[existing paired-read shards](../README.md#fleet-handoff) first. The three
Metal3 thin-gate groups on margin 92 receive credit for the SRAM gate and
diffusion. Sizing the thick-gate receiver does not increase that thin-gate
area. Both variants need full-SoC antenna grading and routed timing.

To submit the sized candidate from a fleet-enabled checkout at its source
commit, use the same two-shard regeneration check as the first trial.

```bash
test "$(git rev-parse HEAD)" = 56178b276a7b8c31f13c42cda0fa24f15da4e8cf &&
    layout/submit_route.sh --repeat 2 --issue 221 --image-profile heavylong \
        --timeout 21600 --profile batch-runner-submit --no-wait
```

## Replay

From the repository root, using the pinned PDK, KLT and standalone KLayout,
generate and grade the four test layouts in a fresh directory. Compare the
deck's measurements and marker polygons, allowing KLayout to reorder items
and XML tags.

```bash
set -euo pipefail
source layout/antenna/run_common.sh
antenna_tools
layout/fetch-sram-views.sh
lib=gf180mcu_fd_sc_mcu7t5v0
record="$PWD/layout/out/antenna-trials/paired-read/pin-loads"
out=$(mktemp -d "$PWD/build/pin-loads.XXXXXX")
"${klayout_python[@]}" layout/antenna/paired-read/pin_loads.py \
    build/sram/sram_256x32.gds "$root/gf180mcuD/libs.ref/$lib/gds/$lib.gds" "$out"
for variant in mux4 paired sized sized_long; do
    run_pdk_deck "$out/$variant.gds" pin_load "$out/$variant.lyrdb" "$out/$variant.log" deep 1
    run_klt_erc "$out/$variant.gds" pin_load "$out/$variant.erc.json"
    test "$klt_status" -eq 3
done
(cd "$out" && sha256sum -c "$record/SHA256SUMS")
python3 -I - "$record" "$out" <<'PY'
import json
import sys
from pathlib import Path
sys.path.insert(0, "layout/antenna")
from parse_lyrdb import read_items

def markers(path):
    return sorted(json.dumps(item, sort_keys=True) for item in read_items(path))

record, out = map(Path, sys.argv[1:])
for variant in ("mux4", "paired", "sized", "sized_long"):
    name = variant + ".lyrdb"
    if markers(record / name) != markers(out / name):
        sys.exit(f"{name}: marker mismatch")
PY
```

To regenerate the sized netlist with Yosys `0.67+post (b8e7da6f)`, run
`yosys -qs layout/antenna/paired-read/prepare.ys` followed by
`yosys -qs layout/antenna/paired-read/size_receivers.ys` and compare its
SHA-256 with the table.
