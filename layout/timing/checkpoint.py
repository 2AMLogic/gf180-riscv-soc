"""Bind a timing probe's post-CTS checkpoint to the inputs used to create it."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path):
    return json.loads(path.read_text())


def probe_inputs(run):
    request = read_json(run / "request.json")
    paths = {macro[key] for macro in request["macros"] for key in ("lef", "gds")
             if macro.get(key)}
    return {"request_sha256": sha256(run / "request.json"),
            "netlist_sha256": sha256(run / request["netlist"]),
            "physical_views": {path: sha256(run / path) for path in sorted(paths)}}


def check_response(response, netlist_digest):
    if response["status"] != "ok" or response["stage_reached"] != "cts":
        raise ValueError("place-and-route did not complete CTS")
    source = response["provenance"]["input"]
    if source["role"] != "netlist" or source["content_hash"] != f"sha256:{netlist_digest}":
        raise ValueError("netlist digest differs from the place-and-route response")


def create_probe(run, command):
    inputs = probe_inputs(run)
    with (run / "response.json").open("w") as response:
        subprocess.run(command, stdout=response, check=True)
    if probe_inputs(run) != inputs:
        raise ValueError("probe inputs changed during place-and-route")
    check_response(read_json(run / "response.json"), inputs["netlist_sha256"])
    inputs.update(checkpoint_sha256=sha256(run / "out/soc_top_cts.odb"),
                  response_sha256=sha256(run / "response.json"))
    (run / "checkpoint.json").write_text(json.dumps(inputs, indent=2) + "\n")


def verified_checkpoint(run, request, response, placed):
    """Verify the probe-time evidence before using the request or timing the ODB."""
    manifest = run / "checkpoint.json"
    if not manifest.is_file():
        raise ValueError("missing checkpoint.json; run layout/timing/probe.sh with a new name")
    proof = read_json(manifest)
    netlist_digest = sha256(run / request["netlist"])
    check_response(response, netlist_digest)
    for field, path in (("request_sha256", "request.json"), ("response_sha256", "response.json"),
                        ("checkpoint_sha256", "out/soc_top_cts.odb")):
        if sha256(run / path) != proof[field]:
            raise ValueError(f"{path} digest differs from the probe's checkpoint record")
    if netlist_digest != proof["netlist_sha256"]:
        raise ValueError("netlist digest differs from the probe's checkpoint record")

    # The request supplies one LEF per instance and one shared GDS for this cell.
    for view in placed["files"]:
        kind = Path(view["dest"]).suffix[1:]
        paths = {macro.get(kind) for macro in request["macros"]}
        if kind == "lef" and None in paths:
            raise ValueError("missing SRAM LEF in the checkpoint request")
        paths.discard(None)
        if not paths or any(proof["physical_views"].get(p) != view["sha256"] for p in paths):
            raise ValueError(f"checkpoint inputs do not match the locked SRAM {kind.upper()}")
    return proof


if __name__ == "__main__":
    try:
        create_probe(Path(sys.argv[1]), sys.argv[2:])
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"probe: {error}")
