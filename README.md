# gf180-riscv-soc

A small RISC-V microcontroller SoC on the
[gf180mcu](https://github.com/google/gf180mcu-pdk) open PDK — an
Ibex/CVE2-class RV32 core, an OBI crossbar, the fleet's own gf180mcu SRAM
macro and a minimal peripheral set — designed by AI agents driving
[klayout-tools](https://github.com/2AMLogic/klayout-tools) and the
open-source cocotb + Icarus, Yosys and OpenROAD flow.

**Status: spec ratified (`spec/soc.md`, 2026-10-17); the origin's integration
RTL and cocotb testbenches are stamped here, the testbenches pass on that
RTL, and the RTL is synthesized to an interim gate-level netlist.** The
committed layout is the route of that netlist with larger SRAM read mux
cells, placed and routed with the 8
`gf180-sram` macros at the pin past the sense-latch fix
([`spec/sram-macro-pin-decision.md`](spec/sram-macro-pin-decision.md)) and a
power grid; it reproduces byte for byte. The in-flow timing estimate at the
slow corner is 16.0 MHz against the 25 MHz target. It is not a signoff Fmax,
and nothing is measured.

**Built agent-native.** Every specification, decision record, testbench, and
line of documentation here is produced by AI agents working from a ratified
spec and an append-only evidence trail — not human-authored work that agents
merely assisted with. Verification is the product: every claim traces to a
recorded result. Where the agents hit friction with the open-source tooling —
most often [klayout-tools](https://github.com/2AMLogic/klayout-tools) — that
friction is filed as a public issue against the tool itself, so the fix
benefits everyone using gf180mcu, not just this repo.

## Why this block, on this PDK

This is a **port**. Its origin is
[sky130-riscv-soc](https://github.com/2AMLogic/sky130-riscv-soc), which owns
the SoC's PDK-independent half — integration RTL, memory map, firmware and
testbenches. That half is designed there once and comes here as stamped
copies; what this repo re-derives is everything the PDK changes:

- **Standard cells and supplies.** The gf180mcu standard-cell libraries are
  built on 5 V-rated devices and are used here at more than one supply. The
  core supply, whether logic and SRAM share it, and the level shifting at the
  core-to-I/O seam are decisions for this repo, not inherited ones.
- **Memory.** The SRAM is the fleet's
  [gf180-sram](https://github.com/2AMLogic/gf180-sram) macro, not a
  sky130 macro retargeted. Its organization sets the memory map's granularity.
- **Timing.** Every frequency is re-earned on this PDK. Nothing from the
  sky130 repo's timing carries over.

It is also an early consumer of `gf180-sram` as a placed macro inside a
standard-cell floorplan, so the macro's views (abstract, timing) get an
integration test here.

## What comes from siblings

| From | What | Edge |
|---|---|---|
| `sky130-riscv-soc` | SoC integration RTL, memory map, firmware, testbenches | `ported_from` (master) |
| `gf180-sram` | 256 x 32 (1 kB) single-port synchronous SRAM macro: GDS, LEF abstract, timing view, behavioural Verilog model | `consumes` |

The SRAM interface is the one ratified in `gf180-sram`'s `spec/sram.md` —
single-port 1RW, one clock, pin interface matching the gf180mcu foundry SRAM
(`A`, `CEN`, `CLK`, `D`, `Q`, `GWEN`, `WEN`), a single 3.3 V supply. This repo
specifies how it uses that interface; it does not redesign it.

## Target specification (ratified in [`spec/soc.md`](spec/soc.md), issue #3)

Port parity with the sky130 origin where the PDK allows; departures go
through decision records. Core, interconnect and peripheral rows follow the
origin's ratified `spec/soc.md` (rows 1-5 and 9, pinned in
`reuse.lock.json`; see `spec/soc.md` Part A); the rest are ratified here.

| Parameter | Target | Fallback | Stretch |
|---|---|---|---|
| Core | CVE2, RV32IMC, same core and configuration as `sky130-riscv-soc` (origin rows 1-2) | RV32EC | + debug module over JTAG |
| Interconnect | OBI v1.4 crossbar, 2 managers x 4 subordinates, as the origin (row 5) | single shared OBI bus | — |
| PDK | `gf180mcuD`, open_pdks `f6eeac7` | — | — |
| Standard cells | `gf180mcu_fd_sc_mcu7t5v0` (7-track) | `gf180mcu_fd_sc_mcu9t5v0` | — |
| SRAM | 4 KB instruction + 4 KB data = 8 × `gf180-sram` 256 x 32 | 2 KB + 2 KB = 4 × | 8 KB + 8 KB = 16 × |
| Peripherals | boot ROM, UART, GPIO, timer | boot ROM, UART, GPIO | SPI flash execute-in-place |
| Core supply | 3.3 V, shared with `gf180-sram` | — | — |
| Signoff Fmax (post-route STA, slow corner) | 25 MHz | 12.5 MHz | 50 MHz |
| Signoff | DRC + LVS clean, STA closed at every corner in `spec/soc.md` (macro Liberty not yet available, see `spec/macro-views-interim-decision.md`) | — | — |

Maturity ladder: spec ratified → origin's SoC RTL and tests passing on this
repo's netlist → synthesized with timing met at the target → placed and
routed with the `gf180-sram` macros, DRC/LVS-clean → post-route
multi-corner STA closed → shuttle seat → measured silicon (bench Fmax).
**Current position: spec ratified; integration RTL stamped and synthesized to
an interim gate-level netlist; that netlist is placed and routed with the
`gf180-sram` macros and a power grid, clean by the router's own DRC check
and matching its as-built netlist in LVS, with the foundry DRC deck not yet
run; the in-flow timing estimate is 16.1 MHz, below the 25 MHz target and not
a signoff Fmax.** The origin's
integration RTL is stamped under `rtl/common/`, with local `soc_sram_i` /
`soc_sram_d` wrappers over the `gf180-sram` macro, and `soc_top` is synthesized
to [`synth/soc_top_synth.v`](synth/soc_top_synth.v). That netlist is a mapping
corner, not a signoff — `klt synthesize` reports no timing for this design, and
the core's `cve2_clock_gate` is replaced at synthesis by an `icgtp_2` ICG
([`spec/clock-gate-decision.md`](spec/clock-gate-decision.md)); the boot
firmware runs on it at zero delay, which is one functional check of the
mapped netlist and not an equivalence proof ([`synth/README.md`](synth/README.md)).
The origin's cocotb testbenches and its `riscv-arch-test` suite are stamped
under `verification/` and pass on that RTL in RTL-level simulation
([`verification/records/`](verification/records/)): the cocotb suites at the
gf180 target configuration, and the 132 selected architectural tests on a
testbench-only RAM with the behavioural SRAM wrapper
([`spec/archtest-decision.md`](spec/archtest-decision.md)). The routed GDS,
the command that regenerates it and the evidence for both are in
[`layout/`](layout/README.md).

## T1 evidence

This block's T1 state is graded by `klt signoff`, not hand-read. The block
manifest is [`manifests/gf180-riscv-soc.json`](manifests/gf180-riscv-soc.json)
and the committed verdict of record is
[`manifests/gf180-riscv-soc.signoff.json`](manifests/gf180-riscv-soc.signoff.json);
CI fails if the record no longer reproduces. The `klayout-tools` version is
pinned in [`.github/klt-version`](.github/klt-version). The committed record
grades 11 T1 items. It marks items 1 (design sources), 2 (layout), 4 (LVS
clean), 9 (testbenches shipped) and 10 (repo hygiene)
`met`, item 6 (statistical claims carry Monte Carlo evidence)
`not_applicable`, and the remaining 5 `unmet`: 3 (DRC clean), 5 (full corner
verification), 7 (post-layout verification), 8 (characterization report) and
11 (power delivery: its supply ERC and LVS are clean, but the route response is
`ok_partial`, see [`layout/README.md`](layout/README.md)).
The tier is `null`. To regenerate the record (exit 3 is expected while items are unmet):

```
uvx --from "klayout-tools==$(cat .github/klt-version)" klt signoff \
  --manifest manifests/gf180-riscv-soc.json --format json \
  > manifests/gf180-riscv-soc.signoff.json
```

Item 10 (repo hygiene) is attested by an inventory of the README, `LICENSE`
and CI workflows plus the PDK-free CI gates
([`manifests/item10-inventory.json`](manifests/item10-inventory.json)); the
committed envelope is
[`manifests/item10.attest.json`](manifests/item10.attest.json) and the block
manifest cites it under `evidence."10"`. The envelope pins the hash of every
inventoried file, so any edit to `README.md`, `LICENSE` or a workflow needs
the envelope regenerated in the same PR (see Reproduce).

Item 2 (Layout) is attested from the committed routed stream,
[`layout/out/soc_top.gds`](layout/out/soc_top.gds)
([`manifests/item2.attest.json`](manifests/item2.attest.json)), which binds
the stream's own sha256 and records that regenerating it produced the same
bytes: two shards of the flow at the `gf180-sram` pin `78d1e25`, on
independent Spot instances, wrote the same GDS (#218; #221 routed it again,
most recently with larger SRAM read mux cells and
`antenna_repair_ratio_margin: 91`;
[`layout/README.md`](layout/README.md)). The stream is the route of the
committed netlist: the response's `provenance.input.content_hash` is the
sha256 of `synth/soc_top_sized_read.v`, which is `synth/soc_top_synth.v` with
larger first-stage SRAM read mux cells
([`layout/README.md`](layout/README.md)).
Before #218 the evidence was withdrawn (#215): that stream was routed from
the previous netlist with the pre-fix macro.

Item 4 (LVS clean) is graded from the committed LVS report,
[`layout/out/lvs/soc_top.lvs.pass.report.json`](layout/out/lvs/soc_top.lvs.pass.report.json),
cited under `evidence."4"` with the stream's sha256 as its content hash: a
`klt lvs` compare of `layout/out/soc_top.gds` against the as-built
post-route Verilog `layout/out/route/soc_top.v`, with the standard cells and
the SRAM abstracted on both sides. It reads `status: match` and
`power_connectivity.status: match`, with no waivers. That is KLayout's
compare against the netlist the router wrote, not a commercial-tool LVS, and
`klt lvs --check` on the report still verifies its inputs
([`layout/out/lvs/README.md`](layout/out/lvs/README.md)).

Item 9 (testbenches shipped) is attested by an inventory of every shipped
bench with its cold-start commands and pinned tools
([`manifests/item9-inventory.json`](manifests/item9-inventory.json),
[`manifests/item9.attest.json`](manifests/item9.attest.json)): the stamped
cocotb testbenches and the `riscv-arch-test` bench. The block manifest cites
the envelope under `evidence."9"`, and the `verification` workflow re-attests
the cocotb cold starts on every run. The two architecture-test cold starts
need the ACT4 toolchain, which CI does not have: they are `local_only`, and the
envelope carries the outcome recorded where that toolchain is.

Item 11 (power delivery, structural) is graded from three reports on the same
route, cited together under `evidence."11"`: the supply ERC
[`layout/out/erc/soc_top.erc-supply.report.json`](layout/out/erc/soc_top.erc-supply.report.json),
item 4's LVS report and the `klt place-and-route` response. The ERC reads
`erc_status: clean`: `VDD` and `VSS` are one island each and not shorted, every
n-well has a tap that reaches `VDD`, and the substrate has one that reaches
`VSS`. This is a check of structure. It says nothing about IR drop or
electromigration, and the substrate check is weak because one tap satisfies
it; the command, the negative controls and the limits are in
[`layout/out/erc/README.md`](layout/out/erc/README.md).

## Reproduce

Nothing is measured here; today's results are the harness checks, the cocotb
suites and the architectural tests on the RTL, the interim gate-level netlist,
the routed layout and the graded T1 record. Use the commands below to reproduce them.

```
python3 -m venv .venv && .venv/bin/pip install cocotb==2.0.1 -r layout/tests/requirements.txt && . .venv/bin/activate
scripts/fetch-cve2.sh && scripts/convert-cve2.sh   # converted CVE2 core (needs sv2v); fetched, never committed
scripts/fetch-sram-model.sh   # gf180-sram behavioural macro model; fetched, never committed
scripts/check.sh lint         # antenna tests (KLayout), stamped-file hashes, record lint, fixture tests, RTL lint (Verilator)
scripts/check.sh suites       # the origin's cocotb suites on this repo's RTL, with both SRAM models
scripts/check.sh all          # lint, then the suites
```

The architectural tests need the ACT4 toolchain
([`docs/environment.md`](docs/environment.md)); with it:

```
python3 -m venv .venv && .venv/bin/pip install cocotb==2.0.1 "klayout-tools==$(cat .github/klt-version)" && . .venv/bin/activate
scripts/setup-env.sh --check-act4
make -C verification archtest archtest-negative
```

The zero-delay gate-level boot run on `synth/soc_top_synth.v` needs the PDK
(`scripts/setup-env.sh --check`) and the venv, not the converted core:

```
scripts/check.sh gate          # make -C verification soc-gate-gf180 soc-gate-gf180-negative
```

It is not in `scripts/check.sh suites` or `all`: the `verification` workflow,
which runs the suites, installs no PDK. CI runs it through
`.github/workflows/gate-boot.yml`, which installs the PDK and the pinned
`iverilog` and calls `scripts/check.sh gate`: nightly, on manual dispatch,
and on a pull request that changes the netlist, one of its pins, the bench,
`scripts/check.sh` or the workflow itself. Not every pull request runs it: one
that changes none of those paths does not. Its recorded run is
`verification/records/soc-gate-gf180/`.

The suites are RTL-level simulation. What each target runs, and what the
second SRAM model does and does not show, is in
[`verification/README.md`](verification/README.md).

The netlist's gate is `synth/regen.sh --check`, which regenerates
`synth/soc_top_synth.v` and fails if it differs byte-for-byte. It needs `klt`
at the version pinned in `.github/klt-version` (any other `klt` is refused),
`yosys` and `sv2v` (the pinned v0.0.13) on `PATH`, and installs nothing
([`synth/README.md`](synth/README.md)). The committed netlist was produced on
the pinned release and reproduces byte-for-byte there. No workflow runs the
gate, so the green `verification` and `klt signoff` runs are not evidence for
it. After moving the pin, compare the netlists before and after with
`python3 -I synth/compare_netlists.py OLD.v synth/soc_top_synth.v`: it drops
the cells nothing reads and reports whether anything else changed.

Regenerate the verdict of record and the item 10 attestation with the pinned
`klt` (see T1 evidence above for the record command):

```
KLT="uvx --from klayout-tools==$(cat .github/klt-version) klt"
$KLT signoff --attest 10 --inventory manifests/item10-inventory.json \
  -o manifests/item10.attest.json
$KLT signoff --attest 10 --check manifests/item10.attest.json \
  --inventory manifests/item10-inventory.json
```

Item 9 is attested the same way, with two differences. Its cold starts are the
suite targets themselves, so run it with the pinned cocotb venv, `iverilog`,
the converted CVE2 core and the macro model in place. And under `--attest` a
bare `klt` inside a cold start resolves to the attesting `klt` itself, so that
one has to import the pinned cocotb as well, because the architecture tests
run through it. The cocotb suites still find `cocotb-config` in the venv:
`klt` takes its own environment off the `PATH` it hands the cold starts. The
two architecture-test cold starts also need the ACT4 toolchain. On a host
without it, add `--skip-local-only` to the first command below (the one with
`-o`) to carry their recorded outcomes when refreshing the envelope. The
`--check` command carries those outcomes automatically.

```
KLT="uvx --python 3.12 --from klayout-tools==$(cat .github/klt-version) --with cocotb==2.0.1 klt"
$KLT signoff --attest 9 --inventory manifests/item9-inventory.json \
  -o manifests/item9.attest.json
$KLT signoff --attest 9 --check manifests/item9.attest.json \
  --inventory manifests/item9-inventory.json
```

If the envelope's `provenance.input.content_hash` changes, update
`evidence."10".content_hash` in `manifests/gf180-riscv-soc.json` and then
regenerate the verdict of record. Later T1 issues extend this section as
results land.

Item 2's envelope carries a regeneration claim, and the recipe below is how
it was made (#218; the cited regeneration is the second shard named in
[`layout/README.md`](layout/README.md); the generator string changed with #222,
when `--lvs-repair` was removed, and the envelope records it at the next
re-attestation). After collecting a fresh route, hash the collected GDS and
compare it with the committed stream before passing the collected hash to
klt. See the fleet instructions in [`layout/README.md`](layout/README.md).

```sh
(
  set -e
  committed_gds=layout/out/soc_top.gds
  regenerated_gds=build/fleet-run/s00/files/build/fleet/soc_top.gds
  regenerated_hash=$(sha256sum "$regenerated_gds")
  if ! cmp -s "$regenerated_gds" "$committed_gds"; then
    printf 'Regenerated GDS differs from %s\n' "$committed_gds" >&2
    exit 1
  fi
  $KLT signoff --attest 2 --input "$committed_gds" \
    --generator "layout/submit_route.sh" \
    --regenerated-hash "sha256:${regenerated_hash%% *}" \
    -o manifests/item2.attest.json
)
```

To re-check the existing claim as recorded, run the attestation check.

```sh
$KLT signoff --attest 2 --input layout/out/soc_top.gds --check manifests/item2.attest.json
```

For item 2 the hash to pin in `evidence."2".content_hash` is the GDS's own
sha256, the first field of `layout/out/soc_top.gds.sha256`.

## Repo layout

```
spec/          ratified spec + decision records
rtl/           PDK-specific RTL; stamped copies from the origin under rtl/common/
firmware/      boot ROM source + the built hex image synth/boot_rom_const.v comes from
verification/  cocotb testbenches and the riscv-arch-test suite (stamped from the origin) + run records
reuse.lock.d/  the per-file manifest of the riscv-arch-test import
synth/         klt synthesize request + the generated gate-level netlist, the netlist comparison tool and its records
layout/        place-and-route flow, the committed routed GDS of the current netlist and its LVS and supply ERC reports (DRC and STA reports to come)
measurements/  silicon characterization (empty until tape-out); the full-chip DRC request of #24
manifests/     block manifest, graded T1 record, item 1, 9 and 10 inventories + envelopes, item 2 envelope
scripts/       environment setup and the check entry point (scripts/check.sh)
docs/          operational notes (docs/environment.md)
```

## License

Apache License 2.0 — see [LICENSE](LICENSE).
