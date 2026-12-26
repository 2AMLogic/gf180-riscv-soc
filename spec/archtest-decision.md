# Decision record: the architectural tests, their test-only memory and the ACT4 toolchain

**Status**: Decided, 2026-12-10
**Resolves**: the `riscv-arch-test` part of T1 item 9 of #4 (via #22)

## Decision

The architectural tests of the verification plan ([`soc.md`](soc.md), Part A,
"Firmware and verification plan") run on this repo's RTL.

**The test pin does not move.** `riscv-non-isa/riscv-arch-test` is imported
whole at `9929db1c3a84f90f808f39f21678d9cd98776147`, the commit [`soc.md`](soc.md)
names: `reuse.lock.json` `imports` names the commit's tarball and
`reuse.lock.d/riscv-arch-test-9929db1c.json`, the sha256 of every file and the
target of every symlink in the commit's tree (4610 files, 108 symlinks).
`scripts/fetch-arch-test.sh` verifies the fetched tree against it and refuses
anything unlisted.

**Stamped, unmodified, from `sky130-riscv-soc` `92cc92ea21f1e17e2dec0095e897c367c7329da3`**
(2026-12-03), each file with that `origin_commit` in `reuse.lock.json`
`stamped`. The RTL edge stays at `e0a4e18`; only these files come from the
later commit:

- `verification/tests/archtest/`: `test_archtest.py`, one cocotb test per
  selected image; `soc_top_archtest.sv`, the testbench top; `fv_request.json`,
  the `klt functional-verification` request; `selection.txt`, the generated
  list of the selected tests and of every other candidate with the reason it is
  skipped; `dut/`, the SoC's ACT4 configuration.
- `verification/tools/archtest_manifest.py`, `archtest_select.py`,
  `klt_cocotb_version.py` and `verification/tools/tests/test_archtest_manifest.py`.
- `scripts/build-archtest.sh`, `scripts/fetch-arch-test.sh` and
  `scripts/patches/act4-9929db1c-mtime.patch`.

`92cc92e` is the last origin commit that touches these files while its lock
pins `9929db1c…`. The origin has since re-pinned to `55b568d5` (`0ba980c`,
its decision record 0009); that pin and its patch are **not** taken, because
[`soc.md`](soc.md) names `9929db1c…` and changing it is a spec change.

### Why not the landing commit

The suite landed at the origin in `534a1a7` (2026-11-26). Run first, as stamped
from that commit on this repo's RTL, it reproduced the origin's own record of
that commit (`verification/records/archtest/20261126T222213Z-534a1a7` there):
131 of 132 tests pass, and `priv/Sm/Sm_mcsr_cntr-00` fails ACT4's self-check on
test case 547 (`Bad Value: 0x40001fbd`, `Expected Value: 0x0200bfb5`); its
report is in the run record, `control-landing-commit-report.json`. The cause
is not the SoC: ACT4's generator at this pin emits a `cp_mtime_write` case for
any DUT with an `mtime` address, whether or not it has the `time` CSR, and CVE2
has neither `time` nor `timeh`. The origin's disposition is its decision record
0008 (operator ruling of 2026-12-02 on `sky130-riscv-soc#221`): a one-line guard
in the generator, `scripts/patches/act4-9929db1c-mtime.patch`. The stamped
`scripts/build-archtest.sh` copies the verified import to `build/archtest/source`
and patches that copy only, and only when the lock pins `9929db1c…`; the fetched
tree in `build/archtest/upstream` stays as the manifest lists it. This repo
takes that ruling with the pin. In the origin's first patched run (its record
0008, 2026-12-03) the guard compiled out cases 546 and 547 of that one test, a
readback through `time`/`timeh` that this core can never satisfy; cases 548 to
550 (`mcycle`, `minstret`, memory-mapped `mtime` wraparound) still ran.

### How the result is read

A selected test passes when the SoC, running the image ACT4 built for it, halts
through `RVMODEL_HALT_PASS`: ACT4 is self-checking, and each image carries the
results of the Sail reference model of the same configuration (`dut/sail.json`).
That this stands in for the plan's "every selected test's signature matches the
reference" is the origin's decision record 0007, which is still **proposed**
there. The row is Part A, so it is not ratified here; the suite is recorded as
it ran.

