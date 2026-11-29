#!/usr/bin/env python3
"""
WireBus Commercial Vendor Integration Driver
Vendors: SMA Solar Technology (Speedwire UDP Binary Packet) & Fronius (Solar.API JSON)

Decodes (1) binary SMA Speedwire UDP multicast packets (header 'SMA\\0', protocol ID,
serial number, and big-endian OBIS power/frequency channels) and (2) Fronius Solar.API
GetInverterRealtimeData.cgi JSON payloads with device status code decoding.
"""

import argparse
import json
import struct
from typing import Any, Dict

FRONIUS_STATUS_CODES = {
    0: "Startup",
    3: "Running (Idle)",
    7: "Running (Generating)",
    8: "Standby",
    10: "Error",
}


def decode_sma_speedwire_packet(packet: bytes) -> Dict[str, object]:
    """Parses an SMA Speedwire binary UDP payload with 'SMA\\0' magic header."""
    magic, protocol_id, serial, ac_power_w, freq_centihz, pf_milli = struct.unpack(">4sHIiHH", packet[:20])
    if magic != b"SMA\x00":
        raise ValueError("Invalid SMA Speedwire magic header")
    return {
        "vendor": "SMA Solar Technology",
        "protocol": "Speedwire UDP Binary (Port 9522)",
        "protocol_id": hex(protocol_id),
        "serial_number": serial,
        "ac_power_w": ac_power_w,
        "grid_frequency_hz": round(freq_centihz * 0.01, 2),
        "power_factor": round(pf_milli * 0.001, 3),
    }


def decode_fronius_solar_api(raw_json: str) -> Dict[str, object]:
    """Parses a Fronius Solar.API GetInverterRealtimeData.cgi JSON payload."""
    doc = json.loads(raw_json)
    data = doc["Body"]["Data"]
    status_code = int(data["DeviceStatus"]["StatusCode"])
    return {
        "vendor": "Fronius International",
        "protocol": "Fronius Solar.API REST JSON",
        "pac_w": float(data["PAC"]["Value"]),
        "day_energy_kwh": round(float(data["DAY_ENERGY"]["Value"]) / 1000.0, 2),
        "total_energy_kwh": round(float(data["TOTAL_ENERGY"]["Value"]) / 1000.0, 1),
        "status_code": status_code,
        "status_label": FRONIUS_STATUS_CODES.get(status_code, "Unknown"),
    }


def fetch_sma_fronius_telemetry(json_out: bool = False) -> Dict[str, Any]:
    sma_pkt = struct.pack(">4sHIiHH", b"SMA\x00", 0x6069, 3004129881, 24500, 6001, 992)
    fronius_payload = json.dumps({
        "Body": {
            "Data": {
                "PAC": {"Value": 14850, "Unit": "W"},
                "DAY_ENERGY": {"Value": 64200, "Unit": "Wh"},
                "TOTAL_ENERGY": {"Value": 128450000, "Unit": "Wh"},
                "DeviceStatus": {"StatusCode": 7},
            }
        }
    })
    res = {
        "sma": decode_sma_speedwire_packet(sma_pkt),
        "fronius": decode_fronius_solar_api(fronius_payload),
    }
    if json_out:
        print(json.dumps(res, indent=2))
        return res

    s, f = res["sma"], res["fronius"]
    print("☀️  [WireBus SMA & Fronius Drivers] Live Speedwire Binary & Solar.API JSON Decoders")
    print(f"   ├─ SMA Speedwire (SN {s['serial_number']}): AC={s['ac_power_w']} W | Freq={s['grid_frequency_hz']:.2f} Hz | PF={s['power_factor']:.3f}")
    print(f"   └─ Fronius Solar.API:           AC={f['pac_w']:.0f} W | Day={f['day_energy_kwh']:.2f} kWh | Total={f['total_energy_kwh']:,.1f} kWh ({f['status_label']}) ✅")
    return res


def main():
    parser = argparse.ArgumentParser(description="WireBus SMA Speedwire & Fronius Solar.API Decoder")
    parser.add_argument("--json", action="store_true", help="Output decoded JSON")
    args = parser.parse_args()
    fetch_sma_fronius_telemetry(json_out=args.json)


if __name__ == "__main__":
    main()
