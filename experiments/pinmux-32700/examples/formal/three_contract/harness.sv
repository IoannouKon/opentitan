// Copyright lowRISC contributors (OpenTitan project).
// Licensed under the Apache License, Version 2.0, see LICENSE for details.
// SPDX-License-Identifier: Apache-2.0

module formal_top(input logic clk,rst_n,we,lock,input logic [W-1:0] value,input logic [127:0] routing_data);
 parameter W=4;
 localparam SelMaskWidth=128;
 localparam logic [127:0] Legal=128'h8003;
  function automatic int unsigned sel_idx_width(logic [SelMaskWidth-1:0] legal);
    int unsigned num_legal = 0;
    for (int unsigned i = 0; i < SelMaskWidth; i++) begin
      num_legal += legal[i];
    end
    return (num_legal > 1) ? $clog2(num_legal) : 1;
  endfunction

  // Index of a legal select value.
  // Returns 0 for illegal values, these must be filtered out by the caller.
  function automatic int unsigned sel_encode(logic [SelMaskWidth-1:0] legal, int unsigned value);
    int unsigned rank = 0;
    sel_encode = 0;
    for (int unsigned i = 0; i < SelMaskWidth; i++) begin
      if (legal[i]) begin
        if (value == i) begin
          sel_encode = rank;
        end
        rank++;
      end
    end
  endfunction

  // Select value of an index.
  // Returns 0 for indices beyond the number of legal values.
  function automatic int unsigned sel_decode(logic [SelMaskWidth-1:0] legal, int unsigned idx);
    int unsigned rank = 0;
    sel_decode = 0;
    for (int unsigned i = 0; i < SelMaskWidth; i++) begin
      if (legal[i]) begin
        if (idx == rank) begin
          sel_decode = i;
        end
        rank++;
      end
    end
  endfunction


 localparam IdxWidth=sel_idx_width(Legal);
 localparam logic[IdxWidth-1:0] IdxResval=IdxWidth'(sel_encode(Legal,15));
 logic locked=0; wire qe=we&&!locked;
 always_ff @(posedge clk or negedge rst_n) if(!rst_n) locked<=0;else if(lock) locked<=1;
    logic [IdxWidth-1:0] idx_q;
    always_ff @(posedge clk or negedge rst_n) begin
      if (!rst_n) begin
        idx_q <= IdxResval;
      end else if (qe && Legal[value]) begin
        idx_q <= IdxWidth'(sel_encode(Legal, int'(value)));
      end
    end


 wire [W-1:0] effective=W'(sel_decode(Legal,int'(idx_q)));
 logic [W-1:0] reference_q;
 always_ff @(posedge clk or negedge rst_n) begin
 if(!rst_n) reference_q<=W'(15);
 else if(qe && Legal[value]) reference_q<=value;
 end
 reg past_valid=0;
 initial assume(!rst_n);
 always @(posedge clk) begin
 past_valid<=1;

 if(past_valid) begin
 assert(effective==reference_q);
 assert(int'(idx_q)<$countones(Legal));
 assert(routing_data[effective]==routing_data[reference_q]);
 if($past(rst_n)&&rst_n) begin
 if(!$past(qe) || !$past(Legal[value])) assert(effective==$past(effective));
 if($past(qe&&Legal[value])) assert(effective==$past(value));
 if($past(locked)) assert(effective==$past(effective));
 end
 if(!$past(rst_n)&&rst_n) assert(effective==W'(15));
 end
 end
 always_comb begin
 if(Legal[value]) assert(W'(sel_decode(Legal,sel_encode(Legal,int'(value))))==value);
 end
 wire reached=(effective==W'(15))&&locked;
endmodule
