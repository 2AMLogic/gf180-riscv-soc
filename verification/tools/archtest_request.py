#!/usr/bin/env python3
"""Print the stamped ACT4 request with its sources re-pointed at this repo.

    python3 -I verification/tools/archtest_request.py REQUEST.json [--rtl DIR] [--cve2 FILE] [--testcase NAME]

verification/tests/archtest/fv_request.json is stamped, so it names the origin's
sources: the RTL flat under rtl/, and rtl/soc_sram_i.sv as the behavioural SRAM
wrapper. Neither is where this repo keeps them. The stamped RTL is under
rtl/common/, rtl/soc_sram_i.sv is here the gf180 macro seam, and the behavioural
wrapper the bench loads its images through is
verification/models/soc_sram_i_behavioural.sv. The request is not edited
(spec/archtest-decision.md): this tool rewrites the path of each source that
moved and changes nothing else.

    ../../../rtl/<name>.sv      -> ../../../rtl/common/<name>.sv
    ../../../rtl/soc_sram_i.sv  -> ../../../verification/models/soc_sram_i_behavioural.sv

Paths stay relative to the request's own directory, verification/tests/archtest,
so the result is piped to `klt functional-verification -` from there: a request
read on stdin resolves its paths against the working directory. Every source
must exist beside the request; one that does not is exit 1.

`--cve2 FILE` selects the converted CVE2 core in place of the stamped default.
`--testcase NAME` sets `testbench.testcase`, cocotb's testcase filter, so one
test runs alone (the negative control does that).
"""
import argparse
import json
import os
import sys
from pathlib import Path

ORIGIN_RTL = "../../../rtl/"
MACRO_SEAM = ORIGIN_RTL + "soc_sram_i.sv"
BEHAVIOURAL = "../../../verification/models/soc_sram_i_behavioural.sv"
STAMPED_CVE2 = "../../../build/cve2/cve2_top.v"


def re_point(request_path, testcase=None, rtl=None, cve2=None):
    """The request at request_path as an object, its sources re-pointed."""
    here = Path(request_path).resolve().parent
    rtl_dir = Path(rtl).resolve() if rtl is not None else (here / ORIGIN_RTL / "common")
    request = json.loads(Path(request_path).read_text())
    sources = []
    for source in request["sources"]:
        if source == MACRO_SEAM:
            source = BEHAVIOURAL
        elif source.startswith(ORIGIN_RTL):
            source = os.path.relpath(rtl_dir / source[len(ORIGIN_RTL):], here)
        elif source == STAMPED_CVE2 and cve2 is not None:
            source = os.path.relpath(Path(cve2).resolve(), here)
        if not (here / source).is_file():
            sys.exit(f"{request_path}: {source}: not found beside the request")
        sources.append(source)
    request["sources"] = sources
    if testcase is not None:
        request["testbench"]["testcase"] = testcase
    return request


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Print the stamped ACT4 request with its sources re-pointed at this repo.")
    parser.add_argument("request", help="the stamped fv_request.json")
    parser.add_argument("--rtl", help="SoC RTL directory (default: the checkout's rtl/common)")
    parser.add_argument("--cve2", help="converted CVE2 Verilog file (default: the stamped path)")
    parser.add_argument("--testcase", default=None,
                        help="run this one test alone (cocotb's testcase filter)")
    options = parser.parse_args(argv)
    if options.testcase == "":
        parser.error("--testcase must name a test")
    print(json.dumps(re_point(options.request, options.testcase, options.rtl, options.cve2), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
