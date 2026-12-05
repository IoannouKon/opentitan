// Copyright lowRISC contributors (OpenTitan project).
// Licensed under the Apache License, Version 2.0, see LICENSE for details.
// SPDX-License-Identifier: Apache-2.0

// Candidate sampled coverage. Attach to the dedicated CSR sequence after review.
class pinmux_compact_sel_cov extends uvm_object;
  `uvm_object_utils(pinmux_compact_sel_cov)

  covergroup write_cg with function sample (
      bit output_select,
      int legal_count,
      bit legal_write,
      bit locked,
      bit accepted,
      int selector_value
  );
    option.per_instance = 1;
    direction_cp: coverpoint output_select;
    count_cp: coverpoint legal_count {
      bins singleton = {1};
      bins power_of_two = {2, 4, 8, 16, 32, 64, 128};
      bins non_power_of_two = {[3 : 127]} with ((item & (item - 1)) != 0);
    }
    legality_cp: coverpoint legal_write;
    locked_cp: coverpoint locked;
    accepted_cp: coverpoint accepted;
    special_cp: coverpoint selector_value {
      bins zero = {0}; bins one = {1}; bins two = {2}; bins routed = {[3 : 127]};
    }
    writes_cross: cross direction_cp, legality_cp, locked_cp, accepted_cp{
      ignore_bins locked_accept = binsof(locked_cp) intersect {1} &&
                                  binsof(accepted_cp) intersect {
        1
      };
      ignore_bins illegal_accept = binsof(legality_cp) intersect {0} &&
                                   binsof(accepted_cp) intersect {
        1
      };
    }
    special_cross: cross direction_cp, special_cp;
  endgroup

  function new(string name = "pinmux_compact_sel_cov");
    super.new(name);
    write_cg = new();
  endfunction
endclass
