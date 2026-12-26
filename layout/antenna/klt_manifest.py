#!/usr/bin/env python3
"""Shrink a full `klt erc --pdk` report to a committable manifest.

    python3 -I layout/antenna/klt_manifest.py <report.json[.gz]> <manifest.json> [check.json]

A graded antenna report carries every gate net with its areas on every level
(hundreds of megabytes for this stream). The manifest keeps what a reader or
`layout/check_layout.py` needs: the sha256 of the full report (and of the
JSON it decompresses to), every field of the report except the per-gate and
per-level tables, the coverage tables as counts, and every violating gate
entry whole. A provenance field longer than 4 KiB (the list of every well) is
replaced by its length. `check.json` is the output of `klt erc --check` on the same
report and is embedded when given. Toolchain-free.
"""
import gzip
import hashlib
import json
import sys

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


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__.strip().splitlines()[0])
    path, out = sys.argv[1:3]
    compressed = open(path, "rb").read()
    raw = gzip.decompress(compressed) if path.endswith(".gz") else compressed
    report = json.loads(raw)
    manifest = {k: v for k, v in report.items() if k not in TABLES}
    # The provenance lists every well of the stream; keep the rest of it whole.
    manifest["provenance"] = {k: (v if len(json.dumps(v)) <= 4096 else {"omitted": "a list of " + str(len(v)) + " entries"})
                              for k, v in report.get("provenance", {}).items()}
    manifest["manifest_of"] = {
        "report": "klt erc --format json, gzip" if path.endswith(".gz") else "klt erc --format json",
        "report_file_sha256": sha256(compressed),
        "report_json_sha256": sha256(raw),
        "report_json_bytes": len(raw),
        "gate_verdicts": {v: sum(1 for g in report["gates"] if g["antenna_verdict"] == v)
                          for v in sorted({g["antenna_verdict"] for g in report["gates"]})},
        "gates_kept": "the entries whose antenna_verdict is violate",
    }
    for table in TABLES:
        if table in report:
            if table == "gates":
                manifest["violating_gates"] = [g for g in report["gates"] if g["antenna_verdict"] == "violate"]
            else:
                manifest[table + "_counts"] = counts(report[table])
    if len(sys.argv) == 4:
        with open(sys.argv[3]) as stream:
            manifest["check"] = json.load(stream)
    with open(out, "w") as stream:
        json.dump(manifest, stream, indent=1)
        stream.write("\n")
    kept = len(manifest["violating_gates"])
    print(f"klt_manifest: {out}: {len(report['gates'])} gate nets, {kept} violating kept, "
          f"report sha256 {manifest['manifest_of']['report_json_sha256'][:12]}…")


if __name__ == "__main__":
    main()
