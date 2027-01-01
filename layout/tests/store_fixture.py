#!/usr/bin/env python3
"""Fixture records of a store-held route, for the tests that need one.

    python3 -I layout/tests/store_fixture.py ROOT REVISION NAME...

Writes ROOT/layout/out/store/REVISION for the files NAME under ROOT and
selects it, in the shapes `klt artifact put` and a store-backed
`klt artifact verify` write. No store is involved: the verification is made
up here, so it is evidence of nothing outside a test. The files themselves are
left alone; a test removes them to stand for a checkout without the bytes.
"""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

LAYOUT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAYOUT))
import stored_route
from stored_route import BLOCK, MANIFEST, OUTPUTS, REPOSITORY, STORE, STREAM, SUMMARY, VERIFICATION

MEDIA_TYPES = {".gds": "application/x-gdsii", ".v": "text/x-verilog", ".json": "application/json"}
ASSET_URL = f"https://github.com/{REPOSITORY}/releases/download/fixture-route/soc_top.gds.gz"
GIT = ["git", "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid"]


def entry(name, sha256, size):
    return {
        "sha256": sha256, "size": size, "kind": "evidence",
        "producer": {"tool": "fixture", "version": "0", "loom.repo": REPOSITORY, "commit": None},
        "uri": f"artifact:evidence/{REPOSITORY.replace('/', '__')}/{sha256[:2]}/{sha256}",
        "name": name, "media_type": MEDIA_TYPES.get(Path(name).suffix, "application/octet-stream"),
    }


def entries_of(root, names):
    return [entry(name, *stored_route.file_identity(Path(root, name))) for name in names]


def store_report(manifest_path, entries, statuses=None):
    """What `klt artifact verify MANIFEST --format json` writes for a store run."""
    rows = [{key: item[key] for key in stored_route.IDENTITY} | {"status": (statuses or {}).get(item["name"], "ok")}
            for item in entries]
    failed = sum(row["status"] != "ok" for row in rows)
    return {"schema_version": 1, "manifest": manifest_path, "status": "failed" if failed else "ok",
            "mode": "store", "entry_count": len(rows), "failed_count": failed, "entries": rows}


def local_report(manifest_path, entries, root):
    """What `klt artifact verify MANIFEST --local --format json` writes: it
    re-hashes the files under `root` and reports the others `absent`, which is
    not a failure."""
    rows = []
    for item in entries:
        path = Path(root, item["name"])
        rows.append({"sha256": item["sha256"], "name": item["name"], "size": item["size"], "path": str(path),
                     "status": "ok" if path.is_file() else "absent"})
    return {"schema_version": 1, "manifest": manifest_path, "status": "ok", "mode": "local", "root": str(root),
            "entry_count": len(rows), "failed_count": 0, "entries": rows}


def summary(revision, entries, publication=None):
    record = {
        "schema": stored_route.SUMMARY_SCHEMA,
        "revision": revision,
        "design_revision": {"commit": "0" * 40, "netlist": "synth/soc_top_sized_read.v",
                            "netlist_sha256": hashlib.sha256(b"fixture netlist").hexdigest()},
        "tools": {"klt": "0.10.19", "klayout": "0.30.14", "openroad": "fixture"},
        "pdk": {"variant": "gf180mcuD", "open_pdks": "f" * 40},
        "outputs": {item["name"]: {"sha256": item["sha256"], "producing_command": "layout/submit_route.sh"}
                    for item in entries},
        "checks": [{"name": "route gate", "command": "layout/fleet_route.sh 16", "result": "pass"}],
    }
    if publication:
        record["publication"] = publication
    return record


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n")


def write_revision(root, revision, entries, report=None, publication=None):
    """Record `entries` as `revision` under `root`; returns its directory.
    `report` replaces the passing store verification."""
    directory = f"{STORE}/{revision}"
    write_json(Path(root, directory, MANIFEST), {"schema_version": 1, "entries": entries})
    write_json(Path(root, directory, VERIFICATION),
               store_report(f"{directory}/{MANIFEST}", entries) if report is None else report)
    write_json(Path(root, directory, SUMMARY), summary(revision, entries, publication))
    return directory


def select(root, directory, entries):
    """Make `directory` the block manifest's route, as its adoption would:
    item 2 cites the store record and pins the stored stream."""
    path = Path(root, BLOCK)
    block = json.loads(path.read_text()) if path.is_file() else {"evidence": {"2": {"file": "manifests/item2.attest.json"}}}
    stream = next(item for item in entries if item["name"] == STREAM)
    block["evidence"]["2"].update(content_hash="sha256:" + stream["sha256"],
                                  artifact_manifest=f"{directory}/{MANIFEST}",
                                  artifact_verification=f"{directory}/{VERIFICATION}")
    write_json(path, block)


def publication_of(entries, compression="gzip"):
    stream = next(item for item in entries if item["name"] == STREAM)
    return {"asset_url": ASSET_URL, "compression": compression, "sha256": stream["sha256"]}


def adopt(root, revision, entries, klt="0.10.19", recorded=False):
    """Everything an adoption changes besides removing the bytes: the record,
    its selection, a production pin that grades it and the published stream
    the README links. With `recorded`, the manifest and the verification are
    already there, written by the tool, and only the summary is added."""
    directory = f"{STORE}/{revision}"
    if recorded:
        write_json(Path(root, directory, SUMMARY), summary(revision, entries, publication_of(entries)))
    else:
        write_revision(root, revision, entries, publication=publication_of(entries))
    select(root, directory, entries)
    pin = Path(root, ".github/klt-version")
    pin.parent.mkdir(exist_ok=True)
    pin.write_text(klt + "\n")
    readme = Path(root, "README.md")
    text = readme.read_text() if readme.is_file() else f"[stream]({STREAM})\n"
    readme.write_text(text.replace(f"]({STREAM})", f"]({ASSET_URL})"))
    return directory


def clean_checkout(source, destination):
    """A git checkout at `destination` of what `source` tracks without the
    three large outputs of the route, committed."""
    listed = subprocess.run(["git", "-C", str(source), "ls-files", "-z"], check=True,
                            capture_output=True).stdout
    for name in filter(None, listed.decode().split("\0")):
        if name not in OUTPUTS:
            target = Path(destination, name)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(Path(source, name), target, follow_symlinks=False)
    commit(destination, "the tracked tree without the route's large outputs", init=True)


def commit(root, message, init=False):
    if init:
        subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    subprocess.run([*GIT, "-C", str(root), "add", "-A"], check=True, capture_output=True)
    subprocess.run([*GIT, "-C", str(root), "commit", "-q", "-m", message], check=True, capture_output=True)


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit("usage: store_fixture.py ROOT REVISION NAME...")
    tree, name = Path(sys.argv[1]), sys.argv[2]
    adopt(tree, name, entries_of(tree, sys.argv[3:]))
