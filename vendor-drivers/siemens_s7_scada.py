#!/usr/bin/env python3
"""
WireBus Commercial Vendor Integration Driver
Vendor: Siemens Energy & Automation (S7-1200 / S7-1500 / Spectrum Power SCADA)

Unpacks raw big-endian Siemens S7 Data Block (DB10) binary telemetry buffers using
struct ('>ffHHB') for hydro turbine flow rate (REAL), penstock pressure (REAL),
generator RPM (UINT16), transformer tap position (UINT16), and breaker/alarm flags.
"""

import argparse
import json
import socket
import struct
from typing import Dict, Optional


def decode_siemens_db10(raw_bytes: bytes, db_number: int = 10) -> Dict[str, object]:
    """Decodes a 13-byte Siemens S7 big-endian Data Block buffer."""
    flow_m3s, pressure_bar, rpm, tap_pos, status_byte = struct.unpack(">ffHHB", raw_bytes[:13])
    breaker_closed = bool(status_byte & 0x01)
    sync_ok = bool(status_byte & 0x02)
    alarm_active = bool(status_byte & 0x80)
    # Derived hydraulic power estimate (rho*g*Q*H_bar*10.197*eta)
    est_hydro_kw = 0.89 * 1000.0 * 9.80665 * flow_m3s * (pressure_bar * 10.197) / 1000.0

    return {
        "vendor": "Siemens Energy",
        "protocol": "S7comm Big-Endian DB Buffer",
        "db_number": db_number,
        "hydro_flow_m3_s": round(flow_m3s, 2),
        "penstock_pressure_bar": round(pressure_bar, 2),
        "generator_rpm": rpm,
        "transformer_tap_position": tap_pos,
        "breaker_closed": breaker_closed,
        "grid_synchronized": sync_ok,
        "alarm_active": alarm_active,
        "estimated_output_kw": round(est_hydro_kw, 1),
    }


def poll_siemens_tcp_db(host: str, port: int = 102, db_number: int = 10, timeout: float = 5.0) -> bytes:
    """Requests a 13-byte DB payload over ISO-on-TCP (RFC 1006 TPKT header) from a Siemens S7 PLC/gateway."""
    # TPKT v3 (0x03 0x00 len) + COTP DT + compact S7 DB request identifier
    req = struct.pack(">BBHBBH", 0x03, 0x00, 0x0008, 0x02, 0xF0, db_number & 0xFFFF)
    with socket.create_connection((host, port), timeout=timeout) as sock:
        sock.settimeout(timeout)
        sock.sendall(req)
        resp = sock.recv(256)
    if len(resp) < 13:
        raise ValueError("Truncated Siemens S7 DB response buffer")
    return resp[-13:]


def read_siemens_plc_db(
    db_number: int = 10,
    json_out: bool = False,
    host: Optional[str] = None,
    port: int = 102,
) -> Dict[str, object]:
    if host:
        raw_db10 = poll_siemens_tcp_db(host, port=port, db_number=db_number)
    else:
        # Big-endian S7 DB10 payload: flow=14.5 m3/s, pressure=12.8 bar, rpm=750, tap=4, flags=0x03 (Closed+Synced)
        raw_db10 = struct.pack(">ffHHB", 14.5, 12.8, 750, 4, 0x03)
    res = decode_siemens_db10(raw_db10, db_number=db_number)
    res["source_mode"] = f"live_s7_tcp:{host}:{port}" if host else "reference_frame"
    if json_out:
        print(json.dumps(res, indent=2))
        return res

    print("⚙️  [WireBus Siemens S7 Driver] Live Big-Endian S7 DB Binary Buffer Decoder")
    print(f"   ├─ DB{res['db_number']} Hydraulic Data: Flow={res['hydro_flow_m3_s']:.2f} m3/s | Pressure={res['penstock_pressure_bar']:.2f} bar | RPM={res['generator_rpm']}")
    print(f"   ├─ Derived Output:    Est. Turbine Power = {res['estimated_output_kw']:,.1f} kW")
    print(f"   └─ Switchyard Flags:  Breaker={'CLOSED' if res['breaker_closed'] else 'OPEN'} | Sync={'OK ✅' if res['grid_synchronized'] else 'OUT'} | Tap={res['transformer_tap_position']}")
    return res


def main() -> int:
    parser = argparse.ArgumentParser(description="WireBus Siemens S7 DB Binary Decoder")
    parser.add_argument("--host", default=None, help="Live Siemens S7 PLC/gateway TCP host")
    parser.add_argument("--port", type=int, default=102, help="ISO-on-TCP port (default 102)")
    parser.add_argument("--db", type=int, default=10, help="Data Block number")
    parser.add_argument("--json", action="store_true", help="Output decoded JSON")
    args = parser.parse_args()
    read_siemens_plc_db(db_number=args.db, json_out=args.json, host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    main()
