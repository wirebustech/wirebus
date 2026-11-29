#!/usr/bin/env python3
"""
WireBus Electrical & Electronics Design Suite (Module 07)
Covering: QElectroTech, KiCad, ngspice, draw.io, and LibreCAD

Computes DC-DC Buck converter power-stage sizing (L, C, MOSFET losses), 3-phase feeder
cable voltage-drop compliance (NEC 3% rule), detects installed CAD binaries, and runs
a live ngspice RC snubber transient simulation when ngspice is installed.
"""

import argparse
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict


def run_ngspice_rc_check() -> Dict[str, object]:
    """Executes a real ngspice batch RC snubber step-response simulation if ngspice is installed."""
    ngspice_bin = shutil.which("ngspice")
    if not ngspice_bin:
        return {"executed": False, "reason": "ngspice binary not found"}

    netlist = """* WireBus Inverter Gate-Drive RC Step Response
Vin in 0 PULSE(0 15 0 1n 1n 10u 20u)
R1 in out 10
C1 out 0 100n ic=0
.tran 0.05u 5u uic
.control
run
meas tran v_at_1u FIND v(out) AT=1u
meas tran v_final FIND v(out) AT=5u
quit
.endc
.end
"""
    with tempfile.TemporaryDirectory() as tmpdir:
        cir = Path(tmpdir) / "gate_rc.cir"
        cir.write_text(netlist, encoding="utf-8")
        proc = subprocess.run([ngspice_bin, "-b", str(cir)], capture_output=True, text=True, timeout=10, shell=False)
        v_1u = None
        v_final = None
        for line in (proc.stdout + "\n" + proc.stderr).splitlines():
            low = line.lower()
            if "v_at_1u" in low and "=" in line:
                try:
                    v_1u = float(line.split("=")[1].strip().split()[0])
                except ValueError:
                    pass
            if "v_final" in low and "=" in line:
                try:
                    v_final = float(line.split("=")[1].strip().split()[0])
                except ValueError:
                    pass
        return {
            "executed": proc.returncode == 0 and v_1u is not None,
            "v_at_1us_v": round(v_1u, 3) if v_1u is not None else None,
            "v_at_5us_v": round(v_final, 3) if v_final is not None else None,
        }


def compute_power_electronics_design() -> Dict[str, object]:
    """Sizes a 400V->48V 5kW synchronous buck converter and verifies 3-phase 480V feeder voltage drop."""
    vin, vout, pout_w, fsw_hz = 400.0, 48.0, 5_000.0, 50_000.0
    duty = vout / vin
    i_out = pout_w / vout
    delta_i = 0.25 * i_out  # 25% peak-to-peak inductor ripple
    inductance_uh = ((vin - vout) * duty / (fsw_hz * delta_i)) * 1e6
    delta_v = 0.01 * vout   # 1% output voltage ripple
    capacitance_uf = (delta_i / (8.0 * fsw_hz * delta_v)) * 1e6

    # 3-Phase 480V AC Feeder Voltage Drop (120 kW load, 85m copper 95mm2 cable, pf=0.95)
    v_ll, p_load_w, pf, length_m, area_mm2 = 480.0, 120_000.0, 0.95, 85.0, 95.0
    rho_cu = 0.0178  # ohm*mm2/m at 45°C
    i_line = p_load_w / (math.sqrt(3.0) * v_ll * pf)
    r_line = rho_cu * length_m / area_mm2
    v_drop = math.sqrt(3.0) * i_line * r_line * pf
    v_drop_pct = (v_drop / v_ll) * 100.0

    tools_present = {t: bool(shutil.which(t)) for t in ("kicad", "freecad", "ngspice", "librecad", "qelectrotech")}
    spice = run_ngspice_rc_check()

    return {
        "buck_converter": {
            "vin_v": vin,
            "vout_v": vout,
            "power_w": pout_w,
            "duty_cycle": round(duty, 3),
            "i_out_a": round(i_out, 1),
            "inductance_uh": round(inductance_uh, 1),
            "capacitance_uf": round(capacitance_uf, 1),
        },
        "feeder_voltage_drop": {
            "line_current_a": round(i_line, 1),
            "voltage_drop_v": round(v_drop, 2),
            "voltage_drop_pct": round(v_drop_pct, 2),
            "nec_3pct_compliant": v_drop_pct <= 3.0,
        },
        "ngspice_live_sim": spice,
        "installed_cad_binaries": tools_present,
    }


def run_cad_electronics_suite(json_out: bool = False):
    res = compute_power_electronics_design()
    if json_out:
        print(json.dumps(res, indent=2))
        return res

    b = res["buck_converter"]
    f = res["feeder_voltage_drop"]
    sp = res["ngspice_live_sim"]
    present = [k for k, v in res["installed_cad_binaries"].items() if v]

    print("📐 [WireBus Electrical & Electronics Design Module] Power Electronics & Live SPICE Engine")
    print("Tools: QElectroTech | KiCad | ngspice | draw.io | LibreCAD | FreeCAD")
    print(f"   ├─ Installed Host CAD:   {', '.join(present) if present else 'none (CLI math mode)'}")
    print(f"   ├─ 5kW Buck (400V->48V): D={b['duty_cycle']:.3f} | Iout={b['i_out_a']:.1f}A | L={b['inductance_uh']:.1f} uH | C={b['capacitance_uf']:.1f} uF")
    print(f"   ├─ 480V 3-Ph Feeder:     I={f['line_current_a']:.1f}A | dV={f['voltage_drop_v']:.2f}V ({f['voltage_drop_pct']:.2f}%) | NEC <=3%: {'PASS ✅' if f['nec_3pct_compliant'] else 'FAIL ❌'}")
    if sp["executed"]:
        print(f"   └─ Live ngspice RC Sim:  V(1us)={sp['v_at_1us_v']}V (theory 9.48V) | V(5us)={sp['v_at_5us_v']}V ✅")
    else:
        print(f"   └─ ngspice Check:        {sp.get('reason', 'skipped')}")
    return res


def main():
    parser = argparse.ArgumentParser(description="WireBus Power Electronics & SPICE Design Suite")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()
    run_cad_electronics_suite(json_out=args.json)


if __name__ == "__main__":
    main()
