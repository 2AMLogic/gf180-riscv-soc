#!/usr/bin/env python3
"""Toolchain-free checks on the committed layout flow (no klt, no OpenROAD).

    python3 -I layout/check_layout.py [request]

`request` checks layout/place_and_route.json: eight sram_256x32 macros, two
groups of four (spec/sram-instance-plan-decision.md), all placed from the
macro-level LEF (never the array-core LEF), the power preset set, the macro
views named in layout/macro-views.lock.json, and the masters too wide for the
tap gap excluded (library.dont_use, which #188 showed a route cannot do
without). Also checks that every
view hash is a sha256, and the floorplan against the macro size the lock
records: every macro, halo included, inside the core area and no two
overlapping; when the pinned LEF has been fetched, that size against the
LEF's own SIZE. With no argument, also check any committed routed
evidence: the successful route response, power grid and GDS checksum, and
that the response was made from the committed netlist. A route made from an
earlier netlist passes only through the record that says so
(netlist_staleness in layout/out/stage-evidence.json), which has to name
both the netlist it was routed from and the one in the tree; the run then
reports the route as stale. The antenna record of the route
(layout/out/antenna) is held to the same stream: its manifest names the
GDS's sha256 and the digests of the record's files. The complete router
net list must agree with the route metrics.

A route whose stream is in the artifact store (stored_route.py) is held to the
same checks without its bytes: the stream's sha256 is then the one the
selected manifest records, on the word of the committed store verification,
and a copy in the checkout must be those bytes. The excerpt of the routed
netlist's SRAM instances (route_macros.py) is held to the netlist either way.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "layout/antenna"))
from router_nets import NET_LIST, ROUTE_METRICS, validate_record
sys.path.insert(0, str(ROOT / "layout"))
import route_macros
import stored_route
from route_netlist import resolve_netlist
from route_status import route_status_ok

fails = []
stale = []
held = []


def check(cond, msg):
    if not cond:
        fails.append(msg)


request_path = ROOT / "layout/place_and_route.json"
req = json.loads(request_path.read_text())
try:
    routed_netlist = resolve_netlist(request_path, req.get("netlist"))
except ValueError as exc:
    sys.exit(f"check_layout: {exc}")
lock = json.loads((ROOT / "layout/macro-views.lock.json").read_text())
reuse = json.loads((ROOT / "reuse.lock.json").read_text())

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
for prefix in ("u_fabric/u_dsram/u_array/g_macro", "u_fabric/g_isram_1rw.u_isram/u_array/g_macro"):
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
# The macro's size is the pinned LEF's; the floorplan is held to it
# (spec/sram-macro-pin-decision.md). Once the LEF is fetched, the lock's
# figure is checked against the LEF's own SIZE.
size = lock.get("macro_size_um")
check(isinstance(size, list) and len(size) == 2 and all(isinstance(v, float) and v > 0 for v in size),
      "macro-views.lock.json: macro_size_um must be [width, height] in um")
if isinstance(size, list) and len(size) == 2:
    w, h = size
    cx0, cy0, cx1, cy1 = req["floorplan"]["core_area_um"]
    boxes = []
    for m in macros:
        x, y, halo = m["x_um"], m["y_um"], m.get("halo", 0)
        check(cx0 <= x - halo and x + w + halo <= cx1 and cy0 <= y - halo and y + h + halo <= cy1,
              f"{m['instance']}: the {w} x {h} um macro with its {halo} um halo does not fit the core area")
        boxes.append((x, y, x + w, y + h, m["instance"]))
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            check(not (a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]),
                  f"{a[4]} and {b[4]} overlap at {w} um wide")
    lef = ROOT / "build/sram/sram_256x32.lef"
    if lef.is_file():
        m = re.search(r"^\s*SIZE ([\d.]+) BY ([\d.]+) ;", lef.read_text(), re.M)
        check(m is not None and (float(m.group(1)), float(m.group(2))) == (w, h),
              f"macro-views.lock.json macro_size_um {size} is not the pinned LEF's SIZE {m.groups() if m else None}")
library = req.get("library")
excluded = library.get("dont_use") if isinstance(library, dict) else None
if not (isinstance(excluded, list) and excluded and all(isinstance(cell, str) and cell for cell in excluded)):
    fails.append("library.dont_use must list the masters wider than the tap gap: it is missing or empty")
    excluded = []


def check_derived_netlist(routed_netlist):
    """A routed netlist other than the synthesis netlist is derived from it.
    Its `.source.json` record names both digests, so that neither file can
    change without the derivation being redone. Both are compared by path:
    a file elsewhere that shares the synthesis netlist's name is neither
    exempt from the record nor accepted as its source."""
    netlist = routed_netlist.resolve()
    synthesis = (ROOT / "synth/soc_top_synth.v").resolve()
    if netlist == synthesis:
        return
    record_path = netlist.with_suffix(".source.json")
    if not record_path.is_file():
        fails.append(f"the routed netlist {netlist.name} has no {record_path.name} record")
        return
    record = json.loads(record_path.read_text())
    for key, path in (("netlist_sha256", netlist), ("source_sha256", synthesis)):
        check(path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == record.get(key),
              f"{record_path.name}: {key} does not match {path.name}; "
              "re-run layout/antenna/paired-read/verify_sized.sh and route again")


check_derived_netlist(routed_netlist)

used = set(re.findall(r"gf180mcu_fd_sc_mcu7t5v0__[a-z0-9_]+", routed_netlist.read_text()))
check(not used & set(excluded),
      "the request excludes cells the input netlist uses: " + ", ".join(sorted(used & set(excluded))))


def file_sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_routed_evidence():
    out = ROOT / "layout/out"
    gds = out / "soc_top.gds"
    digest = out / "soc_top.gds.sha256"
    response = out / "place_and_route.response.json"
    # A selected store revision stands for the outputs it names, and only a
    # sound one: its record, its custody evidence and the adoption rules.
    problems = stored_route.adoption_problems(ROOT)
    if problems:
        fails.extend(problems)
        return
    record = stored_route.load(ROOT)
    in_store = record is not None and not gds.is_file()
    missing = [p.name for p in (gds, digest, response) if not p.is_file() and not (in_store and p == gds)]
    if len(missing) == 3:
        # Before item 2 is claimed, a checkout can contain only stage evidence.
        manifest = json.loads((ROOT / "manifests/gf180-riscv-soc.json").read_text())
        if "2" not in manifest["evidence"]:
            return
    if missing:
        fails.append("routed evidence missing: " + ", ".join(missing))
        return

    if in_store:
        gds_sha = record[stored_route.STREAM]["sha256"]
        held.append(stored_route.selected_revision(ROOT))
    else:
        check(gds.stat().st_size > 0, f"{gds.name} is empty")
        gds_sha = file_sha256(gds)
    report = json.loads(response.read_text())
    check(route_status_ok(report) and report.get("stage_reached") == "route"
          and report.get("hdl_toplevel") == req["hdl_toplevel"] and report.get("gds_path"),
          "committed response must report a completed soc_top route with a GDS")
    check(report.get("power", {}).get("pdn") is True, "committed response: power.pdn is not true")
    netlist_sha = file_sha256(routed_netlist)
    source = report.get("provenance", {}).get("input", {})
    if source.get("content_hash") != "sha256:" + netlist_sha:
        check_stale_route(out, source.get("content_hash"), netlist_sha)
    check(digest.read_text().split() == [gds_sha, gds.name],
          f"{digest.name} does not match {gds.name}")
    fails.extend(route_macros.problems(ROOT))
    check_antenna_record(out, gds_sha)


def check_antenna_record(out, gds_sha):
    """Require the complete antenna evidence set for the committed stream."""
    record = out / "antenna"
    manifest_path = record / "manifest.json"
    if not manifest_path.is_file():
        fails.append("antenna record missing: layout/out/antenna/manifest.json (layout/antenna/run_antenna.sh)")
        return
    manifest = json.loads(manifest_path.read_text())
    recorded_sha = manifest.get("stream", {}).get("sha256")
    if recorded_sha != gds_sha:
        fails.append(f"antenna record names another stream: {recorded_sha} is not "
                     f"{gds_sha} (re-run layout/antenna/run_antenna.sh)")
        return

    required = json.loads((ROOT / "layout/antenna/evidence-files.json").read_text())
    entries = manifest.get("files", {})
    for name in sorted(set(entries).difference(required)):
        fails.append(f"antenna record: {name} is outside the published evidence set")
    for name in required:
        path = record / name
        if not path.is_file():
            fails.append(f"antenna record: required evidence {name} is missing")
        elif name not in entries:
            fails.append(f"antenna record: required evidence {name} is not listed in manifest.json")
        elif file_sha256(path) != entries[name].get("sha256"):
            fails.append(f"antenna record: {name} does not match the digest in manifest.json")
        elif path.stat().st_size != entries[name].get("bytes"):
            fails.append(f"antenna record: {name} does not match the size in manifest.json")

    if (record / NET_LIST).is_file():
        try:
            validate_record(record / NET_LIST, out / ROUTE_METRICS)
        except (OSError, ValueError, KeyError, TypeError) as error:
            fails.append(f"antenna record: invalid router antenna evidence: {error}")

    name = "soc_top.klt-erc-antenna.manifest.json"
    check(manifest.get("klt_erc", {}).get("manifest") == name,
          f"antenna record: manifest.json must refer to {name}")
    if (record / name).is_file():
        provenance = json.loads((record / name).read_text()).get("provenance", {})
        check(provenance.get("input", {}).get("content_hash") == "sha256:" + gds_sha,
              "antenna record: the klt erc manifest was not graded on the committed stream")


def check_stale_route(out, routed, netlist_sha):
    """The response was not made from the committed netlist. That passes only
    when layout/out/stage-evidence.json records it: a netlist_staleness entry
    of status `stale` whose routed_netlist_sha256 is the response's input and
    whose current_netlist_sha256 is the netlist in the tree. A missing record,
    a response it does not describe, or a netlist changed since it was
    written fails."""
    try:
        lag = json.loads((out / "stage-evidence.json").read_text())["netlist_staleness"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        fails.append("committed response does not match the input netlist, and "
                     f"layout/out/stage-evidence.json carries no netlist_staleness record ({e})")
        return
    recorded = lag.get("routed_netlist_sha256")
    check(lag.get("status") == "stale" and isinstance(recorded, str)
          and "sha256:" + recorded == routed and lag.get("current_netlist_sha256") == netlist_sha,
          "committed response does not match the input netlist, and the netlist_staleness "
          "record does not name this response's netlist and the netlist in the tree")
    stale.append((recorded, netlist_sha))


if len(sys.argv) == 1:
    check_routed_evidence()
elif sys.argv[1:] != ["request"]:
    sys.exit("usage: check_layout.py [request]")

if fails:
    print("check_layout: FAIL")
    for f in fails:
        print("  -", f)
    sys.exit(1)
print("check_layout: ok (8 macros, macro-level LEF, pinned views)")
for revision in held:
    print(f"check_layout: the routed stream is in the artifact store ({revision}): its sha256 is the "
          "selected manifest's, on the committed store verification; no layout was read")
for routed, netlist_sha in stale:
    print(f"check_layout: the committed route is STALE against the netlist: routed from {routed}, "
          f"the netlist is {netlist_sha} (layout/out/stage-evidence.json, netlist_staleness)")
