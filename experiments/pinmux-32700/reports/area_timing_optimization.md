# Area and timing characterization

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

These are measured native Yosys/ABC–Nangate45 alternative-flow results. The exact original
ASIC tool/library/corner/constraints and GE normalization are unavailable. Do not convert
to the original kGE claim or call this exact original-flow reproduction.

Area-only mapping is the original experiment. A separate ABC mapping uses identical generic
netlists, BUF_X1 drive/5fF load and an 8000ps target with buffering/sizing. OpenSTA 2.0.17
uses TT25C/1.1V Nangate45, ideal asynchronous core and AON 8ns clocks, 0.5ns uncertainty,
0.1ns slew, 1ns I/O budgets and 5fF outputs. Resets and inter-domain paths are false-pathed.
No placement, wire RC, CTS, real-pad loads, hold repair or production constraints are included.
Arrivals include input budgets where applicable. The worst-slack-path data-delay estimate removes the 1ns budget on input-starting paths; it is not the maximum delay of every cone. No product Fmax is inferred.

The original prototype's area-only critical path includes NOR4_X1 with 685 loads and an
extrapolated 17.77218ns arc, ending in wakeup control rather than the selector path. Its
estimated load is about 100 times the cell's listed limit. Such unbuffered delay numbers
cannot support a physical RTL timing conclusion. Equal constrained mapping removes this
whole-block penalty; the increased logic depth alone did not establish worse timing.
Path-specific write-data, CSR response capture, selector routing and arbitrary-data routing
reports are retained separately. Direct selector-to-external-TL paths are absent because
response registers intervene; unavailable is not zero delay.

A2 is best by measured area in both flows, with only two changed statements per package.
Its timing-driven area is 79.002um^2 (0.312%) below the prototype; selector routing is
55.02ps shorter while CSR capture is 14.97ps longer. The worst-slack change is only 0.70ps.
This is a small, single-flow gain, requiring additional libraries/corners before advocating
RTL churn. B/C improve routing more but increase buffered area and add X/Z-semantic and
integration complexity. Keep every variant and failed experiment in the comparison.

All mapped designs retain negative hold slack under this preliminary model. Slew/load
violations remain on some variants, even with buffering. Setup-positive results are not
closure. Old OpenSTA lacks a max-capacitance reporting API; the explicit netlist/library
load calculation is an analytical diagnostic, not extracted/sign-off capacitance.

The functional flow flattens generic primitives: 77 identified prim_buf pairs alias to wires
in both original netlists. Public official GTECH constraints protect primitive boundaries.
No source security logic was weakened, but this generic mapping does not validate physical
hardening. Adding timing buffers does not certify restoration of protected anchor placement.
Technology mappings and preservation constraints are prerequisites for production ASIC PPA
and security implementation sign-off.

Complete per-design/per-flow tables: [numerical_comparison.md](numerical_comparison.md).
Machine-readable CSV/JSON include activity counts, power proxies and explicit unavailable metrics.
