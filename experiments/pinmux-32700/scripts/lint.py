# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
import pathlib, json, subprocess
from safe_run import run_stage

R = pathlib.Path(__file__).resolve().parents[1]
V = pathlib.Path(
    os.environ.get(
        "PINMUX_VERIBLE_BIN",
        str(pathlib.Path(os.environ.get("PINMUX_TOOLS", "toolchain")) / "verible/bin"),
    )
)
result = {}
for label in ["baseline", "optimized"]:
    p = R / "worktrees" / label
    files = [
        str(p / "hw/top_earlgrey/ip_autogen/pinmux/rtl" / n)
        for n in [
            "pinmux.sv",
            "pinmux_pkg.sv",
            "pinmux_reg_pkg.sv",
            "pinmux_reg_top.sv",
        ]
    ]
    args = [
        str(V / "verible-verilog-lint"),
        "--rules_config="
        + str(p / "hw/lint/tools/veriblelint/lowrisc-styleguide.rules.verible_lint"),
        "--waiver_files=" + str(p / "hw/lint/tools/veriblelint/common.vbl"),
        *files,
    ]
    r = run_stage(
        "verible-" + label,
        args,
        p,
        R / "logs" / ("verible-" + label + ".log"),
        timeout=60,
    )
    result[label] = {k: r.get(k) for k in ["status", "exit", "reason"]}
    print(label, result[label])
result["version"] = subprocess.check_output(
    [str(V / "verible-verilog-lint"), "--version"], text=True, stderr=subprocess.STDOUT
)
(R / "results/lint.json").write_text(json.dumps(result, indent=2))
