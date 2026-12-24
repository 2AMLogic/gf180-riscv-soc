# records

Append-only evidence. A record is never edited after it lands; a later record
supersedes it.

```
records/<kind>/<timestamp>-<sha>/
    provenance.json     required
    ...                 logs, diffs, a README explaining them
```

- `<kind>`: what was run, e.g. `soc-rtl`.
- `<timestamp>`: UTC, `YYYYMMDDTHHMMSSZ`. `<sha>`: 7-40 hex characters of the
  commit the run used.
- `provenance.json` is a JSON object with non-empty values for `commit` (the
  full SHA), `pdk_revision` (the pinned open_pdks revision), `tool_versions`
  (an object, tool to version, from `scripts/setup-env.sh`'s pins) and
  `command` (the command that produced the record).

A record identifies the environment, never the author or the machine: logs
carry `<worktree>` and `<home>` in place of absolute paths. Every record here
is simulation, RTL-level or gate-level at zero delay; none of it is measured.

Check with `python3 -I verification/tools/lint_records.py`.

| Kind | Records | What |
| --- | --- | --- |
| `soc-rtl` | `20261210T134248Z-8aaa5c3` | the origin's cocotb suites on this repo's RTL, with both SRAM models and the controls that must fail |
| `archtest` | `20261210T184147Z-1e776c5` | the origin's `riscv-arch-test` (ACT4) suite on this repo's RTL, on the testbench-only RAM with the behavioural SRAM wrapper, with the negative control and the controls that must fail |
| `soc-gate-gf180` | `20261222T101735Z-7300f85`, superseded by `20261222T122911Z-c141ea5`, then `20261222T143354Z-14bda56`, then [20261224T102118Z-bac8104](soc-gate-gf180/20261224T102118Z-bac8104/README.md) | the boot firmware on `synth/soc_top_synth.v` at zero delay, through the `icgtp_2` clock gate and the generated boot ROM, with a planted single-cell fault and the controls that must fail; the latest on the netlist regenerated at klt 0.10.10 |
