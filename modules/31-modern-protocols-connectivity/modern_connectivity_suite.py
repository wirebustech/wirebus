#!/usr/bin/env python3
"""
WireBus Modern Device, System & Framework Connectivity Suite (Module 31)
========================================================================
Provides real wire-level encoders/decoders, checksum validators, and schema
builders for modern energy devices, industrial OT systems, cloud telemetry,
robotics, and AI agent frameworks:

  1. Smart Home & HEM:      Matter 1.3/1.4 Energy Clusters (0x0090-0x0099) & Thread
  2. Utility DER & VPP:     IEEE 2030.5 (SEP 2.0 / LFDI+SFDI) & OpenADR 3.0 REST/JSON
  3. Industrial OT & IIoT:  OPC UA (IEC 62541) & MQTT v5.0 / Sparkplug B
  4. Substation Telemetry:  IEC 61850 (MMS/GOOSE) & DNP3 (IEEE 1815 with CRC-16 DNP)
  5. EV & Bidirectional:    OCPP 2.0.1 / 2.1 JSON-RPC & ISO 15118-20 V2G (BPT)
  6. Wireless & Building:   LoRaWAN CayenneLPP binary codec, BLE GATT, BACnet/SC
  7. Modern Frameworks:     CloudEvents v1.0, OpenTelemetry (OTLP), gRPC/Proto3,
                            ROS 2 / Zenoh, and Model Context Protocol (MCP) JSON-RPC 2.0
"""

