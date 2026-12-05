# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
import sys, pathlib, os, json, csv, math

A = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(A / "plot-deps"))
os.environ["MPLCONFIGDIR"] = str(A / "matplotlib-cache")
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = json.loads((A / "results/characterization.json").read_text())
labels = ["baseline", "optimized", "A", "B", "C", "A2"]
display = {
    "baseline": "Original",
    "optimized": "Prototype",
    "A": "A",
    "B": "B",
    "C": "C",
    "A2": "A2",
}
plt.rcParams.update(
    {"font.size": 10, "axes.spines.top": False, "axes.spines.right": False}
)


def save(fig, name):
    fig.tight_layout()
    for suffix in ["png", "svg", "pdf"]:
        fig.savefig(A / "plots" / f"{name}.{suffix}", dpi=180)
    plt.close(fig)


fig, axs = plt.subplots(1, 2, figsize=(11, 4))
pareto = {}
for ax, flow in zip(axs, ["area-only", "timing-driven"]):
    points = [
        r for r in rows if ("buffered" in r["design"]) == (flow == "timing-driven")
    ]
    front = []
    for r in points:
        x = r["mapped_area_um2"]
        y = r["worst_setup_slack_ns"]
        if not isinstance(y, (int, float)):
            continue
        name = r["design"].removesuffix("_buffered")
        ax.scatter(x, y, s=45)
        ax.annotate(display[name], (x, y), xytext=(4, 4), textcoords="offset points")
        dominated = any(
            q["mapped_area_um2"] <= x
            and isinstance(q["worst_setup_slack_ns"], (int, float))
            and q["worst_setup_slack_ns"] >= y
            and (q["mapped_area_um2"] < x or q["worst_setup_slack_ns"] > y)
            for q in points
        )
        if not dominated:
            front.append(r)
    front.sort(key=lambda r: r["mapped_area_um2"])
    ax.plot(
        [r["mapped_area_um2"] for r in front],
        [r["worst_setup_slack_ns"] for r in front],
        ":",
        alpha=0.5,
    )
    pareto[flow] = [r["design"] for r in front]
    ax.set(
        title=flow + " mapping",
        xlabel="Mapped area (µm²)",
        ylabel="Worst setup slack at 8 ns (ns)",
    )
    ax.grid(alpha=0.2)
fig.suptitle("Pre-layout area/slack trade-off; no placement or wire parasitics")
save(fig, "area_slack_pareto")
(A / "results/pareto.json").write_text(json.dumps(pareto, indent=2))
base = [next(r for r in rows if r["design"] == n) for n in labels]
fig, axs = plt.subplots(1, 2, figsize=(11, 4))
x = list(range(len(labels)))
seq = [r["seq_area_um2"] for r in base]
comb = [r["comb_area_um2"] for r in base]
axs[0].bar(x, seq, label="Sequential")
axs[0].bar(x, comb, bottom=seq, label="Combinational")
axs[0].set_ylabel("Mapped area (µm²)")
axs[0].legend()
axs[1].bar(x, [r["selector_ff"] for r in base], label="Selector")
axs[1].bar(
    x,
    [r["total_ff"] - r["selector_ff"] for r in base],
    bottom=[r["selector_ff"] for r in base],
    label="Other",
)
axs[1].set_ylabel("Flip-flop count")
axs[1].legend()
for ax in axs:
    ax.set_xticks(x, [display[n] for n in labels])
fig.suptitle("Area-only mapping: complete Pinmux, identical library and settings")
save(fig, "area_and_storage")
fig, ax = plt.subplots(figsize=(11, 4))
keys = [
    "encoder_data_arrival_ns",
    "csr_capture_arrival_ns",
    "selector_route_arrival_ns",
    "data_route_arrival_ns",
]
for j, key in enumerate(keys):
    ax.bar(
        [i + (j - 1.5) * 0.18 for i in x],
        [r[key] if isinstance(r[key], (int, float)) else math.nan for r in base],
        width=0.18,
        label=key.replace("_arrival_ns", "").replace("_", " "),
    )
ax.set_xticks(x, [display[n] for n in labels])
ax.set_ylabel("Reported arrival (ns; input paths include 1 ns budget)")
ax.legend(fontsize=8)
ax.set_title("Pre-layout path-specific characterization, area-only netlists")
save(fig, "path_categories")
activity = json.loads((A / "results/activity.json").read_text())
fig, axs = plt.subplots(1, 2, figsize=(11, 4))
phases = ["1", "2", "3", "4"]
phase_names = ["Static", "Routing", "Legal writes", "Reset"]
for j, label in enumerate(labels):
    if label not in activity:
        continue
    for ax, key in zip(axs, ["storage_bit_toggles", "effective_bit_toggles"]):
        ax.bar(
            [i + (j - 2) * 0.14 for i in range(4)],
            [activity[label].get(p, {}).get(key, 0) for p in phases],
            width=0.14,
            label=display[label],
        )
for ax, title in zip(axs, ["Stored state", "Decoded effective selection"]):
    ax.set_xticks(range(4), phase_names)
    ax.set_title(title)
    ax.set_ylabel("Settled RTL bit transitions")
    ax.legend(fontsize=8)
fig.suptitle("Identical legal-only workloads; RTL toggles are not measured power")
save(fig, "rtl_activity")
flat = [
    dict(design=n, phase=p, **v) for n, ph in activity.items() for p, v in ph.items()
]
if flat:
    with (A / "results/activity.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=flat[0])
        w.writeheader()
        w.writerows(flat)
(A / "results/plot-tools.json").write_text(
    json.dumps({"matplotlib": matplotlib.__version__, "python": sys.version}, indent=2)
)
print("Plots and Pareto fronts saved:", pareto)

fig, axs = plt.subplots(1, 2, figsize=(11, 4))
for ax, flow in zip(axs, ["area-only", "timing-driven"]):
    points = [
        r for r in rows if ("buffered" in r["design"]) == (flow == "timing-driven")
    ]
    for r in points:
        x = r["mapped_area_um2"]
        y = r["derived_critical_data_delay_ns"]
        if isinstance(y, (int, float)):
            ax.scatter(x, y)
            ax.annotate(
                display[r["design"].removesuffix("_buffered")],
                (x, y),
                xytext=(4, 4),
                textcoords="offset points",
            )
    ax.set(
        title=flow + " mapping",
        xlabel="Mapped area (µm²)",
        ylabel="Delay of worst-slack path (ns)",
    )
    ax.grid(alpha=0.2)
fig.suptitle(
    "Constraint-limiting path; input delay budget removed, no wire RC or physical sign-off"
)
save(fig, "area_delay")
