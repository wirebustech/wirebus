#!/usr/bin/env python3
"""
WireBus Connect — Modern Device, Bus, System & Framework Connectivity CLI
=========================================================================
Inspects local Linux communication hardware safely (read-only), tests wire-level
protocol frames, demonstrates canonical telemetry bridging across modern
frameworks, and prints framework integration matrices.

Usage:
  python3 scripts/wirebus_connect.py discover [--json]
  python3 scripts/wirebus_connect.py test-frame <all|dnp3|lorawan|matter|ieee2030_5|openadr3|ocpp201|ot|frameworks>
  python3 scripts/wirebus_connect.py bridge-demo [--json]
  python3 scripts/wirebus_connect.py frameworks [--json]
"""

import argparse
import importlib.util
import json
import os
import shutil
import socket
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
MOD31_PATH = REPO_ROOT / "modules" / "31-modern-protocols-connectivity" / "modern_connectivity_suite.py"
BUS_PATH = REPO_ROOT / "scripts" / "wirebus_bus.py"


def _load_mod31() -> Any:
    spec = importlib.util.spec_from_file_location("wirebus_mod31", str(MOD31_PATH))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load Module 31 at {MOD31_PATH}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_bus() -> Any:
    spec = importlib.util.spec_from_file_location("wirebus_bus_cli", str(BUS_PATH))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load wirebus_bus at {BUS_PATH}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _glob_paths(base: str, prefixes: List[str]) -> List[str]:
    root = Path(base)
    if not root.is_dir():
        return []
    found: List[str] = []
    try:
        for entry in sorted(root.iterdir()):
            if any(entry.name.startswith(p) for p in prefixes):
                found.append(str(entry))
    except OSError:
        return []
    return found


def discover_linux_interfaces() -> Dict[str, Any]:
    """Safely discovers local Linux communication interfaces & protocol tools (read-only)."""
    serial_ports = _glob_paths("/dev", ["ttyUSB", "ttyACM", "ttyAMA", "ttyS0", "wirebus-"])
    can_ifaces = _glob_paths("/sys/class/net", ["can", "vcan", "slcan"])
    wg_ifaces = _glob_paths("/sys/class/net", ["wg"])
    bt_adapters = _glob_paths("/sys/class/bluetooth", ["hci"])
    i2c_buses = _glob_paths("/dev", ["i2c-"])
    spi_buses = _glob_paths("/dev", ["spidev"])
    usbtmc_devs = _glob_paths("/dev", ["usbtmc"])

    cli_tools = [
        "mosquitto_pub",
        "candump",
        "avahi-browse",
        "bluetoothctl",
        "wg",
        "socat",
        "protoc",
        "i2cdetect",
        "docker",
    ]
    available_tools = {tool: (shutil.which(tool) is not None) for tool in cli_tools}

    py_protocol_libs = [
        "pymodbus",
        "paho",
        "asyncua",
        "ocpp",
        "websockets",
        "serial",
        "can",
        "bleak",
        "zeroconf",
        "grpc",
        "opentelemetry",
        "nats",
        "mcp",
    ]
    python_libs = {lib: (importlib.util.find_spec(lib) is not None) for lib in py_protocol_libs}

    return {
        "host_os": os.uname().sysname if hasattr(os, "uname") else sys.platform,
        "hardware_interfaces": {
            "serial_rs485_p1_vedirect": serial_ports,
            "socketcan_bms_ev": [Path(p).name for p in can_ifaces],
            "wireguard_ot_vpn": [Path(p).name for p in wg_ifaces],
            "bluetooth_ble_adapters": [Path(p).name for p in bt_adapters],
            "i2c_embedded_buses": i2c_buses,
            "spi_embedded_buses": spi_buses,
            "usbtmc_lab_instruments": usbtmc_devs,
        },
        "os_protocol_binaries": available_tools,
        "python_protocol_libraries": python_libs,
        "contracts": {
            "grpc_proto": "config/protocols/wirebus_telemetry.proto",
            "mcp_manifest": "config/protocols/wirebus_mcp_manifest.json",
            "udev_rules": "config/linux-hardware/99-wirebus-energy-devices.rules",
            "kernel_modules": "config/linux-hardware/wirebus-protocols.conf",
            "wireguard_template": "config/linux-hardware/wirebus-wg0.conf.example",
        },
    }


