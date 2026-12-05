# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os

# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0
from common import *
import shutil

file = A / "candidate_dv/pinmux_compact_index_assert_fpv.sv"
archive = A / "candidate_dv/pre-per-value-cover"
archive.mkdir(exist_ok=True)
if not (archive / file.name).exists():
    shutil.copy2(file, archive / file.name)
s = file.read_text()
for member, mask, width, gen in [
    ("mio_periph_insel", "MioPeriphInselLegal", "MioInselWidth", "gen_insel"),
    ("mio_outsel", "MioOutselLegal", "MioOutselWidth", "gen_outsel"),
]:
    start = s.index("begin : " + gen) + len("begin : " + gen)
    end = s.find("\n  for (genvar", start)
    if end < 0:
        end = s.index("\nendmodule", start)
    block = s[start:end]
    if "localparam logic [SelMaskWidth-1:0] Legal" not in block:
        block = block.replace(mask + "[k]", "Legal")
        block = (
            "\n    localparam logic [SelMaskWidth-1:0] Legal = SelMaskWidth'("
            + mask
            + "[k]);"
            + block
        )
    if "EveryLegalValue_C" not in block:
        needle = "    if ($countones(Legal)"
        extra = f"""    for (genvar value = 0; value < 2**{width}; value++) begin : gen_value
      if (Legal[value]) begin : gen_legal
        `COVER(EveryLegalValue_C, pinmux.reg2hw.{member}[k].qe &&
               pinmux.reg2hw.{member}[k].q == value)
      end
    end
"""
        assert needle in block
        block = block.replace(needle, extra + needle)
    s = s[:start] + block + s[end:]
file.write_text(s)
VBL = pathlib.Path(
    os.environ.get(
        "PINMUX_VERIBLE_BIN",
        str(pathlib.Path(os.environ.get("PINMUX_TOOLS", "toolchain")) / "verible/bin"),
    )
)
flags = [
    "--formal_parameters_indentation=indent",
    "--named_parameter_indentation=indent",
    "--named_port_indentation=indent",
    "--port_declarations_indentation=indent",
]
formatted = file.with_suffix(".per-value.formatted")
r = run(
    "format-monitor-padded-per-value",
    [VBL / "verible-verilog-format", *flags, file],
    file.parent,
    output=formatted,
    timeout=60,
)
assert r["exit"] == 0
file.write_bytes(formatted.read_bytes())
base = P / "worktrees/optimized"
config = [
    "--rules_config="
    + str(base / "hw/lint/tools/veriblelint/lowrisc-styleguide.rules.verible_lint"),
    "--waiver_files=" + str(base / "hw/lint/tools/veriblelint/common.vbl"),
    "--lint_fatal",
    "--parse_fatal",
]
r = run(
    "lint-monitor-padded-per-value",
    [VBL / "verible-verilog-lint", *config, file],
    file.parent,
    timeout=60,
)
(A / "results/per-value-monitor.json").write_text(
    json.dumps(
        {
            "status": "PASS" if r["exit"] == 0 else "FAIL",
            "scope": "Pinned Verible formatting and lint only; all legal encodings have a generated cover goal. No official cover closure claim.",
        },
        indent=2,
    )
)
