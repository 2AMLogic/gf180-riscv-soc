#!/usr/bin/env python3
"""Read an antenna report as JSON, preserving each marker and its measurements.

    python3 -I layout/antenna/parse_lyrdb.py <report.lyrdb> <items.json>
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter


def read_items(path):
    report = ET.parse(path).getroot()
    items = report.find("items")
    if report.tag != "report-database" or items is None:
        raise ValueError(f"{path}: expected a KLayout report database with an items section")
    for item in items.findall("item"):
        record = {
            "category": item.findtext("category").strip("'"),
            "cell": item.findtext("cell"),
            "multiplicity": int(item.findtext("multiplicity", "1")),
            "shapes": [],
        }
        for value in item.find("values"):
            text = value.text
            match = re.fullmatch(r"\[#(\w+)\] float: (.*)", text)
            if match:
                record[match[1]] = float(match[2])
            elif text.startswith("polygon:"):
                rings = text.removeprefix("polygon: ").strip("()").split("/")
                record["shapes"].append([
                    [tuple(float(c) for c in point.split(",")) for point in ring.split(";")]
                    for ring in rings
                ])
        yield record


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__.strip().splitlines()[0])
    items = list(read_items(sys.argv[1]))
    with open(sys.argv[2], "w") as stream:
        json.dump(items, stream)
        stream.write("\n")
    counts = Counter()
    for item in items:
        counts[item["category"]] += item["multiplicity"]
    print(f"parse_lyrdb: {sum(counts.values())} item(s): " +
          ", ".join(f"{rule} {n}" for rule, n in sorted(counts.items())))


if __name__ == "__main__":
    main()
