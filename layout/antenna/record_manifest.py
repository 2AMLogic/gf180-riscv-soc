#!/usr/bin/env python3
"""Write the manifest of an antenna record directory.

    python3 -I layout/antenna/record_manifest.py <dir> <route metrics.json>

`<dir>` holds the graded antenna record of `layout/out/soc_top.gds`: the
PDK deck's report and log, the `klt erc` manifest, the named findings, the
classification and the controls' outputs. The manifest binds them to the
stream (its sha256, which `layout/check_layout.py` holds the record to) and
to the router's own count. Toolchain-free.
"""
import hashlib
import json
import sys
from pathlib import Path

STREAM = Path("layout/out/soc_top.gds")


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__.strip().splitlines()[0])
    out = Path(sys.argv[1])
    with open(sys.argv[2]) as stream:
        metrics = json.load(stream)
    with (out / "soc_top.klt-erc-antenna.manifest.json").open() as stream:
        klt = json.load(stream)
    with (out / "soc_top.antenna-classification.json").open() as stream:
        classification = json.load(stream)
    files = {p.name: {"sha256": sha256(p), "bytes": p.stat().st_size} for p in sorted(out.iterdir())
             if p.is_file() and p.name != "manifest.json"}
    manifest = {
        "schema": "gf180-riscv-soc.antenna-record/1",
        "stream": {"path": str(STREAM), "sha256": sha256(STREAM), "bytes": STREAM.stat().st_size},
        "klt_erc": {"manifest": "soc_top.klt-erc-antenna.manifest.json", "status": klt["status"],
                    "erc_status": klt["erc_status"], "gate_count": klt["gate_count"],
                    "violating_gates": len(klt["violating_gates"]),
                    "report_json_sha256": klt["manifest_of"]["report_json_sha256"],
                    "check_status": klt.get("check", {}).get("status")},
        "classification": {"file": "soc_top.antenna-classification.json", **classification["summary"]},
        "router": {k: v for k, v in classification["summary"]["router"].items() if v is not None},
        "files": files,
    }
    with (out / "manifest.json").open("w") as stream:
        json.dump(manifest, stream, indent=1)
        stream.write("\n")
    print(f"record_manifest: {out}/manifest.json: {len(files)} file(s) bound to {manifest['stream']['sha256'][:12]}…")


if __name__ == "__main__":
    main()
