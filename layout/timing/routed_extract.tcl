# RC extraction of the routed DEF at one interconnect corner (issue #277).
# Driven by routed_sta.py. Also writes the database the STA reads and a table of
# every net's connections, from which coverage and violation overlap are counted.
read_lef $::env(OPENROAD_RSTA_TLEF)
read_lef $::env(OPENROAD_RSTA_CELL_LEF)
read_lef $::env(OPENROAD_RSTA_SRAM_LEF)
read_def $::env(OPENROAD_RSTA_DEF)

define_process_corner -ext_model_index 0 $::env(OPENROAD_RSTA_RC)
extract_parasitics -ext_model_file $::env(OPENROAD_RSTA_RULES)
write_spef $::env(OPENROAD_RSTA_SPEF)
write_db $::env(OPENROAD_RSTA_ODB)

# net <tab> signal type <tab> routed <tab> connections; a connection is
# instance/pin|master|direction, or port||direction for a top-level port
set out [open $::env(OPENROAD_RSTA_NETS) w]
foreach net [[ord::get_db_block] getNets] {
    set terms {}
    foreach iterm [$net getITerms] {
        set inst [$iterm getInst]
        set mterm [$iterm getMTerm]
        lappend terms "[$inst getName]/[$mterm getName]|[[$inst getMaster] getName]|[$mterm getIoType]"
    }
    foreach bterm [$net getBTerms] {
        lappend terms "[$bterm getName]||[$bterm getIoType]"
    }
    set routed [expr {[$net getWire] ne "NULL"}]
    puts $out "[$net getName]\t[$net getSigType]\t$routed\t[join $terms \t]"
}
close $out
exit
