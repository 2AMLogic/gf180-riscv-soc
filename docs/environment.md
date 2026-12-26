# Environment pins

`scripts/setup-env.sh` pins the tools this repo's own verification uses and is
the source of truth for those only; this note quotes it. Two pins are files
instead, each the one place its value is written: the open_pdks revision in
`.github/open-pdks-revision` and the klt version in `.github/klt-version`.
The origin's RISC-V GCC pin (`PIN_RISCV_GCC`, cited by stamped
`firmware/boot/build.sh`) is deliberately not among them — boot-ROM
regeneration is origin-only here, so that pointer is unresolved by decision
(`spec/stamped-harness-decision.md`). `scripts/setup-env.sh --check` exits 1
when anything differs. The architecture tests add a second set of pins, checked
by `scripts/setup-env.sh --check-act4` alone (`spec/archtest-decision.md`); it
exits 1 when anything differs too.

| Item | Pin | Source |
|------|-----|--------|
| PDK variant | `gf180mcuD` | `spec/pdk-pin-decision.md` |
| open_pdks revision | `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` | `spec/pdk-pin-decision.md`; written in `.github/open-pdks-revision` |
| Icarus Verilog | `13.0` | origin `sky130-riscv-soc` |
| cocotb | `2.0.1` | origin `sky130-riscv-soc` |
| sv2v | `v0.0.13` | origin `sky130-riscv-soc` |

The ACT4 toolchain (`riscv-arch-test`, `make -C verification archtest`) is
pinned beside the others and checked only by `--check-act4`, which needs no PDK:

| Tool | Pin | Source |
|------|-----|--------|
| Sail, `sail_riscv_sim` | `0.16` | origin `sky130-riscv-soc`; the fleet worker spec |
| `riscv64-unknown-elf-gcc` | `16.1.0` (riscv-collab release `2026.08.27`) | origin `sky130-riscv-soc`; the fleet worker spec |
| Ruby, with the gems `udb` `0.1.17`, `udb-gen` `0.1.16`, `udb_helpers` `0.1.4`, `idlc` `0.1.8` | `3.4.11` | origin `sky130-riscv-soc`; the fleet worker spec |
| klayout-tools | `.github/klt-version` | the one place it is written |
| `uv`, `jq`, `patch` | not pinned | `scripts/build-archtest.sh` needs them |

`uv` builds ACT4's own Python environment from `riscv-arch-test`'s `uv.lock`,
which names CPython 3.14, and downloads that interpreter if it is missing. The
RISC-V GCC here is not the firmware compiler: it builds the ACT4 test images
only. On the fleet workers these tools come from the worker spec
(`2AMLogic/2am`, `infra/aws/loom-worker/`); this repo installs none of them.

The PDK is read from `$PDK_ROOT/gf180mcuD/SOURCES` (default `PDK_ROOT=~/.ciel`).
The pinned revision comes from `.github/open-pdks-revision`, which
`layout/submit_route.sh` and `layout/fleet_route.sh` read from the committed
tree as well. A missing or empty file fails the `pdk` line before the deck is
looked at, and `--check-act4` does not read it. The check refuses a tree whose
`open_pdks` line differs, including the older `c6d73a3` tree under `~/.volare`.
The script only checks; it installs and fetches nothing.

cocotb goes in a venv, not on the host. The cocotb suites also need the
converted CVE2 core (sv2v) and the `gf180-sram` behavioural macro model; both
are fetched or generated locally and never committed:

    python3 -m venv .venv && .venv/bin/pip install cocotb==2.0.1
    . .venv/bin/activate && scripts/setup-env.sh --check
    scripts/fetch-cve2.sh && scripts/convert-cve2.sh
    scripts/fetch-sram-model.sh
    make -C verification xbar periph boot soc soc-negative
    make -C verification seam

The architecture tests need the venv to hold the pinned `klt` as well, because
the suite runs through it (`verification/README.md`):

    python3 -m venv .venv && .venv/bin/pip install cocotb==2.0.1 "klayout-tools==$(cat .github/klt-version)"
    . .venv/bin/activate && scripts/setup-env.sh --check-act4
    make -C verification archtest archtest-negative

`scripts/fetch-sram-model.sh` takes the macro model from `gf180-sram` at the
commit pinned in `reuse.lock.json` and checks its sha256 against the lock;
`--check` verifies an already fetched copy without network. The full cold
start, including what each target runs, is in `verification/README.md`.

## CI

`.github/workflows/verification.yml` installs cocotb at the pinned version
(parsed from `scripts/setup-env.sh`) but Icarus Verilog from the distro
(`apt-get install iverilog`), which is **not** guaranteed to be `13.0`. The
lint job likewise installs sv2v from the release tagged `PIN_SV2V` (parsed the
same way), plus distro iverilog, and fetches and converts the CVE2 core — the
RTL lint requires it, so `soc_top.sv` is linted on every CI run. Branch
protection requires the `smoke` check. That job installs the same tools,
fetches the macro model, runs the full cocotb suites through
`scripts/check.sh suites` and then re-attests T1 item 9
(`klt signoff --attest 9 --check`). The tool-version check
(`scripts/setup-env.sh --check`) runs locally. See `spec/stamped-harness-decision.md`.

The zero-delay gate-level boot run (`scripts/check.sh gate`) has its own
workflow, `.github/workflows/gate-boot.yml`, because it needs the PDK: nightly,
on manual dispatch, and on a pull request that changes the netlist, one of its
pins or the bench. It is the one place CI installs the PDK, `gf180mcuD` at the
pinned revision fetched with `ciel` and cached by that revision, and the one
place CI pins Icarus: the distro's `iverilog` is not `13.0`, so the release
source is built and cached. It is not a required check.

The `signoff` job pins Python 3.10 (`.github/workflows/signoff.yml`), and
`scripts/check.sh harness`, which its item 10 re-attestation runs, passes on
3.10: the local `scripts/fetch-import.sh` hashes with a loop rather than the
origin's `hashlib.file_digest`, which Python 3.11 introduced.

CI has none of the ACT4 toolchain, so the architecture tests do not run there:
their two cold starts are `local_only` in the item 9 inventory, and the
`--check` re-attestation carries their committed outcome instead of running
them. What CI does run of that suite is toolchain-free, in
`scripts/check.sh harness`: the manifest tool, the local request and
negative-control tools, the archive fetcher against a `file://` fixture and
against a loopback HTTP upstream that answers 503, the `fetch-import.sh`
divergence check, and `--check-act4` against stub tools.
