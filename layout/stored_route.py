#!/usr/bin/env python3
"""The record of a route whose large outputs are in the artifact store.

    python3 -I layout/stored_route.py check [--revision DIR]
    python3 -I layout/stored_route.py compare NAME FILE [--revision DIR]
    python3 -I layout/stored_route.py publication ASSET [--revision DIR]

A generated file over 5 MB is not committed. The store keeps its bytes and
layout/out/store/<revision>/ keeps the record, one directory per route:

    artifacts.manifest.json  `klt artifact put`: one entry per stored output,
                             named by the repository path the file has when it
                             is restored, with its URI, size, sha256 and
                             media type
    artifacts.verify.json    `klt artifact verify MANIFEST --format json`, run
                             against the store
    summary.json             the design revision, tool and PDK pins, the
                             command that produced each output, and the checks

The block manifest selects a revision by naming its manifest and verification
under evidence."2" (`artifact_manifest`, `artifact_verification`). Until it
does, the route is the tracked one and nothing here applies to it.

An entry is held by the store only on the verification's word: a completed
store run with exactly one `ok` row of that entry's name, URI, size and
sha256. A manifest that parses, a summary, a `--local` run, a regenerated
file and a published copy do not show it. `check` applies this to every
entry, and to the selected revision the rules for adopting one: a production
pin that grades a store-held layout, and the stream published as a release
asset that the README links. `compare` checks a regenerated or restored FILE
against the entry NAME byte for byte, offline. `publication` checks the
downloaded release asset against the digest the record publishes. None of
them contacts the store. No EDA tool, standard library only.
"""
import argparse
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "2AMLogic/gf180-riscv-soc"
BLOCK = "manifests/gf180-riscv-soc.json"
STORE = "layout/out/store"
MANIFEST, VERIFICATION, SUMMARY = "artifacts.manifest.json", "artifacts.verify.json", "summary.json"
STREAM = "layout/out/soc_top.gds"
NETLIST = "layout/out/route/soc_top.v"
LVS_REPORT = "layout/out/lvs/soc_top.lvs.pass.report.json"
OUTPUTS = (STREAM, NETLIST, LVS_REPORT)
# "Over 5 MB" read as decimal megabytes, the lower of the two readings.
LIMIT_BYTES = 5_000_000
SUMMARY_SCHEMA = "gf180-riscv-soc.stored-route/1"
# Releases up to 0.10.18 grade a store-held layout `unverifiable_provenance`
# (2AMLogic/klayout-tools#12465 merged after 0.10.18 was tagged).
MIN_GRADING_KLT = (0, 10, 19)
ROW_STATUSES = ("ok", "missing", "hash_mismatch", "size_mismatch", "key_mismatch")
IDENTITY = ("sha256", "name", "size", "uri")
SHA256 = re.compile(r"[0-9a-f]{64}")
COMMIT = re.compile(r"[0-9a-f]{40}")
ASSET_URL = re.compile(rf"https://github\.com/{re.escape(REPOSITORY)}/releases/download/[^/\s]+/[^/\s]+")


class RecordError(ValueError):
    """A store record that cannot stand for the files it names."""

    def __init__(self, problems):
        super().__init__("; ".join(problems))
        self.problems = list(problems)


def file_identity(path):
    digest, size = hashlib.sha256(), 0
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def is_text(value):
    return isinstance(value, str) and bool(value.strip())


def manifest_problems(manifest):
    """Why `manifest` does not name one stored object per repository path."""
    if not (isinstance(manifest, dict) and manifest.get("schema_version") == 1
            and isinstance(manifest.get("entries"), list) and manifest["entries"]):
        return ["the manifest is not {schema_version: 1, entries: [...]} with an entry"]
    problems, names = [], []
    for index, entry in enumerate(manifest["entries"]):
        if not isinstance(entry, dict):
            problems.append(f"entry {index} is not an object")
            continue
        name, sha256, uri = entry.get("name"), entry.get("sha256"), entry.get("uri")
        label = name if is_text(name) else f"entry {index}"
        if not (is_text(name) and not os.path.isabs(name) and os.path.normpath(name) == name
                and not name.startswith("..")):
            problems.append(f"{label}: name must be the repository path the file is restored to")
        if not (isinstance(sha256, str) and SHA256.fullmatch(sha256)):
            problems.append(f"{label}: sha256 must be 64 lowercase hex digits")
        if not (is_int(entry.get("size")) and entry["size"] > 0):
            problems.append(f"{label}: size must be a positive integer")
        if not (isinstance(uri, str) and re.fullmatch(r"artifact:[^/\s]\S*", uri)
                and uri.rsplit("/", 1)[-1] == sha256):
            problems.append(f"{label}: uri must be artifact:<key> with a key that ends in the sha256")
        if not is_text(entry.get("media_type")):
            problems.append(f"{label}: media_type is missing")
        names.append(name)
    for name in sorted({name for name in names if is_text(name) and names.count(name) > 1}):
        problems.append(f"{name}: named by more than one entry; a revision has its own manifest")
    return problems


