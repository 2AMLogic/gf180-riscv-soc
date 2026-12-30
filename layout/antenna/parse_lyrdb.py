"""Read a KLayout antenna report, preserving each marker and its measurements."""
import re
import xml.etree.ElementTree as ET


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
