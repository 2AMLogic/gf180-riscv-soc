#!/usr/bin/env python3
"""Cut the D-SRAM wrapper out of two netlists, for verify_sized.sh.

    python3 -I seam_module.py gold.v gate.v outdir

Refuses unless the two netlists have the same modules and the only one whose
text differs is soc_sram_d: a proof of that module then covers the netlist.
Writes outdir/{gold,gate,fault}.v, each the module renamed to seam_d. fault.v
is gate.v with the data inputs of one mux2_2 swapped, which the proof has to
reject.
"""
import re
import sys
from pathlib import Path


def modules(path):
    text = Path(path).read_text()
    found = re.findall(r"^(module (\S+?)\s*(\(.*?^endmodule))$", text, re.M | re.S)
    out = {name: (whole, body) for whole, name, body in found}
    if not out or len(out) != len(found) or len(out) != len(re.findall(r"^module ", text, re.M)):
        sys.exit(f"seam_module: could not split {path} into modules")
    return out


gold, gate = modules(sys.argv[1]), modules(sys.argv[2])
if set(gold) != set(gate):
    sys.exit("seam_module: the netlists do not have the same modules")
differ = [name for name in gold if gold[name][0] != gate[name][0]]
if len(differ) != 1 or "soc_sram_d" not in differ[0]:
    sys.exit(f"seam_module: expected only soc_sram_d to differ, got {differ}")

out = Path(sys.argv[3])
texts = {key: "module seam_d " + net[differ[0]][1] + "\n" for key, net in (("gold", gold), ("gate", gate))}
texts["fault"], count = re.subn(
    r"(mux2_2 .*?\.I0\()([^\n]*?)(\),\s*\.I1\()([^\n]*?)(\),)", r"\1\4\3\2\5", texts["gate"], count=1, flags=re.S)
if count != 1 or texts["fault"] == texts["gate"]:
    sys.exit("seam_module: could not plant the fault")
for key, text in texts.items():
    (out / f"{key}.v").write_text(text)
print(f"seam_module: {len(gold)} modules, only {differ[0]} differs")
