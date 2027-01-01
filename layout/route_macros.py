#!/usr/bin/env python3
"""The SRAM macro instances of the routed netlist, as a tracked excerpt.

    python3 -I layout/route_macros.py            write the excerpt and its record

The routed netlist layout/out/route/soc_top.v is over 5 MB, so a later route
keeps it in the artifact store (stored_route.py). The antenna tests read only
how the eight `sram_256x32` instances are connected, so those statements are
kept in the tree: soc_top.macros.v holds them byte for byte, in the netlist's
order, and soc_top.macros.source.json names the sha256 of the netlist they
were cut from and of the excerpt. layout/check_layout.py holds the record to
the netlist of the route (the file, or the selected store entry) and, whenever
the netlist is in the checkout, cuts the excerpt again and compares.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stored_route import NETLIST, RecordError, identity

EXCERPT = "layout/out/route/soc_top.macros.v"
RECORD = "layout/out/route/soc_top.macros.source.json"
MACRO = "sram_256x32"


def excerpt(text):
    """Every `sram_256x32` instance statement of `text`, first line to the
    line that ends it, unchanged."""
    kept, inside = [], False
    for line in text.splitlines(keepends=True):
        inside = inside or re.match(rf"\s*{MACRO}\s", line) is not None
        if inside:
            kept.append(line)
            inside = not line.rstrip().endswith(";")
    return "".join(kept)


def sha256(text):
    return hashlib.sha256(text.encode()).hexdigest()


def problems(root):
    """Why the excerpt is not the macro statements of the route's netlist."""
    paths = [Path(root, name) for name in (EXCERPT, RECORD)]
    try:
        netlist_sha, _ = identity(root, NETLIST)
    except RecordError as error:
        # A tree with no routed netlist at all (before a route) has no excerpt.
        return error.problems if any(path.is_file() for path in paths) else []
    if not all(path.is_file() for path in paths):
        return [f"{NETLIST} has no macro excerpt: run layout/route_macros.py with the netlist in place"]
    text = paths[0].read_text()
    record = json.loads(paths[1].read_text())
    found = []
    if record.get("netlist_sha256") != netlist_sha:
        found.append(f"{RECORD}: the excerpt was cut from another netlist than the route's ({netlist_sha})")
    if record.get("excerpt_sha256") != sha256(text):
        found.append(f"{EXCERPT} does not match the digest in its record")
    netlist = Path(root, NETLIST)
    if netlist.is_file() and excerpt(netlist.read_text()) != text:
        found.append(f"{EXCERPT} is not the {MACRO} statements of {NETLIST}")
    return found


def write(root):
    netlist = Path(root, NETLIST)
    text = excerpt(netlist.read_text())
    if not text:
        sys.exit(f"route_macros: {NETLIST} instantiates no {MACRO}")
    Path(root, EXCERPT).write_text(text)
    record = {"netlist": NETLIST, "netlist_sha256": hashlib.sha256(netlist.read_bytes()).hexdigest(),
              "excerpt": EXCERPT, "excerpt_sha256": sha256(text)}
    Path(root, RECORD).write_text(json.dumps(record, indent=2) + "\n")
    print(f"route_macros: {EXCERPT}: {text.count(MACRO + ' ')} {MACRO} statements of {record['netlist_sha256'][:12]}…")


if __name__ == "__main__":
    if len(sys.argv) != 1:
        sys.exit("usage: route_macros.py")
    write(Path(__file__).resolve().parents[1])
