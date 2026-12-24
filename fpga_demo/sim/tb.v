`timescale 1ns / 1ps
// Testbench: AXI4-Lite accesses to lsrl_axi, register-mode comparisons and the LFSR self-test.
module tb;
  reg clk = 0, rstn = 0;
  always #5 clk = ~clk;
  reg  [11:0] awaddr = 0, araddr = 0;
  reg  awvalid = 0, wvalid = 0, bready = 1, arvalid = 0, rready = 1;
  reg  [31:0] wdata = 0;
  wire awready, wready, bvalid, arready, rvalid;
  wire [1:0] bresp, rresp;
  wire [31:0] rdata;
  lsrl_axi dut (.s_axi_aclk(clk), .s_axi_aresetn(rstn),
    .s_axi_awaddr(awaddr), .s_axi_awprot(3'b0), .s_axi_awvalid(awvalid), .s_axi_awready(awready),
    .s_axi_wdata(wdata), .s_axi_wstrb(4'hF), .s_axi_wvalid(wvalid), .s_axi_wready(wready),
    .s_axi_bresp(bresp), .s_axi_bvalid(bvalid), .s_axi_bready(bready),
    .s_axi_araddr(araddr), .s_axi_arprot(3'b0), .s_axi_arvalid(arvalid), .s_axi_arready(arready),
    .s_axi_rdata(rdata), .s_axi_rresp(rresp), .s_axi_rvalid(rvalid), .s_axi_rready(rready));

  task wr(input [7:0] a, input [31:0] d);
    begin
      @(negedge clk); awaddr = a; wdata = d; awvalid = 1; wvalid = 1;
      while (!(awready)) @(negedge clk);
      awvalid = 0;
      while (wvalid && !wready) @(negedge clk);
      wvalid = 0;
      while (!bvalid) @(negedge clk);
      @(negedge clk);
    end
  endtask
  task rd(input [7:0] a, output [31:0] d);
    begin
      @(negedge clk); araddr = a; arvalid = 1;
      while (!arready) @(negedge clk);
      arvalid = 0;
      while (!rvalid) @(negedge clk);
      d = rdata; @(negedge clk);
    end
  endtask

  integer i, j, errors, differ_seen;
  reg [31:0] v, r, a, lo, hi, m;
  initial begin
    errors = 0; differ_seen = 0;
    repeat (5) @(negedge clk); rstn = 1;
    rd(8'hFC, v); if (v !== 32'h4C53524C) begin $display("MAGIC FAIL %h", v); errors = errors + 1; end
    rd(8'hD4, v); $display("N_IN=%0d", v);
    rd(8'hD8, v); $display("N_OUT=%0d", v);
    for (i = 0; i < 300; i = i + 1) begin
      wr(8'h00, $random); wr(8'h04, $random); wr(8'h08, $random);
      rd(8'h00, v);                                    // read back an input register
      for (j = 0; j < 4; j = j + 1) begin
        rd(8'h40 + 4*j, r); rd(8'h80 + 4*j, a);
        if (r !== a) differ_seen = differ_seen + 1;
      end
      rd(8'hC4, v); if (v[0]) differ_seen = differ_seen + 1;
    end
    $display("register mode: 300 vectors, differing words = %0d", differ_seen);
    wr(8'hC0, 32'h2);                                  // clear counters
    wr(8'hC0, 32'h1);                                  // run LFSR
    repeat (20000) @(negedge clk);
    wr(8'hC0, 32'h0);
    rd(8'hC8, lo); rd(8'hCC, hi); rd(8'hD0, m);
    $display("LFSR mode: tests = %0d, mismatches = %0d", {hi, lo}, m);
    if (`EXPECT_EQUAL && (differ_seen != 0 || m != 0)) errors = errors + 1;
    if (!`EXPECT_EQUAL && m == 0) errors = errors + 1;
    if ({hi, lo} < 19000) errors = errors + 1;
    if (errors == 0) $display("TB PASS"); else $display("TB FAIL (%0d)", errors);
    $finish;
  end
endmodule
