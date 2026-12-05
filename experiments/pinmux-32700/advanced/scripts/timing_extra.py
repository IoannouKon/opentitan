# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os

# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0
from common import *
import re, sys

for label in sys.argv[1:] or [
    "baseline",
    "optimized",
    "A",
    "B",
    "C",
    "baseline_buffered",
    "optimized_buffered",
    "A_buffered",
    "B_buffered",
    "C_buffered",
]:
    d = A / "timing" / label
    text = (d / "netlist.v").read_text()
    writeports = []
    readnets = []
    for m in re.finditer(
        r"assign \\u_reg\.reg_wdata\s*\[\d+\]\s*=\s*(tl_i\[\d+\]);", text
    ):
        writeports.append(m[1])
    for m in re.finditer(
        r"assign \\u_reg\.u_reg_if\.rdata_q\s*\[\d+\]\s*=\s*(tl_o\[\d+\]);", text
    ):
        readnets.append(m[1])
    capture = []
    for m in re.finditer(r"\b(DFF\w+)\s+(\w+)\s*\((.*?)\);", text, re.S):
        q = re.search(r"\.Q\((.*?)\)", m[3])
        if q and q[1].strip() in readnets:
            capture.append(m[2] + "/D")
    assert len(writeports) == 32 and capture, (label, len(writeports), len(capture))
    extra = (
        'puts "SECTION_ENCODER_DATA"\nreport_checks -from [get_ports {'
        + " ".join(writeports)
        + "}] -to $seld -path_delay max -group_count 3 -digits 5\n"
    )
    extra += (
        'puts "SECTION_CSR_CAPTURE"\nreport_checks -from $selq -to [get_pins {'
        + " ".join(capture)
        + "}] -path_delay max -group_count 3 -digits 5\n"
    )
    source = (d / "timing.tcl").read_text()
    (d / "extra.tcl").write_text(source.replace("exit\n", extra + "exit\n"))
    r = run("sta-extra-" + label, [N / "bin/sta", "-exit", "extra.tcl"], d, timeout=120)
    log = (A / "logs" / ("sta-extra-" + label + ".log")).read_text()
    errors = re.findall(r"^Error:.*", log, re.M)
    (d / "extra-result.json").write_text(
        json.dumps(
            {
                "status": "PASS" if r["exit"] == 0 and not errors else "FAIL",
                "errors": errors,
                "write_input_ports": writeports,
                "response_capture_D_pins": capture,
            },
            indent=2,
        )
    )
    print(label, len(capture), "capture registers; errors", errors, flush=True)
