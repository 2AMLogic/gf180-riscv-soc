// Kogge-Stone parallel-prefix adder in technology-independent Verilog (#268).
//
// y = a + b, carry out in y[WIDTH]. No library cell, vendor primitive or
// synthesis attribute: only &, |, ^ on vectors. Level k combines each bit's
// (generate, propagate) pair with the pair 2^k bits below it.
module soc_exp_adder #(
	parameter WIDTH = 33
) (
	input  wire [WIDTH-1:0] a,
	input  wire [WIDTH-1:0] b,
	output wire [WIDTH:0]   y
);
	localparam LEVELS = $clog2(WIDTH);

	wire [WIDTH-1:0] half = a ^ b;
	wire [WIDTH-1:0] g [0:LEVELS];
	wire [WIDTH-1:0] p [0:LEVELS];

	assign g[0] = a & b;
	assign p[0] = a | b;

	genvar k;
	generate
		for (k = 0; k < LEVELS; k = k + 1) begin : level
			localparam SPAN = 1 << k;
			// Bits below SPAN already hold their full prefix: the shifted
			// generate is 0 there and the shifted propagate is padded with 1.
			assign g[k+1] = g[k] | (p[k] & (g[k] << SPAN));
			assign p[k+1] = p[k] & ~(~p[k] << SPAN);
		end
	endgenerate

	// g[LEVELS][i] is the carry out of bit i.
	assign y = {g[LEVELS][WIDTH-1], half ^ (g[LEVELS] << 1)};
endmodule
