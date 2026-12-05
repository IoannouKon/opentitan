# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os

# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0
from common import *

d = A / "verification/monitor-reproducer-unrolled"
d.mkdir(exist_ok=True)
s = """module monitor_tb;
logic clk=0,rst_n=0;always #4 clk=~clk;
logic[1:0] state[2];assign state[0]=0;assign state[1]=2;
First_A:assert property(@(posedge clk) disable iff(!rst_n) 1 |=> $stable(state[0]));
Second_A:assert property(@(posedge clk) disable iff(!rst_n) 1 |=> $stable(state[1]));
initial begin #40;rst_n=1;#80;$display("PASS monitor minimum unrolled");$finish;end
endmodule
"""
(d / "monitor_tb.sv").write_text(s)
r = run(
    "monitor-unrolled-build",
    [
        V,
        "--binary",
        "--assert",
        "--timing",
        "-j",
        "1",
        "--top-module",
        "monitor_tb",
        "--Mdir",
        d / "obj",
        d / "monitor_tb.sv",
    ],
    d,
    timeout=120,
)
if r["exit"] == 0:
    r = run("monitor-unrolled-run", [d / "obj/Vmonitor_tb"], d, timeout=30)
(d / "result.json").write_text(json.dumps(r, indent=2))
