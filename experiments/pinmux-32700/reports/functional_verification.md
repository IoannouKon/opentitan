# Functional verification and official DV candidates

Sources: original `b0ab9e95ffd20a2affdefee4f257d8c516879b81`, Michael Gautschi's
prototype `c37018721cb5991a8984f42d19fd0d1916f0035d` (direct child).
The prototype's author and original commit are retained. All results are independent
alternative-flow research, not reproduction of the original proprietary ASIC environment.

Prior evidence: 14592 focused checks and 29184 real Pinmux CSR/routing checks per
original revision. Advanced baseline/prototype runs each add 7378 counted checks;
A/B/C/A2 each execute the inherited 29184 plus 7378, for 36562 counted checks.
The latter include 1378 one-hot/complement legal-routing checks and 6000 random
transactions, with seeds 0x32700, 0x32701, 0x32702. These are check counts, not
independent UVM tests or a functional coverage percentage.

| Requirement | Executed evidence | Remaining gap |
|---|---|---|
| Every legal value and constants | Exhaustive CSR sweep; one-hot/complement data/OE; component proofs | Full final pad/TAP modes |
| Illegal writes, repeated writes, readback | Directed/random real TL-UL transactions; contract induction | Official scoreboard prediction integration |
| Reset/default | Encoded reset audit and actual hierarchy | RDC, subcycle pulses and all clock ratios |
| REGWEN locking and reopen attempts | Actual rw0c register bus transactions | Formal lock is an interface abstraction |
| Byte masks and command integrity | Rejected partial/error writes; subsequent valid write proves nonvacuity | Exhaustive TL-UL fault matrix |
| Sleep/retention | Four modes, selector update while retained, release | Wakeup/CDC/full-chip sequencing |
| Independent reset ports | rst_sys_ni preserves locked selector bank; rst_ni-only preserves debug latch | Full chip NDM/POR reset-tree integration |
| LC qualifiers | 45 non-Off clear/escalate/bypass codes, each with a positive debug antecedent | Full TAP/JTAG/DFT and physical timing |
| Single choice | Synthetic helper temporal proof | Not a realizable current Earl Grey selector |
| Non-power-of-two and unused binary states | Actual masks and exhaustive combinational comparison | No arbitrary physical corruption claim |
| X/Z internal states | 14496 decoder cases, 6492 encoder samples in Icarus | No complete four-state hierarchy equivalence |

B/C differ from the prototype for 12564 tested unknown-index routing cases. A/A2
helper functions showed no differences in this unit simulation. This is a separate
simulation-semantic concern; binary unused-code fallback matches. It is not evidence
of a security vulnerability or a normal-operation failure.

Verilator builds retain nonfatal compile warnings with -Wno-fatal; this is not full-project lint.

The pinned block DV document primarily uses FPV and marks a dedicated UVM bench TODO.
The existing chip pad-control attributes sequence already has sparse-mask CSR helpers.
Candidate files add a callable exhaustive CSR/readback/locking method, sampled coverage,
index bounds, per-legal-value covers and a testplan fragment. They are NOT installed or
executed in official UVM/FPV. A test entry, reset isolation, scoreboard/RAL predictor
ordering review and porting to the current split hierarchy remain necessary. Illegal-write
covers must be omitted where all field encodings are legal. Coordinate with #32690.

The pinned prim_assert.sv uses dummy macros under VERILATOR, regardless of --assert.
The independent monitor uses direct SystemVerilog assertions and --assert; generated C++
retention and an intentionally failing runtime control validate that it is enabled.
Status: optimized: PASS, A: PASS, A2: PASS, B: PASS, C: PASS.

The first generated-alias monitor failed immediately after reset. A two-state constant
microtest reproduced the issue; explicitly unrolled references pass. A subsequent unrolled check exposed missing padding in the verification legal mask for INSEL write value 63. Production and official FPV already pad masks; the independent checker now follows that convention. Keep the failed
monitor and waveform as tool/setup evidence, not an RTL failure. Corrected monitor runs
are recorded separately. Official macro assertions are still not claimed executed.

Official UVM is BLOCKED: Xcelium and VCS are unavailable. Full Pinmux formal
and security equivalence are not established. An interrupted full-block proof has no
usable result (INCONCLUSIVE). Physical timing, technology-specific primitive preservation,
CDC/RDC sign-off and reliable total dynamic power remain unverified. These experiments
are not production-ready or approved upstream implementations.