def build_framework_matrix() -> Dict[str, Any]:
    """Returns WireBus integration map for modern device ecosystems & software frameworks."""
    return {
        "smart_home_and_hem": [
            {"name": "Matter 1.3/1.4 & Thread", "transport": "IPv6 / 6LoWPAN / mDNS", "clusters": "0x0090, 0x0091, 0x0098, 0x0099"},
            {"name": "Home Assistant & ESPHome", "transport": "MQTT v5 / Native API / REST", "endpoint": "http://127.0.0.1:8123"},
            {"name": "Zigbee 3.0 & BLE GATT", "transport": "USB RCP (/dev/wirebus-thread-zigbee) / BlueZ", "profiles": "SE / ESS 0x181A"},
        ],
        "utility_grid_and_ev": [
            {"name": "IEEE 2030.5 (SEP 2.0 / CA Rule 21)", "transport": "HTTPS mTLS 1.3", "identity": "LFDI + SFDI"},
            {"name": "OpenADR 3.0", "transport": "REST / JSON + OAuth2 Bearer", "objects": "PROGRAM, EVENT, REPORT"},
            {"name": "OCPP 2.0.1 / 2.1 & ISO 15118-20", "transport": "WSS JSON-RPC / TLS 1.3 BPT", "capability": "Plug & Charge + V2G"},
            {"name": "DNP3 (IEEE 1815) & IEC 61850", "transport": "TCP/Serial CRC-16 & L2 GOOSE/MMS", "domain": "Substation & Microgrid Protection"},
        ],
        "industrial_ot_and_building": [
            {"name": "OPC UA (IEC 62541)", "transport": "opc.tcp Basic256Sha256", "endpoint": "opc.tcp://127.0.0.1:4840/wirebus/server/"},
            {"name": "MQTT v5.0 / Sparkplug B", "transport": "TCP/TLS 1883/8883", "topic_pattern": "spBv1.0/{group}/DDATA/{node}/{device}"},
            {"name": "BACnet/SC & KNX", "transport": "WSS TLS 1.3 / UDP", "domain": "Commercial HVAC & Smart Buildings"},
            {"name": "LoRaWAN (CayenneLPP) & SocketCAN", "transport": "Sub-GHz ISM / CAN-FD", "domain": "Field Sensors & LiFePO4 BMS"},
        ],
        "cloud_robotics_and_ai_frameworks": [
            {"name": "gRPC / Protocol Buffers v3", "contract": "config/protocols/wirebus_telemetry.proto", "service": "wirebus.telemetry.v1.TelemetryBus"},
            {"name": "CloudEvents v1.0 (Kafka / NATS / EventBridge)", "spec": "specversion=1.0", "type": "io.wirebus.telemetry.v1"},
            {"name": "OpenTelemetry (OTLP)", "transport": "HTTP/gRPC 4317/4318", "targets": "Grafana, Prometheus, Jaeger, Datadog"},
            {"name": "ROS 2 (DDS) & Eclipse Zenoh", "topic": "/wirebus/microgrid/telemetry", "domain": "Autonomous Energy Robotics & Edge Fleet"},
            {"name": "Model Context Protocol (MCP)", "contract": "config/protocols/wirebus_mcp_manifest.json", "domain": "AI Agents (Gemini, Claude, Antigravity, LangChain)"},
            {"name": "Node-RED & Ignition SCADA", "transport": "MQTT Sparkplug B / OPC UA / HTTP", "compose_profile": "docker compose --profile comms up"},
        ],
    }


