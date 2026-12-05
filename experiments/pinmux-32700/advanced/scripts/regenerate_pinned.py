# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
from common import *
import subprocess

ENV["PYTHONPATH"] = str(A / "generation-deps")
python = os.environ.get("PINMUX_PYTHON", __import__("sys").executable)
wt = P / "worktrees/optimized"
results = {}
for top in ["earlgrey", "darjeeling", "englishbreakfast"]:
    dest = A / "generated_pinned" / top
    dest.parent.mkdir(exist_ok=True)
    cfg = wt / f"hw/top_{top}/ip_autogen/pinmux/data/top_{top}_pinmux.ipconfig.hjson"
    r = run(
        "regenerate-pinned-" + top,
        [
            python,
            wt / "util/ipgen.py",
            "generate",
            "-C",
            wt / "hw/ip_templates/pinmux",
            "-o",
            dest,
            "--config-file",
            cfg,
        ],
        wt,
        timeout=120,
    )
    changes = []
    if r["exit"] == 0:
        old = wt / f"hw/top_{top}/ip_autogen/pinmux"
        for p in dest.rglob("*"):
            if (
                p.is_file()
                and (old / p.relative_to(dest)).exists()
                and p.read_bytes() != (old / p.relative_to(dest)).read_bytes()
            ):
                changes.append(str(p.relative_to(dest)))
    results[top] = {
        "exit": r["exit"],
        "generated_differences": changes,
        "status": "PASS" if r["exit"] == 0 and not changes else "FAIL",
    }
(A / "results/regeneration-pinned.json").write_text(json.dumps(results, indent=2))
print(results)
