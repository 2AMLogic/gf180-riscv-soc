# Netlist regenerated at klt 0.10.10 against the one at 0.10.0

A dated record for #215. It decides nothing and ratifies nothing: it states
what changed in `synth/soc_top_synth.v` when `.github/klt-version` moved from
`0.10.0` to `0.10.10`, and what the functional check on the new netlist did
not show.

| | |
|---|---|
| Old netlist | `synth/soc_top_synth.v` at `93de23e`, made by `klt 0.10.0`, sha256 `f43025bef62a07a317f3b024f56fc72c74ca0600ff7f1bdfb222a815dedfd7d1` |
| New netlist | `synth/soc_top_synth.v` at `bac8104`, made by `klt 0.10.10`, sha256 `362202fb9731aabf1e06bc5b6b7bece6d96a5956c42de0ff337efa8b5c9973b0` |
| Same inputs | the request, the RTL, the boot image, the clock-gate stand-in and the macro black box are byte-identical at both commits (`manifests/item1-inventory.json` records their digests; only the netlist's changed) |
| Same tools | Yosys `0.67+post` (git sha1 `b8e7da6f`), `sv2v v0.0.13`; `synth/regen.sh --check` reproduces each netlist byte-for-byte on its own `klt` |
| Run date | 2026-12-24 |

## Cell counts, before and after

Three counts of the same two netlists. *File* counts the instances written
in the 40 modules of each netlist. *Flat* counts them after Yosys `flatten`,
which is what `klt`'s response reports as `instance_counts_by_type`.
*Clean* counts them after `opt_clean -purge` drops every cell whose output
reaches no other cell and no port. `compare.json` holds all 82 rows; the
library cells whose count changed are these two, and no other type changed
under any of the three counts:

| Type | File, old | File, new | Flat, old | Flat, new | Clean, old | Clean, new |
|---|---|---|---|---|---|---|
| `tiel` | 6 118 | 1 114 | 7 254 | 1 858 | 546 | 546 |
| `tieh` | 85 | 11 | 85 | 11 | 9 | 9 |
| **All cells** | **23 920** | **18 842** | **27 797** | **22 327** | **20 962** | **20 962** |

The flat totals leave out the 57 `$scopeinfo` metadata cells `flatten`
writes, which are not cells of the design; `opt_clean` removes them. The
regeneration removes 5 078 instances from the file and 5 470 from the flat
design, all of them tie cells. The other 78 library cell types and the
`sram_256x32` macro (8) have the same count before and after.

`opt_clean -purge` removes the same 51 non-tie cells from both (27 `and2_1`,
6 `mux2_1`, 4 `nor2_1`, 3 `dffrnq_1`, 3 `nand2_1`, 2 `clkinv_1`, 2 `oai21_1`
and one each of `and3_1`, `aoi21_1`, `clkbuf_1`, `oai211_1`), so those were
already dangling in the old netlist and are not part of the change.

## Comparison

`synth/compare_netlists.py` reads each netlist with the library as black
boxes, flattens it, drops the dangling cells, and compares the two cell
graphs: a color refinement over cells and net bits, then an explicit check
that the induced one-to-one mapping carries every cell to a cell of the same
type with the same connections and every port bit to the port bit of the
same name and index.

```
python3 -I synth/compare_netlists.py old.v synth/soc_top_synth.v --json compare.json
```

Result ([`compare.log.txt`](compare.log.txt)): **identical**. Both cleaned
graphs hold 20 962 cells and 21 221 net bits, every color class is a
singleton on both sides, and the mapping is verified cell by cell. So apart
from the tie cells that drive nothing, the two netlists are the same design:
same cells, same types, same connections.

**What that does not show.** The check is structural and takes the library
cells by type, not by function; it is not an equivalence proof of the
netlists against the RTL, and it says nothing about timing. It shows the
netlist changed only in cells nothing reads, which is what the `clean` after
`hilomap` removes (klayout-tools#9251).

## Controls that must fail

Each is the new netlist with one change, compared against the new netlist
([`controls.diff.txt`](controls.diff.txt)); each exits 1.

| Control | Change | Log |
|---|---|---|
| Tie cell flipped | one `tiel` that drives `imd_val_we_o[0]` in the ALU replaced by a `tieh` | [`control-tiel-to-tieh.log.txt`](control-tiel-to-tieh.log.txt) |
| Data input swapped | the `I0` and `I1` of one `mux2_1` in `uart` exchanged | [`control-mux-swap.log.txt`](control-mux-swap.log.txt) |

The old netlist compared with itself is reported identical, exit 0
([`control-same-netlist.log.txt`](control-same-netlist.log.txt)).

## Related records

- The zero-delay gate-level boot run on the new netlist and its planted
  fault: [`verification/records/soc-gate-gf180/20261224T102118Z-bac8104`](../../verification/records/soc-gate-gf180/20261224T102118Z-bac8104/README.md).
- The committed route, its LVS and supply ERC reports were made from the old
  netlist and are stale against the new one:
  `layout/out/stage-evidence.json`, `netlist_staleness`.
