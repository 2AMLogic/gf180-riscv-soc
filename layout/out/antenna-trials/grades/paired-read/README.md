# Paired SRAM read mux grade

Route of commit `f73c1f03b0395c8b4a9338742a483797f0184e69`, GDS
`7c266014a3945d9f7ffd91bdba484e8ae5e5e0294b7211fc8facf5fd4737cb84`.
Graded with klt 0.10.14, the open_pdks `f6eeac7` deck and unchanged limits.
The four controls gave their expected outcomes. Margin 92 remains the adopted
route. The combined KLT run used `layout/erc-supply-spec.json` and found one
island each for VDD and VSS. Supply ERC was clean with zero findings. The
trial produced neither a standalone supply signoff report nor an LVS result.
[Combined KLT manifest](soc_top.klt-erc-antenna.manifest.json)

Every deck group, with rule, layer, ratio, limit and routed name, is in the
[classification](soc_top.antenna-classification.json). All 48 are
`ANT.16_ii_ANT.3` on Metal2 with supported names, a limit of 400, a highest
ratio of 494.4, 0.5235 um2 of thick gate and no diffusion. Each is an SRAM Q
output feeding a `mux2_1` data input.

The final router log counts three violating nets and the route response names
them. Each matches one of the 48 deck groups. All three names are under `u_fabric/u_dsram/u_array/`. The router and deck Metal2 ratios agree to
two decimal places. KLT flags the same nets on the higher layers listed below.

| D-SRAM output | Final router Metal2 ratio | PDK deck Metal2 ratio | KLT gate | KLT violating layers |
|---|---:|---:|---|---|
| `macro_q[3][15]` | 415.54 | 415.53696 | `gate67799` | Metal4, Metal5 |
| `macro_q[0][25]` | 411.49 | 411.49341 | `gate67153` | Metal3, Metal4, Metal5 |
| `macro_q[0][7]` | 406.29 | 406.29456 | `gate67634` | Metal5 |

The other 45 supported deck nets are absent from the final router listing.
[Final router response](../../rs-20261230T221552Z-f73c1f03-2c047dfa985b53202e7e04d9f9a1a2e5/s00/files/build/fleet/place_and_route.response.json)
· [Route comparison](../../README.md#paired-sram-read-mux-route-graded-not-adopted-221)
