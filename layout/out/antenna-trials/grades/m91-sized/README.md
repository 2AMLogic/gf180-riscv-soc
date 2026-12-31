# Sized SRAM read mux netlist, margin 91

Route of commit `af99a908341ef85a0b551f6d1306a6bf138b9f1f`, GDS
`08649b3d62bafd6d0464afb7344d0608fc551110c38e59a6e1a4286c7ae80c21`.
Graded with klt 0.10.14, the open_pdks `f6eeac7` deck and unchanged limits.
The four controls gave their expected outcomes. It replaced margin 92 as the
[adopted route](../../README.md#margin-91-adopted-221).

The deck reports 0 markers and the router 0 violating nets. `klt erc` flags
48 gates, all with supported names, so this stream does not clear all three
checks. Its LVS matches and its supply ERC is clean. Every gate is in the
[classification](soc_top.antenna-classification.json).
[Route comparison](../../README.md#sized-netlist-margins-91-and-93-graded-221)
