# Margin-92 grade

The first shard of commit `7524153984ee70d10586af9eb1be9e69ab68dc35`
produced GDS `6749021dda37a6479fcc7e0cd5c83d5a5a6f8029e5a02cbb3fec0da2867f0326`.
Its archived request matches `layout/place_and_route.json` at that commit.
The pinned klt 0.10.14 LVS and supply ERC reports both name this GDS digest.

| Check | Result on the first shard |
|---|---|
| Router | 0 violating nets and 0 pins at the final check, 9,405 diodes |
| PDK antenna deck | 28 markers in 6 groups, down from 44 in 8 on margin 88 |
| klt antenna ERC | 124 violating gates, up from 122 on margin 88 |
| LVS | Signal and power connectivity both `match`, 0 errors. Power checked 131,422 instances. |
| Supply ERC | `clean`, 0 findings. VDD, VSS, supply shorts, floating gates and both tie checks are covered. |

Regrading the restored GDS with the pinned open_pdks deck reproduced all 28
marker polygons and measurements. The full klt antenna ERC report reproduced
its recorded JSON SHA-256,
`f9d73367dae7a0b91fcd1bd65b5d3953d38d66b2ce5489d978be57400eedc45d`.

## Residual antenna groups

The ratios below match groups by supported routed net, rule and layer. The
deck limit is 400 in every row. A dash means the deck reported no such group
on that stream. I-SRAM and D-SRAM denote
`u_fabric/g_isram_1rw.u_isram/u_array/` and `u_fabric/u_dsram/u_array/`.

| Rule | Layer | Supported routed net | Margin 85 | Margin 88 | Margin 92 | Markers at 92 |
|---|---|---|---:|---:|---:|---:|
| `ANT.16_i_ANT.4` | Metal3 | D-SRAM `macro_q[0][1]` | — | 456.337 | 611.519 | 7 |
| `ANT.16_i_ANT.4` | Metal3 | D-SRAM `macro_q[3][25]` | — | — | 570.366 | 6 |
| `ANT.16_i_ANT.4` | Metal3 | I-SRAM `macro_q[3][23]` | 404.844 | — | 519.202 | 8 |
| `ANT.16_ii_ANT.3` | Metal2 | I-SRAM `macro_q[2][4]` | 481.488 | 481.488 | 481.488 | 2 |
| `ANT.16_ii_ANT.3` | Metal2 | D-SRAM `macro_q[2][7]` | 477.461 | 477.461 | 479.550 | 2 |
| `ANT.16_ii_ANT.3` | Metal2 | D-SRAM `macro_q[1][18]` | 478.280 | 478.280 | 478.280 | 3 |

The other 13 groups from margin 85 are absent at margin 92. All were
`ANT.16_i_ANT.4` on Metal3. On I-SRAM these were bits 3, 6, 7, 8, 9, 10,
11 and 26 of `macro_q[0]` and bit 29 of `macro_q[3]`. On D-SRAM they were
bits 8 and 9 of `macro_q[0]` and bits 14 and 16 of `macro_q[3]`.

Each Metal3 net at margin 92 has antenna cells on the completed route
(6, 11 and 11 in table order). None connects to the gate through Metal3 or
below. Each group receives 1.035 µm² of SRAM-pin diffusion credit. The three
Metal2 groups receive zero diffusion credit.
[Routed-net classification](soc_top.antenna-classification.json)

Against margin 88, four deck nets cleared and two appeared. Of the 124
supported klt nets, eight are new and six cleared. The number of violating
levels on Metal2/3/4/5 changed from 8/93/100/122 to 8/104/109/124.
The [trial comparison](../../README.md#margin-88-graded-and-adopted-221)
also covers the original margin-85 reference (`dbbd6465…`).

## Check the saved reports

The [physical-checks manifest](physical-checks.manifest.json) identifies the
original LVS and supply ERC reports by SHA-256. Run the following from the
repository root with the fleet artifact broker and pinned gf180mcuD PDK
available. The scratch checkout preserves the reports' relative input paths.

```bash
(
  set -eu -o pipefail
  klt() { uvx --from klayout-tools==0.10.14 klt "$@"; }
  trials=layout/out/antenna-trials
  group=rs-20261230T162714Z-75241539-8b2b497a3d916eafd3cb1f7030eac14d
  shard="$trials/artifacts.manifest.json#$group/s00/files/build/fleet"
  mkdir -p build
  check=$(mktemp -d "$PWD/build/m92-check.XXXXXX")
  git init -q "$check"
  git archive 94764c0 -- layout/erc-supply-spec.json layout/out/lvs/soc_top.lvs.request.json \
    layout/out/lvs/sram_256x32.pinorder.spice | tar -x -C "$check"
  klt artifact get --all "$trials/grades/m92/physical-checks.manifest.json" -o "$check"
  mkdir -p "$check/layout/out/route" "$check/build/lvs"
  klt artifact get "$shard/soc_top.gds" -o "$check/layout/out/soc_top.gds"
  klt artifact get "$shard/run/soc_top.v" -o "$check/layout/out/route/soc_top.v"
  klt artifact get "$shard/run/soc_top.def" -o "$check/build/lvs/soc_top.def"
  cd "$check"
  lvs=layout/out/lvs/soc_top.lvs.pass.report.json
  erc=layout/out/erc/soc_top.erc-supply.report.json
  klt lvs --check "$lvs"
  klt erc --check "$erc"
  jq -e '.status == "match" and .error_count == 0 and .power_connectivity.status == "match"' "$lvs"
  jq -e '.erc_status == "clean" and .erc_finding_count == 0' "$erc"
)
```

The reports used the [LVS request](../../../lvs/soc_top.lvs.request.json)
and the [supply ERC recipe](../../../erc/README.md#reproduce).
The LVS comparison abstracts the eight SRAM instances. Full-chip DRC is
outside this trial.

## Reproducibility and adoption

Margin 92 is the adopted route, replacing margin 88 (`dd75f661…`). The repeat
shard `rs-20261230T182325Z-75241539-d9fa0fd69658bc121b7f0d0332c00687-s00`
wrote the same GDS, DEF and post-route Verilog from the same archived request.
The [trial record](../../README.md#margin-92-adopted-221) has the details.
