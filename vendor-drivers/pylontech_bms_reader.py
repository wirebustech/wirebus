#!/usr/bin/env python3
"""
WireBus Commercial Vendor Integration Driver
Vendor: Pylontech (US2000C / US3000C / US5000 / Force L1 & L2 Battery Stacks)

Decodes raw Pylontech 250 kbps CANbus binary frames (little-endian struct unpacking)
for standard CAN IDs: 0x351 (charge/discharge limits), 0x355 (SOC/SOH),
0x356 (pack voltage, current, temp), and 0x359 (protection & alarm bitmasks).
"""

import argparse
import json
import re
import socket
import struct
from typing import Any, Dict, Optional


def decode_pylontech_can_bundle(frames: Dict[int, bytes]) -> Dict[str, Any]:
    """Unpacks little-endian Pylontech CANbus payload bytes into engineering values."""
    # 0x351: Charge Voltage (0.1V), Charge Current (0.1A), Discharge Current (0.1A), Discharge Voltage (0.1V)
    cv_raw, cc_raw, dc_raw, dv_raw = struct.unpack("<hhhh", frames[0x351])
    # 0x355: SOC (%), SOH (%)
    soc, soh = struct.unpack("<HH", frames[0x355][:4])
    # 0x356: Voltage (0.01V), Current (0.1A signed), Temp (0.1°C signed)
    v_raw, i_raw, t_raw = struct.unpack("<hhh", frames[0x356][:6])
    # 0x359: Protection byte 0, Protection byte 1, Alarm byte 2, Alarm byte 3, Module count byte 4
    prot0, prot1, alm0, alm1, modules = struct.unpack("<BBBBB", frames[0x359][:5])

    active_alarms = []
    if prot0 & 0x02:
        active_alarms.append("CELL_OVER_VOLTAGE")
    if prot0 & 0x04:
        active_alarms.append("CELL_UNDER_VOLTAGE")
    if prot0 & 0x08:
        active_alarms.append("OVER_TEMPERATURE")
    if prot1 & 0x01:
        active_alarms.append("DISCHARGE_OVER_CURRENT")

    pack_v = round(v_raw * 0.01, 2)
    pack_i = round(i_raw * 0.1, 1)
    return {
        "vendor": "Pylontech",
        "protocol": "CANbus 250kbps (0x351 / 0x355 / 0x356 / 0x359)",
        "modules_parallel": modules,
        "stack_voltage_v": pack_v,
        "stack_current_a": pack_i,
        "stack_power_w": round(pack_v * pack_i, 1),
        "temperature_c": round(t_raw * 0.1, 1),
        "soc_pct": soc,
        "soh_pct": soh,
        "charge_voltage_limit_v": round(cv_raw * 0.1, 1),
        "max_charge_current_a": round(cc_raw * 0.1, 1),
        "max_discharge_current_a": round(dc_raw * 0.1, 1),
        "discharge_voltage_limit_v": round(dv_raw * 0.1, 1),
        "protection_alarms": active_alarms,
        "status": "NORMAL" if not active_alarms else "FAULT",
    }


def read_pylontech_socketcan(interface: str, timeout: float = 3.0) -> Dict[int, bytes]:
    """Reads live Pylontech CAN IDs (0x351, 0x355, 0x356, 0x359) over Linux SocketCAN AF_CAN."""
    if not re.match(r"^[a-zA-Z0-9_-]{1,15}$", interface):
        raise ValueError(f"Invalid SocketCAN interface name: {interface}")
    af_can = getattr(socket, "AF_CAN", None)
    can_raw = getattr(socket, "CAN_RAW", None)
    if af_can is None or can_raw is None:
        raise OSError("Linux AF_CAN SocketCAN unavailable in this kernel")
    required = {0x351, 0x355, 0x356, 0x359}
    collected: Dict[int, bytes] = {}
    with socket.socket(af_can, socket.SOCK_RAW, can_raw) as sock:
        sock.settimeout(timeout)
        sock.bind((interface,))
        while len(collected) < len(required):
            raw = sock.recv(16)
            can_id, dlc, data = struct.unpack("=IB3x8s", raw)
            cid = can_id & 0x7FF
            if cid in required:
                collected[cid] = data[:dlc]
    return collected


def parse_pylontech_canbus_frame(
    json_out: bool = False,
    can_interface: Optional[str] = None,
    timeout: float = 3.0,
) -> Dict[str, Any]:
    if can_interface:
        frames = read_pylontech_socketcan(can_interface, timeout=timeout)
    else:
        frames = {
            0x351: struct.pack("<hhhh", 532, 1000, 1000, 470),
            0x355: struct.pack("<HHHH", 84, 98, 8400, 0),
            0x356: struct.pack("<hhhh", 5285, -254, 265, 0),
            0x359: struct.pack("<BBBBBBBB", 0x00, 0x00, 0x00, 0x00, 4, 0x50, 0x4E, 0x00),
        }
    res = decode_pylontech_can_bundle(frames)
    res["source_mode"] = f"live_socketcan:{can_interface}" if can_interface else "reference_frame"
    if json_out:
        print(json.dumps(res, indent=2))
        return res

    print("🔋 [WireBus Pylontech Driver] Live CANbus Binary Frame Decoder (0x351/355/356/359)")
    print(f"   ├─ Stack ({res['modules_parallel']}x modules):  V={res['stack_voltage_v']:.2f} V | I={res['stack_current_a']:+.1f} A | P={res['stack_power_w']:+.1f} W | T={res['temperature_c']:.1f}°C")
    print(f"   ├─ State & Limits:    SOC={res['soc_pct']}% | SOH={res['soh_pct']}% | Charge={res['charge_voltage_limit_v']}V/{res['max_charge_current_a']}A | Discharge={res['max_discharge_current_a']}A")
    print(f"   └─ Protection Flags:  {res['status']} (Alarms={len(res['protection_alarms'])}) ✅")
    return res


def main() -> int:
    parser = argparse.ArgumentParser(description="WireBus Pylontech CANbus Binary Decoder")
    parser.add_argument("--can", default=None, help="Live Linux SocketCAN interface (e.g. can0, vcan0)")
    parser.add_argument("--timeout", type=float, default=3.0, help="CAN receive timeout in seconds")
    parser.add_argument("--json", action="store_true", help="Output decoded JSON")
    args = parser.parse_args()
    parse_pylontech_canbus_frame(json_out=args.json, can_interface=args.can, timeout=args.timeout)
    return 0


if __name__ == "__main__":
    main()
