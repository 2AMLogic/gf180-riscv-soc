# archtest: riscv-arch-test (ACT4) on the SoC (simulation)

The first RTL-level run of the stamped `riscv-arch-test` suite on this repo's
RTL, for T1 item 9 (#22), at `1e776c5`. **Simulation evidence only: it says
nothing about timing, and nothing here is measured.**

The run is the cold start of `verification/README.md`, from a fresh checkout:
no `build/`, no `verification/sim_build/`.

| Run | Result |
| --- | --- |
| `scripts/setup-env.sh --check-act4` | every ACT4 pin matches (`setup-env-check.log.txt`) |
| `make -C verification archtest ARCHTEST_REPORT=report.json` (klt 0.10.0, Icarus 13.0, cocotb 2.0.1) | **132 of 132 passed, 0 failed, 0 skipped** (`report.json`, `results_icarus.xml`, `test_icarus.log.txt`) |
| `make -C verification archtest-negative` | the corrupted reference result is rejected (`archtest-negative.json`, `negative-results_icarus.xml`, `negative-test_icarus.log.txt`) |

## What ran

`riscv-arch-test` at `9929db1c…`, the commit `spec/soc.md` names, fetched
whole and verified file by file against
`reuse.lock.d/riscv-arch-test-9929db1c.json`: 4610 files and 108 symlinks,
nothing unlisted (`make.log.txt`). ACT4 selects 132 tests for the SoC's
configuration (`verification/tests/archtest/selection.txt`; every other of the
7167 candidate tests is listed there with the reason it is rejected). Each is
one cocotb test in `verification/tests/archtest/test_archtest.py`: the image is
loaded into the testbench-only RAM, the SoC comes out of reset through a boot
ROM that jumps to the test's entry point, and ACT4's own self-check decides.
Every image's reference results were produced by the Sail model of the same
configuration (`dut/sail.json`) when `scripts/build-archtest.sh` built it.
`manifest.json` lists the 132 images the bench loaded, with the sha256 of each
image and of its ELF.

| Suite | Selected | Passed | Failed |
| --- | ---: | ---: | ---: |
| `priv/ExceptionsSm` | 4 | 4 | 0 |
| `priv/ExceptionsZc` | 1 | 1 | 0 |
| `priv/InterruptsSm` | 7 | 7 | 0 |
| `priv/Sm` | 27 | 27 | 0 |
| `rv32i/I` | 39 | 39 | 0 |
| `rv32i/M` | 8 | 8 | 0 |
| `rv32i/Misalign` | 9 | 9 | 0 |
| `rv32i/Zca` | 26 | 26 | 0 |
| `rv32i/Zicsr` | 6 | 6 | 0 |
| `rv32i/Zifencei` | 1 | 1 | 0 |
| `rv32i/Zmmul` | 4 | 4 | 0 |

26.2 ms of simulated time in 349 s of wall time; the longest test is
`priv/Sm/Sm_csr_ro-00` at 2.45 ms (about 122 000 clocks), so the bench's
50 million clock hang limit is some 400 times the longest test.
`test_icarus.log.txt` holds the console transcript of every test, decoded from
the SoC's UART: 132 read `RVCP-SUMMARY: TEST PASSED`, none `TEST FAILED`. The
cold start took 12.5 minutes in all: 9.7 for `archtest`, most of it the build,
and 2.8 for `archtest-negative`, which builds again.

## The memory the tests ran on

No ACT4 image fits the ratified memory (each is 31 KB to 147 KB, against 4 KB
of instruction SRAM), so the suite runs on a RAM that exists only in the
testbench: the instruction SRAM elaborated 512 KB deep (`ISRAM_AW = 17`) as the
RTL's default two-port memory (`ISRAM_1RW = 0`), with the behavioural wrapper
for both SRAMs and the data SRAM at its default 8 KB. The ratified build is
unchanged, and so is the RTL. What is decided about this, and why, is in
`spec/archtest-decision.md`.

## Controls

Each control is a run that must fail, or a control that must refuse.

| Control | How | Result |
| --- | --- | --- |
| Generator without the guard | the same bench and request, stamped from the origin's landing commit `534a1a7`, so without the one-line generator patch of the origin's decision record 0008; run on this repo's RTL before anything of this landed (`control-landing-commit-report.json`) | 131 of 132: `priv/Sm/Sm_mcsr_cntr-00` fails its self-check on test case 547, `csrrs x6, timeh`, a CSR CVE2 does not have; klt exit 3 |
| Broken DUT | `rv32i/I/I-add-00` alone, with a copy of `rtl/common/obi_xbar.sv` whose data read from the instruction SRAM has bit 0 flipped (`control-broken-dut.diff.txt`) | ACT4 self-check FAILED; klt exit 3 (`control-broken-dut.json`) |
| Corrupted image | `archtest-negative` with one byte of the `I-add-00` image changed; the image was put back and its sha256 checked against the manifest | refused: `klt exited 1, not 3` (`control-corrupted-image.log.txt`) |
| Missing core | `archtest-negative` with `build/cve2/cve2_top.v` moved aside after the request was written | refused: `klt exited 1, not 3` (`control-missing-core.log.txt`) |

The first control ran with the same RTL and the same request as the recorded
run: `report.json` and `control-landing-commit-report.json` carry the same
request digest and the same source digest. Only the generator differs, which is
what makes the failing test a defect of the generator at this pin and not of
the SoC. The failing test is recorded as failed there, not dropped.

In the broken-DUT control the console text is itself garbled, because the
strings the test prints cross the same path: `Tdstc\`se rign\`turd caoary!mislatci!`
is "Test case signature canary mismatch!" with bit 0 of every character
flipped.

The negative control passes only on the expected failure. `rv32i/I/I-add-00`
runs alone, with one bit of its first reference result flipped before it is
loaded, and fails ACT4's self-check on its first test case (`test: 1`), with
`Bad Value: 0x3d120729` against `Expected Value: 0x3d120728`. The other 131
tests are listed as skipped by the filter.

## Limits of this record

- **It is not macro, seam, region-size or arbitration evidence.** The suite
  ran on the behavioural wrapper, with a 512 KB two-port instruction SRAM that
  the physical build does not have. It shows that the core behaves as the SoC
  wires it: through the crossbar, with the shipped boot ROM, the UART as the
  console and the timer as the machine timer.
- **Pass or fail is ACT4's self-check halt**, not a signature compare against a
  stored reference. That this stands in for the verification plan's wording is
  the origin's decision record 0007, which is still proposed there.
- **Tests ACT4 does not select never ran.** Their reasons are in
  `selection.txt`: an extension the core does not implement, `MXLEN` 32 where
  the test needs 64, or an experimental extension.
- **Two cases of one selected test are compiled out** by the generator guard:
  the two `cp_mtime_write` cases of `priv/Sm/Sm_mcsr_cntr-00` (546 and 547 in
  the origin's numbering), which write `mtime` through memory and read it back
  through `time` and `timeh`. CVE2 has neither CSR. In the generated assembly
  (`build/archtest/source/tests/priv/Sm/Sm_mcsr_cntr-00.S`, not committed) the
  guard closes before `cp_mcycle_wraparound` and `cp_minstret_wraparound`, which
  run.
- Nothing here bears on timing, and the macro model is not involved.

## Provenance

`provenance.json` names the commit, the tool versions, the commands and the
digests: of the `riscv-arch-test` manifest, of the generator as fetched and as
patched in the build copy, of the converted core and of every file here. The
report records its own request digest and source digest, and klt's own hashes
of `results_icarus.xml`, `test_icarus.log.txt` and `build_icarus.log.txt`.
Those three files, and every log here, carry `<worktree>` and `<home>` in place
of this machine's paths, so their hashes here differ from the report's.

Re-run from the repository root at this commit with the ACT4 toolchain
(`scripts/setup-env.sh --check-act4`): `make -C verification archtest
ARCHTEST_REPORT=report.json`, then `make -C verification archtest-negative`.
