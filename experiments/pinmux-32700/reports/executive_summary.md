# Executive summary

Sources: original `b0ab9e95ffd20a2affdefee4f257d8c516879b81`, Michael Gautschi's
prototype `c37018721cb5991a8984f42d19fd0d1916f0035d` (direct child).
The prototype's author and original commit are retained. All results are independent
alternative-flow research, not reproduction of the original proprietary ASIC environment.

| Metric | Original | Prototype | A | A2 | B | C |
|---|---:|---:|---:|---:|---:|---:|
| Selector FFs | 1063 | 400 | 400 | 400 | 400 | 400 |
| Total FFs | 2981 | 2318 | 2318 | 2318 | 2318 | 2318 |
| Area-only area um^2 | 29147.748 | 24673.362 | 24630.27 | 24594.36 | 24846.794 | 24680.81 |
| Area-only logic depth | 13 | 14 | 13 | 14 | 13 | 15 |
| Timing-driven area um^2 | 29884.302 | 25298.994 | 25275.054 | 25219.992 | 25584.146 | 25426.142 |
| Timing-driven setup slack at 8ns (ns) | 4.8659 | 4.98485 | 4.92846 | 4.98555 | 4.91834 | 4.94756 |
| Timing-driven selector routing arrival (ns) | 0.48887 | 0.64704 | 0.59521 | 0.59202 | 0.45055 | 0.42923 |
| Timing-driven CSR capture arrival (ns) | 0.50174 | 0.65891 | 0.79894 | 0.67388 | 0.71579 | 0.68266 |
| Area-only reduction vs original (%) | 0.0000 | 15.3507 | 15.4985 | 15.6217 | 14.7557 | 15.3252 |
| Timing-driven logic depth | 21 | 20 | 20 | 22 | 21 | 22 |
| Timing-driven worst-slack path data delay estimate (ns) | 0.6341 | 0.51515 | 0.57154 | 0.51445 | 0.58166 | 0.55244 |
| Timing-driven R2R arrival (ns) | 0.96496 | 0.97672 | 0.98265 | 0.89263 | 0.98012 | 1.07267 |
| Total workload power | UNAVAILABLE | UNAVAILABLE | UNAVAILABLE | UNAVAILABLE | UNAVAILABLE | UNAVAILABLE |
| Functional regression | PASS (29184 and 7378 separate runs) | PASS (29184 and 7378 separate runs) | PASS (36562 checks) | PASS (36562 checks) | PASS (36562 checks) | PASS (36562 checks) |
| Component formal | PASS, stated scope | PASS, stated scope | PASS, stated scope | PASS, stated scope | PASS, stated scope | PASS, stated scope |
| Protection verification | Directed only; no sign-off | Directed only; no sign-off | Directed only; no sign-off | Directed only; no sign-off | Directed only; no sign-off | Directed only; no sign-off |
| Official UVM | BLOCKED | BLOCKED | BLOCKED | BLOCKED | BLOCKED | BLOCKED |

The original storage and area results are independently confirmed: 1063 to 400 selector
FFs, 2981 to 2318 total FFs, and 29147.748 to 24673.362 um^2 area-only mapping (15.35%).

A2 is the preferred additional RTL review candidate in this limited library/flow:
two changed accumulator assignments per package/template, with 79.002 um^2 less
area in each mapping flow: 0.320% area-only and 0.312% timing-driven, relative to
the prototype in the corresponding flow. In timing-driven mapping,
selector routing improves from 0.64704 to 0.59202 ns while CSR capture changes from
0.65891 to 0.67388 ns. Worst setup slack differs by just 0.00070 ns; this tiny difference
is not meaningful production timing evidence. Do not equate greater logic depth with
worse timing. Keep the prototype as the integration baseline; the additional gain is small.

PASS: 348 prototype selector induction obligations, exhaustive variant combinational
miters, inherited and extended full-hierarchy directed regressions, negative control,
reachable write/lock witness and modified-RTL lint/format checks. A/B/C/A2 each have
36562 counted functional checks, plus directed retention/error/debug qualifiers.
Independent full-hierarchy assertion status: optimized: PASS, A: PASS, A2: PASS, B: PASS, C: PASS.

Official UVM is BLOCKED: Xcelium and VCS are unavailable. Full Pinmux formal
and security equivalence are not established. An interrupted full-block proof has no
usable result (INCONCLUSIVE). Physical timing, technology-specific primitive preservation,
CDC/RDC sign-off and reliable total dynamic power remain unverified. These experiments
are not production-ready or approved upstream implementations.

Published branches are on the personal fork only. No PR or issue comment was created.
See contribution_proposals.md for the most useful verification/documentation contributions.

Complete per-design/per-flow tables: [numerical_comparison.md](numerical_comparison.md).
Machine-readable CSV/JSON include activity counts, power proxies and explicit unavailable metrics.
