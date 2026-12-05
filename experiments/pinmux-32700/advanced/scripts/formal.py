# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
from common import *
import csv, re, sys

pkg = (
    P / "worktrees/optimized/hw/top_earlgrey/ip_autogen/pinmux/rtl/pinmux_pkg.sv"
).read_text()
funcs = pkg[
    pkg.index("  function automatic int unsigned sel_idx_width") : pkg.index(
        "  // Reset values of the MIO_PAD_ATTR"
    )
]
rtl = (
    P / "worktrees/optimized/hw/top_earlgrey/ip_autogen/pinmux/rtl/pinmux.sv"
).read_text()
block = rtl[
    rtl.index("    logic [IdxWidth-1:0] idx_q;") : rtl.index(
        "    assign mio_periph_insel[k]"
    )
]
block = block.replace("reg2hw.mio_periph_insel[k].qe", "qe").replace(
    "reg2hw.mio_periph_insel[k].q", "value"
)
rows = list(csv.DictReader((P / "results/selector_storage.csv").open()))
cases = [
    dict(name="single", mask=1 << 7, width=4, reset=7),
    dict(name="three", mask=(1 << 0) | (1 << 1) | (1 << 15), width=4, reset=15),
    dict(name="five", mask=0x100008023, width=6, reset=0),
]
for row in rows:
    cases.append(
        dict(
            name=row["kind"].lower() + "_" + row["index"],
            mask=int(row["mask_hex"], 16),
            width=int(row["original_width"]),
            reset=int(row["reset"]),
        )
    )
if "--cross-top" in sys.argv:
    cases = []
    for top in ["darjeeling", "englishbreakfast"]:
        path = P / f"worktrees/optimized/hw/top_{top}/ip_autogen/pinmux/rtl"
        reg = (path / "pinmux_reg_pkg.sv").read_text()
        package = (path / "pinmux_pkg.sv").read_text()
        params = {
            k: int(v)
            for k, v in re.findall(
                r"parameter int (NMioPads|NMioPeriphOut) = (\d+);", reg
            )
        }
        widths = [
            (params["NMioPads"] + 1).bit_length(),
            (params["NMioPeriphOut"] + 2).bit_length(),
        ]
        maskwidth = 1 << max(widths)
        for kind, maskname, resetname, w in [
            ("insel", "MioPeriphInselLegal", "MioPeriphInselResval", widths[0]),
            ("outsel", "MioOutselLegal", "MioOutselResval", widths[1]),
        ]:
            masks = [
                int(v, 16)
                for v in re.findall(
                    r"\d+'h([0-9a-f]+)",
                    re.search(maskname + r"\s*=\s*\{(.*?)\};", package, re.S)[1],
                )
            ]
            resets = [
                int(v)
                for v in re.findall(
                    r"\d+'d(\d+)",
                    re.search(resetname + r"\s*=\s*\{(.*?)\};", package, re.S)[1],
                )
            ]
            assert len(masks) == len(resets)
            for n, (mask, reset) in enumerate(sorted(set(zip(masks, resets)))):
                cases.append(
                    dict(
                        name=top + "_" + kind + "_" + str(n),
                        mask=mask,
                        width=w,
                        reset=reset,
                        maskwidth=maskwidth,
                    )
                )
if "--small" in sys.argv:
    cases = cases[:3]
if (
    "--all" not in sys.argv
    and "--small" not in sys.argv
    and "--cross-top" not in sys.argv
):
    cases = cases[3:4]
if "--cross-top" in sys.argv:
    (A / "results/cross-top-configurations.json").write_text(
        json.dumps(cases, indent=2)
    )
