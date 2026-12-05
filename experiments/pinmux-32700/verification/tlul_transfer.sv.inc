// Copyright lowRISC contributors (OpenTitan project).
// Licensed under the Apache License, Version 2.0, see LICENSE for details.
// SPDX-License-Identifier: Apache-2.0

  task automatic transfer(input bit write_en, input logic [31:0] address, input logic [31:0] data,
                          output logic [31:0] result);
    bit granted;
    tl_i = TL_H2D_DEFAULT;
    tl_i.a_valid = 1;
    tl_i.a_opcode = write_en ? PutFullData : Get;
    tl_i.a_size = 2;
    tl_i.a_address = address;
    tl_i.a_data = data;
    tl_i.a_mask = '1;
    tl_i.a_user.instr_type = prim_mubi_pkg::MuBi4False;
    tl_i.a_user.data_intg = get_data_intg(data);
    tl_i.a_user.cmd_intg = get_cmd_intg(tl_i);
    granted = 0;
    for (int i = 0; i < 100; i++) begin
      @(posedge clk);
      if (tl_o.a_ready) begin
        granted = 1;
        break;
      end
    end
    if (!granted) $fatal(1, "TL request timeout");
    @(negedge clk);
    tl_i.a_valid = 0;
    for (int i = 0; i < 100; i++) begin
      @(posedge clk);
      if (tl_o.d_valid) begin
        if (tl_o.d_error) $fatal(1, "TL response error addr=%h", address);
        result = tl_o.d_data;
        @(negedge clk);
        return;
      end
    end
    $fatal(1, "TL response timeout");
  endtask
  task automatic write_reg(input logic [31:0] address, input logic [31:0] data);
    logic [31:0] ignored;
    transfer(1, address, data, ignored);
  endtask
