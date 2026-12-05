# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os

# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0
from common import *
import subprocess

root = A / "variants/A2"
root.mkdir(exist_ok=True)
wt = root / "worktree"
branch = "experiment/pinmux-32700-if-or-lookup"
if not wt.exists():
    subprocess.run(
        [
            "nice",
            "-n",
            "19",
            "ionice",
            "-c",
            "3",
            "git",
            "-C",
            str(P / "repositories/opentitan.git"),
            "worktree",
            "add",
            "-b",
            branch,
            str(wt),
            "c37018721cb5991a8984f42d19fd0d1916f0035d",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
    )
for path in [
    wt / "hw/ip_templates/pinmux/rtl/pinmux_pkg.sv.tpl",
    *[
        wt / f"hw/top_{top}/ip_autogen/pinmux/rtl/pinmux_pkg.sv"
        for top in ["earlgrey", "darjeeling", "englishbreakfast"]
    ],
]:
    s = path.read_text()
    assert "sel_encode = rank;" in s
    path.write_text(
        s.replace("sel_encode = rank;", "sel_encode |= rank;").replace(
            "sel_decode = i;", "sel_decode |= i;"
        )
    )
(root / "rtl.patch").write_text(
    subprocess.check_output(["git", "-C", str(wt), "diff"], text=True)
)
(root / "metadata.json").write_text(
    json.dumps(
        {
            "branch": branch,
            "base": "c37018721cb5991a8984f42d19fd0d1916f0035d",
            "original_prototype_author": "Michael Gautschi",
            "hypothesis": "OR accumulation within original if conditions preserves X/Z procedural behavior while enabling parallel constant lookup logic",
        },
        indent=2,
    )
)
