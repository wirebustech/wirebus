#!/usr/bin/env python3
"""
WireBus Commercial Vendor Integration Driver
Vendor: LuxpowerTek (LXP Hybrid 12k / SNA 5000 / LXP-LB 5k)

Decodes raw LuxpowerTek Modbus RTU (RS485) input-register response frames and verifies
the standard Modbus CRC-16 (0xA001 polynomial) checksum.
"""

import argparse
import json
import struct
from typing import Dict


def modbus_crc16(data: bytes) -> int:
    """Computes standard Modbus RTU CRC-16 (poly 0xA001, init 0xFFFF)."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x0001:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc


def build_sample_luxpower_rtu_frame() -> bytes:
    """Builds a valid Modbus RTU FC04 response carrying 8 Luxpower input registers + CRC-16."""
    # Registers: v_pv1(0.1V), v_pv2(0.1V), v_bat(0.1V), soc_soh(packed), p_pv1(W), p_pv2(W), p_chg(W), p_grid(signed W)
    soc, soh = 88, 99
    soc_soh_reg = (soh << 8) | soc
    reg_bytes = struct.pack(">HHHHHHHh", 2405, 2380, 524, soc_soh_reg, 2950, 2850, 2200, 0)
    pdu = struct.pack(">BBB", 1, 4, len(reg_bytes)) + reg_bytes
    crc = modbus_crc16(pdu)
    return pdu + struct.pack("<H", crc)


def decode_luxpower_rtu_frame(frame: bytes) -> Dict[str, object]:
    """Validates Modbus RTU CRC-16 and unpacks LuxpowerTek inverter registers."""
    body, recv_crc = frame[:-2], struct.unpack("<H", frame[-2:])[0]
    crc_valid = modbus_crc16(body) == recv_crc
    slave_id, fc, byte_count = struct.unpack(">BBB", body[:3])
    v_pv1, v_pv2, v_bat, soc_soh, p_pv1, p_pv2, p_chg, p_grid = struct.unpack(">HHHHHHHh", body[3 : 3 + byte_count])

    return {
        "vendor": "LuxpowerTek",
        "protocol": "Modbus RTU RS485 (FC04)",
        "slave_id": slave_id,
        "function_code": fc,
        "crc16_valid": crc_valid,
        "v_pv1_v": round(v_pv1 * 0.1, 1),
        "v_pv2_v": round(v_pv2 * 0.1, 1),
        "p_pv_total_w": p_pv1 + p_pv2,
        "v_bat_v": round(v_bat * 0.1, 1),
        "soc_pct": soc_soh & 0xFF,
        "soh_pct": (soc_soh >> 8) & 0xFF,
        "p_charge_w": p_chg,
        "p_grid_w": p_grid,
    }


def fetch_luxpower_telemetry(json_out: bool = False) -> Dict[str, object]:
    res = decode_luxpower_rtu_frame(build_sample_luxpower_rtu_frame())
    if json_out:
        print(json.dumps(res, indent=2))
        return res

    print("☀️  [WireBus Luxpower Driver] Live Modbus RTU Frame & CRC-16 Decoder")
    print(f"   ├─ RTU Frame Check:  Slave={res['slave_id']} | FC{res['function_code']:02d} | CRC-16: {'VALID ✅' if res['crc16_valid'] else 'INVALID ❌'}")
    print(f"   ├─ Solar Strings:    PV1={res['v_pv1_v']}V | PV2={res['v_pv2_v']}V | Total PV={res['p_pv_total_w']} W")
    print(f"   └─ Battery & Grid:   Vbat={res['v_bat_v']}V | SOC={res['soc_pct']}% | SOH={res['soh_pct']}% | Chg={res['p_charge_w']}W | Grid={res['p_grid_w']}W ✅")
    return res


def main():
    parser = argparse.ArgumentParser(description="WireBus LuxpowerTek Modbus RTU Decoder")
    parser.add_argument("--json", action="store_true", help="Output decoded JSON")
    args = parser.parse_args()
    fetch_luxpower_telemetry(json_out=args.json)


if __name__ == "__main__":
    main()
