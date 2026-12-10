# Run on klt's floorplan checkpoint, when all eight SRAMs are fixed.
read_db $::env(OPENROAD_LAYOUT_FLOORPLAN_ODB)
set srams {}
foreach inst [[ord::get_db_block] getInsts] {
    if {[[$inst getMaster] getName] eq "sram_256x32"} {
        lappend srams $inst
    }
}
if {[llength $srams] != 8} {
    error "Expected eight sram_256x32 instances, found [llength $srams]"
}
foreach supply {VDD VSS} {
    foreach inst $srams {
        set pin [$inst findITerm $supply]
        if {$pin eq "NULL" || [$pin getNet] eq "NULL" || [[$pin getNet] getName] ne $supply} {
            error "[$inst getName]/$supply is disconnected from the $supply grid"
        }
    }
    check_power_grid -net $supply -floorplanning
}
