#!/usr/bin/env python3
"""
WireBus Commercial Vendor Integration Driver
Vendor: Victron Energy (VE.Direct ASCII Protocol / VE.Bus / Venus OS)

Decodes raw VE.Direct ASCII serial frames (tab-delimited KEY\\tVALUE blocks),
validates the VE.Direct modulo-256 frame checksum, converts engineering units
(mV -> V, mA -> A, 0.01 kWh -> kWh), and maps MPPT charge-state & error codes.
"""

import argparse
import json
import os
from typing import Dict, Optional

try:
    import termios
except ImportError:
    termios = None  # type: ignore[assignment]

CHARGE_STATES = {
    0: "Off",
    2: "Fault",
    3: "Bulk",
    4: "Absorption",
    5: "Float",
    7: "Equalize",
    9: "Inverting",
}


def build_sample_vedirect_frame() -> bytes:
    """Constructs a valid VE.Direct ASCII frame complete with modulo-256 Checksum byte."""
    body = (
        "\r\nPID\t0xA042"
        "\r\nV\t53400"
        "\r\nI\t78500"
        "\r\nVPV\t184200"
        "\r\nPPV\t4192"
        "\r\nCS\t3"
        "\r\nERR\t0"
        "\r\nH20\t4520"
        "\r\nChecksum\t"
    ).encode("ascii")
    checksum_byte = (-sum(body)) & 0xFF
    return body + bytes([checksum_byte])


def parse_vedirect_frame(raw_frame: bytes) -> Dict[str, object]:
    """Parses raw VE.Direct ASCII serial bytes and verifies the modulo-256 checksum."""
    checksum_valid = (sum(raw_frame) & 0xFF) == 0
    fields: Dict[str, str] = {}
    for line in raw_frame.split(b"\r\n"):
        if b"\t" not in line:
            continue
        key_b, val_b = line.split(b"\t", 1)
        key = key_b.decode("ascii", errors="ignore").strip()
        if key == "Checksum":
            continue
        fields[key] = val_b.decode("ascii", errors="ignore").strip()

    cs_code = int(fields.get("CS", "0"))
    return {
        "vendor": "Victron Energy",
        "protocol": "VE.Direct ASCII Serial",
        "checksum_valid": checksum_valid,
        "product_id": fields.get("PID", "unknown"),
        "battery_voltage_v": round(int(fields.get("V", "0")) / 1000.0, 2),
        "battery_current_a": round(int(fields.get("I", "0")) / 1000.0, 2),
        "pv_voltage_v": round(int(fields.get("VPV", "0")) / 1000.0, 2),
        "pv_power_w": int(fields.get("PPV", "0")),
        "charge_state_code": cs_code,
        "charge_state": CHARGE_STATES.get(cs_code, "Unknown"),
        "error_code": int(fields.get("ERR", "0")),
        "yield_today_kwh": round(int(fields.get("H20", "0")) * 0.01, 2),
    }


def read_vedirect_serial(device: str, baudrate: int = 19200, max_bytes: int = 512) -> bytes:
    """Reads a live VE.Direct ASCII frame from a Linux serial port (e.g., /dev/wirebus-vedirect)."""
    if not device.startswith("/dev/"):
        raise ValueError(f"Blocked unsafe serial path (must start with /dev/): {device}")
    fd = os.open(device, os.O_RDONLY | os.O_NOCTTY)
    try:
        if termios is not None:
            attrs = termios.tcgetattr(fd)
            bconst = getattr(termios, f"B{baudrate}", termios.B19200)
            attrs[4] = bconst
            attrs[5] = bconst
            termios.tcsetattr(fd, termios.TCSANOW, attrs)
        return os.read(fd, max_bytes)
    finally:
        os.close(fd)


def fetch_victron_telemetry(
    json_out: bool = False,
    serial_device: Optional[str] = None,
    baudrate: int = 19200,
) -> Dict[str, object]:
    raw_frame = read_vedirect_serial(serial_device, baudrate=baudrate) if serial_device else build_sample_vedirect_frame()
    res = parse_vedirect_frame(raw_frame)
    res["source_mode"] = f"live_serial:{serial_device}@{baudrate}" if serial_device else "reference_frame"
    if json_out:
        print(json.dumps(res, indent=2))
        return res

    print("⚡ [WireBus Victron Driver] Live VE.Direct ASCII Frame Parser & Checksum Verifier")
    print(f"   ├─ Product / Checksum: PID={res['product_id']} | Mod-256 Checksum: {'VALID ✅' if res['checksum_valid'] else 'INVALID ❌'}")
    print(f"   ├─ Battery Bus:        {res['battery_voltage_v']:.2f} V | {res['battery_current_a']:.2f} A | State={res['charge_state']} (CS={res['charge_state_code']})")
    print(f"   └─ Solar Array MPPT:   {res['pv_voltage_v']:.2f} V | {res['pv_power_w']} W | Today Yield={res['yield_today_kwh']:.2f} kWh ✅")
    return res


def main() -> int:
    parser = argparse.ArgumentParser(description="WireBus Victron VE.Direct Frame Decoder")
    parser.add_argument("--serial", default=None, help="Live serial port path (e.g. /dev/wirebus-vedirect)")
    parser.add_argument("--baud", type=int, default=19200, help="VE.Direct baud rate (default 19200)")
    parser.add_argument("--json", action="store_true", help="Output decoded JSON")
    args = parser.parse_args()
    fetch_victron_telemetry(json_out=args.json, serial_device=args.serial, baudrate=args.baud)
    return 0


if __name__ == "__main__":
    main()
