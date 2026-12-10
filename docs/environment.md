# Environment pins

`scripts/setup-env.sh` pins the tools this repo's own verification uses and is
the source of truth for those only; this note quotes it. The origin's RISC-V
GCC pin (`PIN_RISCV_GCC`, cited by stamped `firmware/boot/build.sh`) is
deliberately not among them — boot-ROM regeneration is origin-only here, so
that pointer is unresolved by decision (`spec/stamped-harness-decision.md`).
`scripts/setup-env.sh --check` exits 1 when anything differs.

| Item | Pin | Source |
|------|-----|--------|
| PDK variant | `gf180mcuD` | `spec/pdk-pin-decision.md` |
| open_pdks revision | `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` | `spec/pdk-pin-decision.md` |
| Icarus Verilog | `13.0` | origin `sky130-riscv-soc` |
| cocotb | `2.0.1` | origin `sky130-riscv-soc` |
| sv2v | `v0.0.13` | origin `sky130-riscv-soc` |

The PDK is read from `$PDK_ROOT/gf180mcuD/SOURCES` (default `PDK_ROOT=~/.ciel`).
The check refuses a tree whose `open_pdks` line differs, including the older
`c6d73a3` tree under `~/.volare`. The script only checks; it installs and
fetches nothing.

cocotb goes in a venv, not on the host. The cocotb suites also need the
converted CVE2 core (sv2v) and the `gf180-sram` behavioural macro model; both
are fetched or generated locally and never committed:

    python3 -m venv .venv && .venv/bin/pip install cocotb==2.0.1
    . .venv/bin/activate && scripts/setup-env.sh --check
    scripts/fetch-cve2.sh && scripts/convert-cve2.sh
    scripts/fetch-sram-model.sh
    make -C verification xbar periph boot soc soc-negative
    make -C verification seam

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
