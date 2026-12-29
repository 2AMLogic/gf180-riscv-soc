# Post-route STA at one (logic corner, interconnect corner) pair, both clock
# periods (issue #277). Driven by routed_sta.py. The section names and path
# classes are those of macro_sta.tcl, so macro_sta.parse reads each period.
read_db $::env(OPENROAD_RSTA_ODB)
read_liberty $::env(OPENROAD_RSTA_STD_LIB)
read_liberty $::env(OPENROAD_RSTA_SRAM_LIB)
set_cmd_units -time ns -capacitance pF
create_clock -name clk_i -period [lindex $::env(OPENROAD_RSTA_PERIODS) 0] [get_ports clk_i]
read_spef $::env(OPENROAD_RSTA_SPEF)

set expanded [list -format full_clock_expanded -fields {capacitance slew fanout input_pins} \
    -digits 4 -no_line_splits]

proc begin {name} { puts "===M263_${name}_BEGIN===" }
proc finish {name} { puts "===M263_${name}_END===" }

set macros {}
foreach cell [get_cells -hierarchical *] {
    if {[get_property $cell ref_name] eq "sram_256x32"} { lappend macros $cell }
}
set mac_in {}
set mac_ck {}
set mac_q {}
array set is_macro {}
set instances {}
foreach cell $macros {
    set name [get_full_name $cell]
    set is_macro($name) 1
    set liberty [[$cell cell] liberty_cell]
    if {$liberty eq "NULL"} {
        lappend instances "instance $name NONE NONE"
    } else {
        lappend instances "instance $name [[$liberty liberty_library] name] [$liberty name]"
    }
    foreach pin [get_pins -of_objects $cell] {
        set port [get_property $pin lib_pin_name]
        if {[string match Q* $port]} {
            lappend mac_q $pin
        } elseif {$port eq "CLK"} {
            lappend mac_ck $pin
        } elseif {[regexp {^(A|D|WEN)\[|^(CEN|GWEN)$} $port]} {
            lappend mac_in $pin
        }
    }
}
proc std_only {pins} {
    set out {}
    foreach pin $pins {
        set name [get_full_name $pin]
        set inst [string range $name 0 [expr {[string last / $name] - 1}]]
        if {![info exists ::is_macro($inst)]} { lappend out $pin }
    }
    return $out
}
set std_ck [std_only [all_registers -clock_pins]]
set std_d  [std_only [all_registers -data_pins]]
foreach cell [get_cells -hierarchical *] {
    if {![string match *__icg* [get_property $cell ref_name]]} continue
    foreach pin [get_pins -of_objects $cell] {
        if {[get_property $pin lib_pin_name] in {E TE}} { lappend std_d $pin }
    }
}

# electrical limits and annotation do not depend on the period; the clock is
# propagated first so that clock-tree pins carry their real slew
set_propagated_clock [all_clocks]
begin LIMITS
report_check_types -max_slew -max_capacitance -violators -digits 4
finish LIMITS
begin ANNOTATION
report_parasitic_annotation
finish ANNOTATION

foreach period $::env(OPENROAD_RSTA_PERIODS) {
    puts "===PERIOD $period==="
    create_clock -name clk_i -period $period [get_ports clk_i]
    set_propagated_clock [all_clocks]

    begin INSTANCES
    puts [join $instances \n]
    finish INSTANCES

    foreach {class from to} [list std $std_ck $std_d enter $std_ck $mac_in \
                                  leave $mac_ck $std_d between $mac_ck $mac_in] {
        foreach {check delay} {setup max hold min} {
            begin "PATH_${class}_${check}"
            report_checks -path_delay $delay -path_group clk_i -from $from -to $to \
                -group_path_count 1 -endpoint_path_count 1 {*}$expanded
            finish "PATH_${class}_${check}"
        }
    }
    foreach {check delay} {setup max hold min} {
        begin "PATH_all_${check}"
        report_checks -path_delay $delay -path_group clk_i -group_path_count 1 {*}$expanded
        finish "PATH_all_${check}"
    }

    begin PINS
    foreach pin [concat $mac_in $mac_q] {
        puts "pin [get_full_name $pin] [get_property $pin lib_pin_name] [get_property $pin slack_max] [get_property $pin slack_min]"
    }
    finish PINS
    begin MACRO_CLOCK
    foreach pin $mac_ck {
        puts "clk [get_full_name $pin] [get_property $pin arrival_max_rise] [get_property $pin arrival_min_rise] [get_property $pin slew_max]"
    }
    finish MACRO_CLOCK
    begin Q_NETS
    # report_net by the driving pin: the flattened net names of a DEF-read
    # database do not resolve by name in OpenSTA
    foreach pin $mac_q {
        if {[$pin net] eq "NULL"} continue
        sta::redirect_string_begin
        report_net -digits 4 [get_full_name $pin]
        set report [sta::redirect_string_end]
        if {![regexp {Total capacitance: (?:[0-9.e+-]+-)?([0-9.]+)} $report -> total]} {
            error "no load for [get_full_name $pin]"
        }
        puts "qload [get_full_name $pin] $total"
    }
    finish Q_NETS
    begin CLOCK_SKEW
    report_clock_skew -setup -digits 4
    finish CLOCK_SKEW
    begin MIN_PULSE
    report_check_types -min_pulse_width -verbose -digits 4
    finish MIN_PULSE
    foreach {name group} {ASYNC asynchronous GATING {gated clock}} {
        foreach {check delay} {setup max hold min} {
            begin "OTHER_${name}_${check}"
            report_checks -path_delay $delay -path_group [list $group] -group_path_count 1 {*}$expanded
            finish "OTHER_${name}_${check}"
        }
    }
    begin CHECK_SETUP
    check_setup -verbose
    finish CHECK_SETUP
}
exit
