# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
from common import *
import re, shlex, subprocess, shutil

ENV["PYTHONPATH"] = str(A / "generation-deps")
wt = P / "worktrees/optimized"
python = os.environ.get("PINMUX_PYTHON", __import__("sys").executable)
ENV["PYTHONPATH"] = str(A / "generation-deps")
results = {}
patch = []
for top in ["earlgrey", "darjeeling", "englishbreakfast"]:
    dest = A / "generated_pinned" / top
    before = A / "generated_ipgen_placeholders" / top
    before.mkdir(parents=True, exist_ok=True)
    differences = []
    for name in ["interfaces.md", "registers.md"]:
        path = dest / "doc" / name
        if not (before / name).exists():
            shutil.copy2(path, before / name)
        text = path.read_text()
        matches = list(
            re.finditer(
                r"(?m)^<!-- BEGIN CMDGEN (.*?) -->\n(.*?)^<!-- END CMDGEN -->",
                text,
                re.S,
            )
        )
        for n, m in reversed(list(enumerate(matches))):
            args = shlex.split(m[1])
            assert args[0] == "util/regtool.py"
            args = [python, str(wt / args[0]), *args[1:]]
            output = dest / (name + ".body")
            r = run(
                "doc-v4-" + top + "-" + name.replace(".", "-"),
                args,
                wt,
                output=output,
                timeout=60,
            )
            assert r["exit"] == 0
            text = text[: m.start(2)] + output.read_text() + "\n" + text[m.end(2) :]
        path.write_text(text)
        original = wt / f"hw/top_{top}/ip_autogen/pinmux/doc" / name
        if path.read_bytes() != original.read_bytes():
            differences.append(name)
            r = subprocess.run(
                [
                    "diff",
                    "-u",
                    "--label",
                    f"a/hw/top_{top}/ip_autogen/pinmux/doc/{name}",
                    "--label",
                    f"b/hw/top_{top}/ip_autogen/pinmux/doc/{name}",
                    str(original),
                    str(path),
                ],
                capture_output=True,
                text=True,
            )
            patch.append(r.stdout)
    rtl_diffs = [
        str(f.relative_to(dest))
        for f in dest.rglob("*")
        if f.is_file()
        and (f.suffix in [".sv", ".hjson"])
        and (wt / f"hw/top_{top}/ip_autogen/pinmux" / f.relative_to(dest)).exists()
        and f.read_bytes()
        != (wt / f"hw/top_{top}/ip_autogen/pinmux" / f.relative_to(dest)).read_bytes()
    ]
    results[top] = {
        "RTL_and_HJSON_match": not rtl_diffs,
        "RTL_and_HJSON_differences": rtl_diffs,
        "docs_match_after_CMDGEN": not differences,
        "docs_needing_refresh": differences,
        "method": "ipgen render followed by each documented CMDGEN regtool command in original repository; only separate generated copies updated",
    }
(A / "candidate_dv/generated_docs.patch").write_text("".join(patch))
(A / "results/regeneration-complete.json").write_text(json.dumps(results, indent=2))
print(results)
