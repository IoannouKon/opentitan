# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os

# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0
"""Bounded-resource prototype-to-A2 equivalence attempt; never interpret timeout as PASS."""
from common import *

d = A / "formal/block-equivalence-A2-sampled"
d.mkdir(exist_ok=True)
s = f"""read_json {P}/synthesis/optimized/generic.json
delete t:$scopeinfo
async2sync
dffunmap
rename pinmux gold
design -stash gold_design
read_json {A}/variants/A2/synthesis/generic.json
delete t:$scopeinfo
async2sync
dffunmap
rename pinmux gate
design -stash gate_design
design -copy-from gold_design -as gold gold
design -copy-from gate_design -as gate gate
equiv_make gold gate equiv
hierarchy -top equiv
equiv_struct
equiv_simple -seq 2
equiv_induct -seq 4
equiv_status -assert
"""
(d / "prove.ys").write_text(s)
r = run("block-equiv-A2-sampled", [N / "bin/yosys", "-s", "prove.ys"], d, timeout=600)
log = (A / "logs/block-equiv-A2-sampled.log").read_text()
status = (
    "PASS"
    if r["exit"] == 0 and "Equivalence successfully proven" in log
    else "INCONCLUSIVE"
)
(d / "result.json").write_text(
    json.dumps(
        {
            "status": status,
            "exit": r["exit"],
            "scope": "Prototype versus A2 full flattened generic Pinmux netlists, identical RTL state representation; async2sync normalized sampled-reset model; not arbitrary asynchronous/subcycle behavior; not original/prototype equivalence, physical security equivalence or CDC verification. Unproven cells/tool limits count INCONCLUSIVE.",
            "seconds": r.get("seconds"),
        },
        indent=2,
    )
)
print(status, flush=True)
