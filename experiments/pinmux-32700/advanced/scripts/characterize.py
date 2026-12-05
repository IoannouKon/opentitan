# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
from common import *
import re, collections, csv

lib = LIB.read_text()
cells = {}
for match in re.finditer(r"\bcell\s*\(\s*(\w+)\s*\)\s*\{", lib):
    depth = 1
    end = match.end()
    while depth and end < len(lib):
        depth += (lib[end] == "{") - (lib[end] == "}")
        end += 1
    body = lib[match.end() : end]
    area = re.search(r"\barea\s*:\s*([\d.]+)", body)
    leak = re.search(r"\bcell_leakage_power\s*:\s*([\d.]+)", body)
    cells[match[1]] = {
        "area": float(area[1]),
        "leak_nW": float(leak[1]) if leak else None,
        "seq": bool(re.search(r"\bff\s*\(", body)),
    }
rows = []
details = {}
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
    original_label = label.removesuffix("_buffered")
    source = (
        P / "synthesis" / original_label
        if original_label in ["baseline", "optimized"]
        else A / "variants" / original_label / "synthesis"
    )
    d = A / "buffered" / original_label if label.endswith("_buffered") else source
    if not (d / "mapped.json").exists():
        continue
    mods = json.loads((d / "mapped.json").read_text())["modules"]
    top = mods["pinmux"]
    count = collections.Counter(
        c["type"] for c in top["cells"].values() if c["type"] != "$scopeinfo"
    )
    assert not (set(count) - cells.keys())
    area = sum(cells[t]["area"] * n for t, n in count.items())
    ff = sum(n for t, n in count.items() if cells[t]["seq"])
    seqarea = sum(cells[t]["area"] * n for t, n in count.items() if cells[t]["seq"])
    leak = sum(cells[t]["leak_nW"] * n for t, n in count.items())
    loads = collections.Counter()
    levels = {"0": 0, "1": 0, "x": 0, "z": 0}
    pending = []
    bit_names = collections.defaultdict(list)
    for name, w in top["netnames"].items():
        for i, b in enumerate(w["bits"]):
            if isinstance(b, int):
                bit_names[b].append(name + (f"[{i}]" if len(w["bits"]) > 1 else ""))
    for p in top["ports"].values():
        if p["direction"] == "input":
            levels.update({b: 0 for b in p["bits"]})
    for c in top["cells"].values():
        t = c["type"]
        if t == "$scopeinfo":
            continue
        pins = mods[t]["ports"]
        ins = [
            b
            for k, bs in c["connections"].items()
            if pins[k]["direction"] == "input"
            for b in bs
        ]
        outs = [
            b
            for k, bs in c["connections"].items()
            if pins[k]["direction"] == "output"
            for b in bs
        ]
        loads.update(b for b in ins if isinstance(b, int))
        if cells[t]["seq"]:
            levels.update({b: 0 for b in outs})
        else:
            pending.append((ins, outs))
    while pending:
        old = len(pending)
        new = []
        for ins, outs in pending:
            if all(b in levels for b in ins):
                levels.update(
                    {b: 1 + max([levels[b] for b in ins], default=0) for b in outs}
                )
            else:
                new.append((ins, outs))
        pending = new
        if len(pending) == old:
            break
    timinglog = A / "logs" / ("sta-v4-" + label + ".log")
    timing = {}
    critical = []
    if not timinglog.exists():
        timinglog = A / "logs" / ("sta-v3-" + label + ".log")
    if timinglog.exists():
        text = timinglog.read_text()
        extra = A / "logs" / ("sta-extra-" + label + ".log")
        if extra.exists():
            text += "\n" + extra.read_text()
        for section in [
            "GLOBAL",
            "R2R",
            "I2R",
            "R2O",
            "I2O",
            "HOLD",
            "SEL_WRITE",
            "SEL_READBACK",
            "SEL_ROUTE",
            "DATA_ROUTE",
            "ENCODER_DATA",
            "CSR_CAPTURE",
        ]:
            if "SECTION_" + section not in text:
                continue
            chunk = text.split("SECTION_" + section + "\n", 1)[1].split("SECTION_", 1)[
                0
            ]
            paths = []
            for path in chunk.split("Startpoint:")[1:]:
                arr = re.findall(r"^\s*([-\d.]+)\s+data arrival time", path, re.M)
                sl = re.findall(r"^\s*([-\d.]+)\s+slack", path, re.M)
                if not arr or not sl:
                    continue
                start = path.splitlines()[0]
                endpoint = re.search(r"Endpoint: ([^\n]+)", path)[1]
                names = []
                for node in re.findall(r"(_\d+_)/(?:D|Q|QN)", path):
                    cell = top["cells"].get(node)
                    if cell:
                        q = cell["connections"].get(
                            "Q", cell["connections"].get("QN", [])
                        )
                        names.append(
                            {
                                "cell": node,
                                "aliases": [
                                    n
                                    for b in q
                                    for n in bit_names.get(b, [])
                                    if not n.startswith("_")
                                ][:12],
                            }
                        )
                paths.append(
                    {
                        "startpoint": start,
                        "endpoint": endpoint,
                        "arrival_ns": float(arr[0]),
                        "slack_ns": float(sl[0]),
                        "flop_aliases": names,
                    }
                )
            if paths:
                timing[section] = min(paths, key=lambda p: p["slack_ns"])
        # Trace maximum fanout and the worst-path cell arcs without guessing original RTL names.
    high = []
    for bit, n in loads.most_common(10):
        high.append({"fanout_input_pins": n, "aliases": bit_names.get(bit, [])[:15]})
    details[label] = {
        "timing": timing,
        "highest_fanout_nets": high,
        "depth_unresolved_cells": len(pending),
        "cell_counts": dict(count),
    }
    generic = json.loads((source / "generic.json").read_text())["modules"]["pinmux"]
    qbits = set()
    for name, wire in generic["netnames"].items():
        match = (
            re.fullmatch(r"u_reg.u_mio_(?:periph_insel|outsel)_\d+.q", name)
            if original_label == "baseline"
            else re.fullmatch(r"gen_mio_(?:periph_insel|outsel)\[\d+\].idx_q", name)
        )
        if match:
            qbits.update(x for x in wire["bits"] if isinstance(x, int))
    ff_bits = {
        b
        for c in generic["cells"].values()
        if "DFF" in c["type"].upper()
        for b in c["connections"].get("Q", [])
    }
    assert qbits <= ff_bits
    rows.append(
        {
            "design": label,
            "mapping_flow": (
                "timing-driven ABC8ns"
                if label.endswith("_buffered")
                else "area-only ABC"
            ),
            "selector_ff": len(qbits),
            "total_ff": ff,
            "mapped_area_um2": round(area, 6),
            "seq_area_um2": round(seqarea, 6),
            "comb_area_um2": round(area - seqarea, 6),
            "std_cells": sum(count.values()),
            "max_depth": max(levels.values()),
            "max_fanout_including_clock": loads.most_common(1)[0][1],
            "library_leakage_proxy_uW": round(leak / 1000, 6),
            "worst_setup_slack_ns": timing.get("GLOBAL", {}).get(
                "slack_ns", "UNAVAILABLE"
            ),
            "worst_path_arrival_ns": timing.get("GLOBAL", {}).get(
                "arrival_ns", "UNAVAILABLE"
            ),
            "r2r_arrival_ns": timing.get("R2R", {}).get("arrival_ns", "UNAVAILABLE"),
            "r2r_slack_ns": timing.get("R2R", {}).get("slack_ns", "UNAVAILABLE"),
            "i2r_arrival_ns": timing.get("I2R", {}).get("arrival_ns", "UNAVAILABLE"),
            "r2o_arrival_ns": timing.get("R2O", {}).get("arrival_ns", "UNAVAILABLE"),
            "i2o_arrival_ns": timing.get("I2O", {}).get("arrival_ns", "UNAVAILABLE"),
            "selector_write_arrival_ns": timing.get("SEL_WRITE", {}).get(
                "arrival_ns", "UNAVAILABLE"
            ),
            "selector_readback_arrival_ns": timing.get("SEL_READBACK", {}).get(
                "arrival_ns", "UNAVAILABLE"
            ),
            "selector_route_arrival_ns": timing.get("SEL_ROUTE", {}).get(
                "arrival_ns", "UNAVAILABLE"
            ),
            "data_route_arrival_ns": timing.get("DATA_ROUTE", {}).get(
                "arrival_ns", "UNAVAILABLE"
            ),
            "encoder_data_arrival_ns": timing.get("ENCODER_DATA", {}).get(
                "arrival_ns", "UNAVAILABLE"
            ),
            "csr_capture_arrival_ns": timing.get("CSR_CAPTURE", {}).get(
                "arrival_ns", "UNAVAILABLE"
            ),
            "worst_hold_slack_ns": timing.get("HOLD", {}).get(
                "slack_ns", "UNAVAILABLE"
            ),
            "derived_critical_data_delay_ns": (
                round(
                    timing["GLOBAL"]["arrival_ns"]
                    - (1.0 if "input port" in timing["GLOBAL"]["startpoint"] else 0),
                    5,
                )
                if "GLOBAL" in timing
                else "UNAVAILABLE"
            ),
        }
    )
for row in rows:
    baseline = next(
        x["mapped_area_um2"]
        for x in rows
        if x["design"]
        == ("baseline_buffered" if row["design"].endswith("_buffered") else "baseline")
    )
    row["area_reduction_percent"] = 100 * (baseline - row["mapped_area_um2"]) / baseline
(A / "results/characterization.json").write_text(json.dumps(rows, indent=2))
(A / "results/path-details.json").write_text(json.dumps(details, indent=2))
with (A / "results/characterization.csv").open("w") as f:
    w = csv.DictWriter(f, fieldnames=rows[0])
    w.writeheader()
    w.writerows(rows)
print(json.dumps(rows, indent=2))
