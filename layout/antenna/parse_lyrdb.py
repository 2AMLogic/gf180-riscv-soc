#!/usr/bin/env python3
"""Read the PDK antenna deck's KLayout report database into JSON.

    python3 -I layout/antenna/parse_lyrdb.py <report.lyrdb> <items.json>

Writes one record per report item: its rule (`category`), the values the deck
put on it (`RATIO`, `GATE_AREA`, `DIODES_AREA`, `ANT_PERIMETER`, ...) and the
item's polygon as a bounding box in micrometres. Toolchain-free.
"""
import json
import re
import sys
import xml.etree.ElementTree as ET


def polygon_bbox(text):
    points = [tuple(float(c) for c in p.split(","))
              for ring in re.findall(r"\(([^())]+)\)", text) for p in ring.split(";")]
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return [min(xs), min(ys), max(xs), max(ys)]


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__.strip().splitlines()[0])
    items = []
    for item in ET.parse(sys.argv[1]).getroot().iter("item"):
        values, shape = {}, None
        for value in item.find("values"):
            match = re.match(r"\[#(\w+)\] (\w+): (.*)", value.text)
            if match:
                values[match.group(1)] = float(match.group(3))
            else:
                shape = value.text
        if shape is None or not shape.startswith("polygon"):
            sys.exit(f"parse_lyrdb: an item of {item.findtext('category')} is not a polygon: {values}")
        items.append({"category": item.findtext("category").strip("'"),
                      "bbox": polygon_bbox(shape), **values})
    with open(sys.argv[2], "w") as stream:
        json.dump(items, stream)
        stream.write("\n")
    counts = {}
    for item in items:
        counts[item["category"]] = counts.get(item["category"], 0) + 1
    print(f"parse_lyrdb: {len(items)} item(s): " + ", ".join(f"{c} {n}" for c, n in sorted(counts.items())))


if __name__ == "__main__":
    main()
