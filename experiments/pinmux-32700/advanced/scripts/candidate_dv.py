# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
from common import *
import subprocess

root = A / "candidate_dv"
old = (
    P
    / "worktrees/optimized/hw/top_earlgrey/dv/env/seq_lib/chip_padctrl_attributes_vseq.sv"
)
helper = """
  // Candidate compact-selector CSR regression. Invoke after reset while REGWEN is open.
  // The caller must restore reset afterwards: the final checks close each REGWEN.
  task pinmux_compact_sel_csr_checks();
    for (int kind = 0; kind < 2; kind++) begin
      int count = kind == 0 ? pinmux_reg_pkg::NMioPeriphIn : pinmux_reg_pkg::NMioPads;
      int width = kind == 0 ? pinmux_pkg::MioInselWidth : pinmux_pkg::MioOutselWidth;
      string prefix = kind == 0 ? "mio_periph_insel" : "mio_outsel";
      for (int k = 0; k < count; k++) begin
        uvm_reg csr = get_pinmux_csr(prefix, k);
        uvm_reg regwen = get_pinmux_csr({prefix, "_regwen"}, k);
        uvm_reg_data_t expected = csr.get_reset();
        logic [pinmux_pkg::SelMaskWidth-1:0] legal = kind == 0 ?
            pinmux_pkg::SelMaskWidth'(pinmux_pkg::MioPeriphInselLegal[k]) :
            pinmux_pkg::SelMaskWidth'(pinmux_pkg::MioOutselLegal[k]);
        csr_rd_check(.ptr(csr), .check_val(expected));
        repeat (2) begin
          for (int value = 0; value < (1 << width); value++) begin
            // Automatic write prediction assumes all writes take effect. Correct it
            // explicitly for the documented illegal-write retention behavior.
            csr_wr(.ptr(csr), .value(value), .blocking(1), .predict(0));
            if (legal[value]) expected = value;
            `DV_CHECK(csr.predict(expected, -1, UVM_PREDICT_DIRECT))
            csr_rd_check(.ptr(csr), .check_val(expected));
          end
        end
        csr_wr(.ptr(regwen), .value(0), .blocking(1));
        csr_wr(.ptr(regwen), .value(1), .blocking(1));
        csr_rd_check(.ptr(regwen), .check_val(0));
        csr_wr(.ptr(csr), .value(0), .blocking(1), .predict(0));
        `DV_CHECK(csr.predict(expected, -1, UVM_PREDICT_DIRECT))
        csr_rd_check(.ptr(csr), .check_val(expected));
      end
    end
  endtask
"""
s = old.read_text()
i = s.rfind("endclass")
(root / "chip_padctrl_attributes_vseq.sv").write_text(s[:i] + helper + s[i:])
r = subprocess.run(
    [
        "diff",
        "-u",
        "--label",
        "a/hw/top_earlgrey/dv/env/seq_lib/chip_padctrl_attributes_vseq.sv",
        "--label",
        "b/hw/top_earlgrey/dv/env/seq_lib/chip_padctrl_attributes_vseq.sv",
        str(old),
        str(root / "chip_padctrl_attributes_vseq.sv"),
    ],
    capture_output=True,
    text=True,
)
(root / "chip_csr_helper.patch").write_text(r.stdout)
asserts = "// Copyright lowRISC contributors (OpenTitan project).\n// Licensed under the Apache License, Version 2.0, see LICENSE for details.\n// SPDX-License-Identifier: Apache-2.0\n\n`include \"prim_assert.sv\"\n\nmodule pinmux_compact_index_assert_fpv (\n  input logic clk_i,\n  input logic rst_ni\n);\n  import pinmux_reg_pkg::*;\n  import pinmux_pkg::*;\n\n  for (genvar k = 0; k < NMioPeriphIn; k++) begin : gen_insel\n    `ASSERT(IndexValid_A,\n            int'(pinmux.gen_mio_periph_insel[k].idx_q) < $countones(MioPeriphInselLegal[k]))\n    `COVER(LegalWrite_C, pinmux.reg2hw.mio_periph_insel[k].qe &&\n                       MioPeriphInselLegal[k][pinmux.reg2hw.mio_periph_insel[k].q])\n    if ($countones(MioPeriphInselLegal[k]) < 2**MioInselWidth) begin : gen_illegal_cover\n      `COVER(IllegalWrite_C, pinmux.reg2hw.mio_periph_insel[k].qe &&\n                           !MioPeriphInselLegal[k][pinmux.reg2hw.mio_periph_insel[k].q])\n    end\n  end\n\n  for (genvar k = 0; k < NMioPads; k++) begin : gen_outsel\n    `ASSERT(IndexValid_A,\n            int'(pinmux.gen_mio_outsel[k].idx_q) < $countones(MioOutselLegal[k]))\n    `COVER(LegalWrite_C, pinmux.reg2hw.mio_outsel[k].qe &&\n                       MioOutselLegal[k][pinmux.reg2hw.mio_outsel[k].q])\n    if ($countones(MioOutselLegal[k]) < 2**MioOutselWidth) begin : gen_illegal_cover\n      `COVER(IllegalWrite_C, pinmux.reg2hw.mio_outsel[k].qe &&\n                           !MioOutselLegal[k][pinmux.reg2hw.mio_outsel[k].q])\n    end\n  end\nendmodule\n"
(root / "pinmux_compact_index_assert_fpv.sv").write_text(asserts)
(root / "integration.md").write_text(
    """Candidate fragments for review, not an installed official test. The CSR helper uses the existing chip sequence get_pinmux_csr/CSR API and intentionally corrects expected readback after illegal writes. Call it from a dedicated sequence after initialization/reset and restore reset afterwards; add a test entry, sequence list inclusion and coverage sampling. Confirm RAL predictor ordering with the chip scoreboard in a licensed UVM run before integration. Bind the index monitor alongside the existing pinmux_assert_fpv checker and add its file/testpoints to the FPV core/testplan. Its assertions complement the prototype legal/write checks; Verilator lint does not execute these macros. Coordinate with open PR #32690 rather than duplicating the new FPV architecture.\n"""
)
print(
    "Candidate CSR helper patch and index assertions prepared; official integration/execution pending."
)
