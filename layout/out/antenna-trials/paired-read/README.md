# Paired SRAM read mux placement trial (#221)

All six PDK antenna groups on the margin-92 stream are on SRAM read outputs.
Of the 124 gates flagged by KLT antenna ERC, 83 have a supported SRAM
`macro_q` net name and 82 of those belong to the two outer banks (0 and 3).
Each bit of the four banks meets at one mux in the reference design.
[Margin-92 grading](../../antenna/README.md)

The [trial commit](https://github.com/2AMLogic/gf180-riscv-soc/commit/f73c1f03b0395c8b4a9338742a483797f0184e69)
pairs adjacent banks. One 2:1 mux reads banks 0 and 1, another reads banks 2
and 3, and a third selects the pair. This gives placement two independent
first-stage cells per bit. The Yosys map changes the 32 read muxes in the
array module instantiated by both SRAMs. The other 39 mapped modules compare
byte-for-byte. The macro locations, margin (92), seed (1) and router settings
are the same in both requests. [Map](../../../antenna/paired-read/mux.v) ·
[Generator](../../../antenna/paired-read/prepare.ys)

## Placement results

The table measures half-perimeter wirelength (HPWL) from the centers of the
placed pins on each net. Units are µm. Both full-SoC runs stopped after
detailed placement, before CTS, diode insertion and detailed routing. The
six rows below use the SRAM output pin identified in the baseline deck
classification. An antenna ratio depends on the routed shapes, layers and
connected oxide and diffusion areas. The trial has no antenna grade.

| Baseline rule | Layer | SRAM / bank / Q bit | Baseline deck ratio (limit 400) | Mux4 pin HPWL | Paired pin HPWL |
|---|---|---|---:|---:|---:|
| ANT.16_i_ANT.4 | Metal3 | D / 0 / 1 | 611.519 | 1461.85 | 687.30 |
| ANT.16_i_ANT.4 | Metal3 | D / 3 / 25 | 570.366 | 1277.96 | 816.06 |
| ANT.16_i_ANT.4 | Metal3 | I / 3 / 23 | 519.202 | 1356.63 | 826.41 |
| ANT.16_ii_ANT.3 | Metal2 | I / 2 / 4 | 481.488 | 254.17 | 118.58 |
| ANT.16_ii_ANT.3 | Metal2 | D / 2 / 7 | 479.550 | 184.39 | 114.11 |
| ANT.16_ii_ANT.3 | Metal2 | D / 1 / 18 | 478.280 | 321.36 | 110.46 |

| Placed nets | Mux4 count | Paired count | Mux4 max (µm) | Paired max (µm) | Mux4 sum (µm) | Paired sum (µm) |
|---|---:|---:|---:|---:|---:|---:|
| SRAM Q outputs | 256 | 256 | 1705.11 | 863.44 | 204837.67 | 114930.31 |
| First-stage mux outputs | 0 | 128 | — | 773.99 | — | 53914.78 |
| Both sets | 256 | 384 | 1705.11 | 863.44 | 204837.67 | 168845.09 |

Across those nets the maximum fell 49.4% and the sum fell 17.6%, including
the 128 added interstage nets. Nine SRAM outputs had longer spans. The
largest increase was I-SRAM bank 3 Q[18], from 465.48 to 836.33 µm.
The TSVs include every driver and its placed net name.
[Mux4 pins](mux4.tsv) · [Paired pins](paired.tsv)

Both runs used KLT 0.10.14, the pinned gf180mcuD views, OpenROAD
`26Q3-1510-g6cb3f2b704` and two threads. The routed margin-92 reference
used `26Q4-1310-g98c6045c72` on the fleet. Both placement responses
reached `place` with `ok_partial` and the four known Via1–Via4 skipped
LEF58_EOLENCLOSURE rules. A separate OpenROAD `check_placement` failed on
both checkpoints with the same 4,408 in-row findings (2,528 endcaps and 1,880
tap cells). The two JSON marker reports were byte-identical
(SHA-256 `571d7f2bc7c2db407b1424e2be14e68f6cca2f3f2bd4ecc33de86740bff82e44`).

## Reproduce

The following commands run from the repository root with the tools above on
PATH. Yosys `0.67+post (b8e7da6f)` reproduced the trial netlist. Its SAT
miter proved the map equivalent to the original mux for every combination of
the four inputs and two select bits using the slow-corner Liberty functions.
Swapping banks 0 and 1 in the map made that proof fail. The trial netlist also
passed the three gate-level boot tests for the result block, clock gate and
mid-run reset with the pinned SRAM model.

```bash
set -eu
mkdir -p build
lib=gf180mcu_fd_sc_mcu7t5v0
liberty="${PDK_ROOT:-$HOME/.ciel}/gf180mcuD/libs.ref/$lib/lib/${lib}__ss_125C_3v00.lib"
yosys -p "read_liberty -ignore_miss_func $liberty; read_verilog layout/antenna/paired-read/mux.v; miter -equiv -flatten ${lib}__mux4_1 paired_read_mux miter; sat -verify -prove trigger 0 miter"
yosys -qs layout/antenna/paired-read/prepare.ys
echo '558f019626e894b665fb8f5223f5cefdc566db9fcd2bb50e2f5c7b2c7e2a33e3  synth/soc_top_paired_read.v' | sha256sum -c -
```

Recreate each placement from the corresponding source commit. The span
extractor reads the OpenDB checkpoint and checks that every measured pin
has placed coordinates.

```bash
set -eu -o pipefail
repo=$PWD
mkdir -p build
runs=$(mktemp -d "$repo/build/paired-placement.XXXXXX")
for trial in mux4 paired; do
    case "$trial" in
        mux4) commit=ceccb5f4ceb7bc25b8597eb1e715b446b397bbca ;;
        paired) commit=f73c1f03b0395c8b4a9338742a483797f0184e69 ;;
    esac
    mkdir "$runs/$trial"
    git archive "$commit" | tar -x -C "$runs/$trial"
    # The Docker openroad wrapper mounts the working directory, not $repo.
    cp layout/antenna/paired-read/spans.tcl "$runs/$trial/spans.tcl"
    (
        cd "$runs/$trial"
        LAYOUT_THREADS=2 LAYOUT_TARGET_STAGE=place layout/run_pnr.sh > place.json
        OPENROAD_ANTENNA_ODB=build/layout/.klt/place-and-route/soc_top_place.odb \
            OPENROAD_ANTENNA_SPANS=spans.tsv openroad -no_init -exit -threads 1 \
            ./spans.tcl
        cmp spans.tsv "$repo/layout/out/antenna-trials/paired-read/$trial.tsv"
    )
done
```

## Metal2 pin loads

The fixed Metal2 rectangle on an SRAM Q pin can exceed the thick-gate
antenna limit even after the mux moves closer. A test layout reproduces
the three baseline Metal2 measurements and evaluates larger first-stage
mux inputs at the same perimeters. [Measurements and route trial](pin-loads/README.md)

## Fleet handoff

The fleet submission record reports two identical `heavylong` shards launched
at 22:17 UTC on 2026-12-30 from commit `f73c1f03b0395c8b4a9338742a483797f0184e69`
with a 21,600 s cap and request SHA-256
`e9459246422d68deb72c1db8380d31adf5d1bd0d45b72ea38abc2096ecbb7972`.
The earlier attempt, `rs-20261230T211732Z-f73c1f03`, stopped on upload.
Collection of the launched group requires a worker with the host-native
`batch-runner-submit` profile. The collector refused that profile in this
session before listing the shards. Their terminal states and output digests
are unverified. [Submission record](https://github.com/2AMLogic/gf180-riscv-soc/issues/221#issuecomment-8236389263)

```bash
group=rs-20261230T221552Z-f73c1f03-2c047dfa985b53202e7e04d9f9a1a2e5
python3 "${REPO_SCRIPT_SUBMIT:-$HOME/GitHub/2am/infra/aws/repo-script-submit.py}" \
    --collect "$group" --profile batch-runner-submit --out "build/fleet-run/$group"
```

Grade the resulting GDS with the router, PDK antenna deck and KLT antenna ERC.
Compare it against the adopted margin-92 stream (`6749021d…`, router 0 nets /
0 pins, 28 deck markers in 6 groups, 124 KLT gates) and the issue's margin-85
reference (`dbbd6465…`). The six baseline groups above all remain open. The
paired netlist also adds a logic level to the SRAM read path, whose routed
timing remains unmeasured.
