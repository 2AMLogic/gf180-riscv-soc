#!/usr/bin/env python3
"""Bind the published antenna evidence to the stream and its source reports.

    python3 layout/antenna/record_manifest.py <dir> [--update-docs]

With --update-docs, refresh the generated section of the record README
and the antenna entry in layout/out/stage-evidence.json.

The stream is bound by its sha256 and size: the file's own when the checkout
has it, else those of the selected store manifest (layout/stored_route.py).
"""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from stored_route import RecordError, identity

from classify import markdown
from parse_lyrdb import read_items
from router_nets import NET_LIST, ROUTE_METRICS, validate_record

STREAM = Path("layout/out/soc_top.gds")
KLT_MANIFEST = "soc_top.klt-erc-antenna.manifest.json"
CLASSIFICATION = "soc_top.antenna-classification.json"
DECK_REPORT = "soc_top.pdk-antenna.lyrdb"
README_START = "<!-- BEGIN GENERATED ANTENNA GROUPS -->"
README_END = "<!-- END GENERATED ANTENNA GROUPS -->"


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path):
    return json.loads(path.read_text())


def write_json(path, value, indent=1):
    path.write_text(json.dumps(value, indent=indent) + "\n")


def checked_summary(out, klt, classification):
    source_counts = Counter()
    for item in read_items(out / DECK_REPORT):
        source_counts[item["category"]] += item["multiplicity"]
    summary = classification["summary"]
    classified_counts = {rule: counts["items"] for rule, counts in summary["deck_rules"].items()}
    group_counts = Counter()
    for group in classification["deck"]:
        group_counts[group["rule"]] += group["items"]
    if not (source_counts == group_counts == classified_counts and
            sum(source_counts.values()) == summary["deck_items"] and
            sum(counts["items"] for counts in summary["deck_associations"].values()) == summary["deck_items"] and
            sum(counts["groups"] for counts in summary["deck_associations"].values()) ==
            summary["deck_groups"] == len(classification["deck"])):
        raise ValueError("the classified deck groups do not add up to the source report")

    report_ids = Counter(gate["gate_id"] for gate in klt["violating_gates"])
    classified_ids = Counter(gate["gate_id"] for gate in classification["klt"])
    if report_ids != classified_ids or sum(report_ids.values()) != summary["klt_violating_gates"]:
        raise ValueError("the classified klt gates do not add up to the source report")
    return summary


def update_docs(out, manifest, classification):
    readme = out / "README.md"
    text = readme.read_text()
    before, remainder = text.split(README_START, 1)
    _, after = remainder.split(README_END, 1)
    tables = markdown(classification, read_json(out / NET_LIST)["passes"])
    readme.write_text(f"{before}{README_START}\n\n{tables}\n\n{README_END}{after}")
    stage_path = STREAM.with_name("stage-evidence.json")
    stage = read_json(stage_path)
    evidence = stage["antenna"]
    summary = classification["summary"]
    evidence["stream_sha256"] = manifest["stream"]["sha256"]
    klt = manifest["klt_erc"]
    evidence["klt_erc"].update({
        "status": klt["status"], "gate_nets": klt["gate_count"], "violating_gate_nets": klt["violating_gates"],
        "report_json_sha256": klt["report_json_sha256"],
        "tied_to_a_net": summary["klt_gate_associations"].get("supported", 0),
        "confirmed_overlapping_gates": summary["confirmed_overlapping_klt_gates"],
    })
    evidence["pdk_deck"] = {
        "tool": evidence["pdk_deck"]["tool"],
        "items": summary["deck_items"], "groups": summary["deck_groups"],
        "rules": summary["deck_rules"], "associations": summary["deck_associations"],
        "supported_nets": summary["deck_supported_nets"],
    }
    evidence["router"] = summary["router"]
    evidence["router_overlap"] = summary["router_overlap"]
    evidence["statement"] = (
        "Antenna rules graded on the committed stream by klt erc and the PDK antenna deck (#221). "
        "Deck groups are open defects. See the antenna record for supported and provisional net "
        "associations, unresolved findings, and the measured limits."
    )
    write_json(stage_path, stage, indent=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("directory", type=Path)
    parser.add_argument("--update-docs", action="store_true")
    args = parser.parse_args()
    out = args.directory
    required = read_json(Path(__file__).with_name("evidence-files.json"))
    missing = [name for name in required if not (out / name).is_file()]
    if missing:
        parser.exit(1, f"record_manifest: missing required evidence: {', '.join(missing)}\n")
    try:
        validate_record(out / NET_LIST, STREAM.parent / ROUTE_METRICS)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"record_manifest: invalid router antenna evidence: {error}\n")

    klt = read_json(out / KLT_MANIFEST)
    classification = read_json(out / CLASSIFICATION)
    summary = checked_summary(out, klt, classification)
    try:
        stream_sha, stream_bytes = identity(Path.cwd(), STREAM.as_posix())
    except RecordError as error:
        parser.exit(1, f"record_manifest: {error}\n")
    if klt["provenance"]["input"]["content_hash"] != "sha256:" + stream_sha:
        parser.exit(1, "record_manifest: the klt erc manifest was graded on another stream\n")
    files = {name: {"sha256": sha256(out / name), "bytes": (out / name).stat().st_size} for name in required}
    for name in required:
        if name.startswith("controls/") and name.endswith(".erc.json"):
            control = read_json(out / name)
            gds = name.removesuffix(".erc.json") + ".gds"
            if control["provenance"]["input"]["content_hash"] != "sha256:" + files[gds]["sha256"]:
                parser.exit(1, f"record_manifest: {name} was graded on another control layout\n")
    manifest = {
        "schema": "gf180-riscv-soc.antenna-record/1",
        "stream": {"path": str(STREAM), "sha256": stream_sha, "bytes": stream_bytes},
        "klt_erc": {"manifest": KLT_MANIFEST, "status": klt["status"], "erc_status": klt["erc_status"],
                    "gate_count": klt["gate_count"], "violating_gates": len(klt["violating_gates"]),
                    "report_json_sha256": klt["manifest_of"]["report_json_sha256"],
                    "check_status": klt["check"]["status"]},
        "classification": {"file": CLASSIFICATION, **summary},
        "files": files,
    }
    write_json(out / "manifest.json", manifest)
    if args.update_docs:
        update_docs(out, manifest, classification)
    print(f"record_manifest: {out}/manifest.json: {len(required)} files bound to {stream_sha[:12]}…")


if __name__ == "__main__":
    main()