"Selected" is what ACT4 selects for the SoC's configuration
(`dut/sky130-riscv-soc.yaml`): 132 of 7167 candidate tests. Every other
candidate is listed in `selection.txt` with the criterion it fails (an
extension the core does not implement, `MXLEN` 32 where the test needs 64, or
an experimental extension), and the build stops if that list changes.

## The test-only memory boundary

No ACT4 image fits the ratified memory: each is 31 KB to 147 KB, against 4 KB
of instruction SRAM. The suite therefore runs on a RAM that exists only in the
testbench:

- `soc_top` is elaborated with `ISRAM_AW = 17`: the instruction SRAM 512 KB
  deep at its ratified base `0x1000_0000`, a flat RAM behind the fabric that
  instruction fetch and data accesses both reach. `dut/link.ld` places the
  tests at `0x1000_4000` in it.
- That SRAM is the RTL's default two-port organization (`ISRAM_1RW = 0`), not
  the single-port one of [`row-8a-instruction-sram-decision.md`](row-8a-instruction-sram-decision.md).
  The stamped bench reads its image RAM at `u_fabric.g_isram_1rw1r.u_isram.mem`,
  a path the single-port build does not have. The data SRAM is the RTL default
  too, 8 KB; the tests write their halt code to its first word.
- Both SRAMs are the behavioural wrapper,
  `verification/models/soc_sram_i_behavioural.sv`. No macro, no seam.

The ratified build is unchanged: `ISRAM_1RW = 1`, `ISRAM_AW = DSRAM_AW = 10`,
the `gf180-sram` macro behind `rtl/soc_sram_i.sv` and `rtl/soc_sram_d.sv`
([`row-8-region-sizes-decision.md`](row-8-region-sizes-decision.md),
[`sram-instance-plan-decision.md`](sram-instance-plan-decision.md)). The suite's
result is ISA-conformance evidence for the core as the SoC wires it: through
the crossbar, with the shipped boot ROM, the UART as console and the timer as
the machine timer. It is behavioural-SRAM RTL simulation. It says nothing about
the macro or the seam, about the 4 KB regions, or about the single-port
arbitration of row 8a, and nothing in it is timing or measured.

## The toolchain

ACT4's own requirements fix the tools, and they are the origin's pins
(`scripts/setup-env.sh` at `92cc92e`), which are the fleet worker spec's
(`2AMLogic/2am`, `infra/aws/loom-worker/worker.env`). `scripts/setup-env.sh
--check-act4` checks them and nothing else; no PDK is needed:

