#!/usr/bin/env python3
"""The ACT4 negative control: a corrupted reference result must fail its test.

    python3 -I verification/tools/check_archtest_negative.py KLT ARCHTEST_DIR PREFIX

Runs one selected test, rv32i/I/I-add-00, with one bit of its first reference
result flipped before it is loaded (ARCHTEST_PERTURB, read by the stamped bench
verification/tests/archtest/test_archtest.py), and holds the run to ACT4's own
failure: klt exits 3 (tests ran, one failed), exactly that one test ran, and it
failed with "ACT4 self-check FAILED" on its first test case, where that result
is compared. A DUT that fails that same case for its own reasons looks alike;
the suite target, not this control, is what catches it.

PREFIX.request.json is the request to run: tools/archtest_request.py wrote it
and filtered it to that one test. klt reads it on stdin from ARCHTEST_DIR,
because its paths are relative to that directory, and writes the run into
PREFIX/; klt's report goes to PREFIX.json and its own messages to
PREFIX.log.txt. ARCHTEST_DIR is verification/tests/archtest, three directories
below the repository root, and PREFIX has to be three below it too: the stamped
top reads its boot ROM image relative to klt's output directory, so from
anywhere else the SoC boots without its image and the test hangs.

Anything else fails the control, so an unrelated error cannot stand in for the
expected one: klt's exit 1 (a missing core or image, a build error, no test
executed), exit 0 (the corrupted result accepted), another test running or
failing, more than one failure, a hang (the bench reports "no halt", not ACT4's
fail halt), a self-check failure on a later test case, a report that is not
JSON, or a run past TIMEOUT_SECONDS.
"""
import json
import os
import signal
import subprocess
import sys
from pathlib import Path

TEST = "rv32i/I/I-add-00"
ACT4_FAILURE = "ACT4 self-check FAILED"
FIRST_CASE = 'RVCP: Test Info: "test: 1;'
#: One test takes seconds; a hung one only ends at the bench's own clock limit.
TIMEOUT_SECONDS = 1800


class Rejected(Exception):
    """The control failed: the run was not the expected ACT4 self-check failure."""


def run(klt, archtest_dir, request, outdir, log):
    """klt's exit status and stdout for the request, read on stdin."""
    with request.open("rb") as stdin, log.open("w") as stderr:
        run = subprocess.Popen(
            [klt, "functional-verification", "-", "-o", str(outdir), "--format", "json"],
            cwd=archtest_dir, env={**os.environ, "ARCHTEST_PERTURB": TEST},
            stdin=stdin, stdout=subprocess.PIPE, stderr=stderr, text=True,
            start_new_session=True,
        )
        try:
            stdout, _ = run.communicate(timeout=TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            os.killpg(run.pid, signal.SIGKILL)
            run.wait()
            raise Rejected(f"klt did not finish within {TIMEOUT_SECONDS} s") from None
    return run.returncode, stdout


def selected_test(request):
    """The testcase the request file filters to; Rejected when it is no request."""
    try:
        return json.loads(request.read_text()).get("testbench", {}).get("testcase")
    except (OSError, ValueError) as error:
        raise Rejected(f"{request} is not a readable JSON request ({error})") from None


def verdict(returncode, stdout):
    """The first line of the expected failure, or Rejected naming what ran instead."""
    if returncode != 3:
        raise Rejected(f"klt exited {returncode}, not 3 (3 = tests ran, one failed)")
    try:
        tests = json.loads(stdout)["tests"]
    except (ValueError, KeyError, TypeError):
        raise Rejected("klt exited 3 but printed no JSON report of its tests") from None
    failed = [test for test in tests if test.get("status") == "failed"]
    ran = [test for test in tests if test.get("status") != "skipped"]
    if len(ran) != 1 or len(failed) != 1 or failed[0].get("name") != TEST:
        raise Rejected(
            f"expected {TEST} alone to run and fail; {len(ran)} ran, "
            f"failed: {[test.get('name') for test in failed]}")
    message = failed[0].get("error_message") or ""
    if ACT4_FAILURE not in message:
        raise Rejected(
            f"{TEST} failed, but not through ACT4's self-check: "
            f"{message.splitlines()[0] if message else '(no message)'}")
    case = next((line for line in message.splitlines() if "Test Info:" in line), None)
    if case is None or FIRST_CASE not in case:
        raise Rejected(
            f"{TEST} failed ACT4's self-check, but not on its first test case, "
            f"where the corrupted reference result is compared: {case}")
    return message.splitlines()[0]


def main(argv):
    if len(argv) != 4:
        print(__doc__.split("\n\n", 1)[1].strip(), file=sys.stderr)
        return 2
    klt, archtest_dir, prefix = argv[1], Path(argv[2]).resolve(), Path(argv[3]).absolute()
    request, report, log = (Path(f"{prefix}{suffix}") for suffix in (".request.json", ".json", ".log.txt"))
    try:
        repo = archtest_dir.parents[2]
    except IndexError:
        print(f"archtest-negative: {archtest_dir} is not three directories below the repository root", file=sys.stderr)
        return 2
    try:
        outdir = prefix.resolve()
        if not outdir.is_relative_to(repo) or len(outdir.relative_to(repo).parts) != 3:
            print(f"archtest-negative: {prefix} is not three directories below the repository root {repo}", file=sys.stderr)
            return 1
        for path in (request, report, log):
            if not path.resolve().is_relative_to(repo):
                print(f"archtest-negative: {path} resolves outside the repository root {repo}", file=sys.stderr)
                return 1
        selected = selected_test(request)
        if selected != TEST:
            raise Rejected(f"{request} selects {selected!r}, not {TEST!r} alone")
        report.unlink(missing_ok=True)  # an earlier report must not stand in for this run
        code, stdout = run(klt, archtest_dir, request, outdir, log)
        report.write_text(stdout)
        print(f"archtest-negative: corrupted reference result rejected: {verdict(code, stdout)}")
    except Rejected as error:
        print(f"archtest-negative: {error}", file=sys.stderr)
        tail = log.read_text(errors="replace")[-600:] if log.is_file() else ""
        print(tail, end="", file=sys.stderr)
        return 1
    except (OSError, RuntimeError) as error:
        print(f"archtest-negative: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
