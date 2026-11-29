#!/usr/bin/env python3
"""
WireBus Electrical & Electronics Design Suite (Module 07)
Covering: QElectroTech, KiCad, ngspice, draw.io, LibreCAD, and FreeCAD

Computes DC-DC synchronous buck converter sizing (L, C, MOSFET losses, efficiency),
3-phase feeder voltage-drop compliance (NEC 3% rule including reactance), detects
installed CAD binaries, and runs a live ngspice RC snubber transient simulation.
"""

import argparse
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Optional, TypedDict


class NgspiceResult(TypedDict):
    """Structured result from the batch ngspice RC transient check."""

    executed: bool
    v_at_1us_v: Optional[float]
    v_at_5us_v: Optional[float]
    reason: Optional[str]


class BuckDesign(TypedDict):
    """Synchronous DC-DC buck converter sizing and loss summary."""

    vin_v: float
    vout_v: float
    power_w: float
    fsw_khz: float
    duty_cycle: float
    i_out_a: float
    inductance_uh: float
    capacitance_uf: float
    mosfet_loss_w: float
    efficiency_pct: float


class FeederDrop(TypedDict):
    """3-phase AC feeder voltage drop calculation."""

    line_current_a: float
    voltage_drop_v: float
    voltage_drop_pct: float
    nec_3pct_compliant: bool


class CadSuiteReport(TypedDict):
    """Full structured output for Module 07."""

    buck_converter: BuckDesign
    feeder_voltage_drop: FeederDrop
    ngspice_live_sim: NgspiceResult
    installed_cad_binaries: Dict[str, bool]


def _parse_ngspice_measurement(output: str, metric_name: str) -> Optional[float]:
    """Extracts a numeric measurement value from ngspice stdout/stderr."""
    target = metric_name.lower()
    for line in output.splitlines():
        if target in line.lower() and "=" in line:
            parts = line.split("=", 1)[1].strip().split()
            if parts:
                try:
                    return float(parts[0])
                except ValueError:
                    continue
    return None


def run_ngspice_rc_check() -> NgspiceResult:
    """Executes a batch ngspice gate-drive RC step-response transient simulation."""
    ngspice_bin = shutil.which("ngspice")
    if not ngspice_bin:
        return {
            "executed": False,
            "v_at_1us_v": None,
            "v_at_5us_v": None,
            "reason": "ngspice binary not found",
        }

    netlist = (
        "* WireBus Inverter Gate-Drive RC Step Response\n"
        "Vin in 0 PULSE(0 15 0 1n 1n 10u 20u)\n"
        "R1 in out 10\n"
        "C1 out 0 100n ic=0\n"
        ".tran 0.05u 5u uic\n"
        ".control\n"
        "run\n"
        "meas tran v_at_1u FIND v(out) AT=1u\n"
        "meas tran v_final FIND v(out) AT=5u\n"
        "quit\n"
        ".endc\n"
        ".end\n"
    )
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            cir = Path(tmpdir) / "gate_rc.cir"
            cir.write_text(netlist, encoding="utf-8")
            proc = subprocess.run(
                [ngspice_bin, "-b", str(cir)],
                capture_output=True,
                text=True,
                timeout=10,
                shell=False,
                check=False,
            )
    except (subprocess.TimeoutExpired, OSError) as exc:
        return {
            "executed": False,
            "v_at_1us_v": None,
            "v_at_5us_v": None,
            "reason": f"ngspice execution failed: {exc}",
        }

    combined = f"{proc.stdout}\n{proc.stderr}"
    v_1u = _parse_ngspice_measurement(combined, "v_at_1u")
    v_5u = _parse_ngspice_measurement(combined, "v_final")
    ok = proc.returncode == 0 and v_1u is not None and v_5u is not None
    return {
        "executed": ok,
        "v_at_1us_v": round(v_1u, 3) if v_1u is not None else None,
        "v_at_5us_v": round(v_5u, 3) if v_5u is not None else None,
        "reason": None if ok else f"ngspice exited with code {proc.returncode}",
    }


def size_buck_converter(
    vin_v: float = 400.0,
    vout_v: float = 48.0,
    power_w: float = 5_000.0,
    fsw_khz: float = 50.0,
) -> BuckDesign:
    """Sizes a synchronous buck converter power stage (L, C, SiC MOSFET losses)."""
    if vout_v >= vin_v or vout_v <= 0.0 or power_w <= 0.0 or fsw_khz <= 0.0:
        raise ValueError("Invalid buck converter parameters (require 0 < vout < vin)")

    fsw_hz = fsw_khz * 1_000.0
    duty = vout_v / vin_v
    i_out = power_w / vout_v
    delta_i = 0.25 * i_out
    inductance_uh = ((vin_v - vout_v) * duty / (fsw_hz * delta_i)) * 1e6
    capacitance_uf = (delta_i / (8.0 * fsw_hz * (0.01 * vout_v))) * 1e6

    # SiC MOSFET conduction (Rds_on = 12 mOhm) + switching losses (tr + tf = 35 ns)
    rds_on = 0.012
    p_cond = (i_out ** 2) * rds_on
    p_sw = 0.5 * vin_v * i_out * 35e-9 * fsw_hz
    mosfet_loss = p_cond + p_sw
    eff_pct = (power_w / (power_w + mosfet_loss)) * 100.0

    return {
        "vin_v": vin_v,
        "vout_v": vout_v,
        "power_w": power_w,
        "fsw_khz": fsw_khz,
        "duty_cycle": round(duty, 3),
        "i_out_a": round(i_out, 1),
        "inductance_uh": round(inductance_uh, 1),
        "capacitance_uf": round(capacitance_uf, 1),
        "mosfet_loss_w": round(mosfet_loss, 1),
        "efficiency_pct": round(eff_pct, 2),
    }