| Tool | Pin |
| --- | --- |
| Sail, `sail_riscv_sim` (ACT4's reference model) | `0.16` |
| `riscv64-unknown-elf-gcc` (riscv-collab/riscv-gnu-toolchain, release `2026.08.27`) | `16.1.0` |
| Ruby, with the gems `udb`, `udb-gen`, `udb_helpers`, `idlc` | `3.4.11`, `0.1.17`, `0.1.16`, `0.1.4`, `0.1.8` |
| `klt` ([`../.github/klt-version`](../.github/klt-version)) | `0.10.0` |
| Icarus Verilog, cocotb (the one the selected `klt` imports) | `13.0`, `2.0.1` |
| `uv`, `jq`, `patch` | not pinned; `scripts/build-archtest.sh` needs them on `PATH` |

`reuse.lock.json` carries the first three rows in its `act4_toolchain` block,
and `--check-act4` fails when it disagrees with the script. The two sha256
values in the script (`PIN_SAIL_SHA256`, `PIN_ACT_GCC_SHA256`) are recorded
provenance of the release tarballs; no script verifies them. ACT4's Python
environment comes from its own `uv.lock`, which names CPython 3.14: `uv sync`
downloads that interpreter if it is not installed.

`PIN_ACT_GCC` is a new RISC-V GCC pin in this repo, for the test images only.
[`stamped-harness-decision.md`](stamped-harness-decision.md) is unchanged by
it: boot-ROM regeneration stays origin-only and no committed firmware image is
built with this compiler.

None of Sail, GCC 16, Ruby with the `udb` gems or `uv` is in CI. The suite's
cold starts are `local_only` in the item 9 inventory, CI's `--check` carries
their committed outcome, and what CI does run of this suite is
toolchain-free (`scripts/check.sh harness`).

## Divergence

- **`verification/GNUmakefile`** adds `archtest`, `archtest-build` and
  `archtest-negative`. The stamped `verification/Makefile` is not re-stamped:
  the origin's Makefile at the ACT4 commits also drops `xbar-1rw` and
  `boot-1rw`, which the gf180 target configuration runs
  ([`testbench-stamping-decision.md`](testbench-stamping-decision.md)).
- **`verification/tools/archtest_request.py`** (local) re-points the stamped
  request, which names the origin's flat `rtl/`: `rtl/<name>.sv` becomes
  `rtl/common/<name>.sv`, and `rtl/soc_sram_i.sv`, which is the macro seam
  here, becomes the behavioural wrapper. Nothing else in the request changes,
  and the paths stay relative to the request's directory, so `klt
  functional-verification -` reads it from there.
- **`verification/tools/check_archtest_negative.py`** (local) is the negative
  control, after `tools/check_soc_negative.py`: it holds the run to ACT4's own
  failure (`rv32i/I/I-add-00` alone, `klt` exit 3, "ACT4 self-check FAILED"),
  so a setup error, a hang or an accepted result cannot stand in for it.
- **`scripts/setup-env.sh`** (already local) gains the ACT4 pins, `--check-act4`
  and `PIN_KLT`, read from `.github/klt-version`, the one place it is written.
- **`scripts/fetch-import.sh` is no longer stamped.** It is a local variant, as
  `verification/tools/lint_rtl.sh` is
  ([`rtl-stamping-decision.md`](rtl-stamping-decision.md)): the origin's file
  at `92cc92e` plus the two download guards that the origin's `0867839` dropped.
  Without them a failed per-file download exits with `curl`'s status instead of
  the 1 the file's header promises, which fails
  `layout/tests/test-fetch-sram-views.sh`. The fetched-import path at `e0a4e18`
  has no archive form, so it cannot serve `riscv-arch-test`. The file also
  hashes with a loop instead of `hashlib.file_digest`, which Python 3.11
  introduced, because CI's `signoff` job runs `scripts/check.sh harness` on
  Python 3.10. **Amended** (2026-12-26, #254): both downloads retry a
  transient failure (a timeout, an HTTP 408, 429, 500, 502, 503 or 504) up to
  six times, with `curl`'s backoff of 1, 2, 4, 8, 16 and 32 s, so one download
  holds for at most 63 s and then fails as before. The origin's `--retry 2`
  gave up after three attempts in 3 s, which a short
  `raw.githubusercontent.com` 503 outlasted, failing the `smoke` job at
  "Fetch and convert the CVE2 core". A 404 is not retried, so a wrong pin
  still fails at once. The budget is the one `CURL` array of the file;
  `FETCH_IMPORT_RETRY_DELAY` replaces the backoff with a fixed delay, and
  only the tests set it. Both download paths are held to it by
  `test_fetch_import.py` and `test_fetch_arch_test.py` against the loopback
  HTTP upstream of `verification/tools/tests/loopback_http.py`: three 503s
  and then the pinned bytes publish the verified tree in one invocation, and
  a persistent 503 exhausts the seven attempts, exits 1 with its FAIL line,
  leaves no staging directory and leaves an earlier output tree in place.
  `verification/tools/tests/test_fetch_import.py` fails on any other
  difference from the origin's file. When the origin restores the guards and
  widens the retry, the file can be stamped again, and that job then needs
  Python 3.11 or later.

## Evidence

The run record is `verification/records/archtest/20261210T184147Z-1e776c5`: the
cold start from a fresh checkout, 132 of 132 selected tests passing with the
guard and none skipped, the negative control, and the controls that must fail.
It is RTL-level simulation: nothing in it is measured, and nothing in it is
timing.
