"""Run the stamped banner test and verify the expected negative-control failure."""

import os
import signal
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

VERIFICATION = Path(__file__).resolve().parents[1]
BUILD = VERIFICATION / "sim_build"
RESULTS = BUILD / "soc-negative.xml"
LOG = BUILD / "soc-negative.log"
GOLDEN = VERIFICATION.parent / "firmware/soc/banner.golden"
TIMEOUT_SECONDS = 120


def run_banner():
    BUILD.mkdir(parents=True, exist_ok=True)
    RESULTS.unlink(missing_ok=True)
    with LOG.open("w") as log, subprocess.Popen(
        [os.environ["SOC_NEGATIVE_MAKE"], "--no-print-directory", "soc-banner",
         f"COCOTB_RESULTS_FILE={RESULTS}"],
        cwd=VERIFICATION,
        env={**os.environ, "SOC_PERTURB": "1"},
        stdout=log,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    ) as banner:
        try:
            return banner.wait(timeout=TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            os.killpg(banner.pid, signal.SIGKILL)
            raise


def check_failure():
    # Match the stamped bench's first-byte perturbation and assertion message.
    golden = GOLDEN.read_bytes()
    if not golden:
        raise ValueError("banner golden is empty")
    perturbed = bytes([golden[0] ^ 1]) + golden[1:]
    expected = f"transcript {golden!r} != golden {perturbed!r}"
    cases = ET.parse(RESULTS).findall(".//testcase")
    if len(cases) != 1 or (
        cases[0].get("classname"), cases[0].get("name")
    ) != ("test_banner", "banner_matches_golden"):
        raise ValueError("expected one result from test_banner.banner_matches_golden")
    case = cases[0]
    failure = case.find("failure")
    if (
        len(case) != 1
        or failure is None
        or failure.get("error_type") != "AssertionError"
        or failure.get("error_msg", "").partition("\n")[0] != expected
    ):
        raise ValueError("banner did not fail with the expected perturbed transcript mismatch")
    return expected


def main():
    try:
        status = run_banner()
        if status == 0:
            raise ValueError("the perturbed transcript was accepted")
        if status != 2:  # GNU make returns 2 on a recipe error.
            raise ValueError(f"banner make exited unexpectedly ({status})")
        print(check_failure())
    except (OSError, ET.ParseError, ValueError, subprocess.TimeoutExpired) as error:
        print(f"soc-negative: {error}", file=sys.stderr)
        if LOG.is_file():
            print(LOG.read_text(errors="replace"), end="", file=sys.stderr)
        return 1
    print("soc-negative: perturbed transcript rejected, as required")
    return 0


if __name__ == "__main__":
    sys.exit(main())