def compute_feeder_voltage_drop(
    v_ll: float = 480.0,
    p_load_w: float = 120_000.0,
    pf: float = 0.95,
    length_m: float = 85.0,
    area_mm2: float = 95.0,
) -> FeederDrop:
    """Computes 3-phase AC cable voltage drop including resistance and reactance."""
    rho_cu = 0.0178  # ohm*mm2/m at 45°C
    x_per_m = 0.00008  # 0.08 ohm/km typical 95mm2 multicore cable reactance
    i_line = p_load_w / (math.sqrt(3.0) * v_ll * pf)
    r_line = rho_cu * length_m / area_mm2
    x_line = x_per_m * length_m
    sin_phi = math.sqrt(max(0.0, 1.0 - pf ** 2))
    v_drop = math.sqrt(3.0) * i_line * (r_line * pf + x_line * sin_phi)
    v_drop_pct = (v_drop / v_ll) * 100.0
    return {
        "line_current_a": round(i_line, 1),
        "voltage_drop_v": round(v_drop, 2),
        "voltage_drop_pct": round(v_drop_pct, 2),
        "nec_3pct_compliant": v_drop_pct <= 3.0,
    }


def compute_power_electronics_design(
    vin_v: float = 400.0,
    vout_v: float = 48.0,
    power_w: float = 5_000.0,
    fsw_khz: float = 50.0,
) -> CadSuiteReport:
    """Aggregates buck converter sizing, feeder drop, CAD detection, and ngspice sim."""
    cad_tools = ("kicad", "freecad", "ngspice", "librecad", "qelectrotech")
    return {
        "buck_converter": size_buck_converter(vin_v, vout_v, power_w, fsw_khz),
        "feeder_voltage_drop": compute_feeder_voltage_drop(),
        "ngspice_live_sim": run_ngspice_rc_check(),
        "installed_cad_binaries": {tool: bool(shutil.which(tool)) for tool in cad_tools},
    }


def run_cad_electronics_suite(
    vin_v: float = 400.0,
    vout_v: float = 48.0,
    power_w: float = 5_000.0,
    fsw_khz: float = 50.0,
    json_out: bool = False,
) -> CadSuiteReport:
    """Executes the Module 07 CAD & power electronics suite and prints or emits JSON."""
    res = compute_power_electronics_design(vin_v, vout_v, power_w, fsw_khz)
    if json_out:
        print(json.dumps(res, indent=2))
        return res

    buck = res["buck_converter"]
    feeder = res["feeder_voltage_drop"]
    spice = res["ngspice_live_sim"]
    present = [k for k, v in res["installed_cad_binaries"].items() if v]
    cad_str = ", ".join(present) if present else "none (CLI math mode)"
    nec_badge = "PASS ✅" if feeder["nec_3pct_compliant"] else "FAIL ❌"

    print("📐 [WireBus Electrical & Electronics Design Module] Power Electronics & Live SPICE")
    print("Tools: QElectroTech | KiCad | ngspice | draw.io | LibreCAD | FreeCAD")
    print(f"   ├─ Installed Host CAD:   {cad_str}")
    print(
        f"   ├─ Buck ({buck['vin_v']:.0f}V->{buck['vout_v']:.0f}V): "
        f"D={buck['duty_cycle']:.3f} | Iout={buck['i_out_a']:.1f}A | "
        f"L={buck['inductance_uh']:.1f} uH | C={buck['capacitance_uf']:.1f} uF | "
        f"Loss={buck['mosfet_loss_w']:.1f}W ({buck['efficiency_pct']:.2f}% eff)"
    )
    print(
        f"   ├─ 480V 3-Ph Feeder:     I={feeder['line_current_a']:.1f}A | "
        f"dV={feeder['voltage_drop_v']:.2f}V ({feeder['voltage_drop_pct']:.2f}%) | "
        f"NEC <=3%: {nec_badge}"
    )
    if spice["executed"]:
        print(
            f"   └─ Live ngspice RC Sim:  V(1us)={spice['v_at_1us_v']}V (theory 9.48V) | "
            f"V(5us)={spice['v_at_5us_v']}V ✅"
        )
    else:
        print(f"   └─ ngspice Check:        {spice['reason'] or 'skipped'}")
    return res


def main() -> None:
    """CLI entry point for the WireBus CAD & Power Electronics Suite."""
    parser = argparse.ArgumentParser(description="WireBus Power Electronics & SPICE Design Suite")
    parser.add_argument("--vin", type=float, default=400.0, help="Buck input voltage (V)")
    parser.add_argument("--vout", type=float, default=48.0, help="Buck output voltage (V)")
    parser.add_argument("--power-w", type=float, default=5_000.0, help="Buck output power (W)")
    parser.add_argument("--fsw-khz", type=float, default=50.0, help="Switching frequency (kHz)")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()
    run_cad_electronics_suite(
        vin_v=args.vin,
        vout_v=args.vout,
        power_w=args.power_w,
        fsw_khz=args.fsw_khz,
        json_out=args.json,
    )


if __name__ == "__main__":
    main()
