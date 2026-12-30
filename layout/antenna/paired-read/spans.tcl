# Measure half-perimeter wirelength from placed pin centers, in micrometers.
# OPENROAD_ANTENNA_ODB names a placement checkpoint. Write the TSV to
# OPENROAD_ANTENNA_SPANS so OpenROAD's own messages stay out of the table.
read_db $::env(OPENROAD_ANTENNA_ODB)

proc pin_span {net} {
    set xs {}
    set ys {}
    if {$net eq "NULL" || [llength [$net getBTerms]] || [llength [$net getITerms]] < 2} {
        error "expected an internal multi-pin net, got $net"
    }
    foreach pin [$net getITerms] {
        lassign [$pin getAvgXY] valid x y
        if {!$valid || [[$pin getInst] getPlacementStatus] ni {PLACED FIRM LOCKED COVER}} {
            error "missing placed pin coordinates on [$net getName]"
        }
        lappend xs $x
        lappend ys $y
    }
    set xs [lsort -integer $xs]
    set ys [lsort -integer $ys]
    return [ord::dbu_to_microns [expr {[lindex $xs end] - [lindex $xs 0]
                                     + [lindex $ys end] - [lindex $ys 0]}]]
}

set rows {}
set macros 0
set pairs 0
foreach inst [[ord::get_db_block] getInsts] {
    set name [$inst getName]
    if {[[$inst getMaster] getName] eq "sram_256x32"} {
        incr macros
        set outputs {}
        for {set bit 0} {$bit < 32} {incr bit} {
            lappend outputs [format {Q[%d]} $bit]
        }
    } elseif {[regexp {/u_array/[^/]+\.(low_pair|high_pair)$} $name]} {
        incr pairs
        set outputs {Z}
    } else {
        continue
    }
    foreach port $outputs {
        set pin [$inst findITerm $port]
        if {$pin eq "NULL"} {error "missing $name/$port"}
        set net [$pin getNet]
        set span [pin_span $net]
        lappend rows [join [list "$name/$port" [$net getName] $span] "\t"]
    }
}

if {$macros != 8 || $pairs ni {0 128}} {
    error "expected eight SRAMs and zero or 128 first-stage muxes, found $macros and $pairs"
}
set out [open $::env(OPENROAD_ANTENNA_SPANS) w]
puts $out "driver\tnet\thpwl_um"
puts $out [join [lsort -dictionary $rows] "\n"]
close $out
