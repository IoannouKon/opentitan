# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
import re, csv, json, pathlib, subprocess, math

R = pathlib.Path(__file__).resolve().parents[1]
p = (
    R / "worktrees/optimized/hw/top_earlgrey/ip_autogen/pinmux/rtl/pinmux_pkg.sv"
).read_text()
b = (
    R / "worktrees/baseline/hw/top_earlgrey/ip_autogen/pinmux/rtl/pinmux_pkg.sv"
).read_text()
rows = []
for kind, name, rname, width in [
    ("INSEL", "MioPeriphInselLegal", "MioPeriphInselResval", 6),
    ("OUTSEL", "MioOutselLegal", "MioOutselResval", 7),
]:
    block = re.search(name + r"\s*=\s*\{(.*?)\};", p, re.S)[1]
    assert block == re.search(name + r"\s*=\s*\{(.*?)\};", b, re.S)[1]
    resets = {
        int(i): int(v)
        for v, i in re.findall(
            r"\d+'d(\d+),?\s*//\s*(\d+):",
            re.search(rname + r"\s*=\s*\{(.*?)\};", p, re.S)[1],
        )
    }
    for h, i, label in re.findall(
        r"\d+'h([0-9a-f]+),?\s*//\s*(\d+):\s*([^\n]+)", block
    ):
        mask = int(h, 16)
        legal = [j for j in range(1 << width) if mask >> j & 1]
        compact = max(1, (len(legal) - 1).bit_length())
        reset = resets[int(i)]
        assert reset in legal
        rows.append(
            dict(
                kind=kind,
                index=int(i),
                name=label,
                original_width=width,
                legal_count=len(legal),
                compact_width=compact,
                original_storage=width,
                optimized_storage=compact,
                saved=width - compact,
                reset=reset,
                reset_index=legal.index(reset),
                legal_values=";".join(map(str, legal)),
                mask_hex=h,
            )
        )
rows.sort(key=lambda r: (r["kind"], r["index"]))
with (R / "results/selector_storage.csv").open("w") as f:
    w = csv.DictWriter(f, fieldnames=rows[0])
    w.writeheader()
    w.writerows(rows)
summary = {
    "selectors": len(rows),
    "baseline": sum(r["original_storage"] for r in rows),
    "optimized": sum(r["optimized_storage"] for r in rows),
    "saved": sum(r["saved"] for r in rows),
}
(R / "results/storage.json").write_text(json.dumps(summary, indent=2))
print(summary)
git = ["git", "-C", str(R / "repositories/opentitan.git")]
for file, args in [
    ("prototype.patch", ["diff", "prototype^", "prototype"]),
    ("history.txt", ["log", "-40", "--format=fuller", "prototype"]),
    ("changed-files.txt", ["diff", "--stat", "prototype^", "prototype"]),
]:
    (R / "investigation" / file).write_text(
        subprocess.check_output([*git, *args], text=True)
    )
