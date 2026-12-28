# One corner of the preliminary SRAM-macro-path STA (issue #263). Driven by
# macro_sta.py: the same post-CTS ODB, constraints, clock treatment and
# interconnect estimate at every corner; only the two Liberty files change.
set odb      $::env(OPENROAD_MSTA_ODB)
set std_lib  $::env(OPENROAD_MSTA_STD_LIB)
set sram_lib $::env(OPENROAD_MSTA_SRAM_LIB)
set period   $::env(OPENROAD_MSTA_PERIOD)

read_db $odb
read_liberty $std_lib
read_liberty $sram_lib
set_cmd_units -time ns -capacitance pF
create_clock -name clk_i -period $period [get_ports clk_i]
set_wire_rc -layer Metal2
estimate_parasitics -placement
set_propagated_clock [all_clocks]

set expanded [list -format full_clock_expanded -fields {capacitance slew fanout input_pins} \
    -digits 4 -no_line_splits]

proc begin {name} { puts "===M263_${name}_BEGIN===" }
proc finish {name} { puts "===M263_${name}_END===" }


# --- macro instances and the Liberty cell each one resolved to
set macros {}
foreach cell [get_cells -hierarchical *] {
    if {[get_property $cell ref_name] eq "sram_256x32"} { lappend macros $cell }
}
set mac_in {}
set mac_ck {}
set mac_q {}
begin INSTANCES
foreach cell $macros {
    set name [get_full_name $cell]
    set lc [$cell cell]
    set liberty [$lc liberty_cell]
    if {$liberty eq "NULL"} {
        puts "instance $name NONE NONE"
    } else {
        puts "instance $name [[$liberty liberty_library] name] [$liberty name]"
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
finish INSTANCES

# --- sequential pins of the standard cells only
array set is_macro {}
foreach cell $macros { set is_macro([get_full_name $cell]) 1 }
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
# clock-gate enables are timed endpoints but not register data pins
foreach cell [get_cells -hierarchical *] {
    if {![string match *__icg* [get_property $cell ref_name]]} continue
    foreach pin [get_pins -of_objects $cell] {
        if {[get_property $pin lib_pin_name] in {E TE}} { lappend std_d $pin; puts "clock_gate_pin [get_full_name $pin]" }
    }
}
puts "std_clock_pins [llength $std_ck]"
puts "std_data_pins [llength $std_d]"
puts "macro_input_pins [llength $mac_in]"
puts "macro_clock_pins [llength $mac_ck]"
puts "macro_q_pins [llength $mac_q]"

# --- worst setup and hold per path class, register-clocked path group only
foreach {class from to} [list std $std_ck $std_d enter $std_ck $mac_in \
                              leave $mac_ck $std_d between $mac_ck $mac_in] {
    foreach {check delay} {setup max hold min} {
        begin "PATH_${class}_${check}"
        report_checks -path_delay $delay -path_group clk_i -from $from -to $to \
            -group_path_count 1 -endpoint_path_count 1 {*}$expanded
        finish "PATH_${class}_${check}"
    }
}

# every clk_i path, unfiltered: the classes above must account for its worst
foreach {check delay} {setup max hold min} {
    begin "PATH_all_${check}"
    report_checks -path_delay $delay -path_group clk_i -group_path_count 1 {*}$expanded
    finish "PATH_all_${check}"
}

# --- per-pin coverage: is there a constrained path through each macro pin
begin PINS
foreach pin [concat $mac_in $mac_q] {
    puts "pin [get_full_name $pin] [get_property $pin lib_pin_name] [get_property $pin slack_max] [get_property $pin slack_min]"
}
finish PINS

# --- clock arrival at the macro CLK pins, and the load on every Q net
begin MACRO_CLOCK
foreach pin $mac_ck {
    puts "clk [get_full_name $pin] [get_property $pin arrival_max_rise] [get_property $pin arrival_min_rise] [get_property $pin slew_max]"
}
finish MACRO_CLOCK
begin Q_NETS
set block [ord::get_db_block]
foreach inst [$block getInsts] {
    if {[[$inst getMaster] getName] ne "sram_256x32"} continue
    foreach iterm [$inst getITerms] {
        set net [$iterm getNet]
        if {$net ne "NULL" && [string match Q* [[$iterm getMTerm] getName]]} {
            sta::redirect_string_begin
            report_net -digits 4 [$net getName]
            set report [sta::redirect_string_end]
            regexp {Total capacitance: (?:[0-9.e+-]+-)?([0-9.]+)} $report -> total
            puts "qload [$net getName] $total"
        }
    }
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
exit
