# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
from common import *
import re

labels = __import__("sys").argv[1:] or ["baseline", "optimized"]
for label in labels:
    src = (
        (A / "buffered" / label.removesuffix("_buffered"))
        if label.endswith("_buffered")
        else (
            P / "synthesis" / label
            if label in ["baseline", "optimized"]
            else A / "variants" / label / "synthesis"
        )
    )
    d = A / "timing" / label
    d.mkdir(exist_ok=True)
    export = f"read_json {src}/mapped.json\ndelete t:$scopeinfo\nwrite_verilog -noattr -noexpr -nohex -nodec {d}/netlist.v\n"
    (d / "export.ys").write_text(export)
    r = run("export-" + label, [N / "bin/yosys", "-s", d / "export.ys"], d)
    if r["exit"] != 0:
        continue
    tcl = f"""read_liberty {{{LIB}}}
read_verilog netlist.v
link_design pinmux
create_clock -name core -period 8.0 [get_ports clk_i]
create_clock -name aon -period 8.0 [get_ports clk_aon_i]
set_clock_groups -asynchronous -group [get_clocks core] -group [get_clocks aon]
set_clock_uncertainty 0.5 [all_clocks]
set_clock_transition 0.1 [all_clocks]
set inputs [all_inputs]
foreach p [get_ports {{clk_i clk_aon_i rst_ni rst_sys_ni rst_aon_ni}}] {{
 set ix [lsearch -exact $inputs $p]
 if {{$ix>=0}} {{set inputs [lreplace $inputs $ix $ix]}}
}}
set_input_delay -clock core 1.0 $inputs
set_output_delay -clock core 1.0 [all_outputs]
set_driving_cell -lib_cell BUF_X1 $inputs
set_load 5.0 [all_outputs]
set_false_path -from [get_ports {{rst_ni rst_sys_ni rst_aon_ni}}]
check_setup -verbose
puts "SECTION_GLOBAL"
report_worst_slack
report_tns
report_checks -path_delay max -group_count 5 -digits 5 -format full_clock_expanded
puts "SECTION_R2R"
report_checks -from [all_registers -output_pins] -to [all_registers -data_pins] -path_delay max -group_count 3 -digits 5
puts "SECTION_I2R"
report_checks -from $inputs -to [all_registers -data_pins] -path_delay max -group_count 3 -digits 5
puts "SECTION_R2O"
report_checks -from [all_registers -output_pins] -to [all_outputs] -path_delay max -group_count 3 -digits 5
puts "SECTION_I2O"
report_checks -from $inputs -to [all_outputs] -path_delay max -group_count 3 -digits 5
puts "SECTION_HOLD"
report_checks -path_delay min -group_count 3 -digits 5
puts "SECTION_POWER_CAPABILITIES"
puts [info commands *power*]
exit
"""
    netlist = (d / "netlist.v").read_text()
    selectors = []
    for cell in re.finditer(r"\b(DFF\w+)\s+(\w+)\s*\((.*?)\);", netlist, re.S):
        q = re.search(r"\.Q\((.*?)\)", cell[3])
        if (
            q
            and ("mio_periph_insel" in q[1] or "mio_outsel" in q[1])
            and "regwen" not in q[1]
        ):
            selectors.append(cell[2])
    assert len(selectors) == (1063 if label.startswith("baseline") else 400), len(
        selectors
    )
    extra = (
        "set selq [get_pins {"
        + " ".join(c + "/Q" for c in selectors)
        + "}]\nset seld [get_pins {"
        + " ".join(c + "/D" for c in selectors)
        + "}]\n"
    )
    extra += 'puts "SECTION_SEL_WRITE"\nreport_checks -to $seld -path_delay max -group_count 3 -digits 5\n'
    extra += 'puts "SECTION_SEL_READBACK"\nreport_checks -from $selq -to [get_ports {tl_o*}] -path_delay max -group_count 3 -digits 5\n'
    extra += 'puts "SECTION_SEL_ROUTE"\nreport_checks -from $selq -to [get_ports {mio_to_periph_o* mio_out_o* mio_oe_o*}] -path_delay max -group_count 3 -digits 5\n'
    extra += 'puts "SECTION_DATA_ROUTE"\nreport_checks -from [get_ports {mio_in_i* periph_to_mio_i* periph_to_mio_oe_i*}] -to [get_ports {mio_to_periph_o* mio_out_o* mio_oe_o*}] -path_delay max -group_count 3 -digits 5\n'
    tcl = tcl.replace(
        'puts "SECTION_POWER_CAPABILITIES"', extra + 'puts "SECTION_POWER_CAPABILITIES"'
    )
    (d / "timing.tcl").write_text(tcl)
    r = run("sta-v4-" + label, [N / "bin/sta", "-exit", "timing.tcl"], d, timeout=180)
    text = (A / "logs" / ("sta-v4-" + label + ".log")).read_text()
    errors = re.findall(r"^Error:.*", text, re.M)
    (d / "result.json").write_text(
        json.dumps(
            {
                "status": "PASS" if r["exit"] == 0 and not errors else "FAIL",
                "errors": errors,
                "conditions": "Nangate45 TT 1.1V 25C; ideal asynchronous 8ns clocks, 0.5ns uncertainty, 0.1ns slew, BUF_X1 input driver, 1ns I/O budgets, 5fF output loads; zero wire parasitics; reset paths excluded. Preliminary cell-level estimates, not physical signoff.",
            },
            indent=2,
        )
    )
    print(label, "STA errors", errors, flush=True)
