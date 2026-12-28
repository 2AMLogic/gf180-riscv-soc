# Flat netlist and per-master standard-cell area of a post-CTS ODB (#261).
# Env: OPENROAD_DUMP_ODB, OPENROAD_DUMP_NETLIST (written), OPENROAD_DUMP_CELLS (written: instance,
# master, area in um^2; macros left out).
read_db $::env(OPENROAD_DUMP_ODB)
write_verilog $::env(OPENROAD_DUMP_NETLIST)
set block [ord::get_db_block]
set unit [expr {double([$block getDbUnitsPerMicron])}]
set out [open $::env(OPENROAD_DUMP_CELLS) w]
foreach inst [$block getInsts] {
    set master [$inst getMaster]
    if {[$master isBlock]} continue
    set area [expr {[$master getWidth] / $unit * [$master getHeight] / $unit}]
    puts $out "[$inst getName]\t[$master getName]\t$area"
}
close $out
exit
