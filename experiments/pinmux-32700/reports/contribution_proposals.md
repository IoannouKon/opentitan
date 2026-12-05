# Contribution proposals and draft maintainer comment (not posted)

| Contribution | Engineering value | Readiness / dependencies |
|---|---|---|
| Generated register documentation refresh | Corrects ignore/retain semantics in prototype docs | Concrete candidate patch; coordinate with Michael Gautschi and split-IP regeneration |
| CSR/readback/REGWEN regression | Prevents incorrect RAL prediction and write-protection regressions | Callable chip helper and standalone full-hierarchy evidence; official UVM BLOCKED |
| Index bounds and per-encoding cover goals | Catches invalid internal representation and missing legal cases | Open-source component induction plus candidate official bind; coordinate #32690 |
| Reproducible characterization kit | Replaces unsupported area/timing claims with pinned, auditable comparisons | Public experimental scripts/results; external clean-machine replay pending |
| A2 conditional OR lookup | Small measured area gain with minimal source change | Local functional/formal/lint evidence; more libraries and current split-IP port needed |
| B/C routing experiments | Explores route latency versus duplicate decode cost | Generated-only and X/Z differences; not recommended as first integration step |
| Functional protection coverage | Adds retained-lock, integrity, reset and retention tests | Directed scoped evidence; not security sign-off |

## Draft — not posted

Thanks to Michael Gautschi for the compact-selector prototype. On its direct-parent
baseline I independently reproduced 1063 to 400 selector FFs, 2981 to 2318 total FFs,
and a 15.35% mapped-area reduction in a separate Yosys/ABC–Nangate45 flow. I also prepared
348 component induction obligations with active-assertion/negative-control checks and
full Pinmux directed/random CSR/routing tests; alternative RTL branches each pass 36562
counted functional checks. These are not official UVM coverage or full-block equivalence.

A small conditional-OR lookup experiment saves another 79.002um^2 (0.312%) in the
measured buffered mapping, with mixed path-level timing effects and no physical sign-off.
The strongest near-term contributions appear to be CSR/RAL coverage, internal-index
properties, and refreshing generated illegal-write documentation. I would coordinate
these with the prototype author, #32811 and #32690 rather than duplicate the split-IP work.
Which verification contribution and unused-index/readback contract would be most useful?

This draft is not published. AI assistance was used for experiments and documentation;
personal code review and the project's disclosure/CLA requirements apply before submission.
