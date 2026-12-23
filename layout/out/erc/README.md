# Supply ERC of the committed route (T1 item 11): `erc_status: clean`

`soc_top.erc-supply.report.json` is the `klt erc` report of
`layout/out/soc_top.gds` against the supply spec
[`layout/erc-supply-spec.json`](../../erc-supply-spec.json). `VDD` and `VSS`
are one electrical island each, they are not shorted, and both well and
substrate ties were checked with no finding. The report is committed as klt
wrote it.

| | |
|---|---|
| Engine | klt 0.10.0 (`.github/klt-version`), KLayout 0.30.14, deck `gf180mcu` |
| Layout | `layout/out/soc_top.gds`, sha256 `03cfff9c895f715dd96caea0fd358bd721ae1649c1a3ef02c385597eadb5568b` (= `soc_top.gds.sha256`) |
| Spec | `layout/erc-supply-spec.json`, sha256 `bbc13bca892030d62e0ff802362d4e006bb24547e5bb950087151affdb6f6cfe` |
| Verdict | `erc_status: clean`, `erc_finding_count: 0`, nothing in `erc_coverage.skipped` or `inapplicable` |
| Supplies | `VDD` and `VSS`: `matched_islands: 1`, `expected_islands: 1` |
| Ties | `nwell_tie` (each of the 4,996 merged n-wells to `VDD`) and `substrate_tie` (to `VSS`), both in `erc_coverage.checked` |
| Shorts | none through metal, and none through the substrate (`erc.supply_short.substrate` is in `checked`) |
| Floating gates | none among 196,811 gate nets |

The report's top-level `status` is `not_checked`, and the run exits 4. That
field is the antenna verdict, which `--findings-only` skips on purpose; the
verdict here is `erc_status`.

## What the spec declares

- **Stackup:** Poly2 and Metal1 to Metal5 with their contact and vias, which
  covers every layer of the power grid. `active_layer` on Poly2 keeps the poly
  in tap and filler cells from counting as gates.
- **Supplies:** the standard cells, the SRAM and the grid all label their
  supplies `VDD` and `VSS`, so no `same_net_as` is declared. The labels are on
  34/10 (every standard cell), 42/10 (the SRAM's Metal3 straps) and 81/10 (one
  top-level label per supply).
- **Ties:** a tap is Comp with Nplus inside an n-well, or Comp with Pplus
  outside every n-well. It must reach Metal1 through a drawn Contact
  (`through`), so metal that only crosses a tap does not count.
- **Substrate:** the top-cell extent minus Nwell (21/0), which includes the
  eight SRAMs. `LVPWELL` (204/0) would have skipped them, because the SRAM
  macro draws none.

## Reproduce

From the repository root. The full run is single-threaded and prints nothing
until it ends; it took 17 minutes on a loaded worker (492 s of CPU, 3.5 GB).

```sh
KLT="uvx --from klayout-tools==$(cat .github/klt-version) klt"
$KLT erc --validate-spec layout/erc-supply-spec.json
$KLT erc layout/out/soc_top.gds layout/erc-supply-spec.json \
    --deck gf180mcu --findings-only --compact --format json \
    -o layout/out/erc/soc_top.erc-supply.report.json    # exit 4, see above
$KLT erc --check layout/out/erc/soc_top.erc-supply.report.json    # exit 0
```

`--check` re-hashes the GDS, the spec and the deck. It needs no PDK
installation and does not rerun the ERC; add `--rerun` for that.

## Negative controls

Neither altered layout is committed.

**Supply short.** A copy of the GDS with one 2.0 × 0.5 µm Metal4 rectangle
across a `VDD` strap and the `VSS` strap beside it, run with the same spec and
flags, reads `erc_status: violations`, exit 3, with exactly one finding:
`erc.supply_short`, `VDD` and `VSS`, `via: metal`. With this
saved as `short.py`,
`uvx --from klayout-tools==0.10.0 python -I short.py layout/out/soc_top.gds shorted.gds`
writes the copy. Its sha256 changes on every write, because KLayout stamps the
time into the GDS; the copy that was run was
`197fb415ace24fa287260a4caf30683e250157075e8eb6f1038261016f2853d4`, and a second
one differed from it only in those timestamp records.

```python
import sys
import klayout.db as db
ly = db.Layout(); ly.read(sys.argv[1])
top = ly.top_cell()
# Metal4 (46/0): VSS strap x 30.24-34.72 um, VDD strap x 35.28-39.76 um
top.shapes(ly.layer(46, 0)).insert(db.DBox(34.0, 1000.0, 36.0, 1000.5))
ly.write(sys.argv[2])
```

**Missing tap contacts.** This one ran on a 120 × 120 µm clip of the logic
area (1440, 1000 to 1560, 1120 µm), not on the full layout. Removing the 24
contacts on one n-well's taps added exactly one finding, `erc.missing_tie` on
that well. The unmodified clip already has 12 findings, all on shapes that
touch the cut lines, so only the difference is evidence.

## Limits

- **The substrate tie is weak.** The substrate is a single polygon, so one P+
  tap that reaches `VSS` satisfies the check for the whole die, SRAMs included.
  A separate count of the drawn shapes finds 91,276 P+ taps outside the
  n-wells, all with a contact, 8,433 of them in each SRAM. Whether each one
  reaches `VSS` was not checked. The n-well tie is stronger: every well needs
  its own tap that reaches `VDD`.
- **Islands are counted by label.** A piece of rail cut off together with every
  `VDD` or `VSS` label on it would not be counted. The spec declares no `roles`
  for the supplies, so this is not measured
  (`supply_unlabelled_islands` is empty in the signoff record). Every standard
  cell carries its own supply labels, and the
  [LVS](../lvs/README.md) power check covers every instance's supply pins.
- **Structure only.** Nothing here says anything about IR drop,
  electromigration or tap spacing. Antenna rules were not graded; the route
  still has 20 antenna-violating nets ([`layout/README.md`](../../README.md)).
