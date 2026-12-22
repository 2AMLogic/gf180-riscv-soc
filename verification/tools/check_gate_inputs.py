#!/usr/bin/env python3
"""Check the three inputs of the gate-level boot run against their pins.

    python3 -I verification/tools/check_gate_inputs.py [--netlist PATH]
        [--netlist-sha256 SHA] [--pdk-root DIR] [--cell-model PATH]...
        [--macro-model PATH] [--json FILE]

The run (make -C verification soc-gate-gf180) compiles synth/soc_top_synth.v
with the gf180mcu_fd_sc_mcu7t5v0 Verilog cell models of the pinned PDK and the
pinned sram_256x32 functional model. Each is pinned somewhere else in the repo,
and this tool refuses the run, naming the reason, when any is not the pinned
one:

  netlist      sha256 against manifests/item1-inventory.json
               (derived[0].recorded.derived_sha256), unless --netlist-sha256
               names the expected digest of a copy (the negative control)
  cell models  $PDK_ROOT/gf180mcuD/SOURCES, open_pdks line against
               .github/open-pdks-revision, and the sha256 of both files,
               primitives.v and gf180mcu_fd_sc_mcu7t5v0.v, against
               verification/tools/gate_cell_model_pins.json (the digests of
               that revision's files; SOURCES alone does not vouch for them)
  macro model  sha256 against reuse.lock.json (the 2AMLogic/gf180-sram import)

Every check is applied to the exact file passed to the simulation -- the
caller names each path, and the tool hashes that path -- and the output
carries the path and sha256 of each. On success one line per input goes to
stdout and, with --json, the same facts go to FILE as one JSON object. On any
mismatch the reason goes to stderr and the exit status is 1: a missing PDK or
model is reported as that, never as a pass. Stdlib only.
"""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PDK_VARIANT = "gf180mcuD"  # scripts/setup-env.sh PIN_PDK_VARIANT
LIBRARY = "gf180mcu_fd_sc_mcu7t5v0"
CELL_FILES = ("primitives.v", "gf180mcu_fd_sc_mcu7t5v0.v")


