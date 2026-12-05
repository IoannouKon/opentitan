# Sparse Pinmux #32700 research and reproduction kit

Experimental evidence and verification collateral, not a production-ready change.
Michael Gautschi authored the compact-selector prototype; his original commit is
retained in this branch's history. Additional experiments and documentation used
AI assistance and require personal and maintainer review before upstream submission.

Sources: baseline `b0ab9e95ffd20a2affdefee4f257d8c516879b81`; prototype
`c37018721cb5991a8984f42d19fd0d1916f0035d` (its direct child).
See [issue #32700](https://github.com/lowRISC/opentitan/issues/32700),
[prototype](https://github.com/gautschimi/opentitan/tree/pinmux_compact_sel), and
[sparse Pinmux PR #32648](https://github.com/lowRISC/opentitan/pull/32648).

## Evidence and branches

`reference_results/` contains measured summaries, proof verdicts and library provenance.
`reports/` describes scope, failures, integration dependencies and limitations.
`advanced/candidate_dv/` contains unintegrated official-framework candidates.
`examples/formal/` illustrates generated properties; `formal.py` regenerates every case.
Large netlists, VCDs, raw compilation products and tool binaries are deliberately excluded.
Original raw evidence remains in the investigator's local workspace.

The companion fork branches are `experiment/pinmux-32700-parallel-lookup` (A),
`experiment/pinmux-32700-if-or-lookup` (A2),
`experiment/pinmux-32700-compact-routing` (B) and
`experiment/pinmux-32700-combined` (C). They share the original prototype parent;
each has its own actual RTL patch and concise measurement table. B/C have generated-only
routing changes and an additional X/Z simulation difference, so are less integration-ready.

## Native tools and configuration

Use native Linux/WSL and Python 3.12. Install `requirements.txt` in a separate venv.
Optional documentation generation uses `requirements-generation.txt`; plotting needs
matplotlib. No full SoC environment or commercial license is installed by this kit.
The measured versions and public Nangate45 library URL/SHA256 are in
`reference_results/tools.json`. Use Yosys 0.52, its ABC, sv2v 0.0.13,
Verilator 5.048, OpenSTA 2.0.17 and pinned Verible v0.0-3622-g07b310a3.
Different versions constitute a new characterization, not the identical measured flow.

`PINMUX_TOOLS` names a tool root with this layout:

```
native/usr/bin/{yosys,yosys-abc,sta}
native/usr/{lib/x86_64-linux-gnu,share/yosys,share/tcltk/tcl8.6}
sv2v/sv2v-Linux/sv2v
verilator-5.048/bin/verilator
NangateOpenCellLibrary_typical.lib
```

Set `PINMUX_VERIBLE_BIN` to the Verible binary directory. `PINMUX_FUSESOC` may
select a FuseSoC executable and `PINMUX_PYTHON` the generation Python interpreter.
Four-state unit experiments additionally need Icarus 12 extracted under
`advanced/tools/iverilog-native/usr/`; this optional step is not installed automatically.
Optional generation/plot dependencies may be installed under `advanced/generation-deps`
and `advanced/plot-deps` using the selected Python interpreter's `pip --target`.
The tool layout is explicit; binaries and the technology library are not redistributed.

## Reproduce in a new output directory

From this package directory (all paths below are examples):

```sh
python bootstrap.py --workspace /native/ext4/pinmux-reproduction \
  --local-repository /path/to/existing/opentitan
cd /native/ext4/pinmux-reproduction
export PINMUX_TOOLS=/path/to/pinned-tools
export PINMUX_VERIBLE_BIN=/path/to/pinned-verible/bin
python scripts/analyze.py
python scripts/setup.py
python scripts/synth.py
python scripts/measure.py
python scripts/verify.py
python scripts/full_verify.py
python scripts/depth.py
python scripts/lint.py
python advanced/scripts/formal.py --small
python advanced/scripts/negative_controls.py
python advanced/scripts/formal.py --all
python advanced/scripts/formal.py --cross-top
python advanced/scripts/variants.py
python advanced/scripts/refine_a2.py
python advanced/scripts/variant_synthesis.py A B C A2
python advanced/scripts/compositional.py
python advanced/scripts/compositional.py --a2
python advanced/scripts/compositional.py --cross-top
python advanced/scripts/verification.py baseline optimized A B C A2
python advanced/scripts/assertion_sim_v3.py
python advanced/scripts/buffered.py baseline optimized A B C A2
python advanced/scripts/timing.py baseline optimized A B C A2 \
  baseline_buffered optimized_buffered A_buffered B_buffered C_buffered A2_buffered
python advanced/scripts/timing_extra.py baseline optimized A B C A2 \
  baseline_buffered optimized_buffered A_buffered B_buffered C_buffered A2_buffered
python advanced/scripts/timing_sanity.py baseline optimized A B C A2 \
  baseline_buffered optimized_buffered A_buffered B_buffered C_buffered A2_buffered
python advanced/scripts/characterize.py
python advanced/scripts/electrical.py
python advanced/scripts/power_proxy.py
python advanced/scripts/activity.py
python advanced/scripts/compare_results.py
python advanced/scripts/variant_quality.py
python advanced/scripts/plots.py
```

Omit `--local-repository` to fetch only the pinned prototype and parent. A local
object alternate is read-only and requires retaining its source repository.
Do not run variant creation twice in one workspace; branches already exist afterwards.
Source/top counts are pinned to Earl Grey; this is not a general all-top DV runner.

Resource guards use one job, nice 19/idle I/O, 1.5 GiB group RSS ceiling, 2 GiB
available-RAM floor, 32 MiB/10-second swap-growth stop and per-stage timeouts.
The sv2v heap has a separate 1 GiB limit. Guards signal only their own process groups.
Run expensive stages sequentially. `PINMUX_HOST_DISK` may identify the host filesystem
for the additional free-space check. Never relax the guards to force completion.

The legacy stage cache compares command arguments, not all input contents. Use a fresh
workspace after any source/tool/constraint change. Logs/checkpoints support interrupted
runs only when their inputs remain frozen. An expected failing negative control is not
an RTL regression. Tool setup errors and interrupted proofs must never be reported PASS.
Local clean-workspace bootstrap and analytical replay pass. A clean external-machine
end-to-end reproduction has not been run; original local executions are the measured evidence.

## Interpretation and coordination

Selector storage is independently reproduced as 1063 to 400 FFs; full Pinmux FFs
2981 to 2318. Original/prototype area-only mapping is 29147.748 to 24673.362 um^2
(15.35%). Timing-driven mapping is a separate, equally constrained comparison.
Ideal clocks, zero wire RC, unpreserved generic primitive boundaries and remaining
hold/electrical violations preclude physical timing/security sign-off. Total dynamic
power is unavailable; library leakage and RTL toggles are narrower proxies.

Formal evidence is component induction/combinational equivalence, not complete Pinmux
security equivalence. The first assertion-stripped proof bank was invalid and excluded;
retained assertions, a failing mutation and a reachable write/lock witness validate the
replacement setup. Official macros are disabled by this pinned revision under Verilator;
independent assertion experiments are documented separately, including unsuccessful runs.

Official UVM is BLOCKED by unavailable Xcelium/VCS. Coordinate with Michael Gautschi,
#32794/#32811 partition/follower work and #32690 FPV work before proposing integration.
Publishing these research branches does not imply maintainer approval or upstream readiness.


## Final evidence index

- [Numerical comparison](reports/numerical_comparison.md): all six designs, both
  mapping flows, path categories, sequential/combinational area and leakage proxies.
- [CSV](reference_results/advanced/final_comparison.csv) and
  [JSON](reference_results/advanced/final_comparison.json): complete numerical metrics,
  activity counts, unavailable measurements and scoped verification status.
- [Verification verdicts](reference_results/verification.json),
  [portable smoke replay](reference_results/portable-smoke.json), and
  [failed/incomplete experiments](reference_results/incomplete_experiments.json).
- [Area/slack plot](plots/area_slack_pareto.svg),
  [area/delay plot](plots/area_delay.svg), and [RTL activity](plots/rtl_activity.svg).

All five compact designs pass 836 active independent direct SVA instances plus their
functional checks and expected failing assertion controls. This does not execute the
pinned official macro framework under Verilator. Full-block equivalence remains
INCONCLUSIVE after interrupted attempts; no result is inferred. Documentation and
mask-padding fixes are candidate verification collateral, not production RTL changes.

Python scripts were formatted with Black 25.1.0 and checked for unchanged ASTs.
Full upstream Python CI, official UVM/FPV and a clean external-machine full replay
remain outstanding. Research scripts require maintainer review before upstream adoption.

Published candidate patches use zero context; apply/check them with `git apply --unidiff-zero`. Their applicability to the pinned prototype was checked without modifying source RTL.