def custody_problems(manifest_path, entries, report):
    """Why `report` does not show the store holding every one of `entries`."""
    if not isinstance(report, dict):
        return ["the verification is not a JSON object"]
    if report.get("mode") != "store":
        return [f"the verification ran in mode {report.get('mode')!r}, not against the store: "
                "a --local run reads the checkout and shows nothing about the store"]
    rows = report.get("entries")
    if not (report.get("schema_version") == 1 and "error" not in report and "root" not in report
            and isinstance(rows, list) and is_int(report.get("entry_count"))
            and report["entry_count"] == len(rows)
            and all(isinstance(row, dict) and row.get("status") in ROW_STATUSES and "path" not in row
                    for row in rows)):
        return ["the verification is not a completed `klt artifact verify` store report"]
    failed = sum(row["status"] != "ok" for row in rows)
    problems = []
    if not (is_int(report.get("failed_count")) and report["failed_count"] == failed
            and report.get("status") == ("failed" if failed else "ok")):
        problems.append("the verification's summary disagrees with its rows")
    if report.get("manifest") != manifest_path:
        problems.append(f"the verification is of {report.get('manifest')!r}, not of {manifest_path}")
    for entry in entries:
        name = entry["name"]
        matches = [row for row in rows if row.get("name") == name]
        if not matches:
            problems.append(f"{name}: the verification has no row for it")
        elif len(matches) > 1:
            problems.append(f"{name}: the verification has {len(matches)} rows for it")
        elif matches[0]["status"] != "ok":
            problems.append(f"{name}: the store run reported `{matches[0]['status']}`")
        else:
            differing = [key for key in IDENTITY if matches[0].get(key) != entry[key]]
            extra = sorted(set(matches[0]) - set(IDENTITY) - {"status"})
            if differing or extra:
                problems.append(f"{name}: the `ok` row is of another object "
                                f"({', '.join(differing + extra)} differ)")
    if len(rows) != len(entries):
        problems.append(f"the verification has {len(rows)} rows for the manifest's {len(entries)} entries")
    return problems


def summary_problems(summary, revision, entries):
    """Why `summary` does not say what made the stored outputs of `revision`."""
    if not isinstance(summary, dict) or summary.get("schema") != SUMMARY_SCHEMA:
        return [f"the summary is not a {SUMMARY_SCHEMA} record"]
    problems = []
    if summary.get("revision") != revision:
        problems.append(f"the summary is of revision {summary.get('revision')!r}, not {revision}")
    design = summary.get("design_revision")
    if not (isinstance(design, dict) and isinstance(design.get("commit"), str)
            and COMMIT.fullmatch(design["commit"]) and is_text(design.get("netlist"))
            and isinstance(design.get("netlist_sha256"), str)
            and SHA256.fullmatch(design["netlist_sha256"])):
        problems.append("design_revision must give the commit, the routed netlist and its sha256")
    tools = summary.get("tools")
    if not (isinstance(tools, dict) and is_text(tools.get("klt")) and all(map(is_text, tools.values()))):
        problems.append("tools must pin klt and every other tool by version")
    pdk = summary.get("pdk")
    if not (isinstance(pdk, dict) and is_text(pdk.get("variant"))
            and isinstance(pdk.get("open_pdks"), str) and COMMIT.fullmatch(pdk["open_pdks"])):
        problems.append("pdk must give the variant and the full open_pdks revision")
    outputs = summary.get("outputs")
    if not isinstance(outputs, dict) or set(outputs) != {entry["name"] for entry in entries}:
        problems.append("outputs must describe exactly the manifest's entries")
    else:
        for entry in entries:
            output = outputs[entry["name"]]
            if not (isinstance(output, dict) and output.get("sha256") == entry["sha256"]
                    and is_text(output.get("producing_command"))):
                problems.append(f"{entry['name']}: the summary must give its sha256 and producing command")
    checks = summary.get("checks")
    if not (isinstance(checks, list) and checks and all(
            isinstance(check, dict) and all(is_text(check.get(key)) for key in ("name", "command", "result"))
            for check in checks)):
        problems.append("checks must list each check's name, command and result")
    return problems


def read_json(path, what):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError) as error:
        raise RecordError([f"{what} {path} is unreadable: {error}"]) from None