class Refused(Exception):
    """An input is not the pinned one; str() is the reason."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def pinned_netlist_sha256(repo: Path) -> str:
    inventory = repo / "manifests" / "item1-inventory.json"
    try:
        derived = json.loads(inventory.read_text())["derived"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise Refused(f"{inventory}: could not read the netlist digest ({e})") from e
    for entry in derived:
        if entry.get("path") == "synth/soc_top_synth.v":
            digest = entry.get("recorded", {}).get("derived_sha256")
            if isinstance(digest, str) and digest:
                return digest
    raise Refused(f"{inventory}: no derived_sha256 for synth/soc_top_synth.v")


def check_netlist(path: Path, expected: str | None, repo: Path) -> dict:
    """The netlist against `expected`, or against the inventory pin when None."""
    if expected is None:
        expected = pinned_netlist_sha256(repo)
    if not path.is_file():
        raise Refused(f"netlist missing: {path}")
    got = sha256_file(path)
    if got != expected:
        raise Refused(
            f"netlist {path}: sha256 {got}, pinned {expected}; "
            "the run needs the committed synth/soc_top_synth.v "
            "(regenerating it is synth/regen.sh, out of band for this run)"
        )
    return {"path": str(path), "sha256": got, "pinned_sha256": expected}


def open_pdks_revision(pdk_root: Path) -> str:
    sources = pdk_root / PDK_VARIANT / "SOURCES"
    if not sources.is_file():
        raise Refused(
            f"PDK not found: no {sources} (PDK_ROOT={pdk_root}); the run needs "
            f"{PDK_VARIANT} at the revision in .github/open-pdks-revision"
        )
    for line in sources.read_text().splitlines():
        fields = line.split()
        if fields and fields[0] == "open_pdks":
            return fields[1] if len(fields) > 1 else ""
    raise Refused(f"{sources}: no open_pdks line")


def pinned_cell_sha256(repo: Path, revision: str) -> dict:
    """The trusted digest of each cell model file at open_pdks `revision`."""
    pins_path = repo / "verification" / "tools" / "gate_cell_model_pins.json"
    try:
        pins = json.loads(pins_path.read_text())
        pins_revision = pins["open_pdks_revision"]
        digests = {name: pins["sha256"][name] for name in CELL_FILES}
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise Refused(f"{pins_path}: could not read the cell model digests ({e})") from e
    if pins_revision != revision:
        raise Refused(
            f"{pins_path}: digests are for open_pdks {pins_revision}, "
            f"pinned {revision} (.github/open-pdks-revision)"
        )
    return digests


def check_cell_models(pdk_root: Path, pinned_revision: str, paths: list[Path], repo: Path) -> dict:
    revision = open_pdks_revision(pdk_root)
    if revision != pinned_revision:
        raise Refused(
            f"PDK {pdk_root / PDK_VARIANT}: open_pdks {revision or 'unknown'}, "
            f"pinned {pinned_revision} (.github/open-pdks-revision)"
        )
    # The run needs both: the primitives the flops are built from, and the cells.
    names = sorted(p.name for p in paths)
    if names != sorted(CELL_FILES):
        raise Refused(
            f"cell models are {names}, not both of {list(CELL_FILES)} "
            f"({LIBRARY} Verilog of {PDK_VARIANT})"
        )
    digests = pinned_cell_sha256(repo, revision)
    files = {}
    refusals = []
    for path in paths:
        if not path.is_file():
            raise Refused(
                f"cell model missing: {path} ({LIBRARY} Verilog of {PDK_VARIANT} at {revision})"
            )
        got = sha256_file(path)
        if got != digests[path.name]:
            refusals.append(
                f"cell model {path}: sha256 {got}, pinned {digests[path.name]} "
                f"(open_pdks {revision}, verification/tools/gate_cell_model_pins.json)"
            )
        files[path.name] = {"path": str(path), "sha256": got, "pinned_sha256": digests[path.name]}
    if refusals:
        raise Refused("\n".join(refusals))
    return {
        "pdk_root": str(pdk_root),
        "variant": PDK_VARIANT,
        "library": LIBRARY,
        "open_pdks_revision": revision,
        "files": files,
    }


def check_macro_model(path: Path, repo: Path) -> dict:
    lock_path = repo / "reuse.lock.json"
    try:
        lock = json.loads(lock_path.read_text())
        edge = next(e["commit"] for e in lock["edges"] if e["name"] == "gf180-sram")
        imp = next(i for i in lock["imports"] if i["from"] == "2AMLogic/gf180-sram")
        entry = next(f for f in imp["files"] if f["upstream"] == "views/sram_256x32.v")
    except (OSError, ValueError, KeyError, StopIteration, TypeError) as e:
        raise Refused(f"{lock_path}: could not read the macro model pin ({e})") from e
    if imp["commit"] != edge:
        raise Refused(
            f"{lock_path}: the SRAM model import is pinned at {imp['commit']}, "
            f"the gf180-sram edge at {edge}"
        )
    if not path.is_file():
        raise Refused(
            f"macro model missing: {path}; run scripts/fetch-sram-model.sh to fetch "
            "it at the gf180-sram commit pinned in reuse.lock.json"
        )
    got = sha256_file(path)
    if got != entry["sha256"]:
        raise Refused(
            f"macro model {path}: sha256 {got}, reuse.lock.json says {entry['sha256']}; "
            "run scripts/fetch-sram-model.sh"
        )
    return {
        "path": str(path),
        "sha256": got,
        "gf180_sram_commit": edge,
        "pin": "reuse.lock.json",
    }


def check_all(repo: Path, netlist: Path, netlist_sha256: str | None, pdk_root: Path,
              cell_models: list[Path], macro_model: Path) -> dict:
    revision_pin = repo / ".github" / "open-pdks-revision"
    if not revision_pin.is_file() or not revision_pin.read_text().strip():
        raise Refused(f"{revision_pin} is missing or empty; it holds the open_pdks revision of {PDK_VARIANT}")
    # Every input is checked, so one message names everything that is off.
    refusals = []
    results = {}
    for name, check, args in (
        ("netlist", check_netlist, (netlist, netlist_sha256, repo)),
        ("cell_models", check_cell_models, (pdk_root, revision_pin.read_text().strip(), cell_models, repo)),
        ("macro_model", check_macro_model, (macro_model, repo)),
    ):
        try:
            results[name] = check(*args)
        except Refused as e:
            refusals.append(str(e))
    if refusals:
        raise Refused("\n".join(refusals))
    return results


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--repo", type=Path, default=REPO)
    parser.add_argument("--netlist", type=Path, default=None)
    parser.add_argument("--netlist-sha256", default=None,
                        help="expected digest of --netlist (default: the inventory pin)")
    parser.add_argument("--pdk-root", type=Path, default=None)
    parser.add_argument("--cell-model", type=Path, action="append", default=None, dest="cell_models",
                        help="a cell model file the simulation compiles (default: both of the PDK's)")
    parser.add_argument("--macro-model", type=Path, default=None)
    parser.add_argument("--json", type=Path, default=None, help="also write the facts to this file")
    args = parser.parse_args(argv)
    # Recorded as passed: absolute, but with symbolic links left in place, so
    # each path reads the same here as on the simulator's command line.
    repo = args.repo.resolve()
    netlist = Path(os.path.abspath(args.netlist or repo / "synth" / "soc_top_synth.v"))
    pdk_root = Path(os.path.abspath(args.pdk_root or os.environ.get("PDK_ROOT") or Path.home() / ".ciel"))
    verilog = pdk_root / PDK_VARIANT / "libs.ref" / LIBRARY / "verilog"
    cell_models = [Path(os.path.abspath(p)) for p in (args.cell_models or [verilog / n for n in CELL_FILES])]
    macro_model = Path(os.path.abspath(args.macro_model or repo / "build" / "sram-model" / "sram_256x32.v"))
    try:
        results = check_all(repo, netlist, args.netlist_sha256, pdk_root, cell_models, macro_model)
    except Refused as e:
        print(f"soc-gate-gf180: input refused:\n{e}", file=sys.stderr)
        return 1
    print(f"ok    netlist     {results['netlist']['sha256']}  {netlist}")
    for facts in results["cell_models"]["files"].values():
        print(f"ok    cell model  {facts['sha256']}  {facts['path']}")
    print(f"ok    PDK         {PDK_VARIANT} open_pdks {results['cell_models']['open_pdks_revision']}  {pdk_root}")
    print(f"ok    macro model {results['macro_model']['sha256']}  {macro_model}")
    if args.json is not None:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(results, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
