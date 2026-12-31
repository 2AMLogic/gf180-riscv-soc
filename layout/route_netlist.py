"""Select the netlist that klt place-and-route will read."""

import json
import os
import sys
from pathlib import Path


def resolve_netlist(request_path, netlist):
    """Anchor at the request directory and require an unambiguous file.

    klt checks the original spelling but hands OpenROAD the absolute path
    with '..' collapsed lexically. If a symlink makes those spellings point
    to different files, require the request to name the intended file directly.
    """
    if not isinstance(netlist, str) or not netlist:
        raise ValueError("request.netlist must be a non-empty string")
    request_dir = os.path.dirname(os.path.abspath(request_path))
    spelled = os.path.join(request_dir, netlist)
    routed = Path(os.path.abspath(spelled))
    if os.path.realpath(spelled) != os.path.realpath(routed):
        raise ValueError(f"ambiguous request.netlist {netlist!r}: '..' changes the file across a symlink; "
                         "name the intended file directly")
    if not os.path.isfile(spelled) or not routed.is_file():
        raise ValueError(f"request.netlist {netlist!r} does not name a file")
    return routed


if __name__ == "__main__":
    request_path, regenerated = map(Path, sys.argv[1:])
    try:
        request = json.loads(request_path.read_text())
        routed = resolve_netlist(request_path, request.get("netlist"))
        if routed.read_bytes() != regenerated.read_bytes():
            sys.exit(f"verify_sized: the routed netlist {routed} differs from the regenerated {regenerated}")
    except (OSError, ValueError) as exc:
        sys.exit(f"{request_path}: {exc}")