def load_revision(root, directory):
    """The {name: entry} of the revision recorded in `directory`, a path
    relative to `root`. Raises RecordError unless the manifest, the summary and
    the store verification all hold."""
    directory = Path(directory).as_posix()
    if not re.fullmatch(rf"{re.escape(STORE)}/[A-Za-z0-9][A-Za-z0-9._-]*", directory):
        raise RecordError([f"{directory} is not {STORE}/<revision>"])
    manifest_path = f"{directory}/{MANIFEST}"
    manifest = read_json(Path(root, manifest_path), "manifest")
    problems = manifest_problems(manifest)
    if problems:
        raise RecordError(problems)
    entries = manifest["entries"]
    problems = custody_problems(manifest_path, entries, read_json(Path(root, directory, VERIFICATION),
                                                                  "store verification"))
    problems += summary_problems(read_json(Path(root, directory, SUMMARY), "summary"),
                                 directory.rsplit("/", 1)[-1], entries)
    if problems:
        raise RecordError(problems)
    return {entry["name"]: entry for entry in entries}


def selected_revision(root):
    """The directory of the revision the block manifest selects, or None while
    the route is tracked. Naming only one of the two files is an error. A
    tree with no block manifest (a test's scratch tree) selects nothing."""
    if not Path(root, BLOCK).is_file():
        return None
    layout = read_json(Path(root, BLOCK), "block manifest").get("evidence", {}).get("2")
    keys = ("artifact_manifest", "artifact_verification")
    if not isinstance(layout, dict) or not any(key in layout for key in keys):
        return None
    manifest, verification = (layout.get(key) for key in keys)
    directory = os.path.dirname(manifest) if isinstance(manifest, str) else None
    if manifest != f"{directory}/{MANIFEST}" or verification != f"{directory}/{VERIFICATION}":
        raise RecordError([f'{BLOCK}: evidence."2" must name {STORE}/<revision>/{MANIFEST} and the '
                           f"{VERIFICATION} beside it"])
    return directory


def load(root):
    """The {name: entry} of the selected revision, or None while the route is tracked."""
    directory = selected_revision(root)
    return None if directory is None else load_revision(root, directory)


def tracked(root, names):
    """The `names` the git index of `root` holds; none outside a checkout."""
    if not names:
        return set()
    result = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--", *names],
                            capture_output=True, text=True, check=False)
    return set(filter(None, result.stdout.split("\0"))) if result.returncode == 0 else set()


def checkout_problems(root, record):
    """Why the checkout disagrees with the selected `record`: an output of the
    route in neither place, a copy with other bytes, or the bytes of a stored
    output over the limit committed after all."""
    problems = [f"{name}: neither in the checkout nor in the selected manifest"
                for name in OUTPUTS if name not in record and not Path(root, name).is_file()]
    for name, entry in record.items():
        if Path(root, name).is_file() and file_identity(Path(root, name)) != (entry["sha256"], entry["size"]):
            problems.append(f"{name}: the copy in the checkout is not the stored object {entry['sha256']}")
    large = [name for name, entry in record.items() if entry["size"] > LIMIT_BYTES]
    problems += [f"{name}: over {LIMIT_BYTES} bytes and tracked in git; its bytes belong in the store only"
                 for name in sorted(tracked(root, large))]
    return problems


def identity(root, name):
    """(sha256, size) of the route output `name`: the file's own when the
    checkout has it, else the selected revision's entry. A copy that disagrees
    with the selected revision is an error, as is a file in neither place."""
    record = load(root)
    entry = (record or {}).get(name)
    path = Path(root, name)
    if path.is_file():
        found = file_identity(path)
        if entry and found != (entry["sha256"], entry["size"]):
            raise RecordError([f"{name}: the copy in the checkout is not the stored object {entry['sha256']}"])
        return found
    if entry is None:
        raise RecordError([f"{name}: neither in the checkout nor in a selected store manifest"])
    return entry["sha256"], entry["size"]


def compare_problems(record, name, path):
    """Why the bytes at `path` are not the stored object `name`."""
    if name not in record:
        return [f"{name}: not an entry of the manifest"]
    sha256, size = file_identity(path)
    entry = record[name]
    if (sha256, size) != (entry["sha256"], entry["size"]):
        return [f"{name}: {path} is {size} bytes, sha256 {sha256}; "
                f"the manifest records {entry['size']} bytes, sha256 {entry['sha256']}"]
    return []


def read_publication(root, directory):
    return read_json(Path(root, directory, SUMMARY), "summary").get("publication")


