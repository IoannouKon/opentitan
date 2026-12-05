# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
import os, json, pathlib, hashlib, time
from safe_run import run_stage

P = pathlib.Path(__file__).resolve().parents[2]
A = P / "advanced"
T = pathlib.Path(
    os.environ.get(
        "PINMUX_TOOLS", str(pathlib.Path(__file__).resolve().parents[2] / "toolchain")
    )
)
N = T / "native/usr"
LIB = T / "NangateOpenCellLibrary_typical.lib"
SV2V = T / "sv2v/sv2v-Linux/sv2v"
V = T / "verilator-5.048/bin/verilator"
ENV = dict(
    os.environ,
    PYTHONPATH=str(A / "deps"),
    PYTHONDONTWRITEBYTECODE="1",
    TCL_LIBRARY=str(N / "share/tcltk/tcl8.6"),
    LD_LIBRARY_PATH=str(N / "lib/x86_64-linux-gnu"),
    YOSYS_DATDIR=str(N / "share/yosys"),
    GHCRTS="-N1 -M1G -A16m",
    VERILATOR_ROOT=str(V.parent.parent),
)


def run(name, args, cwd, output=None, timeout=600):
    c = A / "scripts/checkpoints" / (name + ".json")
    if c.exists():
        old = json.loads(c.read_text())
        if old.get("exit") == 0:
            assert old["args"] == list(map(str, args)), (
                name + " changed command requires new stage name"
            )
            print("reuse", name, flush=True)
            return old
        raise RuntimeError(
            "Existing failed/incomplete stage preserved; use a new stage name: " + name
        )
    r = run_stage(
        name,
        list(map(str, args)),
        cwd,
        A / "logs" / (name + ".log"),
        env=ENV,
        output=output,
        timeout=timeout,
        address_limit_mb=0 if pathlib.Path(args[0]) == SV2V else 2048,
    )
    print(name, r["exit"], r.get("reason"), flush=True)
    return r
