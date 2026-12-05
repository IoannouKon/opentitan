# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
from pathlib import Path
from safe_run import run_stage

R = Path(__file__).resolve().parents[1]
F = os.environ.get("PINMUX_FUSESOC", "fusesoc")
for label in ["baseline", "optimized"]:
    p = R / "worktrees" / label
    result = run_stage(
        "setup-" + label,
        [
            F,
            "--cores-root",
            str(p),
            "run",
            "--setup",
            "--target=lint",
            "--mapping=lowrisc:prim_generic:all:0.1",
            "--work-root",
            str(R / "synthesis" / label / "integration"),
            "lowrisc:earlgrey_ip:pinmux:0.1",
        ],
        p,
        R / "logs" / ("setup-" + label + ".log"),
        timeout=180,
    )
    print(label, result["exit"], flush=True)
