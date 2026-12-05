# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
import pathlib, os, json, sys

# Dependencies are installed in the caller-selected Python environment.
import yaml
from safe_run import run_stage

R = pathlib.Path(__file__).resolve().parents[1]
T = pathlib.Path(
    os.environ.get(
        "PINMUX_TOOLS", str(pathlib.Path(__file__).resolve().parents[1] / "toolchain")
    )
)
N = T / "native/usr"
L = T / "NangateOpenCellLibrary_typical.lib"
E = dict(
    os.environ,
    LD_LIBRARY_PATH=str(N / "lib/x86_64-linux-gnu"),
    YOSYS_DATDIR=str(N / "share/yosys"),
    GHCRTS="-N1 -M1G -A16m",
)


def run(n, args, d, out=None):
    return run_stage(
        n,
        args,
        d,
        R / "logs" / (n + ".log"),
        env=E,
        output=out,
        timeout=600,
        address_limit_mb=0 if "sv2v" in str(args[0]) else 2048,
    )


def mapping(d, top):
    commands = f"""read_liberty -lib {L}
read_verilog {top}.v
hierarchy -check -top {top}
synth -top {top} -flatten -noabc -nofsm
write_json generic.json
dfflibmap -liberty {L}
abc -exe {N}/bin/yosys-abc -liberty {L}
clean
check -assert
tee -o stat.json stat -json -liberty {L}
write_json mapped.json
"""
    (d / "synth.ys").write_text(commands)
    return run(d.name + "-map", [str(N / "bin/yosys"), "-s", "synth.ys"], d)


# Toolchain sanity circuit is illustrative, not the production selector or full Pinmux.
d = R / "synthesis/smoke"
d.mkdir(exist_ok=True)
(d / "smoke.v").write_text(
    "module smoke(input clk,rst_n,we,input [5:0] d,output [5:0] q); reg [1:0] idx; always @(posedge clk or negedge rst_n) if(!rst_n) idx<=0; else if(we) case(d) 0:idx<=0; 1:idx<=1; 42:idx<=2; endcase assign q=idx==2?42:idx==1?1:0; endmodule\n"
)
r = mapping(d, "smoke")
print("smoke", r["exit"], flush=True)
if r["exit"] != 0:
    sys.exit(1)
for label in ["baseline", "optimized"]:
    d = R / "synthesis" / label
    integration = d / "integration"
    edam = yaml.safe_load(next(integration.glob("*.eda.yml")).read_text())
    sources = [
        str((integration / f["name"]).resolve())
        for f in edam["files"]
        if f.get("file_type") in ["systemVerilogSource", "verilogSource"]
        and not f.get("is_include_file")
    ]
    includes = sorted(
        set(
            str((integration / f["name"]).resolve().parent)
            for f in edam["files"]
            if f.get("is_include_file")
        )
    )
    (d / "files.json").write_text(
        json.dumps({"sources": sources, "includes": includes}, indent=2)
    )
    args = [
        str(T / "sv2v/sv2v-Linux/sv2v"),
        "--top=pinmux",
        "-DSYNTHESIS",
        *["-I" + i for i in includes],
        *sources,
    ]
    r = run(label + "-sv2v", args, d, d / "pinmux.v")
    print(label, "frontend", r["exit"], flush=True)
    results = {"frontend": r}
    if r["exit"] == 0:
        results["mapping"] = mapping(d, "pinmux")
        print(label, "mapping", results["mapping"]["exit"], flush=True)
    (d / "results.json").write_text(json.dumps(results, indent=2))
