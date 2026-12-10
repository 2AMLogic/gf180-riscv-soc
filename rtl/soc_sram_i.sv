// SRAM wrapper for gf180 on the origin's soc_sram_i(AW, USE_PORT1) interface
// (spec/row-8a-instruction-sram-decision.md: the instruction SRAM is
// single-port 1RW, so the fabric is built with ISRAM_1RW=1).
//
// USE_PORT1=0: the single-port memory, the only configuration the gf180
// macro serves, built on the soc_sram_d array (2**(AW-8) sram_256x32 macros,
// default AW=10: 4 KB); see soc_sram_d.sv for the INTERIM / PROVISIONAL
// notes, which apply here unchanged. At ISRAM_1RW=1 soc_fabric instantiates
// this wrapper with USE_PORT1=0 for both the instruction SRAM and the data
// SRAM. Port 1 is not built and dout1 reads zero.
//
// USE_PORT1=1: the origin's 1rw1r wrapper, the fabric's ISRAM_1RW=0 branch.
// The macro has one port and a second one is a bitcell/macro design, out of
// scope here (CLAUDE.md), so elaborating it is an error: build with
// ISRAM_1RW=1.
module soc_sram_i #(
    parameter int AW        = 10,
    parameter bit USE_PORT1 = 1'b1
) (
    input  logic          clk0,
    input  logic          csb0,
    input  logic          web0,
    input  logic [3:0]    wmask0,
    input  logic [AW-1:0] addr0,
    input  logic [31:0]   din0,
    output logic [31:0]   dout0,
    input  logic          clk1,
    input  logic          csb1,
    input  logic [AW-1:0] addr1,
    output logic [31:0]   dout1
);
  if (USE_PORT1) begin : g_port1_unsupported
    $error("soc_sram_i with USE_PORT1=1 has no gf180 macro: the macro is single-port; build with ISRAM_1RW=1");
  end

  soc_sram_d #(
      .AW(AW)
  ) u_array (
      .clk0,
      .csb0,
      .web0,
      .wmask0,
      .addr0,
      .din0,
      .dout0
  );

  if (!USE_PORT1) begin : g_no_port1
    assign dout1 = '0;
  end
endmodule
