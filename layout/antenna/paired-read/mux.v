// Each first-stage mux can be placed between the two SRAM banks it reads.
(* techmap_celltype = "gf180mcu_fd_sc_mcu7t5v0__mux4_1" *)
module paired_read_mux(input I0, I1, I2, I3, S0, S1, output Z);
  wire banks01, banks23;
  gf180mcu_fd_sc_mcu7t5v0__mux2_1 low_pair  (.I0(I0), .I1(I1), .S(S0), .Z(banks01));
  gf180mcu_fd_sc_mcu7t5v0__mux2_1 high_pair (.I0(I2), .I1(I3), .S(S0), .Z(banks23));
  gf180mcu_fd_sc_mcu7t5v0__mux2_1 read_data (.I0(banks01), .I1(banks23), .S(S1), .Z(Z));
endmodule
