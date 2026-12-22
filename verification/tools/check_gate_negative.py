#!/usr/bin/env python3
"""Run the boot bench on a scratch copy of the netlist with one cell changed, and verify the failure.

    python3 -I verification/tools/check_gate_negative.py

`make -C verification soc-gate-gf180-negative` runs `soc-gate-gf180` on the
committed netlist first (the clean run has to pass), then this check. It
copies synth/soc_top_synth.v into sim_build/, changes one cell in the copy,
and runs the faulted target on the copy with the same bench and assertions, the PDK
and macro-model checks unchanged, with the copy's digest standing in for the
inventory pin (GATE_NETLIST and GATE_NETLIST_SHA256). The copy has to fail
every test at the named assertion below.

The planted fault is in `module cve2_clock_gate`, the one `icgtp_2` of the
netlist: its E is wired to `scan_cg_en_i` instead of `en_i`. `scan_cg_en_i`
is the core's test enable, which `soc_top` ties low, so the cell's latch never
opens and the core clock never runs: the firmware writes nothing.

A refused input, a missing tool, a compile error, a crash or any other outcome
is not that failure: each is reported with the run's log and fails this check.
Stdlib only.
"""

import difflib
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

VERIFICATION = Path(__file__).resolve().parents[1]
NETLIST = VERIFICATION.parent / "synth" / "soc_top_synth.v"
INVENTORY = VERIFICATION.parent / "manifests" / "item1-inventory.json"
SCRATCH = VERIFICATION / "sim_build" / "soc_gate_gf180_negative"
COPY = SCRATCH / "soc_top_synth_faulted.v"
DIFF = SCRATCH / "planted-fault.diff.txt"
RESULTS = SCRATCH / "results.xml"
LOG = SCRATCH / "make.log"
TIMEOUT_SECONDS = 1800

FAULT = ("module cve2_clock_gate: the icgtp_2's E is wired to scan_cg_en_i, the core's "
         "test enable (tied low in soc_top), instead of en_i, so the gate never opens")

# What the faulted copy has to fail with, test by test (cocotb's results.xml
# carries one testcase per test; a failure's error_msg is the AssertionError).
EXPECTED = {
    "boot_result_block_matches_rtl_boot_test":
        "gate-boot: wait: D-SRAM word resume (index 6) never became 0xd00dfeed in 3000 cycles; last 0x0",
    "core_clock_stops_and_restarts_through_the_icgtp_2":
        "gate-boot: gate: the core clock did not restart within 3000 clk_i cycles",
    "reset_mid_run_preserves_boot_count":
        "gate-boot: wait: boot count never became 1 in 3000 cycles; last 0",
}

GATE_MODULE = re.compile(r"^module cve2_clock_gate\(.*?^endmodule", re.M | re.S)
ICG_INSTANCE = re.compile(r"^  gf180mcu_fd_sc_mcu7t5v0__icgtp_2 u_icg \(\n(?:    \.\w+\([^()\n]*\),?\n)+  \);", re.M)
E_PIN = "    .E(en_i),\n"


def plant(text: str) -> str:
    """The netlist with the one cell changed; refuses a text it cannot find the cell in."""
    modules = GATE_MODULE.findall(text)
    if len(modules) != 1:
        raise ValueError(f"expected one module cve2_clock_gate in the netlist, found {len(modules)}")
    instances = ICG_INSTANCE.findall(modules[0])
    if len(instances) != 1:
        raise ValueError(f"expected one icgtp_2 instance in module cve2_clock_gate, found {len(instances)}")
    instance = instances[0]
    if instance.count(E_PIN) != 1 or instance.count(".TE(scan_cg_en_i)") != 1:
        raise ValueError("the icgtp_2 instance does not read .E(en_i) and .TE(scan_cg_en_i)")
    faulted = instance.replace(E_PIN, "    .E(scan_cg_en_i),\n")
    return text.replace(modules[0], modules[0].replace(instance, faulted), 1)


def pinned_digest() -> str:
    derived = json.loads(INVENTORY.read_text())["derived"]
    return next(d["recorded"]["derived_sha256"] for d in derived if d["path"] == "synth/soc_top_synth.v")


def run_faulted(digest: str) -> int:
    SCRATCH.mkdir(parents=True, exist_ok=True)
    RESULTS.unlink(missing_ok=True)
    with LOG.open("w") as log, subprocess.Popen(
        [os.environ["SOC_GATE_NEGATIVE_MAKE"], "--no-print-directory",
         "_soc-gate-gf180-faulted",
         f"GATE_NETLIST={COPY}", f"GATE_NETLIST_SHA256={digest}", f"GATE_SIM_BUILD={SCRATCH}"],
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


def check_failure(results: Path) -> dict:
    """Every test failed with one AssertionError, each the one EXPECTED names."""
    got = {}
    for case in ET.parse(results).findall(".//testcase"):
        name = case.get("name")
        failures = case.findall("failure")
        if case.get("classname") != "test_boot_gate" or name not in EXPECTED:
            raise ValueError(f"unexpected testcase {case.get('classname')}.{name} in the results")
        if len(case) != 1 or len(failures) != 1 or failures[0].get("error_type") != "AssertionError":
            raise ValueError(f"{name} did not fail with one AssertionError")
        got[name] = failures[0].get("error_msg", "").partition("\n")[0]
    if got != EXPECTED:
        for name in EXPECTED:
            if got.get(name) != EXPECTED[name]:
                raise ValueError(f"{name} failed with {got.get(name)!r}, expected {EXPECTED[name]!r}")
        raise ValueError(f"tests in the results: {sorted(got)}")
    return got


def main() -> int:
    try:
        clean = NETLIST.read_text()
        if hashlib.sha256(clean.encode()).hexdigest() != pinned_digest():
            raise ValueError(f"{NETLIST} is not the committed netlist of {INVENTORY.name}; the clean target refused it")
        faulted = plant(clean)
        SCRATCH.mkdir(parents=True, exist_ok=True)
        COPY.write_text(faulted)
        DIFF.write_text("".join(difflib.unified_diff(
            clean.splitlines(True), faulted.splitlines(True),
            "a/synth/soc_top_synth.v", "b/sim_build/soc_gate_gf180_negative/soc_top_synth_faulted.v")))
        digest = hashlib.sha256(faulted.encode()).hexdigest()
        status = run_faulted(digest)
        if status == 0:
            raise ValueError("the faulted netlist passed the boot test")
        if status != 2:  # GNU make returns 2 on a recipe error.
            raise ValueError(f"the run on the faulted netlist exited unexpectedly ({status})")
        got = check_failure(RESULTS)
    except (OSError, ET.ParseError, ValueError, KeyError, StopIteration, subprocess.TimeoutExpired) as error:
        print(f"soc-gate-gf180-negative: {error}", file=sys.stderr)
        if LOG.is_file():
            print(LOG.read_text(errors="replace"), end="", file=sys.stderr)
        return 1
    print(DIFF.read_text(), end="")
    for name, message in got.items():
        print(f"soc-gate-gf180-negative: {name}: {message}")
    print(f"soc-gate-gf180-negative: the faulted netlist ({digest}) failed at the named assertions, as required")
    return 0


if __name__ == "__main__":
    sys.exit(main())
