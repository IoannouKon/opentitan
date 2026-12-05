# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os

# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0
"""Join completed measurements without inventing unavailable physical/power metrics."""
from common import *
import csv

measurements = json.loads((A / "results/characterization.json").read_text())
m = {r["design"]: r for r in measurements}
power = json.loads((A / "results/power-proxies.json").read_text())
activity = json.loads((A / "results/activity.json").read_text())
checks = json.loads((A / "results/assertion-simulation.json").read_text())
rows = []
for label, title in [
    ("baseline", "Original"),
    ("optimized", "Prototype"),
    ("A", "A"),
    ("A2", "A2"),
    ("B", "B"),
    ("C", "C"),
]:
    row = {
        "design": title,
        "selector_FFs": m[label]["selector_ff"],
        "total_FFs": m[label]["total_ff"],
        "FFs_saved_vs_original": m["baseline"]["total_ff"] - m[label]["total_ff"],
        "extra_FFs_vs_prototype": m[label]["total_ff"] - m["optimized"]["total_ff"],
    }
    for suffix, prefix in [("", "area_only"), ("_buffered", "timing_driven")]:
        source = m[label + suffix]
        p = power[label + suffix]
        for key in [
            "mapped_area_um2",
            "seq_area_um2",
            "comb_area_um2",
            "std_cells",
            "max_depth",
            "area_reduction_percent",
            "worst_setup_slack_ns",
            "worst_hold_slack_ns",
            "derived_critical_data_delay_ns",
            "r2r_arrival_ns",
            "i2r_arrival_ns",
            "r2o_arrival_ns",
            "i2o_arrival_ns",
            "encoder_data_arrival_ns",
            "csr_capture_arrival_ns",
            "selector_route_arrival_ns",
            "data_route_arrival_ns",
        ]:
            row[prefix + "_" + key] = source[key]
        row[prefix + "_area_change_vs_prototype_um2"] = (
            source["mapped_area_um2"] - m["optimized" + suffix]["mapped_area_um2"]
        )
        for key in [
            "library_scalar_leakage_proxy_uW",
            "sequential_leakage_proxy_uW",
            "combinational_leakage_proxy_uW",
            "clock_pin_charging_proxy_uW",
        ]:
            row[prefix + "_" + key] = p[key]
        assert (
            abs(
                p["library_scalar_leakage_proxy_uW"]
                - source["library_leakage_proxy_uW"]
            )
            < 0.000002
        )
        assert p["mapped_DFF_count"] == source["total_ff"]
    row["total_dynamic_power"] = "UNAVAILABLE"
    row["physical_timing_signoff"] = "NOT RUN"
    for phase, name in [
        ("1", "static"),
        ("2", "routing"),
        ("3", "legal_writes"),
        ("4", "reset"),
    ]:
        v = activity[label][phase]
        row[name + "_clocks"] = v["clock_rises"]
        row[name + "_storage_toggles"] = v["storage_bit_toggles"]
        row[name + "_effective_toggles"] = v["effective_bit_toggles"]
        assert (
            v["input_trace_sha256"] == activity["baseline"][phase]["input_trace_sha256"]
        )
    row["original_regression_checks"] = 29184
    row["extended_run_checks"] = 7378 if label in ["baseline", "optimized"] else 36562
    row["independent_SVA_status"] = (
        "NOT APPLICABLE" if label == "baseline" else checks[label]["status"]
    )
    row["independent_SVA_instances"] = (
        "NOT APPLICABLE"
        if label == "baseline"
        else checks[label]["assertion_instances"]
    )
    row["official_UVM"] = "BLOCKED"
    row["full_block_equivalence"] = "INCONCLUSIVE / not established"
    rows.append(row)
with (A / "results/final_comparison.csv").open("w") as f:
    w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
(A / "results/final_comparison.json").write_text(json.dumps(rows, indent=2))
text = "# Complete numerical comparison\n\nAll numbers are alternative-flow model measurements/analyses, not physical sign-off.\nArea-only and timing-driven mappings are separate, identically applied flows.\n\n"
for prefix, title in [
    ("area_only", "Area-only mapping"),
    ("timing_driven", "Timing-driven ABC mapping"),
]:
    text += (
        "## "
        + title
        + "\n\n| Design | Selector FF | Total FF | Cells | Area um^2 | Sequential area | Combinational area | Depth | Worst setup slack ns | Worst hold slack ns |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n"
    )
    for r in rows:
        text += (
            "| "
            + r["design"]
            + " | "
            + str(r["selector_FFs"])
            + " | "
            + str(r["total_FFs"])
            + " | "
            + " | ".join(
                str(r[prefix + "_" + key])
                for key in [
                    "std_cells",
                    "mapped_area_um2",
                    "seq_area_um2",
                    "comb_area_um2",
                    "max_depth",
                    "worst_setup_slack_ns",
                    "worst_hold_slack_ns",
                ]
            )
            + " |\n"
        )
    text += "\n| Design | R2R arrival ns | I2R arrival ns | R2O arrival ns | I2O arrival ns | Encoder input arrival ns | CSR capture arrival ns | Selector route arrival ns | Data route arrival ns |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|\n"
    for r in rows:
        text += (
            "| "
            + r["design"]
            + " | "
            + " | ".join(
                str(r[prefix + "_" + key])
                for key in [
                    "r2r_arrival_ns",
                    "i2r_arrival_ns",
                    "r2o_arrival_ns",
                    "i2o_arrival_ns",
                    "encoder_data_arrival_ns",
                    "csr_capture_arrival_ns",
                    "selector_route_arrival_ns",
                    "data_route_arrival_ns",
                ]
            )
            + " |\n"
        )
    text += "\n| Design | Library leakage proxy uW | Sequential leakage proxy | Combinational leakage proxy | Clock-pin C*V^2*f proxy uW | Total dynamic power |\n|---|---:|---:|---:|---:|---|\n"
    for r in rows:
        text += (
            "| "
            + r["design"]
            + " | "
            + " | ".join(
                f"{r[prefix+'_'+key]:.6f}"
                for key in [
                    "library_scalar_leakage_proxy_uW",
                    "sequential_leakage_proxy_uW",
                    "combinational_leakage_proxy_uW",
                    "clock_pin_charging_proxy_uW",
                ]
            )
            + " | UNAVAILABLE |\n"
        )
    text += "\n"
text += """## Interpretation

Timing uses ideal asynchronous core/AON 8ns clocks, 0.5ns uncertainty, 0.1ns slew,
1ns I/O budgets and 5fF loads at TT25C/1.1V. Arrivals include the input budget on
input-starting paths. R2R includes clock-to-Q. No product Fmax, wire RC, CTS or
physical hold closure is established. Unbuffered overloaded paths exceed library
load limits; their delay estimates are not credible physical predictions.

Leakage sums are library cell-mix proxies; clock-pin C*V^2*f is not total/internal
power. Both clocks are assumed to run at 125MHz for this proxy only. Actual power
requires validated activity annotation, internal tables, loads and physical context.
Generic primitive boundaries are not preserved as in a production technology flow.
See CSV/JSON for all metrics, area deltas, matched workload counts and verification status.
"""
(A / "results/final_comparison.md").write_text(text)
print("Compared six designs, two mapping flows, power proxies and matched activity.")
