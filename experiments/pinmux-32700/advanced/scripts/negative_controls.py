# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
from common import *
import shutil

original = A / "formal/three_contract"
for label, change in [
    ("bad-decode", ("wire [W-1:0] effective =", "unused")),
    ("cover-reachable", None),
]:
    d = A / "formal" / label
    d.mkdir(exist_ok=True)
    version = 3 if label == "cover-reachable" else 2
    if (d / "verdict.json").exists() and json.loads(
        (d / "verdict.json").read_text()
    ).get("frontend_version") == version:
        print("reuse negative control", label, flush=True)
        continue
    text = (original / "harness.v").read_text()
    if label == "bad-decode":
        # Flip a decoded readback bit, including after reset. Property must detect it.
        needle = "wire [W - 1:0] effective ="
        assert needle in text
        a, b = text.split(needle, 1)
        expr, rest = b.split(";", 1)
        text = a + needle + " (" + expr + ") ^ 1;" + rest
    if label == "cover-reachable":
        text = text.replace(
            "wire reached = (effective == sv2v_cast_E16C3_signed(15))",
            "wire reached = (effective == sv2v_cast_E16C3_signed(0))",
        )
    text = text.replace("wire reached =", "(* keep *) wire reached =")
    (d / "harness.v").write_text(text)
    common = "read_verilog -formal -sv harness.v\nprep -top formal_top -flatten\nasync2sync\ndffunmap\nopt_clean\n"
    if label == "bad-decode":
        cmd = "sat -verify -prove-asserts -set-assumes -seq 4 -timeout 15 -show-ports -dump_vcd counterexample.vcd\n"
    else:
        cmd = "sat -seq 4 -set-assumes -set-at 1 rst_n 0 -set-at 2 rst_n 1 -set-at 3 rst_n 1 -set-at 4 rst_n 1 -set-at 2 we 1 -set-at 2 value 0 -set-at 3 we 0 -set-at 3 lock 1 -set-at 4 reached 1 -show-ports -show reached -dump_vcd witness.vcd\n"
    (d / "test.ys").write_text(common + cmd)
    r = run(
        "formal-v" + str(version) + "-" + label,
        [N / "bin/yosys", "-s", "test.ys"],
        d,
        timeout=45,
    )
    log = (A / "logs" / ("formal-v" + str(version) + "-" + label + ".log")).read_text()
    good = "proof did fail" in log if label == "bad-decode" else "model found" in log
    (d / "verdict.json").write_text(
        json.dumps(
            {
                "frontend_version": version,
                "status": "PASS" if good else "FAIL",
                "purpose": (
                    "Expected failing assertion"
                    if label == "bad-decode"
                    else "Reachable legal write changing reset value 15 to 0 followed by locking"
                ),
                "tool_exit": r["exit"],
            },
            indent=2,
        )
    )
    print(label, good, flush=True)
