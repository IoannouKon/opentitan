# RTL integration and attribution review

Sources: original `b0ab9e95ffd20a2affdefee4f257d8c516879b81`, Michael Gautschi's
prototype `c37018721cb5991a8984f42d19fd0d1916f0035d` (direct child).
The prototype's author and original commit are retained. All results are independent
alternative-flow research, not reproduction of the original proprietary ASIC environment.

```mermaid
flowchart LR
  TL["TL-UL + REGWEN-gated QE"] --> Legal["Padded legal mask"]
  Legal --> Enc["Encode legal value"] --> Q["Compact index register"]
  Q --> Dec["Decode external selector"] --> CSR["CSR readback"]
  Dec --> Normal["Decoded routing: prototype/A/A2"]
  Q --> Direct["Direct legal-choice routing: B/C"]
```

The original design stores the full external selector directly and routes/readbacks
from that register. A/A2 only alter helper expression structure; B/C change the
combinational route while keeping decoded CSR readback and all existing control priorities.

A replaces conditional overwrite with parallel OR terms. A2 retains the original if
structure and changes only the two assignments to |=. Both update the template and all
three generated package copies. B directly indexes the vector of legal choices and retains
CSR decode and the original decoded-zero fallback. C combines A and B. B/C have generated-only
Earl Grey routing changes; they are not production template integrations. No extra registers,
pipeline stages, access-control ownership or lifecycle-control equations are changed.

Regeneration with pinned generator dependencies reproduced RTL/HJSON for Earl Grey,
Darjeeling and English Breakfast. After documented CMDGEN steps, interfaces documentation
matches, but generated register descriptions remain stale in the prototype. The separate
candidate generated_docs.patch updates illegal-write descriptions from zero/high-Z to
ignore/retain. This is a concrete contribution to coordinate with the original author.

The hwext storage/readback change means automatic RAL prediction must not blindly predict
illegal write data. CSR field widths/offsets remain unchanged (695 offsets audited in the
original reproduction). Reset values must be legal; minimum one-bit index declarations
avoid zero widths. Constant/single-choice synthesis may fold away storage. Dense configurations provide no analytical storage reduction: Darjeeling 52 to 52 selector bits; English Breakfast 510 to 510. No full PPA for those tops is claimed. Wider/dense top
masks were checked at helper level, not complete cross-top implementation simulation.

Latest integration review: split shell #32794 was merged at
64ee50f2aafe558320576a19e4a4fe5ce25127cc. PRs #32811 (partition/followers) and
#32690 (FPV architecture) remain open at the 2026-12-04 recheck. The inspected master
was e8753fa8269f9b37fb0986a424bee8a2c7f52710. Current primary RTL still needs a
purposeful compact-storage port. Coordinate before implementation; do not blindly cherry-pick.

PASS: pinned Verible lint, modified-line formatting, and git diff --check for all four RTL
variants. B/C received whitespace-only alignment corrections; non-whitespace content is
identical to measured RTL. New DV files and added method lines lint clean. The copied
whole chip class retains a pre-existing 101-character line at line 289; whole-file lint
therefore FAILS unchanged. No unrelated source is reformatted to hide that diagnostic.

OpenTitan's contributing guidance requires scoped, atomic commits, Apache licensing,
a per-commit Signed-off-by and coordination for larger design changes. The new commits use
k.ioannou <132226067+IoannouKon@users.noreply.github.com>; original prototype authorship is
retained. A sign-off does not establish organisational collaborator eligibility; that remains
a personal/project-admin check before any upstream submission. No PR was opened.

Physical primitive-preservation limitations are documented in area_timing_optimization.md;
Boolean simulation does not establish preserved implementation hardening.
