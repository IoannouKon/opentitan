# Power proxies and switching activity

Reliable total/internal dynamic power is NOT RUN. The available older OpenSTA APIs were
not connected to a validated mapped-netlist activity annotation flow. Default activity
is not presented as workload measurement. No proportional power claim follows from FF count.

Nangate45 scalar leakage sums for area-only mappings are 542.929187uW original and
470.914562uW prototype at the stated TT25C/1.1V model. These are library cell-mix proxies,
not state-conditioned silicon measurements. Clock-pin C*V^2*f proxies at 125MHz for both
ideal domains are 439.442uW original and 341.561uW compact. They exclude cell internal
power, clocks/CTS/gating, wire capacitance, pads and all other switching.

The matched legal-only RTL workload has static (128 cycles), routing (128), legal writes
(512 clocks/256 writes) and reset (138 clocks) phases. Static/routing selector-state toggles
are zero. Frequent-write storage toggles are 567 original versus 292 compact; effective
selection toggles remain 567. Reset storage toggles are 336 versus 167, with effective
selection toggles 336 in both. These settled RTL bit transitions exclude physical glitches.
Input waveform hashes and clock counts must agree before comparisons are accepted.
The VCD alias parser originally lost baseline storage/effective aliases; its old result
was invalidated, corrected and checked against the baseline alias identity. It is excluded.

Requirements for credible power: validated gate-level VCD/SAIF annotation, realistic domain
frequencies/workloads, pin loads, internal-power tables and ideally extracted interconnect.
The raw legal-workload VCDs remain local; the activity parser and measured summaries are public.

Complete per-design/per-flow tables: [numerical_comparison.md](numerical_comparison.md).
Machine-readable CSV/JSON include activity counts, power proxies and explicit unavailable metrics.

The complete comparison includes all six designs in both mapping flows, with separate sequential and combinational leakage sums. These are model proxies, not measured silicon power.