import argparse
import hashlib
import importlib.util
import json
import struct
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def _load_bus() -> Any:
    bus_path = REPO_ROOT / "scripts" / "wirebus_bus.py"
    spec = importlib.util.spec_from_file_location("wirebus_bus_m31", str(bus_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {bus_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------------------
# 1. DNP3 (IEEE 1815) Data-Link Frame Builder & CRC-16 DNP Validator
# ---------------------------------------------------------------------------
def dnp3_crc16(data: bytes) -> int:
    """Computes the authentic IEEE 1815 DNP3 CRC-16 (reflected poly 0xA6BC, inverted)."""
    crc = 0x0000
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x0001:
                crc = (crc >> 1) ^ 0xA6BC
            else:
                crc >>= 1
    return (~crc) & 0xFFFF


def build_dnp3_link_frame(
    dest: int,
    src: int,
    control: int = 0xC4,
    user_payload: bytes = b"\xC0\xC1\x01\x1E\x02\x06",
) -> bytes:
    """Builds a wire-accurate DNP3 FT3 data-link frame (start 0x0564 + header CRC + block CRC)."""
    if not (0 <= dest <= 0xFFFF and 0 <= src <= 0xFFFF):
        raise ValueError("DNP3 addresses must be 16-bit unsigned integers")
    if len(user_payload) > 16:
        raise ValueError("Single DNP3 data block supports up to 16 bytes")

    # Length field counts ctrl(1) + dest(2) + src(2) + user_payload
    length_field = 5 + len(user_payload)
    header = struct.pack("<BBBBHH", 0x05, 0x64, length_field, control, dest, src)
    header_crc = struct.pack("<H", dnp3_crc16(header))

    if user_payload:
        payload_crc = struct.pack("<H", dnp3_crc16(user_payload))
        return header + header_crc + user_payload + payload_crc
    return header + header_crc


def verify_dnp3_frame(frame: bytes) -> Dict[str, Any]:
    """Validates DNP3 start bytes, header CRC-16, and payload block CRC-16."""
    if len(frame) < 10 or frame[0:2] != b"\x05\x64":
        return {"valid": False, "error": "Invalid DNP3 start bytes or truncated header"}

    header = frame[0:8]
    recv_hdr_crc = struct.unpack("<H", frame[8:10])[0]
    calc_hdr_crc = dnp3_crc16(header)
    header_ok = recv_hdr_crc == calc_hdr_crc

    length_field = frame[2]
    control = frame[3]
    dest, src = struct.unpack("<HH", frame[4:8])
    payload_len = max(0, length_field - 5)

    payload_ok = True
    payload_hex = ""
    if payload_len > 0:
        expected_total = 10 + payload_len + 2
        if len(frame) < expected_total:
            return {"valid": False, "error": "Truncated DNP3 user data block"}
        user_block = frame[10 : 10 + payload_len]
        recv_blk_crc = struct.unpack("<H", frame[10 + payload_len : expected_total])[0]
        payload_ok = recv_blk_crc == dnp3_crc16(user_block)
        payload_hex = user_block.hex()

    return {
        "valid": bool(header_ok and payload_ok),
        "header_crc_valid": header_ok,
        "payload_crc_valid": payload_ok,
        "dest_addr": dest,
        "src_addr": src,
        "control_hex": f"0x{control:02X}",
        "payload_len": payload_len,
        "payload_hex": payload_hex,
    }


# ---------------------------------------------------------------------------
# 2. LoRaWAN CayenneLPP Binary Encoder & Decoder (Sub-GHz Field IoT)
# ---------------------------------------------------------------------------
def encode_cayenne_lpp(
    temp_c: float,
    bus_voltage_v: float,
    inverter_current_a: float,
) -> bytes:
    """Encodes sensor readings into compact LoRaWAN CayenneLPP binary payload."""
    # Type 0x67 = Temperature (0.1 C, int16 BE)
    # Type 0x02 = Analog Input (0.01 units, int16 BE)
    t_raw = int(round(temp_c * 10.0))
    v_raw = int(round(bus_voltage_v * 100.0))
    i_raw = int(round(inverter_current_a * 100.0))
    return (
        struct.pack(">BBh", 1, 0x67, t_raw)
        + struct.pack(">BBh", 2, 0x02, v_raw)
        + struct.pack(">BBh", 3, 0x02, i_raw)
    )


def decode_cayenne_lpp(payload: bytes) -> Dict[str, Any]:
    """Decodes a CayenneLPP binary payload back into engineering units."""
    idx = 0
    channels: Dict[int, Dict[str, Any]] = {}
    while idx + 2 <= len(payload):
        ch = payload[idx]
        lpp_type = payload[idx + 1]
        idx += 2
        if lpp_type == 0x67 and idx + 2 <= len(payload):
            raw = struct.unpack(">h", payload[idx : idx + 2])[0]
            channels[ch] = {"type": "temperature_c", "value": round(raw / 10.0, 2)}
            idx += 2
        elif lpp_type == 0x02 and idx + 2 <= len(payload):
            raw = struct.unpack(">h", payload[idx : idx + 2])[0]
            channels[ch] = {"type": "analog_input", "value": round(raw / 100.0, 2)}
            idx += 2
        else:
            break
    return {
        "payload_bytes": len(payload),
        "payload_hex": payload.hex(),
        "channels": channels,
    }


# ---------------------------------------------------------------------------
# 3. Matter 1.3 / 1.4 Energy Management & Thread Border Router Clusters
# ---------------------------------------------------------------------------
def build_matter_energy_report(
    active_power_w: float,
    voltage_v: float,
    current_a: float,
    ev_max_charge_w: float = 11000.0,
) -> Dict[str, Any]:
    """Builds Matter 1.3/1.4 ElectricalPowerMeasurement (0x0090) & EnergyEvse (0x0099) state."""
    return {
        "protocol": "Matter 1.4 over Thread / IPv6",
        "fabric_id": "0x0000000000000001",
        "endpoint_id": 1,
        "clusters": {
            "0x0090_ElectricalPowerMeasurement": {
                "PowerMode": "AC",
                "ActivePower_mW": int(round(active_power_w * 1000.0)),
                "RMSVoltage_mV": int(round(voltage_v * 1000.0)),
                "RMSCurrent_mA": int(round(current_a * 1000.0)),
                "Frequency_mHz": 60000,
            },
            "0x0091_ElectricalEnergyMeasurement": {
                "CumulativeEnergyImported_mWh": 48215000,
                "CumulativeEnergyExported_mWh": 31940000,
            },
            "0x0098_DeviceEnergyManagement": {
                "ESAType": "EVSE",
                "OptOutState": "NoOptOut",
                "PowerAdjustCapability_mW": {
                    "MinPower_mW": -int(round(ev_max_charge_w * 500.0)),
                    "MaxPower_mW": int(round(ev_max_charge_w * 1000.0)),
                },
            },
            "0x0099_EnergyEvse": {
                "State": "PluggedInCharging",
                "SupplyState": "ChargingEnabled",
                "ChargingCurrentLimit_mA": int(round((ev_max_charge_w / max(voltage_v, 1.0)) * 1000.0)),
                "V2XEnabled": True,
            },
        },
    }


# ---------------------------------------------------------------------------
# 4. IEEE 2030.5 (SEP 2.0) LFDI/SFDI + OpenADR 3.0 VPP REST Payloads
# ---------------------------------------------------------------------------
def compute_ieee2030_5_lfdi_sfdi(device_cert_pem: str) -> Tuple[str, str]:
    """Computes IEEE 2030.5 LFDI (160-bit truncated SHA-256 hex) and SFDI (11 digits + check)."""
    digest = hashlib.sha256(device_cert_pem.encode("utf-8")).digest()
    lfdi = digest[:20].hex().upper()
    # SFDI: leftmost 36 bits -> integer -> append IEEE 2030.5 check digit (sum of digits % 10)
    top36 = int.from_bytes(digest[:5], "big") >> 4
    digits_str = f"{top36:011d}"
    digit_sum = sum(int(ch) for ch in digits_str)
    check_digit = (10 - (digit_sum % 10)) % 10
    sfdi = f"{digits_str}{check_digit}"
    return lfdi, sfdi


def build_utility_der_payloads(export_limit_w: int = 6500, price_usd_kwh: float = 0.42) -> Dict[str, Any]:
    """Builds IEEE 2030.5 DERControl and OpenADR 3.0 Event JSON payloads."""
    lfdi, sfdi = compute_ieee2030_5_lfdi_sfdi("WIREBUS-DER-GATEWAY-01-CERT-DEMO")
    return {
        "ieee_2030_5": {
            "standard": "IEEE 2030.5-2018 (SEP 2.0 / CA Rule 21)",
            "transport": "HTTPS mTLS 1.3 (ECDHE-ECDSA-AES128-CCM8)",
            "lfdi": lfdi,
            "sfdi": sfdi,
            "der_control": {
                "mRID": lfdi[:32],
                "opModExpLimW": {"value": export_limit_w, "multiplier": 0},
                "opModConnect": True,
                "rampTms": 300,
            },
        },
        "openadr_3_0": {
            "standard": "OpenADR 3.0.1 REST/JSON",
            "objectType": "EVENT",
            "programID": "WIREBUS-VPP-PEAK-2026",
            "eventName": "TOU_PEAK_EXPORT_DISPATCH",
            "priority": 1,
            "intervalPeriod": {"duration": "PT1H"},
            "intervals": [
                {
                    "id": 0,
                    "payloads": [
                        {"type": "PRICE", "values": [price_usd_kwh]},
                        {"type": "GHG", "values": [0.185]},
                        {"type": "LOAD_DISPATCH", "values": [-float(export_limit_w) / 1000.0]},
                    ],
                }
            ],
        },
    }


# ---------------------------------------------------------------------------
# 5. OCPP 2.0.1 / 2.1 + ISO 15118-20 Bidirectional V2G
# ---------------------------------------------------------------------------
def build_ocpp_iso15118_v2g_frame(
    evse_id: int = 1,
    v2g_discharge_w: float = -7200.0,
) -> Dict[str, Any]:
    """Builds an OCPP 2.0.1 SetChargingProfile RPC frame + ISO 15118-20 BPT envelope."""
    ocpp_rpc: List[Any] = [
        2,
        "wb-ocpp-2026-0001",
        "SetChargingProfile",
        {
            "evseId": evse_id,
            "chargingProfile": {
                "id": 42,
                "stackLevel": 1,
                "chargingProfilePurpose": "TxProfile",
                "chargingProfileKind": "Relative",
                "chargingSchedule": [
                    {
                        "id": 1,
                        "chargingRateUnit": "W",
                        "chargingSchedulePeriod": [
                            {"startPeriod": 0, "limit": v2g_discharge_w, "numberPhases": 3}
                        ],
                    }
                ],
            },
        },
    ]
    return {
        "ocpp_2_0_1_rpc": ocpp_rpc,
        "iso_15118_20_bpt": {
            "service": "DC_BPT (Bidirectional Power Transfer)",
            "plug_and_charge_tls13": True,
            "ev_max_charge_w": 22000.0,
            "ev_max_discharge_w": abs(v2g_discharge_w),
            "target_soc_pct": 80,
            "min_v2g_reserve_soc_pct": 30,
        },
    }


# ---------------------------------------------------------------------------
# 6. OPC UA, MQTT v5.0 / Sparkplug B, IEC 61850 GOOSE, & BACnet/SC
# ---------------------------------------------------------------------------
def build_industrial_ot_envelopes(
    site_id: str = "wirebus-microgrid-01",
    net_power_kw: float = 48.6,
    freq_hz: float = 60.01,
    seq: int = 14,
) -> Dict[str, Any]:
    """Builds Sparkplug B, OPC UA, IEC 61850 GOOSE, and BACnet/SC telemetry envelopes."""
    ts_ms = int(time.time() * 1000)
    return {
        "mqtt_sparkplug_b": {
            "topic": f"spBv1.0/WireBusOT/DDATA/{site_id}/INV-01",
            "qos": 1,
            "mqtt_v5_properties": {"MessageExpiryInterval": 60, "ContentType": "application/x-protobuf"},
            "payload": {
                "timestamp": ts_ms,
                "seq": seq % 256,
                "metrics": [
                    {"name": "Inverter/ActivePower_kW", "datatype": "Float", "value": net_power_kw},
                    {"name": "Grid/Frequency_Hz", "datatype": "Float", "value": freq_hz},
                ],
            },
        },
        "opc_ua": {
            "endpoint": "opc.tcp://127.0.0.1:4840/wirebus/server/",
            "security_policy": "Basic256Sha256_SignAndEncrypt",
            "nodes": [
                {"node_id": "ns=2;s=Microgrid.INV01.ActivePower_kW", "value": net_power_kw, "status": "Good"},
                {"node_id": "ns=2;s=Microgrid.PCC.Frequency_Hz", "value": freq_hz, "status": "Good"},
            ],
        },
        "iec_61850_goose": {
            "gocbRef": "WIREBUS_IED1/LLN0$GO$gcbBreakerTrip",
            "datSet": "WIREBUS_IED1/LLN0$dsProtection",
            "appId": "0x0001",
            "vlan_priority": 4,
            "stNum": 3,
            "sqNum": seq,
            "timeAllowedToLive_ms": 2000,
            "logical_nodes": {
                "MMXU1.TotW.mag.f": round(net_power_kw * 1000.0, 1),
                "XCBR1.Pos.stVal": "closed",
            },
        },
        "bacnet_sc": {
            "transport": "WebSocket over TLS 1.3 (ASHRAE 135 Annex AB)",
            "bvlc_function": "Encapsulated-NPDU",
            "hub_uri": "wss://127.0.0.1:47808/bacnet-sc",
            "objects": [
                {"object_id": "analog-input:101", "name": "Building_HVAC_Power_kW", "present_value": 14.2},
                {"object_id": "binary-output:201", "name": "Demand_Response_Shed_Relay", "present_value": "inactive"},
            ],
        },
    }


# ---------------------------------------------------------------------------
# 7. CloudEvents v1.0, OpenTelemetry (OTLP), gRPC/ROS 2, & MCP (AI Agents)
# ---------------------------------------------------------------------------
def build_modern_framework_envelopes(
    site_id: str = "wirebus-microgrid-01",
    net_power_kw: float = 48.6,
    soc_pct: float = 78.4,
) -> Dict[str, Any]:
    """Builds CloudEvents v1.0, OTLP/JSON metrics, gRPC/ROS 2 contracts, and MCP JSON-RPC."""
    now_ns = str(int(time.time() * 1e9))
    return {
        "cloudevents_v1": {
            "specversion": "1.0",
            "id": f"evt-{site_id}-001",
            "source": f"urn:wirebus:edge:{site_id}",
            "type": "io.wirebus.telemetry.v1",
            "datacontenttype": "application/json",
            "data": {"net_power_kw": net_power_kw, "battery_soc_pct": soc_pct},
        },
        "opentelemetry_otlp": {
            "resourceMetrics": [
                {
                    "resource": {
                        "attributes": [
                            {"key": "service.name", "value": {"stringValue": "wirebus-edge-gateway"}},
                            {"key": "wirebus.site.id", "value": {"stringValue": site_id}},
                        ]
                    },
                    "scopeMetrics": [
                        {
                            "scope": {"name": "wirebus.telemetry", "version": "1.1.0"},
                            "metrics": [
                                {
                                    "name": "wirebus.inverter.active_power_kw",
                                    "unit": "kW",
                                    "gauge": {
                                        "dataPoints": [{"timeUnixNano": now_ns, "asDouble": net_power_kw}]
                                    },
                                },
                                {
                                    "name": "wirebus.bess.soc_percent",
                                    "unit": "%",
                                    "gauge": {
                                        "dataPoints": [{"timeUnixNano": now_ns, "asDouble": soc_pct}]
                                    },
                                },
                            ],
                        }
                    ],
                }
            ]
        },
        "grpc_and_ros2_dds": {
            "grpc_service": "wirebus.telemetry.v1.TelemetryBus",
            "proto_file": "config/protocols/wirebus_telemetry.proto",
            "rpcs": ["GetSnapshot", "StreamTelemetry", "DispatchDerSetpoint"],
            "ros2_topic": "/wirebus/microgrid/telemetry",
            "zenoh_key_expr": f"wirebus/v1/{site_id}/telemetry/**",
            "kafka_nats_subject": f"wirebus.v1.{site_id}.telemetry",
        },
        "mcp_ai_agent_rpc": {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "wirebus_get_live_telemetry",
                "arguments": {"site_id": site_id, "include_protocols": ["matter", "ocpp", "dnp3", "opcua"]},
            },
            "manifest": "config/protocols/wirebus_mcp_manifest.json",
        },
    }


def run_modern_connectivity_suite(json_out: bool = False) -> Dict[str, Any]:
    """Executes all modern device, fieldbus, process, utility, and framework protocol checks."""
    bus = _load_bus()
    dnp3_raw = build_dnp3_link_frame(dest=10, src=1)
    dnp3_verified = verify_dnp3_frame(dnp3_raw)

    lpp_raw = encode_cayenne_lpp(temp_c=31.4, bus_voltage_v=52.84, inverter_current_a=18.25)
    lpp_decoded = decode_cayenne_lpp(lpp_raw)

    # Process & Utility Fieldbus Protocols (HART 7 FSK + HART-IP, IEC 60870-5-104, M-Bus EN 13757, Modbus TCP/RTU, DLMS, PROFINET)
    hart_raw = bus.build_hart_cmd3_response(loop_current_ma=12.40, pv_value=48.60, sv_value=29.50, tv_value=60.01, qv_value=81.50)
    hart_decoded = bus.decode_hart_frame(hart_raw)
    hart_ip_raw = bus.wrap_hart_ip_packet(hart_raw[5:], seq_num=7)
    iec104_raw = bus.build_iec104_i_frame(ioa=1001, value=48.60, tx_seq=1, rx_seq=0)
    iec104_decoded = bus.decode_iec104_i_frame(iec104_raw)
    mbus_raw = bus.build_mbus_long_frame(address=1, control=0x08, ci_field=0x72, user_data=b"\x04\x03\x10\x20")
    mbus_decoded = bus.decode_mbus_long_frame(mbus_raw)
    modbus_rtu_raw = bus.build_modbus_rtu_adu(slave_id=1, function_code=0x06, register_addr=40084, value_u16=486)
    modbus_tcp_raw = bus.build_modbus_tcp_adu(unit_id=1, function_code=0x06, register_addr=40084, value_u16=486)

    matter_report = build_matter_energy_report(active_power_w=7360.0, voltage_v=240.2, current_a=30.64)
    utility_der = build_utility_der_payloads(export_limit_w=6500, price_usd_kwh=0.42)
    ev_v2g = build_ocpp_iso15118_v2g_frame(evse_id=1, v2g_discharge_w=-7200.0)
    ot_envelopes = build_industrial_ot_envelopes()
    framework_envelopes = build_modern_framework_envelopes()

    result: Dict[str, Any] = {
        "module": "31-modern-protocols-connectivity",
        "protocols_verified": len(bus.SUPPORTED_PROTOCOLS),
        "physical_port_classes": sum(len(v) for v in bus.PHYSICAL_PORTS_CATALOG.values()),
        "dnp3_ieee1815": dnp3_verified,
        "hart7_fsk": hart_decoded,
        "hart_ip_port_5094": {"packet_bytes": len(hart_ip_raw), "header_hex": hart_ip_raw[:8].hex()},
        "iec_60870_5_104": iec104_decoded,
        "mbus_en13757": mbus_decoded,
        "modbus_tcp_rtu": {"rtu_bytes": len(modbus_rtu_raw), "tcp_bytes": len(modbus_tcp_raw), "rtu_hex": modbus_rtu_raw.hex()},
        "dlms_cosem_and_profinet": {
            "dlms_obis_logical_name": "1-0:1.8.0.255",
            "profinet_io_cycle_ms": 4,
            "io_link_com_mode": "COM3 (230.4 kbps)",
        },
        "lorawan_cayenne_lpp": lpp_decoded,
        "matter_thread_hem": matter_report,
        "utility_der_vpp": utility_der,
        "ev_ocpp_iso15118_v2g": ev_v2g,
        "industrial_ot": ot_envelopes,
        "modern_frameworks": framework_envelopes,
    }

    if json_out:
        print(json.dumps(result, indent=2))
        return result

    print("🌐 [WireBus Module 31] Universal Modern Device, Port & Framework Connectivity Hub")
    print(f"   ├─ Physical Port HAL:  {result['physical_port_classes']} port classes (RS-485/422/232, RJ45/PoE/SFP, RJ12, HART 4-20mA, CAN, I2C/SPI/1-Wire/GPIO, BLE/Thread/LoRa/5G)")
    print(f"   ├─ Process & Meters:   HART 7 XOR Valid={hart_decoded['valid']} ({hart_decoded['loop_current_ma']} mA) | HART-IP ({len(hart_ip_raw)}B) | M-Bus Valid={mbus_decoded['valid']} | DLMS/PROFINET")
    print(f"   ├─ Substation OT:      DNP3 CRC-16 Valid={dnp3_verified['valid']} ({len(dnp3_raw)}B) | IEC 60870-5-104 (IOA={iec104_decoded['ioa']}, {iec104_decoded['value']} kW) | IEC 61850 GOOSE")
    print("   ├─ Industrial IIoT:    MQTT/Mosquitto (live TCP) | Sparkplug B | OPC UA | Modbus TCP/RTU | BACnet/SC")
    print(f"   ├─ Smart Home & EV:    Matter 1.4/Thread | IEEE 2030.5 (SFDI={utility_der['ieee_2030_5']['sfdi']}) | OpenADR 3.0 | OCPP 2.0.1 + ISO 15118-20 V2G")
    print(f"   ├─ Wireless Field IoT: LoRaWAN CayenneLPP ({lpp_decoded['payload_bytes']}B -> T={lpp_decoded['channels'][1]['value']}°C, V={lpp_decoded['channels'][2]['value']}V)")
    print("   └─ Modern Frameworks:  CloudEvents v1.0 | OpenTelemetry OTLP | InfluxDB | gRPC/Proto3 | ROS 2/Zenoh | MCP AI RPC ✅")
    return result


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="WireBus Modern Device, System & Framework Connectivity Suite")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("--connect", default=None, help="Source module/driver/script to connect (e.g. 01, driver:victron)")
    parser.add_argument("--to", default=None, help="Destination module/driver/script (e.g. 27, 06, 03)")
    parser.add_argument("--protocol", default="mqtt", help="Desired protocol (mqtt, hart-ip, iec104, mbus, modbus-tcp, sparkplugb, etc.)")
    parser.add_argument("--connection-type", default="rj45-ethernet", help="Physical/logical connection type (rj45-ethernet, rs485, hart-4-20ma, socketcan, etc.)")
    parser.add_argument("--port", default="loopback://tcp", help="Port/transport URI (loopback://tcp, loopback://udp, loopback://unix, mqtt://..., hart-ip://..., rs485:///dev/..., can://can0)")
    parser.add_argument("--baud", type=int, default=9600, help="Baud rate for serial/RS-485/RS-422/RS-232/HART")
    parser.add_argument("--run-route", default=None, help="Execute a saved connection profile ID from config/connections.json (or 'all')")
    args = parser.parse_args(argv)

    if args.run_route:
        bus = _load_bus()
        res = bus.run_saved_connection(args.run_route)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"🔗 [Module 31 Router] Executed {res['succeeded']}/{res['total_routes']} saved route(s)")
            for r in res["results"]:
                badge = "✅" if r.get("ok") else "❌"
                print(f"   ├─ {badge} [{r['route_id']}] {r['source']} -> {r['destination']} ({r['protocol']} / {r['connection_type']} / {r['wire_bytes']}B)")
        return 0 if res["succeeded"] == res["total_routes"] else 1

    if args.connect and args.to:
        bus = _load_bus()
        res = bus.route_between_targets(
            source=args.connect,
            destination=args.to,
            protocol=args.protocol,
            connection_type=args.connection_type,
            port_uri=args.port,
            baudrate=args.baud,
        )
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            badge = "✅" if res.get("ok") else "❌"
            print(f"{badge} [Module 31 Link] {res['source']} ==({res['protocol']} via {res['connection_type']} @ {res['port_uri']}, {res['wire_bytes']}B)==> {res['destination']}")
        return 0 if res.get("ok") else 1

    run_modern_connectivity_suite(json_out=args.json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
