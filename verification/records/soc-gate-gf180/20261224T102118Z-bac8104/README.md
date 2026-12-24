# soc-gate-gf180: the boot run on the netlist regenerated at klt 0.10.10

Run at `bac8104`, the commit that moves `.github/klt-version` from `0.10.0`
to `0.10.10` and regenerates `synth/soc_top_synth.v`
(sha256 `362202fb9731aabf1e06bc5b6b7bece6d96a5956c42de0ff337efa8b5c9973b0`) in
#215. **Simulation evidence only: zero-delay gate-level simulation, no
timing, nothing measured, and no equivalence proof.** The netlist, the
bench, the boot image, the cell models and the macro model are the earlier
records' except for the netlist; [`20261222T122911Z-c141ea5`](../20261222T122911Z-c141ea5/README.md)
describes the bench, the clock-gate observations and the coverage limits,
and [`20261222T143354Z-14bda56`](../20261222T143354Z-14bda56/README.md) the
runner controls.

## What changed in the netlist

Only the tie cells that drive no load: `klt` 0.10.10 runs `clean` after
`hilomap` (klayout-tools#9251), so the regenerated netlist holds 5,078
fewer instances in its modules, all of them `tiel` and `tieh`
(`synth/README.md`). The inputs were checked the same way as before
(`inputs.json`): the netlist against the digest recorded in
`manifests/item1-inventory.json`, which this commit moves to the new
netlist, both cell-model files against
`verification/tools/gate_cell_model_pins.json`, and the macro model against
`reuse.lock.json`.

## Results

- `make -C verification soc-gate-gf180`: 3 tests PASS, 0 skip
  (`soc-gate-gf180.log.txt`). The boot signature block reads as in the
  earlier records: `sig 0x600dc0de mtvec 0x1 traps 2 mcause 5 mepc 0xc0
  mtval 0x30000000`, `resume 0xd00dfeed`, 1 boot, 2 after a mid-run reset,
  3 after a reset from completion.
- `make -C verification soc-gate-gf180-negative`: the faulted netlist fails
  all 3 tests at their named assertions
  (`soc-gate-gf180-negative.log.txt`, `negative-results.xml`). The planted
  fault is the same one-cell change to the clock gate's enable
  (`planted-fault.diff.txt`), on the new netlist.

## Controls that must fail

| Control | Change | Log |
| --- | --- | --- |
| Stale netlist | `GATE_NETLIST` naming the previous netlist, sha256 `f43025be...`, under the inventory pin for the new one | `control-stale-netlist.log.txt` |

It exits 2 before iverilog runs and names both digests: the run is pinned to
the regenerated netlist, and putting the previous one back is refused.

## Provenance

Icarus Verilog 13.0, cocotb 2.0.1, Python 3.12.3;
`scripts/setup-env.sh --check` passes (`setup-env-check.log.txt`). Logs carry
`<worktree>`, `<home>` and `<scratch>` in place of absolute paths.
