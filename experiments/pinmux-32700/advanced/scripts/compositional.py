# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
from common import *
import csv, re, sys

variant = "A2" if "--a2" in sys.argv else "A"
old = (
    P / "worktrees/optimized/hw/top_earlgrey/ip_autogen/pinmux/rtl/pinmux_pkg.sv"
).read_text()
new = (
    A
    / f"variants/{variant}/worktree/hw/top_earlgrey/ip_autogen/pinmux/rtl/pinmux_pkg.sv"
).read_text()


def extract(text, suffix):
    s = text[
        text.index("  function automatic int unsigned sel_idx_width") : text.index(
            "  // Reset values of the MIO_PAD_ATTR"
        )
    ]
    for name in ["sel_idx_width", "sel_encode", "sel_decode"]:
        s = s.replace(name, name + suffix)
    return s


import sys

cross = "--cross-top" in sys.argv
rows = list(csv.DictReader((P / "results/selector_storage.csv").open()))
if cross:
    configs = json.loads((A / "results/cross-top-configurations.json").read_text())
    rows = [
        {
            "mask_hex": format(c["mask"], "x"),
            "original_width": c["width"],
            "compact_width": max(1, (c["mask"].bit_count() - 1).bit_length()),
            "legal_count": c["mask"].bit_count(),
        }
        for c in configs
    ]
    for top in ["darjeeling", "englishbreakfast"]:
        actual = (
            P / f"worktrees/optimized/hw/top_{top}/ip_autogen/pinmux/rtl/pinmux_pkg.sv"
        ).read_text()
        assert extract(actual, "_old") == extract(old, "_old")
d = (
    A
    / "formal"
    / (
        "compositional-cross-top"
        if cross
        else ("compositional-A2" if variant == "A2" else "compositional")
    )
)
d.mkdir(exist_ok=True)
frontname = (
    "comp-cross-front"
    if cross
    else ("comp-A2-front" if variant == "A2" else "comp-front")
)
proofname = (
    "comp-cross-proof"
    if cross
    else ("comp-A2-proof" if variant == "A2" else "comp-proof-lowered")
)
s = (
    "module comp(input logic[6:0] value,input logic[3:0] idx,input logic[127:0] data);localparam SelMaskWidth=128;\n"
    + extract(old, "_old")
    + extract(new, "_new")
)
for n, r in enumerate(rows):
    mask = int(r["mask_hex"], 16)
    w = int(r["original_width"])
    cw = int(r["compact_width"])
    num = int(r["legal_count"])
    s += f"""if(1) begin: sel_{n}
 localparam logic[127:0] Legal=128'h{mask:x};
 wire[{cw-1}:0] id=idx[{cw-1}:0];
 wire[127:0] masked=data&Legal;
 wire[{num-1}:0] compact_data;
 for(genvar j=0;j<{num};j++)begin: choice
 localparam int Sel=sel_decode_old(Legal,j);
 assign compact_data[j]=masked[Sel];end
 wire old_route=masked[sel_decode_old(Legal,int'(id))];
 wire new_route=(int'(id)<{num})?compact_data[id]:masked[0];
 always_comb begin
 assert(sel_encode_old(Legal,int'(value[{w-1}:0]))==sel_encode_new(Legal,int'(value[{w-1}:0])));
 assert(sel_decode_old(Legal,int'(id))==sel_decode_new(Legal,int'(id)));
 assert(old_route==new_route);
 end end
"""
s += "endmodule\n"
if cross:
    s = s.replace("input logic[3:0] idx", "input logic[6:0] idx")
(d / "harness.sv").write_text(s)
r = run(
    frontname,
    [SV2V, "--exclude=Assert", "harness.sv"],
    d,
    output=d / "harness.v",
    timeout=180,
)
if r["exit"] == 0:
    assert (
        "assert (" in (d / "harness.v").read_text()
        or "assert(" in (d / "harness.v").read_text()
    ), "No assertions after frontend"
    (d / "prove.ys").write_text(
        "read_verilog -formal -sv harness.v\nprep -top comp -flatten\nopt\nchformal -lower\ndelete t:$print\nsat -verify -prove-asserts -show-ports -timeout 120 -dump_vcd counterexample.vcd\n"
    )
    r = run(proofname, [N / "bin/yosys", "-s", "prove.ys"], d, timeout=240)
    log = (A / "logs" / (proofname + ".log")).read_text()
    status = (
        "PASS"
        if r["exit"] == 0
        and "no model found: SUCCESS" in log
        and "Import proof for assert" in log
        else (
            "INCONCLUSIVE"
            if r["exit"] == "RESOURCE_STOP" or "timed out" in log.lower()
            else "FAIL"
        )
    )
    (d / "result.json").write_text(
        json.dumps(
            {
                "status": status,
                "proof": "Exhaustive combinational SAT: parallel lookup equivalence and direct compact routing including every unused index, all configured masks in this harness, arbitrary data. Composes with extracted-state temporal proofs; not full-block equivalence.",
            },
            indent=2,
        )
    )
    print(status, flush=True)
