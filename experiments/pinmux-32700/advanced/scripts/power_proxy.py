# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
from common import *
import re, collections

lib = LIB.read_text()
caps = {}
leak = {}
ff_types = set()
for match in re.finditer(r"\bcell\s*\(\s*(\w+)\s*\)\s*\{", lib):
    depth = 1
    end = match.end()
    while depth and end < len(lib):
        depth += (lib[end] == "{") - (lib[end] == "}")
        end += 1
    body = lib[match.end() : end]
    if re.search(r"\bff\s*\(", body):
        ff_types.add(match[1])
    ck = re.search(
        r"\bpin\s*\(\s*CK\s*\)\s*\{.*?\bcapacitance\s*:\s*([\d.]+)", body, re.S
    )
    scalar = re.search(r"\bcell_leakage_power\s*:\s*([\d.]+)", body)
    if ck:
        caps[match[1]] = float(ck[1])
    if scalar:
        leak[match[1]] = float(scalar[1])
results = {}
for label in [
    "baseline",
    "optimized",
    "A",
    "B",
    "C",
    "A2",
    "baseline_buffered",
    "optimized_buffered",
    "A_buffered",
    "B_buffered",
    "C_buffered",
    "A2_buffered",
]:
    orig = label.removesuffix("_buffered")
    d = (
        A / "buffered" / orig
        if label.endswith("_buffered")
        else (
            P / "synthesis" / orig
            if orig in ["baseline", "optimized"]
            else A / "variants" / orig / "synthesis"
        )
    )
    if not (d / "mapped.json").exists():
        continue
    top = json.loads((d / "mapped.json").read_text())["modules"]["pinmux"]
    count = collections.Counter(
        c["type"] for c in top["cells"].values() if c["type"] != "$scopeinfo"
    )
    cap = sum(caps.get(k, 0) * v for k, v in count.items())
    l = sum(leak[k] * v for k, v in count.items())
    sequential_leak = sum(leak[k] * v for k, v in count.items() if k in ff_types)
    frequency = 125e6
    voltage = 1.1
    results[label] = {
        "mapped_DFF_count": sum(v for k, v in count.items() if k in ff_types),
        "sequential_leakage_proxy_uW": sequential_leak / 1000,
        "combinational_leakage_proxy_uW": (l - sequential_leak) / 1000,
        "library_scalar_leakage_proxy_uW": l / 1000,
        "DFF_clock_pin_capacitance_fF": cap,
        "clock_pin_charging_proxy_uW": cap * 1e-15 * voltage**2 * frequency * 1e6,
        "assumptions": "Both clock domains continuously at 125MHz, 1.1V, TT25C. Clock-pin charging proxy C*V^2*f only; excludes internal power, wiring, CTS, gating and other switching. Scalar leakage sum is not state-conditioned silicon power. Neither is total power.",
    }
(A / "results/power-proxies.json").write_text(json.dumps(results, indent=2))
print(json.dumps(results, indent=2))
