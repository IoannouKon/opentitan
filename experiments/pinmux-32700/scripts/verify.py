# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
import pathlib, json, os, csv
from safe_run import run_stage

R = pathlib.Path(__file__).resolve().parents[1]
T = pathlib.Path(
    os.environ.get(
        "PINMUX_TOOLS", str(pathlib.Path(__file__).resolve().parents[1] / "toolchain")
    )
)
V = T / "verilator-5.048/bin/verilator"
d = R / "verification"
p = R / "worktrees/optimized/hw/top_earlgrey/ip_autogen/pinmux/rtl/pinmux.sv"
s = p.read_text()
start = s.index("  logic [NMioPeriphIn-1:0][MioInselWidth-1:0] mio_periph_insel;")
end = s.index("  /////////////////////\n  // MIO Input Muxes", start)
block = s[start:end]
(d / "selector_bank.sv").write_text(
    "module selector_bank(input logic clk_i, rst_ni, input pinmux_reg_pkg::pinmux_reg2hw_t reg2hw, output pinmux_reg_pkg::pinmux_hw2reg_t hw2reg);\nimport pinmux_reg_pkg::*; import pinmux_pkg::*;\n"
    + block
    + "\nendmodule\n"
)
rows = list(csv.DictReader((R / "results/selector_storage.csv").open()))
tests = []
bits = []
for r in rows:
    i = int(r["index"])
    member = "mio_periph_insel" if r["kind"] == "INSEL" else "mio_outsel"
    gen = "gen_" + member
    w = int(r["original_width"])
    legal = [int(x) for x in r["legal_values"].split(";")]
    reset = int(r["reset"])
    bits.append(f"$bits(dut.{gen}[{i}].idx_q)")
    tests.append(
        f"""expected={reset}; if(hw2reg.{member}[{i}].d !== {w}'d{reset}) $fatal(1,"reset {member} {i}");
for(int value=0;value<{1<<w};value++) begin
 reg2hw.{member}[{i}].q={w}'(value); reg2hw.{member}[{i}].qe=1;
 #5; clk=1; #5; clk=0;
 if(({1<<w}'h{int(r['mask_hex'],16):x} >> value)&1) expected=value;
 if(hw2reg.{member}[{i}].d !== {w}'(expected)) $fatal(1,"write/readback {member} {i} value=%0d",value);
 checks++;
end
reg2hw.{member}[{i}].qe=0; reg2hw.{member}[{i}].q='1;
#5;clk=1;#5;clk=0;
if(hw2reg.{member}[{i}].d !== {w}'(expected)) $fatal(1,"write disable");
"""
    )
tb = (
    """module tb; import pinmux_reg_pkg::*; import pinmux_pkg::*; logic clk=0,rst=0; pinmux_reg2hw_t reg2hw; pinmux_hw2reg_t hw2reg; int expected, checks=0;
selector_bank dut(.clk_i(clk),.rst_ni(rst),.reg2hw,.hw2reg);
initial begin $dumpfile("selectors.vcd"); $dumpvars(0,tb); reg2hw='0; #5;clk=1;#5;clk=0;rst=1;#1;
$display("ELABORATED_SELECTOR_BITS=%0d","""
    + "+".join(bits)
    + ");\n"
    + "".join(tests)
    + """rst=0;#5;clk=1;#5;clk=0;rst=1;#1;
"""
    + "".join(
        f'if(hw2reg.{"mio_periph_insel" if r["kind"]=="INSEL" else "mio_outsel"}[{r["index"]}].d != {r["reset"]}) $fatal(1,"reset after writes");\n'
        for r in rows
    )
    + """$display("PASS exhaustive writes=%0d; reset and write-disable checks",checks); $finish; end endmodule
"""
)
(d / "tb.sv").write_text(tb)
files = json.loads((R / "synthesis/optimized/files.json").read_text())
env = dict(os.environ, VERILATOR_ROOT=str(V.parent.parent))
args = [
    str(V),
    "--binary",
    "--timing",
    "--trace",
    "-j",
    "1",
    "-Wno-fatal",
    "--top-module",
    "tb",
    "--Mdir",
    str(d / "obj"),
    *["-I" + i for i in files["includes"]],
    *files["sources"],
    str(d / "selector_bank.sv"),
    str(d / "tb.sv"),
]
r = run_stage(
    "selector-build", args, d, R / "logs/selector-build.log", env=env, timeout=600
)
print("build", r["exit"], flush=True)
if r["exit"] == 0:
    r = run_stage(
        "selector-run",
        [str(d / "obj/Vtb")],
        d,
        R / "logs/selector-run.log",
        env=env,
        timeout=60,
    )
    print("run", r["exit"], flush=True)
