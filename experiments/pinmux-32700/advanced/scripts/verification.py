# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

import os
from common import *
import sys, csv

rows = list(csv.DictReader((P / "results/selector_storage.csv").open()))
# Reject the obsolete assertion-stripped proof cache before accepting this extension.
import subprocess

formal_records = json.loads((A / "results/formal-all.json").read_text())
if len(formal_records) != 340 or not all(
    x.get("assertions_retained") and x["status"] == "PASS" for x in formal_records
):
    for script, args in [
        ("formal.py", ["--small"]),
        ("negative_controls.py", []),
        ("formal.py", ["--all"]),
    ]:
        subprocess.run([sys.executable, str(A / "scripts" / script), *args], check=True)
        if script == "formal.py" and args == ["--small"]:
            assert all(
                x["status"] == "PASS"
                for x in json.loads((A / "results/formal-small.json").read_text())
            ), "Small active-assertion proofs need investigation"
        if script == "negative_controls.py":
            assert all(
                json.loads((A / "formal" / n / "verdict.json").read_text())["status"]
                == "PASS"
                for n in ["bad-decode", "cover-reachable"]
            ), "Negative control/cover failed"
for label in sys.argv[1:] or ["baseline", "optimized", "A", "B", "C"]:
    revision = "r2" if label in ["A", "B", "C", "A2"] else "r1"
    d = A / "verification" / (label + "-r2" if revision == "r2" else label)
    d.mkdir(exist_ok=True)
    original = (
        P
        / "verification"
        / ("baseline" if label == "baseline" else "optimized")
        / "full_tb.sv"
    )
    s = original.read_text()
    # Keep the existing real-TL-UL harness, replacing only its initial stimulus.
    prefix = s[: s.index(" for(int kind=0;kind<2;kind++) begin")]
    prefix = (
        prefix.replace("module full_tb;", "`timescale 1ns/1ps\nmodule full_tb;")
        .replace("always #5 clk=~clk", "always #4 clk=~clk")
        .replace(".sleep_en_i('0)", ".sleep_en_i(sleep)")
        .replace(".strap_en_i('0)", ".strap_en_i(strap)")
        .replace(".lc_hw_debug_en_i(lc_ctrl_pkg::Off)", ".lc_hw_debug_en_i(lc_debug)")
        .replace(".lc_hw_debug_clr_i(lc_ctrl_pkg::Off)", ".lc_hw_debug_clr_i(lc_clr)")
        .replace(".lc_escalate_en_i(lc_ctrl_pkg::Off)", ".lc_escalate_en_i(lc_esc)")
        .replace(".lc_check_byp_en_i(lc_ctrl_pkg::Off)", ".lc_check_byp_en_i(lc_byp)")
        .replace(".rst_sys_ni(rst_n)", ".rst_sys_ni(rst_sys_n)")
    )
    prefix = prefix.replace(
        "output logic [31:0] result);",
        "output logic [31:0] result, input logic[3:0] byte_mask=15, input bit corrupt=0, input bit expect_error=0);",
    )
    prefix = (
        prefix.replace(
            "write_en ? PutFullData : Get",
            "write_en ? (byte_mask==15 ? PutFullData : PutPartialData) : Get",
        )
        .replace("tl_i.a_mask = '1;", "tl_i.a_mask = byte_mask;")
        .replace(
            "tl_i.a_user.cmd_intg = get_cmd_intg(tl_i);",
            "tl_i.a_user.cmd_intg = get_cmd_intg(tl_i); if(corrupt) tl_i.a_user.cmd_intg ^= 1;",
        )
        .replace(
            'if (tl_o.d_error) $fatal(1, "TL response error addr=%h", address);',
            'if (tl_o.d_error !== expect_error) $fatal(1, "TL response error addr=%h expected=%0d got=%0d",address,expect_error,tl_o.d_error);',
        )
    )
    declarations = """
 logic sleep=0,rst_sys_n=1,strap=0; lc_ctrl_pkg::lc_tx_t lc_debug=lc_ctrl_pkg::Off,lc_clr=lc_ctrl_pkg::Off,lc_esc=lc_ctrl_pkg::Off,lc_byp=lc_ctrl_pkg::Off;
 int model[2][106]; bit locked_model[2][106]; int phase=0,coverage_legal=0,coverage_illegal=0,coverage_locked=0,coverage_mask_error=0;
 int seed=1,prng=1,kind,k,val,partial;logic[3:0] be;
 function automatic int unsigned next_rand();
 prng ^= prng<<13;prng ^= prng>>17;prng ^= prng<<5;return unsigned'(prng);endfunction
 function automatic int address_for(int kind,int k);
 return (kind==0?32'(PINMUX_MIO_PERIPH_INSEL_0_OFFSET):32'(PINMUX_MIO_OUTSEL_0_OFFSET))+4*k;endfunction
 function automatic logic[127:0] mask_for(int kind,int k);
 return kind==0?128'(MioPeriphInselLegal[k]):128'(MioOutselLegal[k]);endfunction
 task automatic reset_all();
 sleep=0;strap=0;lc_debug=lc_ctrl_pkg::Off;lc_clr=lc_ctrl_pkg::Off;lc_esc=lc_ctrl_pkg::Off;lc_byp=lc_ctrl_pkg::Off;rst_sys_n=0;rst_n=0;tick(5);rst_sys_n=1;rst_n=1;tick(5);
 foreach(model[t,i]) begin model[t][i]=resets[t][i];locked_model[t][i]=0;end
 endtask
 task automatic route_check(int kind,int k,int selected);
 bit legal,want,want_oe;logic[127:0] mask;
 mask=mask_for(kind,k);legal=mask[selected];
 if(kind==0) begin
 want=selected==0?0:selected==1?1:pads[selected-2];if(!legal) want=0;
 if(inputs[k] !== want) $fatal(1,"routing in k=%0d sel=%0d",k,selected);
 end else begin
 want=selected==0?0:selected==1?1:selected==2?0:periph[selected-3];
 want_oe=selected<2?1:selected==2?0:oes[selected-3];if(!legal)begin want=0;want_oe=0;end
 if(dut.mio_out[k] !== want || dut.mio_oe[k] !== want_oe) $fatal(1,"routing out k=%0d sel=%0d",k,selected);
 end
 endtask
"""
    assigns = []
    for r in rows:
        kind = r["kind"]
        i = r["index"]
        member = "mio_periph_insel" if kind == "INSEL" else "mio_outsel"
        if label == "baseline":
            q = f"dut.u_reg.u_{member}_{i}.q"
            eff = q
        else:
            q = f"dut.gen_{member}[{i}].idx_q"
            eff = f"dut.{member}[{i}]"
        assigns.append((q, eff))
    declarations += (
        f'wire [{1062 if label=="baseline" else 399}:0] storage_state = {{'
        + ",".join(a for a, b in assigns)
        + "};\nwire[1062:0] effective_state={"
        + ",".join(b for a, b in assigns)
        + "};\n"
    )
    pos = prefix.index("initial begin $dumpfile")
    prefix = prefix[:pos] + declarations + prefix[pos:]
    stimulus = (
        """
 reset_all();
 // One-hot and complementary routing for every legal value.
 for(kind=0;kind<2;kind++) for(k=0;k<(kind==0?106:61);k++) begin
 mask=mask_for(kind,k);addr=address_for(kind,k);
 for(val=0;val<(kind==0?64:128);val++) if(mask[val]) begin
 transfer(1,addr,val,rb);model[kind][k]=val;
 for(int polarity=0;polarity<2;polarity++) begin
 pads=(61'(1)<<((val>=2?val-2:0)%61));periph=(116'(1)<<((val>=3?val-3:0)%116));
 if(polarity)begin pads=~pads;periph=~periph;end
 oes=~periph;tick(2);route_check(kind,k,val);checks++;
 end
 end end
 for(int trial=0;trial<3;trial++) begin
 reset_all();seed=32'h32700+trial;prng=seed;$display("SEED=%0d",seed);
 for(int n=0;n<2000;n++) begin
 kind=next_rand()%2;k=next_rand()%(kind==0?106:61);addr=address_for(kind,k);val=next_rand()%(kind==0?64:128);mask=mask_for(kind,k);
 pads=61'(next_rand());pads=(pads<<30)^next_rand();periph=116'(next_rand());periph=(periph<<60)^next_rand();oes=~periph;
 be=next_rand()%2?4'(1<<(next_rand()%4)):15;
 transfer(1,addr,val,rb,be,0,!be[0]);
 if(!be[0])coverage_mask_error++;
 else if(locked_model[kind][k])coverage_locked++;
 else begin
 if(mask[val])coverage_legal++;else coverage_illegal++;
 if("""
        + ("1" if label == "baseline" else "mask[val]")
        + """)model[kind][k]=val;
 end
 transfer(0,addr,0,rb);if(rb!=model[kind][k])$fatal(1,"random readback seed=%0d n=%0d",seed,n);
 route_check(kind,k,model[kind][k]);checks++;
 if(next_rand()%100==0)begin
 wen=(kind==0?32'(PINMUX_MIO_PERIPH_INSEL_REGWEN_0_OFFSET):32'(PINMUX_MIO_OUTSEL_REGWEN_0_OFFSET))+4*k;
 transfer(1,wen,0,rb);locked_model[kind][k]=1;transfer(1,wen,1,rb);transfer(0,wen,0,rb);if(rb!=0)$fatal(1,"reopen lock");
 end
 end end
 // Retention takes priority over selector updates in each configured sleep mode.
 for(int mode=0;mode<4;mode++) begin
 reset_all();transfer(1,PINMUX_MIO_OUTSEL_0_OFFSET,1,rb);transfer(1,PINMUX_MIO_PAD_SLEEP_EN_0_OFFSET,1,rb);transfer(1,PINMUX_MIO_PAD_SLEEP_MODE_0_OFFSET,mode,rb);
 sleep=1;tick(5);transfer(1,PINMUX_MIO_OUTSEL_0_OFFSET,0,rb);
 if(dut.mio_out[0] !== (mode==1||mode==3) || dut.mio_oe[0] !== (mode!=2))$fatal(1,"sleep mode=%0d",mode);
 sleep=0;tick(5);transfer(1,PINMUX_MIO_PAD_SLEEP_STATUS_0_OFFSET,0,rb);tick(3);
 if(dut.mio_out[0] !== 0 || dut.mio_oe[0] !== 1)$fatal(1,"sleep release");
 end
 // Independent reset-port behavior: rst_sys_ni does not reset the selector CSR bank.
 reset_all();transfer(1,PINMUX_MIO_OUTSEL_0_OFFSET,1,rb);transfer(1,PINMUX_MIO_OUTSEL_REGWEN_0_OFFSET,0,rb);rst_sys_n=0;tick(4);rst_sys_n=1;tick(4);transfer(1,PINMUX_MIO_OUTSEL_0_OFFSET,0,rb);transfer(0,PINMUX_MIO_OUTSEL_0_OFFSET,0,rb);if(rb!=1)$fatal(1,"system reset selector lock");
 // Invalid command integrity must not change the selector.
 reset_all();transfer(1,PINMUX_MIO_OUTSEL_0_OFFSET,1,rb);transfer(1,PINMUX_MIO_OUTSEL_0_OFFSET,0,rb,15,1,1);transfer(0,PINMUX_MIO_OUTSEL_0_OFFSET,0,rb);if(rb!=1)$fatal(1,"integrity rejected write");transfer(1,PINMUX_MIO_OUTSEL_0_OFFSET,0,rb);transfer(0,PINMUX_MIO_OUTSEL_0_OFFSET,0,rb);if(rb!=0)$fatal(1,"integrity recovery valid write");
 // Debug-enable latching and qualification are unchanged: test the actual hardened logic.
 reset_all();lc_debug=lc_ctrl_pkg::On;tick(6);strap=1;tick(2);strap=0;lc_debug=lc_ctrl_pkg::Off;tick(8);
 if(dut.pinmux_hw_debug_en_o !== lc_ctrl_pkg::On)$fatal(1,"debug latch set");
 rst_n=0;tick(4);rst_n=1;tick(8);if(dut.pinmux_hw_debug_en_o !== lc_ctrl_pkg::On)$fatal(1,"debug latch main reset retention");
 for(int qualifier=0;qualifier<3;qualifier++)for(int code=0;code<16;code++)if(code!=int'(lc_ctrl_pkg::Off))begin
 reset_all();lc_debug=lc_ctrl_pkg::On;tick(6);strap=1;tick(2);strap=0;lc_debug=lc_ctrl_pkg::Off;tick(8);
 if(dut.pinmux_hw_debug_en_o !== lc_ctrl_pkg::On)$fatal(1,"debug latch antecedent");
 case(qualifier)
 0:lc_clr=lc_ctrl_pkg::lc_tx_t'(code);
 1:lc_esc=lc_ctrl_pkg::lc_tx_t'(code);
 2:lc_byp=lc_ctrl_pkg::lc_tx_t'(code);
 endcase
 tick(8);if(dut.pinmux_hw_debug_en_o === lc_ctrl_pkg::On)$fatal(1,"debug qualifier code=%0d qualifier=%0d",code,qualifier);
 end
 $display("PASS debug latch retention and 45 non-Off qualifier encodings");
 // Identical legal-only power/activity workload, phase tags normalize by clock cycles.
 reset_all();for(kind=0;kind<2;kind++)for(k=0;k<(kind==0?106:61);k++)begin mask=mask_for(kind,k);val=0;for(int v=0;v<128;v++)if(mask[v])val=v;transfer(1,address_for(kind,k),val,rb);end
 phase=1;$display("PHASE_STATIC %0t",$time);tick(128);
 phase=2;$display("PHASE_ROUTING %0t",$time);for(int n=0;n<128;n++)begin pads=61'(1)<<(n%61);periph=116'(1)<<(n%116);oes=~periph;tick();end
 phase=3;$display("PHASE_WRITES %0t",$time);prng=32'h32700;
 for(int n=0;n<256;n++)begin kind=next_rand()%2;k=next_rand()%(kind==0?106:61);mask=mask_for(kind,k);partial=next_rand()%$countones(mask);val=0;for(int v=0;v<128;v++)if(mask[v])begin if(partial==0)begin val=v;break;end partial--;end transfer(1,address_for(kind,k),val,rb);end
 phase=4;$display("PHASE_RESET %0t",$time);reset_all();tick(128);phase=0;
 $display("PASS advanced checks=%0d legal=%0d illegal=%0d locked=%0d partial_error=%0d",checks,coverage_legal,coverage_illegal,coverage_locked,coverage_mask_error);$finish;end endmodule
"""
    )
    if label in ["A", "B", "C", "A2"]:
        old = original.read_text()
        begin = old.index(" for(int kind=0;kind<2;kind++) begin")
        end = old.index(' $display("PASS full Pinmux', begin)
        prefix += (
            "reset_all();\n"
            + old[begin:end]
            + '\n$display("PASS inherited regression checks=%0d",checks);\n'
        )
    (d / "full_tb.sv").write_text(prefix + stimulus)
    files = json.loads(
        (
            P / "synthesis" / label / "files.json"
            if label in ["baseline", "optimized"]
            else A / "variants" / label / "files.json"
        ).read_text()
    )
    args = [
        V,
        "--binary",
        "--timing",
        "--trace",
        "--trace-depth",
        "1",
        "-j",
        "1",
        "-Wno-fatal",
        "--comp-limit-parens",
        "20",
        "--output-groups",
        "0",
        "-CFLAGS",
        "-O0",
        "--output-split",
        "1000",
        "--output-split-cfuncs",
        "1000",
        "--top-module",
        "full_tb",
        "--Mdir",
        d / "obj",
        *["-I" + i for i in files["includes"]],
        *files["sources"],
        d / "full_tb.sv",
    ]
    r = run(
        ("advanced-r2-build-" if revision == "r2" else "advanced-build-") + label,
        args,
        d,
        timeout=600,
    )
    if r["exit"] == 0:
        r = run(
            ("advanced-r2-run-" if revision == "r2" else "advanced-run-") + label,
            [d / "obj/Vfull_tb"],
            d,
            timeout=180,
        )
    (d / "result.json").write_text(json.dumps(r, indent=2))
    index_path = A / "results/verification-index.json"
    index = json.loads(index_path.read_text()) if index_path.exists() else {}
    index[label] = {
        "revision": revision,
        "directory": str(d),
        "build_stage": ("advanced-r2-build-" if revision == "r2" else "advanced-build-")
        + label,
        "run_stage": ("advanced-r2-run-" if revision == "r2" else "advanced-run-")
        + label,
        "exit": r["exit"],
    }
    index_path.write_text(json.dumps(index, indent=2))

    if r["exit"] != 0:
        raise SystemExit(1)