def run_bridge_demo() -> Dict[str, Any]:
    """Translates raw field telemetry (DNP3 + LoRaWAN) into CloudEvents, OTLP, Sparkplug B & MCP."""
    m31 = _load_mod31()
    dnp3 = m31.verify_dnp3_frame(m31.build_dnp3_link_frame(dest=10, src=1))
    lpp = m31.decode_cayenne_lpp(m31.encode_cayenne_lpp(temp_c=29.5, bus_voltage_v=53.1, inverter_current_a=24.0))
    power_kw = round((lpp["channels"][2]["value"] * lpp["channels"][3]["value"]) / 1000.0, 3)

    ot = m31.build_industrial_ot_envelopes(net_power_kw=power_kw, freq_hz=60.0)
    fw = m31.build_modern_framework_envelopes(net_power_kw=power_kw, soc_pct=81.5)
    return {
        "pipeline": "Raw Field Frame -> Canonical Telemetry -> Multi-Framework Fan-Out",
        "ingress": {
            "dnp3_crc16_valid": dnp3["valid"],
            "lorawan_bus_voltage_v": lpp["channels"][2]["value"],
            "lorawan_current_a": lpp["channels"][3]["value"],
            "derived_dc_power_kw": power_kw,
        },
        "egress": {
            "sparkplug_b_topic": ot["mqtt_sparkplug_b"]["topic"],
            "cloudevents_type": fw["cloudevents_v1"]["type"],
            "otlp_metric_count": len(fw["opentelemetry_otlp"]["resourceMetrics"][0]["scopeMetrics"][0]["metrics"]),
            "mcp_tool": fw["mcp_ai_agent_rpc"]["params"]["name"],
            "grpc_service": fw["grpc_and_ros2_dds"]["grpc_service"],
        },
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="WireBus Connect — Modern Protocol & Framework CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_disc = sub.add_parser("discover", help="Inspect local Linux communication hardware and tools")
    p_disc.add_argument("--json", action="store_true", help="Emit JSON output")

    p_test = sub.add_parser("test-frame", help="Run wire-level frame encoding/validation self-tests")
    p_test.add_argument(
        "protocol",
        choices=["all", "dnp3", "lorawan", "matter", "ieee2030_5", "openadr3", "ocpp201", "ot", "frameworks"],
        default="all",
        nargs="?",
    )

    p_bridge = sub.add_parser("bridge-demo", help="Run end-to-end raw-to-framework protocol bridge demo")
    p_bridge.add_argument("--json", action="store_true", help="Emit JSON output")

    p_fw = sub.add_parser("frameworks", help="Show supported modern device & software framework matrix")
    p_fw.add_argument("--json", action="store_true", help="Emit JSON output")

    p_ports = sub.add_parser("ports", help="List & scan ALL physical communication ports (RS-485/422/232, RJ45, HART, CAN, I2C, SPI, BLE, Thread, etc.)")
    p_ports.add_argument("--json", action="store_true", help="Emit JSON output")

    p_protos = sub.add_parser("protocols", help="List all 24+ universal WireBus communication protocols & URI schemes")
    p_protos.add_argument("--json", action="store_true", help="Emit JSON output")

    p_send = sub.add_parser("send", help="Run ANY module (01-31/all), vendor driver, or example script and transmit over any protocol & port")
    p_send.add_argument("target", help="Module (e.g. 27, all), driver (driver:victron, drivers), example (examples), or 'everything'")
    p_send.add_argument("--protocol", default="mqtt", help="Protocol (mqtt, sparkplugb, hart, hart-ip, modbus-tcp, modbus-rtu, iec104, mbus, dnp3, influxdb, cloudevents, otlp, mcp, etc.)")
    p_send.add_argument("--endpoint", default="dry-run", help="URI: mqtt://host:port/topic, tcp://host:port, udp://host:port, hart-ip://host:5094, http://..., serial:///dev/..., rs485:///dev/..., hart:///dev/..., or dry-run")
    p_send.add_argument("--baud", type=int, default=9600, help="Baud rate for serial/RS-485/RS-422/RS-232/HART")
    p_send.add_argument("--dry-run", action="store_true", help="Encode frames without opening external sockets or serial ports")
    p_send.add_argument("--json", action="store_true", help="Emit JSON output")

    p_listen = sub.add_parser("listen", help="Localhost-only UDP/TCP telemetry listener for testing live frames (HART-IP, Modbus, JSON)")
    p_listen.add_argument("--transport", choices=["udp", "tcp"], default="udp")
    p_listen.add_argument("--port", type=int, default=5094, help="Localhost port to bind (default 5094 HART-IP)")
    p_listen.add_argument("--max-messages", type=int, default=1, help="Stop after receiving N messages")
    p_listen.add_argument("--timeout", type=float, default=5.0, help="Socket timeout in seconds")

    args = parser.parse_args(argv)

    if args.command == "discover":
        info = discover_linux_interfaces()
        if args.json:
            print(json.dumps(info, indent=2))
            return 0
        print("🔌 [WireBus Connect] Host Hardware & Protocol Bus Discovery")
        for key, vals in info["hardware_interfaces"].items():
            print(f"   ├─ {key:<26}: {vals if vals else 'none detected'}")
        ready_bins = [k for k, v in info["os_protocol_binaries"].items() if v]
        ready_py = [k for k, v in info["python_protocol_libraries"].items() if v]
        print(f"   ├─ OS Protocol Tools Ready   : {ready_bins}")
        print(f"   └─ Python Protocol Libs Ready: {ready_py}")
        return 0

    if args.command == "test-frame":
        m31 = _load_mod31()
        full = m31.run_modern_connectivity_suite(json_out=False) if args.protocol == "all" else None
        if full is not None:
            return 0
        key_map = {
            "dnp3": lambda: m31.verify_dnp3_frame(m31.build_dnp3_link_frame(dest=10, src=1)),
            "lorawan": lambda: m31.decode_cayenne_lpp(m31.encode_cayenne_lpp(31.4, 52.84, 18.25)),
            "matter": lambda: m31.build_matter_energy_report(7360.0, 240.2, 30.64),
            "ieee2030_5": lambda: m31.build_utility_der_payloads()["ieee_2030_5"],
            "openadr3": lambda: m31.build_utility_der_payloads()["openadr_3_0"],
            "ocpp201": lambda: m31.build_ocpp_iso15118_v2g_frame(),
            "ot": lambda: m31.build_industrial_ot_envelopes(),
            "frameworks": lambda: m31.build_modern_framework_envelopes(),
        }
        print(json.dumps(key_map[args.protocol](), indent=2))
        return 0

    if args.command == "bridge-demo":
        res = run_bridge_demo()
        if args.json:
            print(json.dumps(res, indent=2))
            return 0
        print("🌉 [WireBus Protocol Bridge] Field Hardware -> Modern Cloud/OT/AI Fan-Out")
        print(f"   ├─ Ingress: DNP3 CRC Valid={res['ingress']['dnp3_crc16_valid']} | LoRaWAN DC={res['ingress']['derived_dc_power_kw']} kW")
        print(f"   ├─ Sparkplug B: {res['egress']['sparkplug_b_topic']}")
        print(f"   ├─ CloudEvents: {res['egress']['cloudevents_type']} | OTLP Metrics={res['egress']['otlp_metric_count']}")
        print(f"   └─ gRPC/MCP:    {res['egress']['grpc_service']} | MCP Tool={res['egress']['mcp_tool']} ✅")
        return 0

    if args.command == "frameworks":
        matrix = build_framework_matrix()
        if args.json:
            print(json.dumps(matrix, indent=2))
            return 0
        print("🧩 [WireBus Modern Device, System & Framework Integration Matrix]")
        for group, items in matrix.items():
            print(f"\n  [{group}]")
            for item in items:
                print(f"   ├─ {item['name']}")
        return 0

    if args.command == "ports":
        bus = _load_bus()
        port_info = bus.scan_live_ports()
        if args.json:
            print(json.dumps(port_info, indent=2))
            return 0
        print("🔌 [WireBus Physical Ports & Communication HAL]")
        for grp, entries in port_info["catalog"].items():
            print(f"\n  [{grp}]")
            for e in entries:
                print(f"   ├─ {e['port']}")
        print(f"\n  [live host scan] RJ45/Wi-Fi={port_info['rj45_ethernet_and_wifi']} | Serial/RS-485/HART={port_info['serial_rs485_rs422_rs232_hart_p1']} | CAN={port_info['socketcan_and_canfd']}")
        return 0

    if args.command == "protocols":
        bus = _load_bus()
        payload = {
            "protocols": bus.SUPPORTED_PROTOCOLS,
            "uri_schemes": ["mqtt://", "mosquitto://", "tcp://", "udp://", "hart-ip://", "http://", "https://", "serial:///dev/...", "rs485:///dev/...", "rs422:///dev/...", "rs232:///dev/...", "hart:///dev/...", "dry-run"],
        }
        if args.json:
            print(json.dumps(payload, indent=2))
            return 0
        print(f"📡 [WireBus Universal Protocols ({len(payload['protocols'])})]: {', '.join(payload['protocols'])}")
        print(f"🔗 [Supported Transport URIs]: {', '.join(payload['uri_schemes'])}")
        return 0

    if args.command == "send":
        bus = _load_bus()
        res = bus.execute_and_publish(
            target=args.target,
            protocol=args.protocol,
            endpoint=args.endpoint,
            baudrate=args.baud,
            dry_run=args.dry_run,
        )
        if args.json:
            print(json.dumps(res, indent=2))
            return 0 if res["succeeded"] == res["total_targets"] else 1
        print(f"📡 [WireBus Send] Dispatched {res['succeeded']}/{res['total_targets']} target(s) via {args.protocol} -> {args.endpoint}")
        for d in res["dispatches"]:
            badge = "✅" if d.get("ok") else "❌"
            print(f"   ├─ {badge} {d['target']} ({d.get('payload_bytes', 0)} B)")
        return 0 if res["succeeded"] == res["total_targets"] else 1

    if args.command == "listen":
        received: List[Dict[str, Any]] = []
        if args.transport == "udp":
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.settimeout(args.timeout)
                sock.bind(("127.0.0.1", args.port))
                for _ in range(args.max_messages):
                    data, addr = sock.recvfrom(65535)
                    received.append({"from": f"{addr[0]}:{addr[1]}", "bytes": len(data), "hex": data[:64].hex()})
        else:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
                srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                srv.settimeout(args.timeout)
                srv.bind(("127.0.0.1", args.port))
                srv.listen(4)
                for _ in range(args.max_messages):
                    conn, addr = srv.accept()
                    with conn:
                        conn.settimeout(args.timeout)
                        data = conn.recv(65535)
                        received.append({"from": f"{addr[0]}:{addr[1]}", "bytes": len(data), "hex": data[:64].hex()})
        print(json.dumps({"transport": args.transport, "port": args.port, "received": received}, indent=2))
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
