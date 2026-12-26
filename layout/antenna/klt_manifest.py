#!/usr/bin/env python3
"""Shrink a full `klt erc --pdk` report to a committable manifest.

    python3 -I layout/antenna/klt_manifest.py <report.json[.gz]> <exit-status> [<manifest.json> <check.json>]

A graded antenna report carries every gate net with its areas on every level
(hundreds of megabytes for this stream). The manifest keeps what a reader or
`layout/check_layout.py` needs: the sha256 of the full report (and of the
JSON it decompresses to), every field of the report except the per-gate and
per-level tables, the coverage tables as counts, and every violating gate
entry whole. A provenance field longer than 4 KiB (the list of every well) is
replaced by its length. `check.json` is the output of `klt erc --check` on the same
report and is embedded when given. Toolchain-free.
"""
import argparse
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path

TABLES = ("gates", "coverage", "erc_coverage")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def counts(table):
    out = {}
    for name, value in table.items():
        if isinstance(value, list):
            out[name + "_count"] = len(value)
        else:
            out[name] = value
    return out


def validate_report(report, exit_status):
    statuses = {"clean": 0, "clean_partial": 0, "violations": 3}
    status = report.get("status")
    if status not in statuses or statuses[status] != exit_status:
        raise ValueError(f"klt erc exited {exit_status} with an incompatible report status {status!r}")
    if report.get("pdk") != "gf180mcu":
        raise ValueError("expected a gf180mcu antenna report")
    gates = report["gates"]
    verdicts = Counter(gate["antenna_verdict"] for gate in gates)
    if len(gates) != report["gate_count"] or (exit_status == 3) != bool(verdicts["violate"]):
        raise ValueError("klt erc report has inconsistent antenna gate counts or verdict")
    return verdicts


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report", type=Path)
    parser.add_argument("exit_status", type=int)
    parser.add_argument("manifest", type=Path, nargs="?")
    parser.add_argument("check", type=Path, nargs="?")
    args = parser.parse_args()
    if (args.manifest is None) != (args.check is None):
        parser.error("provide both the manifest path and the klt --check result when writing a manifest")
    compressed = args.report.read_bytes()
    gzipped = args.report.suffix == ".gz"
    raw = gzip.decompress(compressed) if gzipped else compressed
    report = json.loads(raw)
    verdicts = validate_report(report, args.exit_status)
    if args.manifest is None:
        print(verdicts["violate"])
        return
    check = json.loads(args.check.read_text())
    if check.get("status") != "match":
        parser.error("klt erc --check did not match the report")
    manifest = {k: v for k, v in report.items() if k not in TABLES}
    # The provenance lists every well of the stream; keep the rest of it whole.
    manifest["provenance"] = {k: (v if len(json.dumps(v)) <= 4096 else {"omitted": "a list of " + str(len(v)) + " entries"})
                              for k, v in report.get("provenance", {}).items()}
    manifest["manifest_of"] = {
        "report": "klt erc --format json, gzip" if gzipped else "klt erc --format json",
        "report_file_sha256": sha256(compressed),
        "report_json_sha256": sha256(raw),
        "report_json_bytes": len(raw),
        "gate_verdicts": dict(sorted(verdicts.items())),
        "gates_kept": "the entries whose antenna_verdict is violate",
    }
    for table in TABLES:
        if table in report:
            if table == "gates":
                manifest["violating_gates"] = [g for g in report["gates"] if g["antenna_verdict"] == "violate"]
            else:
                manifest[table + "_counts"] = counts(report[table])
    # The full report is identified by digest. Its temporary directory
    # varies between runs and is not part of the published evidence.
    manifest["check"] = {**check, "report": args.report.name}
    with args.manifest.open("w") as stream:
        json.dump(manifest, stream, indent=1)
        stream.write("\n")
    kept = len(manifest["violating_gates"])
    print(f"klt_manifest: {args.manifest}: {len(report['gates'])} gate nets, {kept} violating kept, "
          f"report sha256 {manifest['manifest_of']['report_json_sha256'][:12]}…")


if __name__ == "__main__":
    main()
