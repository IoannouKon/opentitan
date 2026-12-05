# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
import json, pathlib

R = pathlib.Path(__file__).resolve().parents[1]
answer = {}
for label in ["baseline", "optimized"]:
    mods = json.loads((R / "synthesis" / label / "mapped.json").read_text())["modules"]
    top = mods["pinmux"]
    levels = {"0": 0, "1": 0, "x": 0, "z": 0}
    pending = []
    for p in top["ports"].values():
        if p["direction"] == "input":
            levels.update({b: 0 for b in p["bits"]})
    for c in top["cells"].values():
        t = c["type"]
        if t == "$scopeinfo":
            continue
        ports = mods[t]["ports"]
        ins = [
            b
            for k, bs in c["connections"].items()
            if ports[k]["direction"] == "input"
            for b in bs
        ]
        outs = [
            b
            for k, bs in c["connections"].items()
            if ports[k]["direction"] == "output"
            for b in bs
        ]
        if t.startswith("DFF"):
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
    answer[label] = {
        "max_combinational_cell_levels": max(levels.values()),
        "unresolved_cells": len(pending),
        "method": "Unit depth per mapped combinational cell, flop Q/top inputs/constants as roots; includes clock/reset networks. Not timing.",
    }
(R / "results/logic_depth.json").write_text(json.dumps(answer, indent=2))
print(answer)
