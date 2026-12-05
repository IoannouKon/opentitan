# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
from common import *
import sys

for label in sys.argv[1:] or ["baseline", "optimized", "A", "B", "C"]:
    source = (
        P / "synthesis" / label
        if label in ["baseline", "optimized"]
        else A / "variants" / label / "synthesis"
    )
    d = A / "buffered" / label
    d.mkdir(parents=True, exist_ok=True)
    (d / "abc.constr").write_text("set_driving_cell BUF_X1\nset_load 5.0\n")
    ys = f"""read_json {source}/generic.json
dfflibmap -liberty {LIB}
abc -exe {N}/bin/yosys-abc -liberty {LIB} -constr abc.constr -D 8000
clean
check -assert
tee -o stat.json stat -json -liberty {LIB}
write_json mapped.json
"""
    (d / "map.ys").write_text(ys)
    r = run("buffered-" + label, [N / "bin/yosys", "-s", "map.ys"], d, timeout=300)
    (d / "result.json").write_text(json.dumps(r, indent=2))