results = []
for c in cases:
    for mode in ["contract", "legal_equivalence"]:
        name = c["name"] + "_" + mode
        d = A / "formal" / name
        d.mkdir(exist_ok=True)
        text = (
            """module formal_top(input logic clk,rst_n,we,lock,input logic [W-1:0] value,input logic [127:0] routing_data);
 parameter W="""
            + str(c["width"])
            + """;
 localparam SelMaskWidth="""
            + str(c.get("maskwidth", 128))
            + """;
 localparam logic [SelMaskWidth-1:0] Legal=128'h"""
            + format(c["mask"], "x")
            + """;
"""
            + funcs
            + """
 localparam IdxWidth=sel_idx_width(Legal);
 localparam logic[IdxWidth-1:0] IdxResval=IdxWidth'(sel_encode(Legal,"""
            + str(c["reset"])
            + """));
 logic locked=0; wire qe=we&&!locked;
 always_ff @(posedge clk or negedge rst_n) if(!rst_n) locked<=0;else if(lock) locked<=1;
"""
            + block.replace("clk_i", "clk").replace("rst_ni", "rst_n")
            + """
 wire [W-1:0] effective=W'(sel_decode(Legal,int'(idx_q)));
 logic [W-1:0] reference_q;
 always_ff @(posedge clk or negedge rst_n) begin
 if(!rst_n) reference_q<=W'("""
            + str(c["reset"])
            + """);
 else if(qe"""
            + ("" if mode == "legal_equivalence" else " && Legal[value]")
            + """) reference_q<=value;
 end
 reg past_valid=0;
 initial assume(!rst_n);
 always @(posedge clk) begin
 past_valid<=1;
"""
            + ("if(qe) assume(Legal[value]);\n" if mode == "legal_equivalence" else "")
            + """
 if(past_valid) begin
 assert(effective==reference_q);
 assert(int'(idx_q)<$countones(Legal));
 assert(routing_data[effective]==routing_data[reference_q]);
 if($past(rst_n)&&rst_n) begin
 if(!$past(qe) || !$past(Legal[value])) assert(effective==$past(effective));
 if($past(qe&&Legal[value])) assert(effective==$past(value));
 if($past(locked)) assert(effective==$past(effective));
 end
 if(!$past(rst_n)&&rst_n) assert(effective==W'("""
            + str(c["reset"])
            + """));
 end
 end
 always_comb begin
 if(Legal[value]) assert(W'(sel_decode(Legal,sel_encode(Legal,int'(value))))==value);
 end
 wire reached=(effective==W'("""
            + str(c["mask"].bit_length() - 1)
            + """))&&locked;
endmodule
"""
        )
        (d / "harness.sv").write_text(text)
        r = run(
            "formal-v2-front-" + name,
            [SV2V, "--exclude=Assert", "harness.sv"],
            d,
            output=d / "harness.v",
            timeout=60,
        )
        if r["exit"] != 0:
            results.append(dict(case=name, status="FAIL", stage="frontend"))
            continue
        assert re.search(
            r"\bassert\s*\(", (d / "harness.v").read_text()
        ), "Assertions missing after conversion"
        ys = "read_verilog -formal -sv harness.v\nprep -top formal_top -flatten\nasync2sync\ndffunmap\nopt_clean\nsat -verify -prove-asserts -set-assumes -tempinduct -seq 2 -maxsteps 8 -timeout 20 -show-ports -dump_vcd counterexample.vcd\n"
        (d / "prove.ys").write_text(ys)
        r = run(
            "formal-v2-prove-" + name,
            [N / "bin/yosys", "-s", "prove.ys"],
            d,
            timeout=60,
        )
        log = (A / "logs" / ("formal-v2-prove-" + name + ".log")).read_text()
        state = (
            "PASS"
            if r["exit"] == 0
            and "Induction step proven" in log
            and "Import proof for assert" in log
            else (
                "INCONCLUSIVE"
                if "timed out" in log.lower() or r["exit"] == "RESOURCE_STOP"
                else "FAIL"
            )
        )
        results.append(
            dict(
                case=name,
                status=state,
                assertions_retained=True,
                kind=(
                    "unbounded temporal induction" if state == "PASS" else "not proven"
                ),
                exit=r["exit"],
                seconds=r.get("seconds"),
                assumptions=(
                    "reset at initial step; effective writes legal"
                    if mode == "legal_equivalence"
                    else "reset at initial step; write/lock/value/data otherwise unconstrained"
                ),
            )
        )
        (
            A
            / "results"
            / (
                "formal-"
                + (
                    "cross-top"
                    if "--cross-top" in sys.argv
                    else (
                        "small"
                        if "--small" in sys.argv
                        else "all" if "--all" in sys.argv else "first"
                    )
                )
                + ".json"
            )
        ).write_text(json.dumps(results, indent=2))
        print(name, state, flush=True)
