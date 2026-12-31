# Sized SRAM read mux netlist, margin 93

Route of commit `68fee8df2fcb1f9b39172cce5ca72e1af52dabc3`, GDS
`2698a6dae81712f825dda7bbe3a31aacd2844906b21cf0d7a2e72f8282b4ffac`.
Graded with klt 0.10.14, the open_pdks `f6eeac7` deck and unchanged limits.
The four controls gave their expected outcomes. Margin 92 remains the adopted
route.

The deck reports 0 markers and the router 0 violating nets. `klt erc` flags
50 gates, all with supported names, so this stream does not clear all three
checks. LVS and supply ERC were not run. Every gate is in the
[classification](soc_top.antenna-classification.json).
[Route comparison](../../README.md#sized-netlist-margins-91-and-93-graded-221)
