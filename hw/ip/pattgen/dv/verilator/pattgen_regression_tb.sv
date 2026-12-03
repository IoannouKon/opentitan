// Copyright lowRISC contributors (OpenTitan project).
// Licensed under the Apache License, Version 2.0, see LICENSE for details.
// SPDX-License-Identifier: Apache-2.0

module pattgen_regression_tb;
  timeunit 1ns / 1ps;

  import pattgen_ctrl_pkg::*;
  import pattgen_reg_pkg::*;

  localparam int NumChannels = 2;
  logic clk_i = 1'b0;
  logic rst_ni = 1'b1;
  pattgen_chan_ctrl_t ctrl[NumChannels];
  pattgen_reg2hw_t reg2hw;
  pattgen_hw2reg_t hw2reg;
  logic [NumChannels-1:0] pcl, pda, done, intr;
  string suite, scenario;
  int errors, scenarios;
  realtime last_posedge;

  always #5ns clk_i = ~clk_i;
  always @(posedge clk_i) last_posedge = $realtime;

  always @(pcl or pda) begin
    // Asserting reset may change the pins between rising edges.
    if (rst_ni && $realtime != last_posedge) begin
      $display("FAIL %s: output changed between rising edges at %0t", scenario, $time);
      errors++;
    end
  end

  always_comb begin
    reg2hw                                       = '0;
    reg2hw.ctrl.enable_ch0.q                     = ctrl[0].enable;
    reg2hw.ctrl.polarity_ch0.q                   = ctrl[0].polarity;
    reg2hw.ctrl.inactive_level_pcl_ch0.q         = ctrl[0].inactive_level_pcl;
    reg2hw.ctrl.inactive_level_pda_ch0.q         = ctrl[0].inactive_level_pda;
    reg2hw.prediv_ch0.q                          = ctrl[0].prediv;
    reg2hw.size.len_ch0.q                        = ctrl[0].len;
    reg2hw.size.reps_ch0.q                       = ctrl[0].reps;
    {reg2hw.data_ch0[1].q, reg2hw.data_ch0[0].q} = ctrl[0].data;
    reg2hw.ctrl.enable_ch1.q                     = ctrl[1].enable;
    reg2hw.ctrl.polarity_ch1.q                   = ctrl[1].polarity;
    reg2hw.ctrl.inactive_level_pcl_ch1.q         = ctrl[1].inactive_level_pcl;
    reg2hw.ctrl.inactive_level_pda_ch1.q         = ctrl[1].inactive_level_pda;
    reg2hw.prediv_ch1.q                          = ctrl[1].prediv;
    reg2hw.size.len_ch1.q                        = ctrl[1].len;
    reg2hw.size.reps_ch1.q                       = ctrl[1].reps;
    {reg2hw.data_ch1[1].q, reg2hw.data_ch1[0].q} = ctrl[1].data;
  end

  // Observe the hardware interrupt-state write strobes. No CSR bus model is needed.
  assign done = {hw2reg.intr_state.done_ch1.de, hw2reg.intr_state.done_ch0.de};

  pattgen_core dut (
    .clk_i,
    .rst_ni,
    .reg2hw,
    .hw2reg,
    .pda0_tx_o(pda[0]),
    .pcl0_tx_o(pcl[0]),
    .pda1_tx_o(pda[1]),
    .pcl1_tx_o(pcl[1]),
    .intr_done_ch0_o(intr[0]),
    .intr_done_ch1_o(intr[1])
  );

  function automatic pattgen_chan_ctrl_t make_cfg(bit polarity, bit [1:0] idle);
    pattgen_chan_ctrl_t cfg = '{
        enable: 1'b0,
        polarity: polarity,
        inactive_level_pcl: idle[1],
        inactive_level_pda: idle[0],
        prediv: 32'd1,
        data: 64'hB2,
        len: 6'd7,
        reps: 10'd1
    };
    return cfg;
  endfunction

  function automatic logic [1:0] idle_pins(pattgen_chan_ctrl_t cfg);
    return {cfg.inactive_level_pcl, cfg.inactive_level_pda};
  endfunction

  function automatic int pattern_cycles(pattgen_chan_ctrl_t cfg);
    return 2 * (int'(cfg.prediv) + 1) * (int'(cfg.len) + 1) * (int'(cfg.reps) + 1);
  endfunction

  task automatic check_outputs(int ch, logic [1:0] pins, bit event_done);
    if ({pcl[ch], pda[ch], done[ch]} !== {pins, event_done} ||
        {pcl[1-ch], pda[1-ch], done[1-ch]} !== 3'b000) begin
      $display("FAIL %s at %0t: ch%0d expected %b/%b, pcl=%b pda=%b done=%b", scenario, $time, ch,
               pins, event_done, pcl, pda, done);
      errors++;
    end
    if (suite == "normal") $display("TRACE %0t %b %b %b", $time, pcl, pda, done);
  endtask

  task automatic sample_outputs(int ch, logic [1:0] pins, bit event_done);
    @(posedge clk_i);
    #1ns;
    check_outputs(ch, pins, event_done);
  endtask

  task automatic configure(int ch, pattgen_chan_ctrl_t cfg);
    scenarios++;
    @(negedge clk_i);
    rst_ni = 1'b0;
    ctrl   = '{default: '0};
    sample_outputs(ch, 2'b00, 1'b0);
    @(negedge clk_i);
    rst_ni   = 1'b1;
    ctrl[ch] = cfg;
    sample_outputs(ch, 2'b00, 1'b0);
    sample_outputs(ch, idle_pins(cfg), 1'b0);
  endtask

  task automatic play(int ch, pattgen_chan_ctrl_t cfg, int cycles);
    int half_period = int'(cfg.prediv) + 1;
    int last_cycle = pattern_cycles(cfg) - 1;
    @(negedge clk_i);
    ctrl[ch].enable = 1'b1;
    for (int cycle = 0; cycle < cycles; cycle++) begin
      bit clock_phase = 1'(cycle / half_period);
      int bit_index = (cycle / (2 * half_period)) % (int'(cfg.len) + 1);
      sample_outputs(ch, {cfg.polarity ^ clock_phase, cfg.data[bit_index]}, cycle == last_cycle);
    end
  endtask

  task automatic disable_channel(int ch);
    @(negedge clk_i);
    ctrl[ch].enable = 1'b0;
  endtask

  task automatic check_abort(int ch, pattgen_chan_ctrl_t cfg, int cycles, string label);
    scenario = $sformatf("%s ch%0d pol=%b idle=%b cycle=%0d", label, ch, cfg.polarity,
                         idle_pins(cfg), cycles);
    configure(ch, cfg);
    play(ch, cfg, cycles);
    disable_channel(ch);
    repeat (20) sample_outputs(ch, idle_pins(cfg), 1'b0);
  endtask

  task automatic check_completion(int ch, pattgen_chan_ctrl_t cfg, int disable_delay);
    scenario = $sformatf(
        "completion ch%0d pol=%b idle=%b div=%0d disable_delay=%0d",
        ch,
        cfg.polarity,
        idle_pins(
            cfg
        ),
        cfg.prediv,
        disable_delay
    );
    configure(ch, cfg);
    play(ch, cfg, pattern_cycles(cfg));
    if (disable_delay >= 0) begin
      repeat (disable_delay) sample_outputs(ch, idle_pins(cfg), 1'b0);
      disable_channel(ch);
    end
    repeat (4) sample_outputs(ch, idle_pins(cfg), 1'b0);
  endtask

  task automatic check_restart(int ch, pattgen_chan_ctrl_t first_cfg, bit after_completion,
                               int disabled_cycles);
    pattgen_chan_ctrl_t next_cfg = make_cfg(~first_cfg.polarity, ~idle_pins(first_cfg));
    next_cfg.prediv = 32'd0;
    next_cfg.data = 64'h9;
    next_cfg.len = 6'd3;
    next_cfg.reps = 10'd0;
    scenario = $sformatf(
        "restart ch%0d pol=%b idle=%b after_done=%b disabled_cycles=%0d",
        ch,
        first_cfg.polarity,
        idle_pins(
            first_cfg
        ),
        after_completion,
        disabled_cycles
    );
    configure(ch, first_cfg);
    play(ch, first_cfg, after_completion ? pattern_cycles(first_cfg) : 6);
    @(negedge clk_i);
    ctrl[ch] = next_cfg;
    sample_outputs(ch, idle_pins(first_cfg), 1'b0);
    // The new idle configuration takes a second edge to reach the output flops.
    repeat (disabled_cycles - 1) begin
      sample_outputs(ch, idle_pins(next_cfg), 1'b0);
    end
    play(ch, next_cfg, pattern_cycles(next_cfg));
    repeat (3) sample_outputs(ch, idle_pins(next_cfg), 1'b0);
  endtask

  task automatic check_reset(int ch, pattgen_chan_ctrl_t cfg, string phase);
    cfg.data = 64'hFF;
    scenario =
        $sformatf("reset ch%0d pol=%b idle=%b phase=%s", ch, cfg.polarity, idle_pins(cfg), phase);
    configure(ch, cfg);
    if (phase == "active") play(ch, cfg, 1);
    if (phase == "done") play(ch, cfg, pattern_cycles(cfg));
    #1ns;
    rst_ni = 1'b0;
    #1ns;
    check_outputs(ch, 2'b00, 1'b0);
    sample_outputs(ch, 2'b00, 1'b0);
    @(negedge clk_i);
    rst_ni   = 1'b1;
    ctrl[ch] = cfg;
    sample_outputs(ch, 2'b00, 1'b0);
    sample_outputs(ch, idle_pins(cfg), 1'b0);
    play(ch, cfg, pattern_cycles(cfg));
    repeat (3) sample_outputs(ch, idle_pins(cfg), 1'b0);
  endtask

  initial begin
    if (!$value$plusargs("suite=%s", suite)) $fatal(1, "Specify +suite=<name>");
    $dumpfile("pattgen.vcd");
    $dumpvars(0, pattgen_regression_tb);

    for (int ch = 0; ch < NumChannels; ch++) begin
      for (int pol = 0; pol < 2; pol++) begin
        for (int idle = 0; idle < 4; idle++) begin
          pattgen_chan_ctrl_t cfg = make_cfg(1'(pol), 2'(idle));
          case (suite)
            "abort": begin
              int abort_cycles[] = '{1, 2, 3, 5, pattern_cycles(cfg) - 1};
              foreach (abort_cycles[i]) check_abort(ch, cfg, abort_cycles[i], "abort");
            end
            "normal": begin
              check_completion(ch, cfg, -1);
              cfg.prediv = 32'd0;
              cfg.len = 6'd0;
              cfg.reps = 10'd0;
              check_completion(ch, cfg, -1);
            end
            "boundary": begin
              // Use the original PR's motivating pattern and fastest divider.
              cfg.prediv = 32'd0;
              cfg.data = 64'hA;
              cfg.len = 6'd3;
              cfg.reps = 10'd0;
              check_completion(ch, cfg, 0);
              check_completion(ch, cfg, 3);
            end
            "restart": begin
              check_restart(ch, cfg, 1'b0, 1);
              check_restart(ch, cfg, 1'b0, 2);
              check_restart(ch, cfg, 1'b1, 1);
            end
            "reset": begin
              check_reset(ch, cfg, "idle");
              check_reset(ch, cfg, "active");
              check_reset(ch, cfg, "done");
            end
            default: $fatal(1, "Unknown suite %s", suite);
          endcase
        end
      end
      if (suite == "abort") begin
        pattgen_chan_ctrl_t cfg = make_cfg(1'b0, 2'b11);
        check_abort(ch, cfg, 5, "issue32098 inactive high");
        cfg = make_cfg(1'b1, 2'b00);
        cfg.data = 64'hB3;
        check_abort(ch, cfg, 5, "issue32098 inactive low");
      end
    end

    $display("RESULT %s %s scenarios=%0d errors=%0d", suite, errors == 0 ? "PASS" : "FAIL",
             scenarios, errors);
    $finish;
  end

  initial begin
    #1ms;
    $fatal(1, "Regression timed out");
  end
endmodule : pattgen_regression_tb
