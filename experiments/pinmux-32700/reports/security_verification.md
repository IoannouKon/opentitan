# Security-related functional requirements traceability

This work checks preservation of specified public behavior. It makes no vulnerability,
physical fault-resilience or complete security-equivalence claim.

| Requirement | Affected interface | Evidence | Gap |
|---|---|---|---|
| REGWEN rw0c protection | Compact block consumes gated QE | Actual CSR lock/reopen/write attempts; abstract lock induction | Official register/scoreboard proof |
| Legal sparse connectivity | Encode/decode and routed index | All configured masks, one-hot routing, arbitrary-data component proof | Final TAP/partition/follower modes |
| Reset defaults | Encoded state | All Earl Grey defaults legal; temporal proof; actual reset | Physical reset/RDC |
| BUS.INTEGRITY | Register interface unchanged | Rejected malformed command while unlocked, then valid write accepted | Exhaustive protocol fault matrix |
| Retention priority | Final output mux unchanged | Four modes and update/release checks | Full sleep/wakeup/AON regression |
| Lifecycle/debug qualification | Control logic untouched | 45 non-Off clear/escalate/bypass encodings with positive antecedents | Complete TAP/JTAG/DFT/CDC and physical timing |
| Independent reset retention | Specified reset ports | Selector lock retained across rst_sys_ni; debug retained across rst_ni-only | Chip reset-tree integration |
| Unused internal indices | Different state representation | Binary fallback comparison; reachable index-bound proof | Maintainer fault/X/Z policy |
| Physical primitive preservation | Alternative synthesis mapping | Generic flow limitation explicitly audited | Production technology constraints/sign-off |

Official sources are the public register HJSON, Pinmux programming/theory documents,
FPV checker and countermeasure list in the pinned source tree. No lifecycle controls,
REGWEN ownership, integrity equations, hardened decoders or retention priorities are removed.
Candidate index bounds expose invalid representation independently of decoded software values.
No new recovery or fault policy is introduced without a maintainer decision.

Independent direct-assertion simulation: optimized: PASS, A: PASS, A2: PASS, B: PASS, C: PASS.
Official UVM is BLOCKED: Xcelium and VCS are unavailable. Full Pinmux formal
and security equivalence are not established. An interrupted full-block proof has no
usable result (INCONCLUSIVE). Physical timing, technology-specific primitive preservation,
CDC/RDC sign-off and reliable total dynamic power remain unverified. These experiments
are not production-ready or approved upstream implementations.
