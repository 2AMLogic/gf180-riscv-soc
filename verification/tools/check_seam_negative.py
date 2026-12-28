#!/usr/bin/env python3
"""Run the byte-store bench with one write-mask bit broken, and verify the failure.

    python3 -I verification/tools/check_seam_negative.py

`make -C verification seam-fw-negative` runs `seam-fw-bytes` on the committed
wrappers first (the clean run has to pass), then this check. It copies
rtl/soc_sram_i.sv and rtl/soc_sram_d.sv into sim_build/, changes the D-SRAM
wrapper's copy so that byte lane 2 is write-enabled on every write, and runs the
same target on the seam with SEAM_RTL pointing at the copies. The byte-store
test has to fail at the assertion below: the `sb` to lane 0 also writes lane 2.

A missing tool, a compile error, a timeout, a crash or any other outcome is not
that failure: each is reported with the run's log and fails this check.
Stdlib only.
"""

import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

VERIFICATION = Path(__file__).resolve().parents[1]
RTL = VERIFICATION.parent / "rtl"
BUILD = VERIFICATION / "sim_build"
SCRATCH = BUILD / "seam_fw_negative"
RUN = BUILD / "seam_fw_negative_bytes_seam"
RESULTS = RUN / "results.xml"
LOG = SCRATCH / "make.log"
TIMEOUT_SECONDS = 600

MASK_BIT = "{8{wmask0[2]}}"
FAULT = "{8{1'b1}}"
EXPECTED = ("seam-fw: lanes: sb to lane 0: D-SRAM word 1 reads 0x11e233a5, "
            "expected 0x112233a5")


def plant(text: str) -> str:
    """The wrapper with lane 2 always enabled; refuses a text without that one bit."""
    if text.count(MASK_BIT) != 1:
        raise ValueError(f"expected one {MASK_BIT} in soc_sram_d.sv, found {text.count(MASK_BIT)}")
    return text.replace(MASK_BIT, FAULT)


def run_faulted() -> int:
    with LOG.open("w") as log, subprocess.Popen(
        [os.environ["SEAM_NEGATIVE_MAKE"], "--no-print-directory", "seam-fw-bytes",
         f"SEAM_RTL={SCRATCH}", "SEAM_FW_MODELS=seam", f"SEAM_FW_BUILD={SCRATCH}"],
        cwd=VERIFICATION,
        stdout=log,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    ) as run:
        try:
            return run.wait(timeout=TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            os.killpg(run.pid, signal.SIGKILL)
            raise


def check_failure(results: Path) -> None:
    """The byte-store test failed with the named assertion, and only it failed."""
    cases = {case.get("name"): case for case in ET.parse(results).findall(".//testcase")}
    if set(cases) != {"byte_and_halfword_stores", "result_block"}:
        raise ValueError(f"unexpected tests in the results: {sorted(cases)}")
    case = cases["byte_and_halfword_stores"]
    failure = case.find("failure")
    if len(case) != 1 or failure is None or failure.get("error_type") != "AssertionError":
        raise ValueError("byte_and_halfword_stores did not fail with one AssertionError")
    message = failure.get("error_msg", "").partition("\n")[0]
    if message != EXPECTED:
        raise ValueError(f"byte_and_halfword_stores failed with {message!r}, expected {EXPECTED!r}")
    if len(cases["result_block"]):
        raise ValueError("result_block did not pass")


def main() -> int:
    try:
        # A stale result or compiled simulator must not stand in for this run.
        for path in (SCRATCH, RUN):
            if path.exists():
                shutil.rmtree(path)
        SCRATCH.mkdir(parents=True)
        shutil.copy2(RTL / "soc_sram_i.sv", SCRATCH)
        (SCRATCH / "soc_sram_d.sv").write_text(plant((RTL / "soc_sram_d.sv").read_text()))
        status = run_faulted()
        if status == 0:
            raise ValueError("the faulted wrapper passed the byte-store test")
        if status != 2:  # GNU make returns 2 on a recipe error.
            raise ValueError(f"the run on the faulted wrapper exited unexpectedly ({status})")
        check_failure(RESULTS)
    except (OSError, ET.ParseError, ValueError, subprocess.TimeoutExpired) as error:
        print(f"seam-fw-negative: {error}", file=sys.stderr)
        if LOG.is_file():
            print(LOG.read_text(errors="replace"), end="", file=sys.stderr)
        return 1
    print(f"seam-fw-negative: {EXPECTED}")
    print("seam-fw-negative: the broken write-mask bit was rejected at the named assertion, as required")
    return 0


if __name__ == "__main__":
    sys.exit(main())
