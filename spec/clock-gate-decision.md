# Decision record: core clock gate at synthesis

**Status**: Decided, 2026-12-09 (operator ruling). Implements issue #43.
**Divergence**: one module of the unmodified core is replaced at synthesis.

## Question

How does the core's `cve2_clock_gate` reach the `gf180mcu_fd_sc_mcu7t5v0`
library? The stamped module is a behavioural latch plus AND; `klt synthesize`
leaves its `$_DLATCH_N_` unmapped, which is not a library cell and blocks
place-and-route (#23).

## Rulings

- 2026-10-28: map the latch with `klt`, core unmodified. Not reachable:
  klt only maps wire-for-wire and refuses a polarity mismatch
  (klayout-tools#9215).
- 2026-12-09 (operator, round `20261209-r33`, `r33-q63`): **option (a)**,
  superseding the 2026-10-28 unmodified-core ruling. Substitute
  `cve2_clock_gate` at synthesis with an `icgtp_*` ICG stand-in.

## Decision

Substitute `cve2_clock_gate` with
[`synth/cve2_clock_gate_icg.v`](../synth/cve2_clock_gate_icg.v) (sha256
`0ef192ea965ec020e809204bbc95ca9c0f961e73741dfaddd6577e2d2d5bd716`): same module name and ports, one
`gf180mcu_fd_sc_mcu7t5v0__icgtp_2`.

- **Divergence from the unmodified core**: module `cve2_clock_gate`. The
  stamped `rtl/` is not edited and the `cve2_clock_gate.sv` sha256 in
  `reuse.lock.json` is unchanged (`10c56666...705e`). `synth/regen.sh`
  strips the module from the sv2v-converted core into
  `build/synth/cve2_top_nogate.v` (untracked) and the request lists the
  stand-in instead, as the boot ROM constants are.
- **Pin handling, from the library model** (`statetable("CLK E TE")`,
  `state_function "(CLK&IQ2)"`, `latch_posedge_precontrol`): the latch
  follows `E | TE` while `CLK` is low and `Q = CLK & latch`. That is the
  stamped function with `E = en_i`, `TE = scan_cg_en_i` (the core's
  `test_en_i`). `TE` is driven from the core's test enable, not tied.
- **Netlist evidence** (`synth/soc_top_synth.v`): instance
  `u_icg` is `.CLK(clk_i) .E(en_i) .TE(scan_cg_en_i) .Q(clk_o)`;
  `yosys ... select -assert-none t:$dlatch* t:$_DLATCH*` exits 0.
  `instance_counts_by_type`: 80 `gf180mcu_fd_sc_mcu7t5v0` cell types, one
  of them `icgtp_2`, plus 8 `sram_256x32`; nothing else. 20 753 instances
  on `klt 0.10.1.dev1532`; 26 084 on the pinned `klt 0.10.0`, whose 5 331
  extra are tie cells with no load ([`synth/README.md`](../synth/README.md)).
- **Drive strength `_2`**: the gate output is the root of the core clock
  tree, so the smallest `_1` was judged under-driven; `_4` is not warranted
  before CTS. A choice for this mapping only; CTS sizing is open (below).

## Consequences: open items, not measured

- **CTS**: how the clock tree treats the ICG output (insertion delay, skew
  between gated core flops and ungated clock sinks) is decided in #23.
- **STA**: the ICG's clock-gating setup and hold checks on `E`/`TE` and the
  `icgtp_2` choice are checked in #23. No timing or power figure comes from
  this record.
- **Behaviour** (2026-12-22, #203): the boot firmware test runs on the
  committed netlist at zero delay, with the cell model of the pinned PDK
  ([`../verification/records/soc-gate-gf180/`](../verification/records/soc-gate-gf180/),
  `make -C verification soc-gate-gf180`). It shows the core clock held off
  after each reset through the `icgtp_2`, while `E` is low, and released when
  `E` returns; a planted fault that holds the gate closed fails the run at
  its named assertions. The boot image never sleeps the core, so the
  controller's sleep and wake through the gate is not exercised. This is one
  firmware test, not an equivalence proof: the origin's architectural tests
  have **not** been rerun on the netlist, and no equivalence claim is made.
  Expected difference from the behavioural latch, from the cell model only:
  none in function at zero delay; the cell adds real delay and a
  clock-gating timing check the behavioural model lacks.

## Rejected

- Wait for klayout-tools#9411 (active-low latch mapping): undated, and a
  discrete latch plus AND is treated less cleanly by CTS and STA.
- Tie the gate open: changes the core's clocking behaviour and gives up all
  core clock gating.
