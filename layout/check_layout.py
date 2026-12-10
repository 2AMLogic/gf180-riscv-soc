#!/usr/bin/env python3
"""Toolchain-free checks on the committed layout flow (no klt, no OpenROAD).

    python3 -I layout/check_layout.py [request]

`request` checks layout/place_and_route.json: eight sram_256x32 macros, two
groups of four (spec/sram-instance-plan-decision.md), all placed from the
macro-level LEF (never the array-core LEF), the power preset set, and the
macro views named in layout/macro-views.lock.json. Also checks that every
view hash is a sha256. With layout/out/place_and_route.response.json present
(the routed run's evidence) it additionally requires power.pdn true; absent,
that is not checked and nothing here claims a routed layout exists.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)


req = json.load(open(os.path.join(ROOT, "layout/place_and_route.json")))
lock = json.load(open(os.path.join(ROOT, "layout/macro-views.lock.json")))
reuse = json.load(open(os.path.join(ROOT, "reuse.lock.json")))

edge = next(e for e in reuse["edges"] if e["name"] == lock["edge"])
check(re.fullmatch(r"[0-9a-f]{40}", edge["commit"]), "gf180-sram edge commit is not a full sha")
check(edge["commit"] != "d0bacc0fceb6e9400e54e3efe15ec1630711faa9",
      "gf180-sram edge is still the pre-macro-LEF pin d0bacc0")
for f in lock["files"]:
    check(re.fullmatch(r"[0-9a-f]{64}", f["sha256"]), f"{f['upstream']}: not a sha256")

macros = req.get("macros", [])
check(len(macros) == 8, f"expected 8 macros, found {len(macros)}")
names = [m["instance"] for m in macros]
check(len(set(names)) == len(names), "duplicate macro instance")
for prefix in ("u_fabric/u_dsram/g_macro", "u_fabric/g_isram_1rw.u_isram/u_array/g_macro"):
    for i in range(4):
        want = f"{prefix}\\[{i}\\].u_macro"
        check(want in names, f"macro instance {want} missing")
for m in macros:
    check(m["lef"] == "../build/sram/sram_256x32.lef",
          f"{m['instance']}: expected the pinned macro-level LEF, got {m['lef']}")
# klt 0.10.0 imports the GDS once per declaration, even for a shared master.
gds_views = [m["gds"] for m in macros if "gds" in m]
check(gds_views == ["../build/sram/sram_256x32.gds"],
      "declare the pinned shared SRAM GDS exactly once across the eight instances")
check(req["pdk"]["cell_library"] == "gf180mcu_fd_sc_mcu7t5v0", "cell library is not spec/cell-library-decision.md's")
check(req["pdk"].get("corner") == "ss_125C_3v00", "corner is not the slow corner of spec/soc.md")
check("preset" in req.get("power", {}), "power preset missing: no PDN would be built")
check(req["floorplan"]["method"] == "explicit", "macro placement needs the explicit floorplan")

resp = os.path.join(ROOT, "layout/out/place_and_route.response.json")
if os.path.exists(resp):
    r = json.load(open(resp))
    check(r.get("power", {}).get("pdn") is True, "committed response: power.pdn is not true")

if fails:
    print("check_layout: FAIL")
    for f in fails:
        print("  -", f)
    sys.exit(1)
print("check_layout: ok (8 macros, macro-level LEF, pinned views)")
