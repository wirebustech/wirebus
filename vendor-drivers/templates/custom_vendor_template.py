#!/usr/bin/env python3
"""
WireBus Custom Vendor Driver Boilerplate Template (Universal Bus Enabled)
Vendor: __VENDOR_NAME__
Category: __VENDOR_CATEGORY__ (Solar / Wind / Hydro / Storage / EV / Process)
Protocol: __VENDOR_PROTOCOL__ (ModbusTCP / ModbusRTU / RS485 / HART / CANbus / MQTT / OPCUA / IEC104 / S7comm)
"""

import argparse
import importlib.util
import json
from pathlib import Path
from typing import Any, Dict

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


class CustomVendorDriver:
    def __init__(self, host: str = "127.0.0.1", port: int = 502, unit_id: int = 1) -> None:
        self.vendor_name = "__VENDOR_NAME__"
        self.category = "__VENDOR_CATEGORY__"
        self.protocol = "__VENDOR_PROTOCOL__"
        self.host = host
        self.port = port
        self.unit_id = unit_id

    def read_telemetry(self) -> Dict[str, Any]:
        """Reads operational telemetry from equipment registers/ports."""
        return {
            "vendor": self.vendor_name,
            "category": self.category,
            "protocol": self.protocol,
            "status": "ONLINE",
            "active_power_kw": 45.2,
            "operating_freq_hz": 60.00,
            "alarm_code": 0,
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="WireBus Custom Vendor Driver")
    parser.add_argument("--json", action="store_true", help="Output decoded JSON")
    parser.add_argument("--publish", default=None, help="Optional endpoint URI (mqtt://, tcp://, udp://, serial:///dev/..., hart:///dev/...)")
    parser.add_argument("--protocol", default="mqtt", help="Target WireBus bus protocol")
    args = parser.parse_args()

    driver = CustomVendorDriver()
    data = driver.read_telemetry()

    if args.publish:
        bus_path = REPO_ROOT / "scripts" / "wirebus_bus.py"
        spec = importlib.util.spec_from_file_location("wirebus_bus_tpl", str(bus_path))
        if spec and spec.loader:
            bus = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(bus)
            wire_bytes, ctype = bus.format_for_protocol(driver.vendor_name, data, args.protocol)
            tx = bus.send_over_endpoint(args.publish, wire_bytes, content_type=ctype)
            data["transmission"] = tx

    if args.json:
        print(json.dumps(data, indent=2))
    else:
        print(f"✅ [{driver.vendor_name} Telemetry]: Power={data['active_power_kw']} kW | Status={data['status']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
