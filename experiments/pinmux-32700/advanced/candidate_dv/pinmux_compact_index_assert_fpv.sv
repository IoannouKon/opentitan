// Copyright lowRISC contributors (OpenTitan project).
// Licensed under the Apache License, Version 2.0, see LICENSE for details.
// SPDX-License-Identifier: Apache-2.0

`include "prim_assert.sv"

module pinmux_compact_index_assert_fpv (
  input logic clk_i,
  input logic rst_ni
);
  import pinmux_reg_pkg::*;
  import pinmux_pkg::*;

  for (genvar k = 0; k < NMioPeriphIn; k++) begin : gen_insel
    localparam logic [SelMaskWidth-1:0] Legal = SelMaskWidth'(MioPeriphInselLegal[k]);
    `ASSERT(IndexValid_A, int'(pinmux.gen_mio_periph_insel[k].idx_q) < $countones(Legal))
    `COVER(LegalWrite_C,
           pinmux.reg2hw.mio_periph_insel[k].qe && Legal[pinmux.reg2hw.mio_periph_insel[k].q])
    for (genvar value = 0; value < 2 ** MioInselWidth; value++) begin : gen_value
      if (Legal[value]) begin : gen_legal
        `COVER(EveryLegalValue_C,
               pinmux.reg2hw.mio_periph_insel[k].qe && pinmux.reg2hw.mio_periph_insel[k].q == value)
      end
    end
    if ($countones(Legal) < 2 ** MioInselWidth) begin : gen_illegal_cover
      `COVER(IllegalWrite_C,
             pinmux.reg2hw.mio_periph_insel[k].qe && !Legal[pinmux.reg2hw.mio_periph_insel[k].q])
    end
  end

  for (genvar k = 0; k < NMioPads; k++) begin : gen_outsel
    localparam logic [SelMaskWidth-1:0] Legal = SelMaskWidth'(MioOutselLegal[k]);
    `ASSERT(IndexValid_A, int'(pinmux.gen_mio_outsel[k].idx_q) < $countones(Legal))
    `COVER(LegalWrite_C, pinmux.reg2hw.mio_outsel[k].qe && Legal[pinmux.reg2hw.mio_outsel[k].q])
    for (genvar value = 0; value < 2 ** MioOutselWidth; value++) begin : gen_value
      if (Legal[value]) begin : gen_legal
        `COVER(EveryLegalValue_C,
               pinmux.reg2hw.mio_outsel[k].qe && pinmux.reg2hw.mio_outsel[k].q == value)
      end
    end
    if ($countones(Legal) < 2 ** MioOutselWidth) begin : gen_illegal_cover
      `COVER(IllegalWrite_C,
             pinmux.reg2hw.mio_outsel[k].qe && !Legal[pinmux.reg2hw.mio_outsel[k].q])
    end
  end
endmodule
