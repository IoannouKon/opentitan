# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
from common import *
import sys

for label in sys.argv[1:] or ["A", "B", "C"]:
    root = A / "variants" / label
    wt = root / "worktree"
    d = root / "synthesis"
    d.mkdir(exist_ok=True)
    files = json.loads((P / "synthesis/optimized/files.json").read_text())
    sources = []
    for f in files["sources"]:
        old = pathlib.Path(f)
        if (
            "/lowrisc_earlgrey_ip_pinmux_" in f
            or "/lowrisc_earlgrey_ip_pinmux_pkg_" in f
        ):
            candidate = wt / "hw/top_earlgrey/ip_autogen/pinmux/rtl" / old.name
            sources.append(str(candidate) if candidate.exists() else f)
        else:
            sources.append(f)
    files["sources"] = sources
    (root / "files.json").write_text(json.dumps(files, indent=2))
    cmd = [
        SV2V,
        "--top=pinmux",
        "-DSYNTHESIS",
        *["-I" + i for i in files["includes"]],
        *sources,
    ]
    r = run("variant-front-" + label, cmd, d, output=d / "pinmux.v", timeout=300)
    if r["exit"] != 0:
        continue
    ys = (P / "synthesis/optimized/synth.ys").read_text()
    (d / "synth.ys").write_text(ys)
    r = run("variant-map-" + label, [N / "bin/yosys", "-s", "synth.ys"], d, timeout=600)
    (root / "synthesis-result.json").write_text(json.dumps(r, indent=2))
