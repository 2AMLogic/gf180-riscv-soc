// Synthesis-time stand-in for the stamped cve2_clock_gate (issue #43,
// spec/clock-gate-decision.md). The stamped module is a behavioural
// latch-plus-AND that klt never maps; this replaces it with the library's
// integrated clock gate. Same module name and ports. rtl/ is not edited.
//
// icgtp_* (latch_posedge_precontrol): while CLK is low the latch follows
// E | TE; Q = CLK & latch. That is the stamped gate's function, with
// E = en_i and TE = scan_cg_en_i (the core's test enable).
module cve2_clock_gate (
    input  clk_i,
    input  en_i,
    input  scan_cg_en_i,
    output clk_o
);
  gf180mcu_fd_sc_mcu7t5v0__icgtp_2 u_icg (
      .CLK(clk_i),
      .E  (en_i),
      .TE (scan_cg_en_i),
      .Q  (clk_o)
  );
endmodule
