# Complete numerical comparison

All numbers are alternative-flow model measurements/analyses, not physical sign-off.
Area-only and timing-driven mappings are separate, identically applied flows.

## Area-only mapping

| Design | Selector FF | Total FF | Cells | Area um^2 | Sequential area | Combinational area | Depth | Worst setup slack ns | Worst hold slack ns |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 1063 | 2981 | 13497 | 29147.748 | 15858.92 | 13288.828 | 13 | -2.93453 | -0.41427 |
| Prototype | 400 | 2318 | 12595 | 24673.362 | 12331.76 | 12341.602 | 14 | -18.60102 | -0.41427 |
| A | 400 | 2318 | 12524 | 24630.27 | 12331.76 | 12298.51 | 13 | -4.54874 | -0.41427 |
| A2 | 400 | 2318 | 12432 | 24594.36 | 12331.76 | 12262.6 | 14 | -16.74014 | -0.41427 |
| B | 400 | 2318 | 12777 | 24846.794 | 12331.76 | 12515.034 | 13 | -11.75329 | -0.41427 |
| C | 400 | 2318 | 12520 | 24680.81 | 12331.76 | 12349.05 | 15 | -13.57079 | -0.41427 |

| Design | R2R arrival ns | I2R arrival ns | R2O arrival ns | I2O arrival ns | Encoder input arrival ns | CSR capture arrival ns | Selector route arrival ns | Data route arrival ns |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 7.33623 | 10.37048 | 0.55692 | 2.87333 | 8.47662 | 0.48578 | 0.46515 | 1.29986 |
| Prototype | 22.57513 | 26.05064 | 0.64704 | 2.94793 | 24.13751 | 0.66756 | 0.64704 | 1.26378 |
| A | 4.83904 | 12.01861 | 0.60276 | 2.93715 | 11.86348 | 0.80043 | 0.59521 | 1.25583 |
| A2 | 16.94082 | 24.19519 | 0.61063 | 2.94714 | 23.48711 | 0.68365 | 0.59202 | 1.2483 |
| B | 15.63494 | 19.20968 | 0.64924 | 2.86599 | 17.05694 | 0.69445 | 0.42733 | 1.25324 |
| C | 17.90543 | 21.02575 | 0.56327 | 2.78584 | 18.322 | 0.66878 | 0.40572 | 1.2862 |

| Design | Library leakage proxy uW | Sequential leakage proxy | Combinational leakage proxy | Clock-pin C*V^2*f proxy uW | Total dynamic power |
|---|---:|---:|---:|---:|---|
| Original | 542.929187 | 256.066450 | 286.862736 | 439.442435 | UNAVAILABLE |
| Prototype | 470.914562 | 198.961882 | 271.952680 | 341.561393 | UNAVAILABLE |
| A | 469.987021 | 198.961882 | 271.025139 | 341.561393 | UNAVAILABLE |
| A2 | 469.434680 | 198.961882 | 270.472798 | 341.561393 | UNAVAILABLE |
| B | 473.875247 | 198.961882 | 274.913365 | 341.561393 | UNAVAILABLE |
| C | 470.686755 | 198.961882 | 271.724873 | 341.561393 | UNAVAILABLE |

## Timing-driven ABC mapping

| Design | Selector FF | Total FF | Cells | Area um^2 | Sequential area | Combinational area | Depth | Worst setup slack ns | Worst hold slack ns |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 1063 | 2981 | 14420 | 29884.302 | 15858.92 | 14025.382 | 21 | 4.8659 | -0.41427 |
| Prototype | 400 | 2318 | 13379 | 25298.994 | 12331.76 | 12967.234 | 20 | 4.98485 | -0.41427 |
| A | 400 | 2318 | 13332 | 25275.054 | 12331.76 | 12943.294 | 20 | 4.92846 | -0.41427 |
| A2 | 400 | 2318 | 13216 | 25219.992 | 12331.76 | 12888.232 | 22 | 4.98555 | -0.41427 |
| B | 400 | 2318 | 13701 | 25584.146 | 12331.76 | 13252.386 | 21 | 4.91834 | -0.41427 |
| C | 400 | 2318 | 13454 | 25426.142 | 12331.76 | 13094.382 | 22 | 4.94756 | -0.41427 |

| Design | R2R arrival ns | I2R arrival ns | R2O arrival ns | I2O arrival ns | Encoder input arrival ns | CSR capture arrival ns | Selector route arrival ns | Data route arrival ns |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 0.96496 | 2.13259 | 0.55692 | 1.6341 | 1.91785 | 0.50174 | 0.48887 | 1.31198 |
| Prototype | 0.97672 | 2.19526 | 0.64704 | 1.51515 | 1.98271 | 0.65891 | 0.64704 | 1.28953 |
| A | 0.98265 | 2.16779 | 0.60276 | 1.57154 | 1.89993 | 0.79894 | 0.59521 | 1.26859 |
| A2 | 0.89263 | 2.15738 | 0.61063 | 1.51445 | 1.91712 | 0.67388 | 0.59202 | 1.253 |
| B | 0.98012 | 2.17629 | 0.64924 | 1.58166 | 1.96676 | 0.71579 | 0.45055 | 1.2519 |
| C | 1.07267 | 2.17754 | 0.50167 | 1.55244 | 1.92057 | 0.68266 | 0.42923 | 1.28614 |

| Design | Library leakage proxy uW | Sequential leakage proxy | Combinational leakage proxy | Clock-pin C*V^2*f proxy uW | Total dynamic power |
|---|---:|---:|---:|---:|---|
| Original | 560.416254 | 256.066450 | 304.349804 | 439.442435 | UNAVAILABLE |
| Prototype | 486.198748 | 198.961882 | 287.236867 | 341.561393 | UNAVAILABLE |
| A | 485.724381 | 198.961882 | 286.762499 | 341.561393 | UNAVAILABLE |
| A2 | 484.759763 | 198.961882 | 285.797882 | 341.561393 | UNAVAILABLE |
| B | 492.283478 | 198.961882 | 293.321597 | 341.561393 | UNAVAILABLE |
| C | 489.125333 | 198.961882 | 290.163452 | 341.561393 | UNAVAILABLE |

## Interpretation

Timing uses ideal asynchronous core/AON 8ns clocks, 0.5ns uncertainty, 0.1ns slew,
1ns I/O budgets and 5fF loads at TT25C/1.1V. Arrivals include the input budget on
input-starting paths. R2R includes clock-to-Q. No product Fmax, wire RC, CTS or
physical hold closure is established. Unbuffered overloaded paths exceed library
load limits; their delay estimates are not credible physical predictions.

Leakage sums are library cell-mix proxies; clock-pin C*V^2*f is not total/internal
power. Both clocks are assumed to run at 125MHz for this proxy only. Actual power
requires validated activity annotation, internal tables, loads and physical context.
Generic primitive boundaries are not preserved as in a production technology flow.
See CSV/JSON for all metrics, area deltas, matched workload counts and verification status.
