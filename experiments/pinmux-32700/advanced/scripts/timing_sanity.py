# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os

# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0
from common import *
import re, sys

result = (
    json.loads((A / "results/timing-sanity.json").read_text())
    if (A / "results/timing-sanity.json").exists()
    else {}
)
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
    if not (d / "timing.tcl").exists():
        continue
    log = (A / "logs" / ("sta-v4-" + label + ".log")).read_text()
    global_section = log.split("SECTION_GLOBAL\n", 1)[1].split("SECTION_R2R", 1)[0]
    arcs = re.findall(
        r"^\s*([\d.]+)\s+[\d.]+\s+[v^]\s+(_\d+_)/(Z|ZN)\s+\((\w+)\)",
        global_section,
        re.M,
    )
    arc = max(arcs, key=lambda x: float(x[0]))
    netlist = (d / "netlist.v").read_text()
    cell = re.search(r"\b" + arc[3] + r"\s+" + arc[1] + r"\s*\((.*?)\);", netlist, re.S)
    net = re.search(r"\." + arc[2] + r"\((.*?)\)", cell[1])[1].strip()
    extra = (
        'puts "SECTION_CAP_SLEW"\nreport_check_types -max_transition -all_violators -digits 5\nputs "SECTION_DRIVER_LOAD"\nreport_net -verbose -digits 5 {'
        + net
        + "}\n"
    )
    s = (d / "timing.tcl").read_text().replace("exit\n", extra + "exit\n")
    (d / "sanity-v2.tcl").write_text(s)
    r = run(
        "sta-cap-slew-v2-" + label,
        [N / "bin/sta", "-exit", "sanity-v2.tcl"],
        d,
        timeout=120,
    )
    text = (A / "logs" / ("sta-cap-slew-v2-" + label + ".log")).read_text()
    errors = re.findall(r"^Error:.*", text, re.M)
    result[label] = {
        "status": "PASS" if r["exit"] == 0 and not errors else "FAIL",
        "errors": errors,
        "largest_reported_arc_delay_ns": float(arc[0]),
        "arc_cell": arc[1],
        "cell_type": arc[3],
        "net": net,
        "note": "PASS means diagnostic commands ran, not electrical limits met. Legacy OpenSTA lacks a max-capacitance report; report_net and library limits must be compared explicitly.",
    }
(A / "results/timing-sanity.json").write_text(json.dumps(result, indent=2))
print(result)
