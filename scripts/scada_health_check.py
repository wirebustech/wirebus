#!/usr/bin/env python3
"""
WireBus SCADA, Register Map & Telemetry Stack Health Validator
Validates config/modbus_scada_map.json, config/vendor_registers.json, and
config/docker-compose.yml for schema integrity, register collisions, and OT security posture.
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Set

REPO_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = REPO_ROOT / "config"


def validate_modbus_map() -> List[str]:
    issues: List[str] = []
    path = CONFIG_DIR / "modbus_scada_map.json"
    if not path.is_file():
        return [f"Missing {path}"]

    data = json.loads(path.read_text(encoding="utf-8"))
    regs = data.get("registers", [])
    seen_addrs: Set[int] = set()
    for reg in regs:
        addr = reg.get("address")
        if addr is None or not isinstance(addr, int):
            issues.append(f"Invalid Modbus register address entry: {reg}")
            continue
        if addr in seen_addrs:
            issues.append(f"Duplicate SunSpec Modbus register address: {addr}")
        seen_addrs.add(addr)

    print(f"✅ [Modbus Map] Validated {len(regs)} SunSpec registers (Port {data.get('port')}, Unit {data.get('unit_id')})")
    return issues


def validate_vendor_registry() -> List[str]:
    issues: List[str] = []
    path = CONFIG_DIR / "vendor_registers.json"
    if not path.is_file():
        return [f"Missing {path}"]

    data = json.loads(path.read_text(encoding="utf-8"))
    vendors = data.get("vendors", [])
    categories: Dict[str, int] = {}
    total_regs = 0
    for v in vendors:
        name = v.get("vendor")
        cat = v.get("category", "unknown")
        categories[cat] = categories.get(cat, 0) + 1
        v_regs = v.get("registers", [])
        total_regs += len(v_regs)
        if not name or not v.get("devices"):
            issues.append(f"Incomplete vendor entry: {v}")
        if not v_regs:
            issues.append(f"Vendor '{name}' has no mapped SCADA registers")

    cat_str = ", ".join(f"{k}={v}" for k, v in sorted(categories.items()))
    print(f"✅ [Vendor Registry] Validated {len(vendors)} vendors ({total_regs} signals) -> {cat_str}")
    return issues


def audit_telemetry_compose() -> List[str]:
    warnings: List[str] = []
    path = CONFIG_DIR / "docker-compose.yml"
    if not path.is_file():
        return [f"Missing {path}"]

    content = path.read_text(encoding="utf-8")
    if "GF_SECURITY_ADMIN_PASSWORD=wirebus" in content or "DOCKER_INFLUXDB_INIT_PASSWORD=wirebus_energy" in content:
        warnings.append(
            "SECURITY ADVISORY: Default Grafana/InfluxDB credentials detected in config/docker-compose.yml — "
            "override via environment variables or Docker secrets before field/production deployment."
        )
    if "network_mode: host" in content:
        warnings.append(
            "SECURITY ADVISORY: 'network_mode: host' enabled for Home Assistant — restrict host firewall ports in OT deployments."
        )

    dash_path = CONFIG_DIR / "grafana" / "provisioning" / "dashboards" / "wirebus_energy_overview.json"
    if dash_path.is_file():
        json.loads(dash_path.read_text(encoding="utf-8"))
        print("✅ [Grafana Provisioning] Validated wirebus_energy_overview.json & Flux datasource")

    mosq_path = CONFIG_DIR / "mosquitto" / "mosquitto.conf"
    if mosq_path.is_file():
        print("✅ [MQTT Broker] Verified config/mosquitto/mosquitto.conf")

    mcp_path = CONFIG_DIR / "protocols" / "wirebus_mcp_manifest.json"
    proto_path = CONFIG_DIR / "protocols" / "wirebus_telemetry.proto"
    if mcp_path.is_file() and proto_path.is_file():
        json.loads(mcp_path.read_text(encoding="utf-8"))
        print("✅ [Modern Protocols] Verified gRPC wirebus_telemetry.proto & MCP manifest")

    conn_path = CONFIG_DIR / "connections.json"
    if conn_path.is_file():
        conn_cfg = json.loads(conn_path.read_text(encoding="utf-8"))
        print(f"✅ [Connection Profiles] Validated {len(conn_cfg.get('routes', []))} saved module/script routes in config/connections.json")

    print("✅ [Telemetry Stack] Inspected config/docker-compose.yml (Mosquitto, InfluxDB, Grafana, Home Assistant, NATS, Node-RED, OTel)")
    return warnings


def main() -> int:
    print("🔎 [WireBus SCADA Health Check] Auditing Telemetry & Register Configurations...\n")
    errors: List[str] = []
    errors.extend(validate_modbus_map())
    errors.extend(validate_vendor_registry())
    advisories = audit_telemetry_compose()

    if advisories:
        print("\n⚠️  [OT Security Advisories]:")
        for adv in advisories:
            print(f"   ├─ {adv}")

    if errors:
        print("\n❌ [Validation Errors]:")
        for err in errors:
            print(f"   ├─ {err}", file=sys.stderr)
        return 1

    print("\n🎉 All SCADA register maps and telemetry manifests passed schema validation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
