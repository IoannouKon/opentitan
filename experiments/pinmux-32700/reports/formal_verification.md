# Formal proof scope and quality

PASS: 340 active-assertion temporal-induction obligations (334 actual Earl Grey
selector cases plus six synthetic cases), and eight cross-top obligations for the four
unique Darjeeling/English Breakfast configurations. Each selector has an arbitrary-write
contract and a separate legal-operation equivalence proof. Yosys SAT uses bounded base
cases and temporal induction, with explicit timeout and an eight-step induction limit;
PASS requires the induction-success message and imported assertions. These are unbounded
component proofs under the documented model, not just bounded simulation.

The actual production helper functions and clocked index block are extracted. Initial
sampled reset is assumed; later sampled reset, writes, values, routing data and sticky-lock
requests are otherwise arbitrary. Legal equivalence constrains only effective writes to
legal masks. Illegal-write behavior intentionally differs from original full-width storage.
The contract proves legal encode/decode, effective readback/routing, illegal/no-write hold,
reset defaults, index validity and locked hold. The sticky-lock interface is an abstraction;
real register/TL-UL gating is exercised separately in simulation. async2sync abstracts reset
sampling and does not prove subcycle reset/glitch behavior or physical corruption response.

Exhaustive combinational SAT miters compare A/C lookup and B/C direct routing for every
Earl Grey mask, arbitrary routing data and all binary compact indices (including unused
codes). A separate A2 miter passes. Four dense cross-top configurations are also compared
against A helper logic. The changed clocked state block remains identical. These facts
support composition at the selector boundary, not a complete hierarchy/security proof.

The first 340 apparent passes were invalid: the default sv2v frontend stripped assertions
and assumptions. A bad-decoder mutation exposed the problem. Those results are excluded.
The corrected frontend uses --exclude=Assert, checks assertions survive conversion and
checks they are imported into SAT. The deliberately broken decoder FAILS a four-cycle BMC
as expected and emits a counterexample; a legal write changing reset value 15 to 0 then
locking has a reachable witness. These controls PASS. An initial $check-cell import error
was resolved with chformal -lower; only diagnostic $print cells are removed.

Full-block equivalence: INCONCLUSIVE. The interrupted attempt did not produce a verdict;
its script/output were incomplete after WSL interruption. No proof is inferred from silence,
a process exit, a timeout or partial tool output. Full Pinmux security equivalence is NOT RUN.

All generated property assumptions and reproduction commands are in formal.py,
compositional.py and negative_controls.py. Representative harnesses are supplied with the
kit; full counterexamples and raw proof logs remain local. The component proof accepts only
reachable binary indices; all unused binary encodings have a separate combinational fallback
check. The intended policy for corrupted/X/Z states remains a maintainer decision.


The direct whole-block Yosys attempt stopped with “No SAT model available for async FF
cell ... ($_DFF_PN0_)”. A subsequent async2sync-normalized attempt progressed through
internal matching/proof points but was interrupted without a completed verdict. Those
partial proof points do not establish output equivalence. Future work needs a carefully
partitioned, clock-aware miter and explicit treatment of undriven/unused proof points.
Repeated long whole-block runs were deferred after the interruption; guards were not relaxed.
