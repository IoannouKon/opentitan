# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
from common import *
import re, collections

results = {}
input_names = [
    "clk",
    "rst_n",
    "rst_sys_n",
    "pads",
    "periph",
    "oes",
    "tl_i",
    "sleep",
    "strap",
    "lc_debug",
    "lc_clr",
    "lc_esc",
    "lc_byp",
]
for label in ["baseline", "optimized", "A", "B", "C", "A2"]:
    index = (
        json.loads((A / "results/verification-index.json").read_text())
        if (A / "results/verification-index.json").exists()
        else {}
    )
    p = (
        pathlib.Path(index[label]["directory"]) / "full.vcd"
        if label in index
        else A / "verification" / label / "full.vcd"
    )
    if not p.exists():
        continue
    codes = {}
    chosen = {}
    current = {}
    pending = {}
    scope = []
    time_ps = 0
    last = 0
    totals = {}
    old_phase = 0
    input_hashes = {}

    def flush():
        global old_phase, last
        if not pending:
            return
        phase = int(pending.get("phase", current.get("phase", "0")), 2)
        if phase in [1, 2, 3, 4]:
            t = totals.setdefault(
                str(phase),
                {
                    "clock_rises": 0,
                    "storage_bit_toggles": 0,
                    "effective_bit_toggles": 0,
                    "pad_bit_toggles": 0,
                    "peripheral_bit_toggles": 0,
                    "tl_input_bit_toggles": 0,
                    "start_ps": time_ps,
                    "end_ps": time_ps,
                },
            )
            t["end_ps"] = time_ps
            h = input_hashes.setdefault(str(phase), hashlib.sha256())
            if any(n in pending for n in input_names):
                frame = [
                    time_ps - t["start_ps"],
                    *[pending.get(n, current.get(n, "0")) for n in input_names],
                ]
                h.update(json.dumps(frame, separators=(",", ":")).encode())
            for name, key in [
                ("storage_state", "storage_bit_toggles"),
                ("effective_state", "effective_bit_toggles"),
                ("pads", "pad_bit_toggles"),
                ("periph", "peripheral_bit_toggles"),
                ("tl_i", "tl_input_bit_toggles"),
            ]:
                if name in pending and name in current:
                    x, y = current[name], pending[name]
                    if not any(z in x + y for z in "xz"):
                        t[key] += (int(x, 2) ^ int(y, 2)).bit_count()
            if pending.get("clk") == "1" and current.get("clk") == "0":
                t["clock_rises"] += 1
        current.update(pending)
        pending.clear()

    with p.open() as f:
        for line in f:
            w = line.split()
            if not w:
                continue
            if w[0] == "$scope":
                scope.append(w[2])
            elif w[0] == "$upscope":
                scope.pop()
            elif (
                w[0] == "$var"
                and scope in [["full_tb"], ["TOP", "full_tb"]]
                and w[4] in ["phase", "storage_state", "effective_state", *input_names]
            ):
                codes.setdefault(w[3], []).append(w[4])
                chosen[w[4]] = w[3]
            elif w[0] == "$enddefinitions":
                break
        assert {
            "phase",
            "storage_state",
            "effective_state",
            *input_names,
        } <= chosen.keys(), chosen
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line[0] == "#":
                flush()
                time_ps = int(line[1:])
                continue
            if line[0] in "bB":
                value, code = line[1:].split()
            elif line[0] in "01xz":
                value, code = line[0], line[1:]
            else:
                continue
            if code in codes:
                for name in codes[code]:
                    pending[name] = value.lower()
        flush()
    for phase, h in input_hashes.items():
        totals[phase]["input_trace_sha256"] = h.hexdigest()
    results[label] = totals
for phase in results.get("baseline", {}):
    assert (
        results["baseline"][phase]["storage_bit_toggles"]
        == results["baseline"][phase]["effective_bit_toggles"]
    ), "Aliased baseline traces must match"
for phase in results.get("baseline", {}):
    assert len({ph[phase]["input_trace_sha256"] for ph in results.values()}) == 1, (
        "Variable-input waveforms differ in phase " + phase
    )
    assert (
        len({ph[phase]["clock_rises"] for ph in results.values()}) == 1
    ), "Clock counts differ"
(A / "results/activity.json").write_text(json.dumps(results, indent=2))
print(json.dumps(results, indent=2))
