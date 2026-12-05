# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
from common import *
import subprocess

repo = P / "repositories/opentitan.git"
for label, title in [
    ("A", "parallel-lookup"),
    ("B", "compact-routing"),
    ("C", "combined"),
]:
    root = A / "variants" / label
    root.mkdir(exist_ok=True)
    wt = root / "worktree"
    branch = "experiment/pinmux-32700-" + title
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
                str(repo),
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
    if label in ["A", "C"]:
        for path in [
            wt / "hw/ip_templates/pinmux/rtl/pinmux_pkg.sv.tpl",
            *[
                wt / f"hw/top_{top}/ip_autogen/pinmux/rtl/pinmux_pkg.sv"
                for top in ["earlgrey", "darjeeling", "englishbreakfast"]
            ],
        ]:
            s = path.read_text()
            assert "sel_encode = rank;" in s
            s = s.replace(
                """        if (value == i) begin
          sel_encode = rank;
        end""",
                """        sel_encode |= (value == i) ? rank : 0;""",
            ).replace(
                """        if (idx == rank) begin
          sel_decode = i;
        end""",
                """        sel_decode |= (idx == rank) ? i : 0;""",
            )
            path.write_text(s)
    if label in ["B", "C"]:
        path = wt / "hw/top_earlgrey/ip_autogen/pinmux/rtl/pinmux.sv"
        s = path.read_text()
        s = s.replace(
            """    // Index using configured insel.
    assign mio_to_periph_o[k] = mio_mux_legal[mio_periph_insel[k]];""",
            """    // Route directly from the compact index; keep CSR readback decoded.
    localparam int NumChoices = $countones(MioPeriphInselLegal[k]);
    logic [NumChoices-1:0] compact_data;
    for (genvar j = 0; j < NumChoices; j++) begin : gen_choice
      localparam int Sel = sel_decode(SelMaskWidth'(MioPeriphInselLegal[k]), j);
      assign compact_data[j] = mio_mux_legal[Sel];
    end
    assign mio_to_periph_o[k] = (int'(gen_mio_periph_insel[k].idx_q) < NumChoices) ?
        compact_data[gen_mio_periph_insel[k].idx_q] : mio_mux_legal[0];""",
        )
        needle = """    // Check individual sleep enable status bits
    assign mio_out[k]"""
        replacement = """    // Route directly from compact storage. Preserve the decoded-zero fallback.
    localparam int NumChoices = $countones(MioOutselLegal[k]);
    logic [NumChoices-1:0] compact_data, compact_oe;
    logic selected_data, selected_oe;
    for (genvar j = 0; j < NumChoices; j++) begin : gen_choice
      localparam int Sel = sel_decode(SelMaskWidth'(MioOutselLegal[k]), j);
      assign compact_data[j] = periph_data_mux_legal[Sel];
      assign compact_oe[j]   = periph_oe_mux_legal[Sel];
    end
    assign selected_data = (int'(gen_mio_outsel[k].idx_q) < NumChoices) ?
        compact_data[gen_mio_outsel[k].idx_q] : periph_data_mux_legal[0];
    assign selected_oe = (int'(gen_mio_outsel[k].idx_q) < NumChoices) ?
        compact_oe[gen_mio_outsel[k].idx_q] : periph_oe_mux_legal[0];

    // Check individual sleep enable status bits
    assign mio_out[k]"""
        assert needle in s
        s = (
            s.replace(needle, replacement)
            .replace("periph_data_mux_legal[mio_outsel[k]]", "selected_data")
            .replace("periph_oe_mux_legal[mio_outsel[k]]", "selected_oe")
        )
        path.write_text(s)
    subprocess.run(["git", "-C", str(wt), "diff", "--check"], check=True)
    (root / "rtl.patch").write_text(
        subprocess.check_output(["git", "-C", str(wt), "diff"], text=True)
    )
    (root / "metadata.json").write_text(
        json.dumps(
            {
                "branch": branch,
                "base": "c37018721cb5991a8984f42d19fd0d1916f0035d",
                "original_prototype_author": "Michael Gautschi",
                "hypothesis": title,
                "generated_only_routing_experiment": label in ["B", "C"],
            },
            indent=2,
        )
    )
    print(label, "prepared", flush=True)
