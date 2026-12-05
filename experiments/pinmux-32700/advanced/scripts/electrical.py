# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os

# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0
from common import *
import re, collections

library = LIB.read_text()
pins = {}


def body_at(text, start):
    depth = 1
    end = start
    while depth and end < len(text):
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return text[start:end]


for cell in re.finditer(r"\bcell\s*\(\s*(\w+)\s*\)\s*\{", library):
    body = body_at(library, cell.end())
    group = {}
    for pin in re.finditer(r"\bpin\s*\(\s*(\w+)\s*\)\s*\{", body):
        b = body_at(body, pin.end())
        direction = re.search(r"\bdirection\s*:\s*(\w+)", b)
        cap = re.search(r"(?<!_)\bcapacitance\s*:\s*([\d.]+)", b)
        limit = re.search(r"\bmax_capacitance\s*:\s*([\d.]+)", b)
        group[pin[1]] = {
            "direction": direction[1] if direction else "",
            "cap_fF": float(cap[1]) if cap else 0,
            "max_cap_fF": float(limit[1]) if limit else None,
        }
    pins[cell[1]] = group
sanity = json.loads((A / "results/timing-sanity.json").read_text())
result = {}
for label, info in sanity.items():
    orig = label.removesuffix("_buffered")
    src = (
        A / "buffered" / orig
        if label.endswith("_buffered")
        else (
            P / "synthesis" / orig
            if orig in ["baseline", "optimized"]
            else A / "variants" / orig / "synthesis"
        )
    )
    top = json.loads((src / "mapped.json").read_text())["modules"]["pinmux"]
    caps = collections.Counter()
    violations = []
    for c in top["cells"].values():
        if c["type"] == "$scopeinfo":
            continue
        for port, bits in c["connections"].items():
            p = pins[c["type"]][port]
            if p["direction"] == "input":
                for bit in bits:
                    if isinstance(bit, int):
                        caps[bit] += p["cap_fF"]
    for p in top["ports"].values():
        if p["direction"] == "output":
            for bit in p["bits"]:
                if isinstance(bit, int):
                    caps[bit] += 5.0
    for name, c in top["cells"].items():
        if c["type"] == "$scopeinfo":
            continue
        for port, bits in c["connections"].items():
            p = pins[c["type"]][port]
            if p["direction"] == "output" and p["max_cap_fF"]:
                for bit in bits:
                    if caps[bit] > p["max_cap_fF"]:
                        violations.append(
                            {
                                "cell": name,
                                "type": c["type"],
                                "pin": port,
                                "load_fF": caps[bit],
                                "limit_fF": p["max_cap_fF"],
                                "ratio": caps[bit] / p["max_cap_fF"],
                            }
                        )
    netlist = (A / "timing" / label / "netlist.v").read_text()
    load = 0
    fanout = 0
    for cell in re.finditer(r"\b(\w+)\s+(_\d+_)\s*\((.*?)\);", netlist, re.S):
        if cell[1] not in pins:
            continue
        for port, net in re.findall(r"\.(\w+)\((.*?)\)", cell[3]):
            if (
                net.strip() == info["net"]
                and pins[cell[1]][port]["direction"] == "input"
            ):
                load += pins[cell[1]][port]["cap_fF"]
                fanout += 1
    driver = pins[info["cell_type"]]
    out = [p for p in driver.values() if p["direction"] == "output" and p["max_cap_fF"]]
    limit = out[0]["max_cap_fF"] if len(out) == 1 else None
    text = (
        (A / "logs" / ("sta-cap-slew-v2-" + label + ".log"))
        .read_text()
        .split("SECTION_CAP_SLEW\n")[-1]
        .split("SECTION_DRIVER_LOAD")[0]
    )
    slew = re.findall(
        r"^\S+\s+([\d.]+)\s+([\d.]+)\s+(-[\d.]+)\s+\(VIOLATED\)", text, re.M
    )
    result[label] = {
        "nominal_max_cap_overloads": len(violations),
        "worst_nominal_cap_ratio": max([v["ratio"] for v in violations], default=1),
        "critical_arc_cell": info["arc_cell"],
        "critical_arc_type": info["cell_type"],
        "critical_net_fanout_pins": fanout,
        "critical_net_nominal_load_fF": load,
        "critical_driver_max_cap_fF": limit,
        "critical_load_ratio": load / limit if limit else None,
        "reported_max_transition_violating_pins": len(slew),
        "max_reported_transition_ns": max([float(v[1]) for v in slew], default=0),
        "worst_overloads": sorted(violations, key=lambda v: -v["ratio"])[:5],
        "method": "Analytical sum of Liberty nominal sink-pin capacitances plus declared 5fF output loads; zero wire cap. Electrical-limit proxy, not extracted or transition-dependent load signoff. Slew rows come from OpenSTA max_transition report.",
    }
(A / "results/electrical.json").write_text(json.dumps(result, indent=2))
print(
    {
        k: {
            f: v[f]
            for f in [
                "critical_net_fanout_pins",
                "critical_load_ratio",
                "nominal_max_cap_overloads",
                "reported_max_transition_violating_pins",
            ]
        }
        for k, v in result.items()
    }
)
