# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os

# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0
from common import *
import csv, re

old = (
    P / "worktrees/optimized/hw/top_earlgrey/ip_autogen/pinmux/rtl/pinmux_pkg.sv"
).read_text()
one = (
    A / "variants/A/worktree/hw/top_earlgrey/ip_autogen/pinmux/rtl/pinmux_pkg.sv"
).read_text()
two = (
    A / "variants/A2/worktree/hw/top_earlgrey/ip_autogen/pinmux/rtl/pinmux_pkg.sv"
).read_text()


def extract(text, suffix):
    s = text[
        text.index("  function automatic int unsigned sel_idx_width") : text.index(
            "  // Reset values of the MIO_PAD_ATTR"
        )
    ]
    for name in ["sel_idx_width", "sel_encode", "sel_decode"]:
        s = s.replace(name, name + suffix)
    return s


rows = list(csv.DictReader((P / "results/selector_storage.csv").open()))
cases = [
    dict(
        mask=int(r["mask_hex"], 16),
        w=int(r["original_width"]),
        cw=int(r["compact_width"]),
    )
    for r in rows
]
for c in json.loads((A / "results/cross-top-configurations.json").read_text()):
    cases.append(
        dict(
            mask=c["mask"],
            w=c["width"],
            cw=max(1, (c["mask"].bit_count() - 1).bit_length()),
        )
    )
d = A / "verification/four-state"
d.mkdir(exist_ok=True)
s = (
    "module four_state_tb; localparam SelMaskWidth=128;\n"
    + extract(old, "_old")
    + extract(one, "_a")
    + extract(two, "_a2")
    + f"logic[127:0] masks[0:{len(cases)-1}];int widths[0:{len(cases)-1}],cwidths[0:{len(cases)-1}];\n"
)
s += """logic[127:0] mask, compact_data, data; logic[31:0] idx,value,old_dec,a_dec,a2_dec,old_enc,a_enc,a2_enc; logic old_route,b_route;int choices,rank;
integer decoder_cases=0,encoder_cases=0,a_decoder_diffs=0,a_encoder_diffs=0,b_route_diffs=0;
initial begin
"""
for i, c in enumerate(cases):
    s += f'masks[{i}]=128\'h{c["mask"]:x}; widths[{i}]={c["w"]};cwidths[{i}]={c["cw"]};\n'
s += f"""for(int k=0;k<{len(cases)};k++) begin
 mask=masks[k];choices=$countones(mask);data=128'hfedcba9876543210a55a55aa12ab34cd;data[0]=0;data[1]=1;compact_data=0;rank=0;
 for(int bitnum=0;bitnum<128;bitnum++)if(mask[bitnum])begin compact_data[rank]=data[bitnum];rank++;end
 for(int code=0;code<(1<<(2*cwidths[k]));code++)begin
 idx=0;for(int bitnum=0;bitnum<cwidths[k];bitnum++)begin
 case((code>>(2*bitnum))&3) 0:idx[bitnum]=0;1:idx[bitnum]=1;2:idx[bitnum]=1'bx;3:idx[bitnum]=1'bz;endcase end
 old_dec=sel_decode_old(mask,idx);a_dec=sel_decode_a(mask,idx);a2_dec=sel_decode_a2(mask,idx);
 if(old_dec!==a_dec)a_decoder_diffs++;
 if(old_dec!==a2_dec)$fatal(1,"A2 four-state decoder k=%0d code=%0d",k,code);
 old_route=data[old_dec];b_route=(int'(idx)<choices)?compact_data[idx]:data[0];if(old_route!==b_route)b_route_diffs++;
 decoder_cases++;
 end
 for(int base=0;base<3;base++)for(int bitnum=0;bitnum<widths[k];bitnum++)for(int xz=0;xz<2;xz++)begin
 value=base==0?0:base==1?32'(128-$clog2(1)):((1<<widths[k])-1);
 if(base==1)begin value=0;for(int v=0;v<128;v++)if(mask[v])value=v;end
 value[bitnum]=xz?1'bz:1'bx;
 old_enc=sel_encode_old(mask,value);a_enc=sel_encode_a(mask,value);a2_enc=sel_encode_a2(mask,value);
 if(old_enc!==a_enc)a_encoder_diffs++;
 if(old_enc!==a2_enc)$fatal(1,"A2 four-state encoder");encoder_cases++;
 end
 end
 $display("PASS A2 four-state helper checks decoder=%0d encoder=%0d; A decoder differences=%0d encoder differences=%0d; B direct-route differences=%0d",decoder_cases,encoder_cases,a_decoder_diffs,a_encoder_diffs,b_route_diffs);
 if(b_route_diffs==0)$fatal(1,"Four-state contrast was not exercised");
 $dumpfile("four_state.vcd");$dumpvars(0,idx,old_dec,a_dec,a2_dec,old_route,b_route);
 mask=masks[0];idx=32'bx;old_dec=sel_decode_old(mask,idx);a_dec=sel_decode_a(mask,idx);a2_dec=sel_decode_a2(mask,idx);#1;
 $display("EXAMPLE idx=X: original=%h A=%h A2=%h",old_dec,a_dec,a2_dec);
 idx=0;old_dec=sel_decode_old(mask,idx);a_dec=sel_decode_a(mask,idx);a2_dec=sel_decode_a2(mask,idx);#1;$finish;
end endmodule
"""
(d / "four_state_tb.sv").write_text(s)
native = A / "tools/iverilog-native/usr"
args = [
    native / "bin/iverilog",
    "-B",
    native / "lib/x86_64-linux-gnu/ivl",
    "-g2012",
    "-s",
    "four_state_tb",
    "-o",
    "sim.vvp",
    "four_state_tb.sv",
]
r = run("four-state-v3-compile", args, d, timeout=60)
if r["exit"] == 0:
    r = run(
        "four-state-v3-run",
        [native / "bin/vvp", "-M", native / "lib/x86_64-linux-gnu/ivl", "sim.vvp"],
        d,
        timeout=120,
    )
(d / "result.json").write_text(json.dumps(r, indent=2))
