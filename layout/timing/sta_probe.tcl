set odb     $::env(OPENROAD_PROBE_ODB)
set lib     $::env(OPENROAD_PROBE_LIB)
set period  $::env(OPENROAD_PROBE_PERIOD)
set count   $::env(OPENROAD_PROBE_COUNT)
set top     $::env(OPENROAD_PROBE_TOP)
set clk     $::env(OPENROAD_PROBE_CLOCK)

read_db $odb
read_liberty $lib
set_cmd_units -time ns -capacitance pF
create_clock -name $clk -period $period [get_ports $clk]
set_wire_rc -layer Metal2
estimate_parasitics -placement

set expanded [list -format full_clock_expanded -fields {capacitance slew fanout input_pins} \
    -digits 4 -no_line_splits]

proc emit {marker args} {
    puts "===KLT220_${marker}_BEGIN==="
    uplevel 1 $args
    puts "===KLT220_${marker}_END==="
}

puts "engine [ord::openroad_git_describe]"
puts "odb $odb"
puts "liberty $lib"
puts "clock $clk period_ns $period"
puts "top $top"
puts "cells [llength [get_cells *]]"
puts "registers [llength [all_registers]]"
puts "clocks [llength [all_clocks]]"

set_propagated_clock [all_clocks]
emit PROP_WORST         report_worst_slack -max -digits 4
emit PROP_TNS           report_tns -max -digits 4
emit PROP_HOLD          report_worst_slack -min -digits 4
emit PROP_SKEW          report_clock_skew -setup -digits 4
emit PROP_LATENCY       report_clock_latency -clocks $clk -digits 4
emit PROP_PATHS         report_checks -path_delay max -path_group $clk \
    -group_path_count $count -endpoint_path_count 1 -unique_paths_to_endpoint \
    -sort_by_slack {*}$expanded
set blocks {
    register_file u_core/u_cve2_core/register_file_i/*
    cs_registers  u_core/u_cve2_core/cs_registers_i/*
    if_stage      u_core/u_cve2_core/if_stage_i/*
    id_stage      u_core/u_cve2_core/id_stage_i/*
    ex_block      u_core/u_cve2_core/ex_block_i/*
    load_store    u_core/u_cve2_core/load_store_unit_i/*
    timer         u_fabric/u_timer/*
    uart          u_fabric/u_uart/*
    gpio          u_fabric/u_gpio/*
    rom           u_fabric/u_rom/*
    xbar          u_fabric/u_xbar/*
}
foreach {name pattern} $blocks {
    emit "BLOCK_$name" report_checks -path_delay max -path_group $clk -to $pattern \
        -group_path_count 1 -endpoint_path_count 1 {*}$expanded
}
set ends [list -violators -format end -no_line_splits]
emit SETUP_VIOLATORS    report_check_types -max_delay {*}$ends
emit RECOVERY_VIOLATORS report_check_types -recovery {*}$ends
emit GATING_VIOLATORS   report_check_types -clock_gating_setup {*}$ends

unset_propagated_clock [all_clocks]
emit IDEAL_WORST        report_worst_slack -max -digits 4
emit IDEAL_TNS          report_tns -max -digits 4
emit IDEAL_HOLD         report_worst_slack -min -digits 4
emit IDEAL_WORST_PATH   report_checks -path_delay max -path_group $clk \
    -group_path_count 1 -endpoint_path_count 1 {*}$expanded
exit
