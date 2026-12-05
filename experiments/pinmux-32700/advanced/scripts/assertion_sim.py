# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os

# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0
from common import *
import sys, re

records = (
    json.loads((A / "results/assertion-simulation.json").read_text())
    if (A / "results/assertion-simulation.json").exists()
    else {}
)
for label in sys.argv[1:] or ["optimized", "A", "B", "C", "A2"]:
    d = A / "verification" / ("assertions-" + label)
    d.mkdir(exist_ok=True)
    index = json.loads((A / "results/verification-index.json").read_text())
    previous = pathlib.Path(
        index.get(label, {}).get("directory", str(A / "verification" / label))
    )
    s = (previous / "full_tb.sv").read_text()
    assert s.endswith("endmodule\n")
    mon = """\n// Independent direct SVA: pinned prim_assert.sv uses dummy macros for Verilator.
 AssertionControl_A: assert property (@(posedge clk) !$test$plusargs("negative_control"));
"""
    for member, num, mask in [
        ("mio_periph_insel", 106, "MioPeriphInselLegal"),
        ("mio_outsel", 61, "MioOutselLegal"),
    ]:
        mon += f"""for(genvar k=0;k<{num};k++) begin : check_{member}
 wire [$bits(dut.gen_{member}[k].idx_q)-1:0] idx=dut.gen_{member}[k].idx_q;
 wire qe=dut.reg2hw.{member}[k].qe;
 wire [$bits(dut.reg2hw.{member}[k].q)-1:0] value=dut.reg2hw.{member}[k].q;
 wire [$bits(dut.{member}[k])-1:0] effective=dut.{member}[k];
 IndexValid_A: assert property (@(posedge clk) disable iff(!rst_n) int'(idx)<$countones({mask}[k]));
 EffectiveLegal_A: assert property (@(posedge clk) disable iff(!rst_n) {mask}[k][effective]);
 LegalWrite_A: assert property (@(posedge clk) disable iff(!rst_n) qe && {mask}[k][value] |=> effective==$past(value));
 IllegalWriteHold_A: assert property (@(posedge clk) disable iff(!rst_n) qe && !{mask}[k][value] |=> $stable(idx));
 NoWriteHold_A: assert property (@(posedge clk) disable iff(!rst_n) !qe |=> $stable(idx));
end
"""
    (d / "full_tb.sv").write_text(s[: -len("endmodule\n")] + mon + "endmodule\n")
    files = json.loads(
        (
            P / "synthesis/optimized/files.json"
            if label == "optimized"
            else A / "variants" / label / "files.json"
        ).read_text()
    )
    args = [
        V,
        "--binary",
        "--assert",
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
        d / "obj",
        *["-I" + i for i in files["includes"]],
        *files["sources"],
        d / "full_tb.sv",
    ]
    build = run("assertion-build-" + label, args, d, timeout=600)
    if build["exit"] != 0:
        raise SystemExit("Assertion build failed: " + label)
    generated = "".join(f.read_text() for f in (d / "obj").glob("*.cpp"))
    assert (
        "IndexValid_A" in generated
        and "IllegalWriteHold_A" in generated
        and "AssertionControl_A" in generated
    ), "Assertions missing from C++"
    positive = run("assertion-positive-" + label, [d / "obj/Vfull_tb"], d, timeout=180)
    assert positive["exit"] == 0, "Positive assertion simulation failed"
    checkpoint = A / "scripts/checkpoints" / ("assertion-negative-" + label + ".json")
    if checkpoint.exists():
        negative = json.loads(checkpoint.read_text())
        assert negative.get("exit") not in [
            0,
            None,
            "RESOURCE_STOP",
        ], "Not a completed expected assertion failure"
    else:
        negative = run(
            "assertion-negative-" + label,
            [d / "obj/Vfull_tb", "+negative_control"],
            d,
            timeout=60,
        )
    log = (A / "logs" / ("assertion-negative-" + label + ".log")).read_text()
    detected = negative["exit"] != 0 and "AssertionControl_A" in log
    assert detected, "Assertion negative control did not fail as expected"
    records[label] = {
        "status": "PASS",
        "positive_exit": positive["exit"],
        "negative_control_detected": detected,
        "negative_exit": negative["exit"],
        "assertion_instances": 167 * 5 + 1,
        "scope": "Direct SVA index validity, effective legality, legal-write effect, illegal/no-write hold in complete RTL hierarchy. Pinned OpenTitan assertion macros still disabled by their VERILATOR guard. No full official FPV/UVM claim.",
    }
    (A / "results/assertion-simulation.json").write_text(json.dumps(records, indent=2))
    print(label, "PASS positive + expected failing assertion control", flush=True)
