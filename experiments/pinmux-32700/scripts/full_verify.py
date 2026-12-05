# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
import pathlib, re, json, os, csv
from safe_run import run_stage

R = pathlib.Path(__file__).resolve().parents[1]
T = pathlib.Path(
    os.environ.get(
        "PINMUX_TOOLS", str(pathlib.Path(__file__).resolve().parents[1] / "toolchain")
    )
)
V = T / "verilator-5.048/bin/verilator"
rows = list(csv.DictReader((R / "results/selector_storage.csv").open()))
transfer = (R / "verification/tlul_transfer.sv.inc").read_text()
for label in ["baseline", "optimized"]:
    d = R / "verification" / label
    d.mkdir(exist_ok=True)
    p = R / "worktrees" / label / "hw/top_earlgrey/ip_autogen/pinmux/rtl/pinmux.sv"
    header = p.read_text().split(");", 1)[0]
    ports = []
    values = {
        "clk_i": "clk",
        "clk_aon_i": "clk",
        "rst_ni": "rst_n",
        "rst_sys_ni": "rst_n",
        "rst_aon_ni": "rst_n",
        "scanmode_i": "prim_mubi_pkg::MuBi4False",
        "tl_i": "tl_i",
        "tl_o": "tl_o",
        "mio_in_i": "pads",
        "periph_to_mio_i": "periph",
        "periph_to_mio_oe_i": "oes",
        "mio_to_periph_o": "inputs",
        "mio_out_o": "outputs",
        "mio_oe_o": "out_oe",
    }
    for line in header.splitlines():
        m = re.match(r"\s*(input|output)\s+.*?\b(\w+)\s*,?\s*(?://.*)?$", line)
        if m:
            direction, name = m.groups()
            val = values.get(
                name,
                (
                    (
                        "lc_ctrl_pkg::Off"
                        if name.startswith("lc_") and name.endswith(("_en_i", "_clr_i"))
                        else "'0"
                    )
                    if direction == "input"
                    else ""
                ),
            )
            ports.append(f".{name}({val})")
    init = "".join(
        f"resets[{0 if r['kind']=='INSEL' else 1}][{r['index']}]={r['reset']};\n"
        for r in rows
    )
    tb = (
        """module full_tb; import pinmux_reg_pkg::*; import pinmux_pkg::*; import tlul_pkg::*;
 logic clk=0,rst_n=0;always #5 clk=~clk; tl_h2d_t tl_i;tl_d2h_t tl_o;
 logic [NMioPads-1:0] pads='0,outputs,out_oe;logic [NMioPeriphOut-1:0] periph='0,oes='0;logic [NMioPeriphIn-1:0] inputs;
 int expected,checks=0,resets[2][106],addr,wen,count,limit;logic[31:0] rb;logic[127:0] mask;bit legal,want,want_oe;
 pinmux dut("""
        + ",".join(ports)
        + """);
 task automatic tick(input int n=1);repeat(n) @(negedge clk);endtask
"""
        + transfer
        + """initial begin $dumpfile("full.vcd");$dumpvars(1,full_tb);tl_i=TL_H2D_DEFAULT;
"""
        + init
        + """tick(5);rst_n=1;tick(5);
 for(int kind=0;kind<2;kind++) begin
 count=kind==0?106:61;limit=kind==0?64:128;
 for(int k=0;k<count;k++) begin
 addr=(kind==0?32'(PINMUX_MIO_PERIPH_INSEL_0_OFFSET):32'(PINMUX_MIO_OUTSEL_0_OFFSET))+4*k;
 wen=(kind==0?32'(PINMUX_MIO_PERIPH_INSEL_REGWEN_0_OFFSET):32'(PINMUX_MIO_OUTSEL_REGWEN_0_OFFSET))+4*k;
 mask=kind==0?128'(MioPeriphInselLegal[k]):128'(MioOutselLegal[k]);expected=resets[kind][k];
 transfer(0,addr,0,rb);if(rb!=expected) $fatal(1,"initial readback");
 for(int repeat_write=0;repeat_write<2;repeat_write++) for(int val=0;val<limit;val++) begin
 pads=~pads;periph=~periph;oes=~oes;
 transfer(1,addr,val,rb);legal=mask[val];
 if("""
        + ("legal" if label == "optimized" else "1'b1")
        + """) expected=val;
 transfer(0,addr,0,rb);if(rb!=expected) $fatal(1,"CSR kind=%0d k=%0d val=%0d expected=%0d got=%0d",kind,k,val,expected,rb);
 legal=mask[expected];
 if(kind==0) begin
 want=expected==0?0:expected==1?1:pads[expected-2];if(!legal) want=0;
 if(inputs[k] !== want) $fatal(1,"input routing k=%0d val=%0d",k,expected);
 end else begin
 want=expected==0?0:expected==1?1:expected==2?0:periph[expected-3];
 want_oe=expected<2?1:expected==2?0:oes[expected-3];if(!legal) begin want=0;want_oe=0;end
 if(dut.mio_out[k] !== want || dut.mio_oe[k] !== want_oe) $fatal(1,"output routing k=%0d val=%0d",k,expected);
 end
 checks++;
 end
 transfer(1,wen,0,rb);transfer(1,addr,0,rb);transfer(0,addr,0,rb);if(rb!=expected) $fatal(1,"REGWEN");
 end end
 rst_n=0;tick(5);rst_n=1;tick(5);
 for(int kind=0;kind<2;kind++) for(int k=0;k<(kind==0?106:61);k++) begin
 addr=(kind==0?32'(PINMUX_MIO_PERIPH_INSEL_0_OFFSET):32'(PINMUX_MIO_OUTSEL_0_OFFSET))+4*k;
 transfer(0,addr,0,rb);if(rb!=resets[kind][k]) $fatal(1,"post reset");end
 $display("PASS full Pinmux CSR/routing writes=%0d; REGWEN and reset",checks);$finish;end endmodule
"""
    )
    (d / "full_tb.sv").write_text(tb)
    files = json.loads((R / "synthesis" / label / "files.json").read_text())
    env = dict(os.environ, VERILATOR_ROOT=str(V.parent.parent))
    args = [
        str(V),
        "--binary",
        "--timing",
        "--trace",
        "--trace-depth",
        "1",
        "-j",
        "1",
        "-Wno-fatal",
        "--comp-limit-parens",
        "20",
        "--output-groups",
        "0",
        "-CFLAGS",
        "-O0",
        "--output-split",
        "1000",
        "--output-split-cfuncs",
        "1000",
        "--top-module",
        "full_tb",
        "--Mdir",
        str(d / "obj"),
        *["-I" + i for i in files["includes"]],
        *files["sources"],
        str(d / "full_tb.sv"),
    ]
    r = run_stage(
        "full-build-" + label,
        args,
        d,
        R / "logs" / ("full-build-" + label + ".log"),
        env=env,
        timeout=600,
    )
    print(label, "build", r["exit"], flush=True)
    if r["exit"] == 0:
        r = run_stage(
            "full-run-" + label,
            [str(d / "obj/Vfull_tb")],
            d,
            R / "logs" / ("full-run-" + label + ".log"),
            env=env,
            timeout=180,
        )
        print(label, "run", r["exit"], flush=True)
