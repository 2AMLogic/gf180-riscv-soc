# Supply ERC of the committed route (T1 item 11): `erc_status: clean`

`soc_top.erc-supply.report.json` is the `klt erc` report of
`layout/out/soc_top.gds` against the supply spec
[`layout/erc-supply-spec.json`](../../erc-supply-spec.json). `VDD` and `VSS`
are one electrical island each, they are not shorted, and both well and
substrate ties were checked with no finding. The report is committed as klt
wrote it.

The GDS this report checked is the route of the sized read mux netlist
`synth/soc_top_sized_read.v` (sha256 `f156c4f97124…`, derived from
`soc_top_synth.v`), made on klt 0.10.14 with the `gf180-sram` macros at
`78d1e25`, eight antenna repair passes and `antenna_repair_ratio_margin: 91`
(#221); it replaces the report of GDS `6749021d…` (at commit `21d0951`), which
read the same. Reports of earlier
streams are at commits `dd19a20`, `65d2188`, `bfeba46`, `a037b3f` and `8b0b08f`.
It is cited for item 11 under `evidence."11"` of
`manifests/gf180-riscv-soc.json`, with item 4's LVS report and the
`klt place-and-route` response of the same stream. **Item 11 is `unmet`
(`check_failed`)** although this report is clean: the response is
`ok_partial` (four via LEF rules skipped), which `klt signoff` 0.10.14 does
not accept
([klayout-tools#11758](https://github.com/2AMLogic/klayout-tools/issues/11758)).

| | |
|---|---|
| Engine | klt 0.10.14 (`.github/klt-version`), KLayout 0.30.14, deck `gf180mcu` (content hash `0cfbff58…`) |
| Layout | `layout/out/soc_top.gds`, sha256 `08649b3d62bafd6d0464afb7344d0608fc551110c38e59a6e1a4286c7ae80c21` (= `soc_top.gds.sha256`) |
| Spec | `layout/erc-supply-spec.json`, sha256 `bbc13bca892030d62e0ff802362d4e006bb24547e5bb950087151affdb6f6cfe` |
| Verdict | `erc_status: clean`, `erc_finding_count: 0`, nothing in `erc_coverage.skipped` or `inapplicable` |
| Supplies | `VDD` and `VSS`: `matched_islands: 1`, `expected_islands: 1` |
| Ties | `nwell_tie` (each merged n-well to `VDD`) and `substrate_tie` (to `VSS`), both in `erc_coverage.checked` |
| Shorts | none through metal, and none through the substrate (`erc.supply_short.substrate` is in `checked`) |
| Floating gates | none among 191,620 gate nets |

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

### Layers the spec does not declare

`erc_coverage.layers_in_stream_without_declaration` is not empty. The report
lists `["21/10", "36/10", "63/63", "204/10"]`:

| Layer | What the GDS holds there |
|---|---|
| 21/10 | n-well label `VNW`, one in each of 118 standard-cell masters |
| 204/10 | p-well label `VPW`, one in each of the same 118 masters |
| 36/10 | Metal2 label layer: 107 signal labels in the SRAM and 28 at the top level, and the 28 top-level pin rectangles, all inside drawn Metal2 (36/0) |
| 63/63 | library vendor, product, version and metric text in 120 standard-cell masters |

None of the four carries a `VDD` or `VSS` label, and none holds metal the ERC
did not see. Metal2 has no `label_layer` in the spec, and 36/10 shows that this
leaves out only signal names.

The list is filtered. With `--deck gf180mcu` (`provenance.deck`), klt keeps only
the deck's conducting layers and layers that carry text. The spec declares all
12 of the deck's conducting layers, so these four are listed for their text.
The filter drops five more layers that are drawn but not declared, none of them
a routing layer: 0/0 (cell and die outlines), 55/0 (Dualgate), 112/1 (V5_XTOR),
115/5 (diode marker) and 204/0 (LVPWELL).

## Reproduce

From the repository root. The full run is single-threaded and prints nothing
until it ends; on klt 0.10.10 it took about 5 minutes on a loaded worker, beside
a concurrent LVS (the previous report, on klt 0.10.0, took 17).

```sh
KLT="uvx --from klayout-tools==$(cat .github/klt-version) klt"
$KLT erc --validate-spec layout/erc-supply-spec.json
$KLT erc layout/out/soc_top.gds layout/erc-supply-spec.json \
    --deck gf180mcu --findings-only --compact --format json \
    -o layout/out/erc/soc_top.erc-supply.report.json    # exit 4, see above
$KLT erc --check layout/out/erc/soc_top.erc-supply.report.json    # exit 0
```

`--check` re-hashes the GDS, the spec and the deck. It needs no PDK
installation and does not rerun the ERC; add `--rerun` for that. For a route
whose GDS is in the artifact store, fetch it to `layout/out/soc_top.gds` first
([`layout/README.md`](../../README.md#retrieval-and-replaying-the-physical-checks)).

## Negative controls

Neither altered layout is committed.

**Supply short.** A copy of the GDS with one 2.0 × 0.5 µm Metal4 rectangle
across a `VDD` strap and the `VSS` strap beside it, run with the same spec and
flags, reads `erc_status: violations`, exit 3, with exactly one finding
(repeated on every stream up to `36e46918…`, with the same
result; it was not repeated on this stream, whose straps are the request's
unchanged preset):
`erc.supply_short`, `VDD` and `VSS`, `via: metal`. With this
saved as `short.py`,
`uvx --from klayout-tools==$(cat .github/klt-version) python -I short.py layout/out/soc_top.gds shorted.gds`
writes the copy (klt 0.10.10 had no `klt python`; the previous report was
made through it on klt 0.10.0). Its sha256 changes on every write, because
KLayout stamps the time into the GDS; the copy run on `36e46918…` was
`dced93b7aa916e043976c6074484a2ab1cf64877648d78afbef620f0e0d139fa`. On the
stream before #221 the copy that was run was
`a5874bd781cc934a3d473609b8e7c346656516a35f35e28543325eb169481c93`; on the
one before that, `197fb415ace24fa287260a4caf30683e250157075e8eb6f1038261016f2853d4`,
and a second one differed from it only in those timestamp records.

```python
import sys
import klayout.db as db
ly = db.Layout(); ly.read(sys.argv[1])
top = ly.top_cell()
# Metal4 (46/0): VSS strap x 30.24-34.72 um, VDD strap x 35.28-39.76 um
top.shapes(ly.layer(46, 0)).insert(db.DBox(34.0, 1000.0, 36.0, 1000.5))
ly.write(sys.argv[2])
```

**Missing tap contacts.** This one ran on the stream before #221
(`7da170b8…`), on a 120 × 120 µm clip of the logic area (1440, 1000 to
1560, 1120 µm), not on the full layout; it was not repeated on this stream,
whose tap rows and wells are the same cells at the same places. Removing the 24
contacts on one n-well's taps added exactly one finding, `erc.missing_tie` on
that well. The unmodified clip already has 12 findings, all on shapes that
touch the cut lines, so only the difference is evidence.

## Limits

- **The substrate tie is weak.** The substrate is a single polygon, so one P+
  tap that reaches `VSS` satisfies the check for the whole die, SRAMs included.
  A separate count of the drawn shapes on the stream before #218
  (`03cfff9c…`) found 91,276 P+ taps outside the n-wells, all with a contact,
  8,433 of them in each SRAM; the count was not repeated on the two streams
  since, and whether each one reaches `VSS` was not checked either time. The region is also the spec's own statement,
  not a drawn layer, so klt lists this tie under
  `erc_coverage.checked_by_well_assertion`. The n-well tie is stronger: every
  well needs its own tap that reaches `VDD`.
- **Islands are counted by label.** A piece of rail cut off together with every
  `VDD` or `VSS` label on it would not be counted. The spec declares no `roles`
  for the supplies, so this is not measured
  (`supply_unlabelled_islands` is empty in the signoff record). Every standard
  cell carries its own supply labels, and the
  [LVS](../lvs/README.md) power check covers every instance's supply pins.
- **Structure only.** Nothing here says anything about IR drop,
  electromigration or tap spacing. Antenna rules are graded apart from this
  report, on the same stream. `klt erc` flags 48 gate nets, the open
  defects; the PDK deck reports no marker, and the router's own check reports
  none after eight repair passes. [Antenna record for #221](../antenna/README.md)
