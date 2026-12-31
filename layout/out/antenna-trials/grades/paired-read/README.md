# Paired SRAM read mux grade

Route of commit `f73c1f03b0395c8b4a9338742a483797f0184e69`, GDS
`7c266014a3945d9f7ffd91bdba484e8ae5e5e0294b7211fc8facf5fd4737cb84`.
Graded with klt 0.10.14, the open_pdks `f6eeac7` deck and unchanged limits.
The four controls gave their expected outcomes. **Not adopted.** LVS and
supply ERC were not run.

Every deck group, with rule, layer, ratio, limit and routed name, is in the
[classification](soc_top.antenna-classification.json). All 48 are
`ANT.16_ii_ANT.3` on Metal2 with supported names, a limit of 400, a highest
ratio of 494.4, 0.5235 um2 of thick gate and no diffusion. Each is an SRAM Q
output feeding a `mux2_1` data input. The
[route and comparison](../../README.md#paired-sram-read-mux-route-graded-not-adopted-221)
are in the trial record.
