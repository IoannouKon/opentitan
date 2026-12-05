# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os

# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0
from common import *
import subprocess, re, difflib

VBL = pathlib.Path(
    os.environ.get(
        "PINMUX_VERIBLE_BIN",
        str(pathlib.Path(os.environ.get("PINMUX_TOOLS", "toolchain")) / "verible/bin"),
    )
)
base = P / "worktrees/optimized"
flags = [
    "--formal_parameters_indentation=indent",
    "--named_parameter_indentation=indent",
    "--named_port_indentation=indent",
    "--port_declarations_indentation=indent",
]
config = [
    "--rules_config="
    + str(base / "hw/lint/tools/veriblelint/lowrisc-styleguide.rules.verible_lint"),
    "--waiver_files=" + str(base / "hw/lint/tools/veriblelint/common.vbl"),
    "--lint_fatal",
    "--parse_fatal",
]
records = {}
for label in ["A", "B", "C", "A2"]:
    root = A / "variants" / label / "worktree"
    dest = A / "variants" / label / "quality"
    dest.mkdir(exist_ok=True)
    names = subprocess.check_output(
        ["git", "-C", str(root), "diff", "--name-only"], text=True
    ).splitlines()
    files = [root / n for n in names if n.endswith(".sv")]
    r = run(
        "variant-lint-publication-" + label,
        [VBL / "verible-verilog-lint", *config, *files],
        root,
        timeout=60,
    )
    record = {"lint": "PASS" if r["exit"] == 0 else "FAIL", "format": []}
    for n in names:
        if not n.endswith(".sv"):
            continue
        patch = subprocess.check_output(
            ["git", "-C", str(root), "diff", "--unified=0", "--", n], text=True
        )
        ranges = []
        for start, count in re.findall(
            r"@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", patch
        ):
            count = int(count or 1)
            if count:
                ranges.append(str(start) + "-" + str(int(start) + count - 1))
        target = dest / (n.split("/")[1] + "-" + pathlib.Path(n).name)
        path = root / n
        fmt = run(
            "variant-range-format-publication-"
            + label
            + "-"
            + n.split("/")[1]
            + "-"
            + path.stem,
            [
                VBL / "verible-verilog-format",
                *flags,
                "--lines=" + ",".join(ranges),
                path,
            ],
            root,
            output=target,
            timeout=60,
        )
        equal = fmt["exit"] == 0 and target.read_bytes() == path.read_bytes()
        (dest / (n.split("/")[1] + "-" + path.name + ".format.diff")).write_text(
            "".join(
                difflib.unified_diff(
                    path.read_text().splitlines(True),
                    target.read_text().splitlines(True),
                    fromfile=n,
                    tofile=n + " (range formatter)",
                )
            )
        )
        record["format"].append(
            {
                "file": n,
                "status": "PASS" if equal else "FAIL",
                "scope": "modified line ranges only; original generated formatting preserved",
            }
        )
    diffcheck = subprocess.run(
        ["git", "-C", str(root), "diff", "--check"], capture_output=True, text=True
    )
    record["diff_check"] = "PASS" if diffcheck.returncode == 0 else "FAIL"
    record["diff_check_output"] = diffcheck.stdout + diffcheck.stderr
    record["format_status"] = (
        "PASS" if all(x["status"] == "PASS" for x in record["format"]) else "FAIL"
    )
    records[label] = record
(A / "results/variant-quality.json").write_text(json.dumps(records, indent=2))
print(json.dumps(records, indent=2))