def publication_problems(root, directory, record):
    """Why the selected stream is not published: the summary must name a
    release asset of this repository with the stream's uncompressed sha256,
    and the README must link that asset in place of the checkout path."""
    publication = read_publication(root, directory)
    if not (isinstance(publication, dict) and isinstance(publication.get("asset_url"), str)
            and ASSET_URL.fullmatch(publication["asset_url"])
            and publication.get("compression") in ("none", "gzip")):
        return [f"{directory}/{SUMMARY}: publication must name the release asset of the stream "
                "(asset_url, compression none or gzip, sha256 of the uncompressed bytes)"]
    problems = []
    if STREAM not in record or publication.get("sha256") != record[STREAM]["sha256"]:
        problems.append("publication: sha256 is not the stored stream's")
    readme = Path(root, "README.md").read_text()
    if publication["asset_url"] not in readme:
        problems.append(f"README.md does not link the published stream {publication['asset_url']}")
    if f"]({STREAM})" in readme:
        problems.append(f"README.md still links {STREAM}, which is not in the checkout")
    return problems


def asset_problems(root, directory, record, asset):
    """Why the downloaded release `asset` is not the stored stream."""
    problems = publication_problems(root, directory, record)
    if problems:
        return problems
    publication = read_publication(root, directory)
    digest, size = hashlib.sha256(), 0
    opener = gzip.open if publication["compression"] == "gzip" else open
    try:
        with opener(asset, "rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
                size += len(chunk)
    except (OSError, EOFError) as error:
        return [f"{asset}: unreadable as a {publication['compression']} asset: {error}"]
    entry = record[STREAM]
    if (digest.hexdigest(), size) != (entry["sha256"], entry["size"]):
        return [f"{asset}: {size} bytes uncompressed, sha256 {digest.hexdigest()}; the published and "
                f"stored stream is {entry['size']} bytes, sha256 {entry['sha256']}"]
    return []


def klt_pin(root):
    text = Path(root, ".github/klt-version").read_text().strip()
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", text)
    return text, tuple(map(int, match.groups())) if match else None


def adoption_problems(root):
    """Why the selected revision cannot be the route of record; nothing while
    the route is tracked. Beyond the record itself: the stream is an entry and
    the block manifest pins its digest, the checkout agrees with the record,
    the production pin is a release that grades a store-held layout, and the
    stream is published."""
    try:
        directory = selected_revision(root)
        if directory is None:
            return []
        record = load_revision(root, directory)
    except RecordError as error:
        return error.problems
    problems = checkout_problems(root, record)
    pin = json.loads(Path(root, BLOCK).read_text())["evidence"]["2"].get("content_hash")
    if STREAM not in record:
        problems.append(f"{STREAM}: not an entry of the selected manifest")
    elif pin != "sha256:" + record[STREAM]["sha256"]:
        problems.append(f'{BLOCK}: evidence."2".content_hash is not the stored stream\'s sha256')
    text, version = klt_pin(root)
    if version is None or version < MIN_GRADING_KLT:
        floor = ".".join(map(str, MIN_GRADING_KLT))
        problems.append(f".github/klt-version pins {text}, which grades a store-held layout "
                        f"`unverifiable_provenance`: pin a release from {floor} on in the same change")
    return problems + publication_problems(root, directory, record)


def main():
    parser = argparse.ArgumentParser(description="Check the record of a store-held route.")
    commands = parser.add_subparsers(dest="command", required=True)
    arguments = {"check": (), "compare": ("name", "file"), "publication": ("asset",)}
    for command, positional in arguments.items():
        sub = commands.add_parser(command)
        for argument in positional:
            sub.add_argument(argument)
        sub.add_argument("--revision", help=f"a {STORE}/<revision> directory (default: the selected one)")
    args = parser.parse_args()
    try:
        directory = args.revision.rstrip("/") if args.revision else selected_revision(ROOT)
        if directory is None:
            if args.command != "check":
                sys.exit("stored_route: no revision is selected; name one with --revision")
            print("stored_route: ok (the route is tracked; no store-held revision is selected)")
            return
        record = load_revision(ROOT, directory)
    except RecordError as error:
        problems = error.problems
    else:
        if args.command == "compare":
            problems = compare_problems(record, args.name, args.file)
        elif args.command == "publication":
            problems = asset_problems(ROOT, directory, record, args.asset)
        else:
            problems = [] if args.revision else adoption_problems(ROOT)
    if problems:
        print("stored_route: FAIL")
        for problem in problems:
            print("  -", problem)
        sys.exit(1)
    print(f"stored_route: ok ({args.command}, {directory}: {len(record)} stored outputs)")


if __name__ == "__main__":
    main()
