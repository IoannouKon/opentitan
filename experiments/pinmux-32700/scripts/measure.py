# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
import json, csv, pathlib, re, collections

R = pathlib.Path(__file__).resolve().parents[1]
T = pathlib.Path(
    os.environ.get(
        "PINMUX_TOOLS", str(pathlib.Path(__file__).resolve().parents[1] / "toolchain")
    )
)
lib = (T / "NangateOpenCellLibrary_typical.lib").read_text()
areas = {
    n: float(a)
    for n, a in re.findall(r"cell\s*\(\s*(\w+)\s*\).*?area\s*:\s*([\d.]+)", lib, re.S)
}
rows = []
for label in ["baseline", "optimized"]:
    p = R / "synthesis" / label
    if not (p / "stat.json").exists():
        continue
    stats = json.loads((p / "stat.json").read_text())["modules"]["\\pinmux"]
    m = json.loads((p / "mapped.json").read_text())["modules"]["pinmux"]
    cells = collections.Counter(
        c["type"] for c in m["cells"].values() if c["type"] != "$scopeinfo"
    )
    unknown = set(cells) - areas.keys()
    assert not unknown, unknown
    sequential = sum(v for k, v in cells.items() if k.startswith("DFF"))
    sa = sum(areas[k] * v for k, v in cells.items() if k.startswith("DFF"))
    area = sum(areas[k] * v for k, v in cells.items())
    assert abs(area - stats["area"]) < 0.01
    g = json.loads((p / "generic.json").read_text())["modules"]["pinmux"]
    qbits = set()
    for n, wire in g["netnames"].items():
        match = (
            re.fullmatch(r"u_reg.u_mio_(?:periph_insel|outsel)_\d+.q", n)
            if label == "baseline"
            else re.fullmatch(r"gen_mio_(?:periph_insel|outsel)\[\d+\].idx_q", n)
        )
        if match:
            qbits.update(x for x in wire["bits"] if isinstance(x, int))
    flops = {
        bit
        for c in g["cells"].values()
        if "DFF" in c["type"].upper()
        for bit in c["connections"].get("Q", [])
    }
    assert qbits <= flops
    rows.append(
        dict(
            design=label,
            flow="independent Nangate45 Yosys area-driven; no timing constraints",
            cell_area_um2=round(area, 6),
            sequential_area_um2=round(sa, 6),
            combinational_area_um2=round(area - sa, 6),
            total_flip_flops=sequential,
            selector_flip_flops=len(qbits),
            standard_cells=sum(cells.values()),
            mux_cells=sum(v for k, v in cells.items() if k.startswith("MUX")),
            nand2_area_um2=areas["NAND2_X1"],
            gate_equivalents=round(area / areas["NAND2_X1"], 3),
            critical_path_delay="NOT RUN",
            logic_depth="NOT RUN",
        )
    )
with (R / "results/synthesis_comparison.csv").open("w") as f:
    w = csv.DictWriter(f, fieldnames=rows[0])
    w.writeheader()
    w.writerows(rows)
(R / "results/measurements.json").write_text(json.dumps(rows, indent=2))
print(json.dumps(rows, indent=2))
