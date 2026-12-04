# Experimental Pinmux #32700: conditional OR lookup (A2)

Research branch; not a production-ready implementation or an upstream submission.
Related public proposal: https://github.com/lowRISC/opentitan/issues/32700.

## Attribution and source

This experiment builds directly on Michael Gautschi's compact-selector prototype
`c37018721cb5991a8984f42d19fd0d1916f0035d`; its parent baseline is
`b0ab9e95ffd20a2affdefee4f257d8c516879b81`. His commit and attribution are preserved.
Only the additional experiment is attributed to this branch's new commit.
AI assistance was used to develop local experiments, scripts and documentation;
maintainer and human review remain necessary.

## Change

Retain the original conditional lookup structure and change the two accumulator assignments from `=` to `|=`. This is two changed lines per template/generated package, eight across four files. No state or interface change.

## Measured results

Same native Yosys 0.52 / ABC / sv2v 0.0.13 / Nangate45 TT library as the
independent reproduction. Area-only and timing-driven mappings are separate flows.

| Metric | Prototype | This experiment |
|---|---:|---:|
| Selector FFs | 400 | 400 |
| Total FFs | 2318 | 2318 |
| Area-only mapped area (um^2) | 24673.362 | 24594.360 |
| Area-only combinational depth | 14 | 14 |
| Timing-driven mapped area (um^2) | 25298.994 | 25219.992 |
| Timing-driven worst setup slack at 8ns (ns) | 4.98485 | 4.98555 |
| Timing-driven selector-to-routing arrival (ns) | 0.64704 | 0.59202 |

Timing uses ideal asynchronous core/AON 8ns clocks, 0.5ns uncertainty, 0.1ns slew,
1ns I/O budgets, BUF_X1 input drivers, 5fF output loads and no wire RC/placement/CTS.
Timing-driven ABC uses the same generic netlists with an 8000ps target and buffering.
Hold and electrical violations remain; positive setup slack is not timing closure.
The original area-only netlists have severely overloaded nets, so their delays are
not reliable physical timing predictions. Generic primitive preservation is not
validated in this alternative functional mapping flow. No physical or security
sign-off, production ASIC PPA, or total-power claim is made.

## Verification and limitations

- PASS: 36562 counted full-production-hierarchy Verilator CSR/routing checks,
  including inherited exhaustive tests plus three randomized seeds, reset, locks,
  byte masks and routing. Additional directed checks cover retention and error handling.
- PASS: 340 active-assertion prototype selector induction obligations, eight prototype
  cross-top obligations, and exhaustive variant lookup/routing miters for Earl Grey.
  Cross-top full-hierarchy variant simulation has not been run.
  The state block is unchanged; component proof composition is not full-block equivalence.
- PASS: deliberately broken decoder is detected; a legal write and lock witness is reachable.
- PASS: pinned Verible RTL lint and git diff whitespace check. Modified-line formatter status: PASS. The only formatter correction was whitespace alignment in B/C; the measured
  and published RTL are identical after whitespace removal.
- INCONCLUSIVE: interrupted full-block equivalence attempt; no result is claimed.
- BLOCKED: official commercial UVM (Xcelium/VCS unavailable).
- NOT RUN: physical timing, complete security equivalence, reliable total dynamic power.

The pinned OpenTitan assertion macros expand to dummies under Verilator. Directed
`$fatal` checks and the separate SAT properties are active; this is not execution
of the official assertion framework. Initial assertion-stripped apparent formal
passes were invalidated and replaced by retained-assertion proofs; they are excluded.

## Reproduction and integration

The companion branch `experiment/pinmux-32700-investigation` contains the source-pinned
reproduction kit, scripts, candidate DV changes, result tables and scope documentation:
https://github.com/IoannouKon/opentitan/tree/experiment/pinmux-32700-investigation/experiments/pinmux-32700

Use its isolated workspace setup and run the documented synthesis, component formal,
full-hierarchy verification and timing scripts sequentially with one job and memory guards.
Public source revisions and this experiment's RTL patch are the inputs; generated netlists,
waveforms, tool binaries and private credentials are intentionally excluded.

Upstream partition/follower and FPV work (#32794, #32811, #32690) must be coordinated
before porting. No pipeline stages, REGWEN ownership or lifecycle-control logic is modified.
No PR or issue comment is created by publishing this research branch.

## Additional active-assertion verification

PASS: 836 independent direct SVA instances monitor index validity, effective legality,
legal-write effect and illegal/no-write hold in the complete production hierarchy.
The run also completes all 36562 functional checks. A deliberately failing runtime
assertion control is detected, and assertion code is present in generated C++.
The official pinned macros remain disabled under Verilator; this is independent
verification, not an official FPV/UVM pass. See assertion-verification.json and the
companion kit's assertion_sim_v3.py. Early monitor errors (generated alias history and
missing legal-mask padding) were corrected without changing production RTL.
