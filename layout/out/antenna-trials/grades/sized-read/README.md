# Sized SRAM read mux grade

Route of commit `56178b276a7b8c31f13c42cda0fa24f15da4e8cf`, GDS
`98506395ff41963fd01b7a75b773c4853c68ca71c96ca70e48e14a4e00108206`.
Graded with klt 0.10.14, the open_pdks `f6eeac7` deck and unchanged limits.
The four controls gave their expected outcomes. Margin 92 remains the adopted
route.

The deck reports 2 markers in 1 group: `ANT.16_ii_ANT.3`, Metal2, ratio 457.91,
limit 400, `u_fabric/net2065` (supported). The router's final check flags the
same net. `klt erc` flags 48 gates, all with supported names, none on that net.
Every group and gate is in the
[classification](soc_top.antenna-classification.json).
[Route comparison](../../README.md#larger-receiver-route-graded-not-adopted-221)
