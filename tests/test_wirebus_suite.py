#!/usr/bin/env python3
"""
WireBus Physics, Billing, Protocol & Security Regression Test Suite
Run via: pytest -v tests/  (or python3 -m unittest discover -s tests -v)
"""

import importlib.util
import json
import socket
import struct
import subprocess
import sys
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_module_from_path(name: str, rel_path: str) -> Any:
    """Dynamically loads a repository Python script as a module for unit testing."""
    path = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, str(path))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


class TestWireBusModulesAndPhysics(unittest.TestCase):
    """Validates all 31 functional modules, physics invariants, billing, and protocols."""

    def test_all_31_modules_emit_valid_json(self) -> None:
        mod_dirs = sorted(p for p in (REPO_ROOT / "modules").iterdir() if p.is_dir())
        self.assertEqual(len(mod_dirs), 31, "Expected 31 functional module directories")
        for mod_dir in mod_dirs:
            py_files = sorted(p for p in mod_dir.iterdir() if p.suffix == ".py" and not p.name.startswith("_"))
            self.assertTrue(py_files, f"No .py script in {mod_dir.name}")
            proc = subprocess.run(
                [sys.executable, str(py_files[0]), "--json"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"{mod_dir.name} failed: {proc.stderr}")
            data = json.loads(proc.stdout)
            self.assertIsInstance(data, dict, f"{mod_dir.name} --json must return a JSON object")

    def test_dc_opf_power_balance_and_thermal_limits(self) -> None:
        mod = load_module_from_path("wb_mod03", "modules/03-microgrid-energy-systems/grid_modeling_suite.py")
        res = mod.solve_5bus_dc_opf()
        total_gen = sum(res["generator_dispatch_mw"].values())
        self.assertAlmostEqual(total_gen, res["total_load_mw"], places=1)
        self.assertLessEqual(res["max_line_loading_pct"], 100.0)

    def test_cad_buck_converter_and_ngspice_tau(self) -> None:
        mod = load_module_from_path("wb_mod07", "modules/07-cad-electronics-design/cad_electronics_suite.py")
        res = mod.compute_power_electronics_design()
        buck = res["buck_converter"]
        self.assertAlmostEqual(buck["duty_cycle"], 0.12, places=3)
        self.assertGreater(buck["efficiency_pct"], 90.0)
        self.assertTrue(res["feeder_voltage_drop"]["nec_3pct_compliant"])
        spice = res["ngspice_live_sim"]
        if spice["executed"]:
            # 15 * (1 - exp(-1)) = 9.4818 V at t = 1*tau = 1us
            self.assertAlmostEqual(spice["v_at_1us_v"], 9.48, delta=0.05)

    def test_leontief_matrix_lca_sanity(self) -> None:
        mod = load_module_from_path("wb_mod25", "modules/25-energy-sustainability-lca/energy_sustainability_lca_carbon.py")
        lca = mod.run_brightway_matrix_lca()
        self.assertLess(lca["Onshore_Wind"]["lca_2026_gco2eq_kwh"], lca["Solar_PV"]["lca_2026_gco2eq_kwh"])
        self.assertLess(lca["Solar_PV"]["lca_2026_gco2eq_kwh"], lca["Natural_Gas_CCGT"]["lca_2026_gco2eq_kwh"])

    def test_homeowner_net_metering_and_csv_ingestion(self) -> None:
        mod = load_module_from_path("wb_mod27", "modules/27-home-energy-net-metering/home_energy_net_metering_suite.py")
        sim = mod.simulate_home_month(pv_kw=7.2, battery_kwh=13.5, daily_load_kwh=28.0, days=30)
        bills = sim["monthly_bills_usd"]
        self.assertLess(bills["nem_2_0_retail_1to1"], bills["baseline_flat_no_solar"])
        self.assertLess(bills["nem_3_0_tou_net_billing"], bills["baseline_flat_no_solar"])

        csv_rows = mod.load_interval_csv(REPO_ROOT / "examples" / "sample_home_smart_meter.csv")
        self.assertEqual(len(csv_rows), 24)
        csv_res = mod.simulate_home_month(battery_kwh=10.0, interval_rows=csv_rows)
        self.assertTrue(csv_res["system_config"]["source_mode"].startswith("csv_import"))
        self.assertGreater(csv_res["smart_meter_obis"]["total_solar_generation_kwh"], 30.0)

    def test_vendor_protocol_checksums_and_decoders(self) -> None:
        victron = load_module_from_path("wb_victron", "vendor-drivers/victron_vrm_bridge.py")
        valid_frame = victron.build_sample_vedirect_frame()
        self.assertTrue(victron.parse_vedirect_frame(valid_frame)["checksum_valid"])
        tampered = valid_frame[:-1] + bytes([(valid_frame[-1] ^ 0xFF)])
        self.assertFalse(victron.parse_vedirect_frame(tampered)["checksum_valid"])

        lux = load_module_from_path("wb_lux", "vendor-drivers/luxpower_cloud_client.py")
        rtu = lux.build_sample_luxpower_rtu_frame()
        self.assertTrue(lux.decode_luxpower_rtu_frame(rtu)["crc16_valid"])
        bad_rtu = rtu[:-1] + bytes([(rtu[-1] ^ 0x01)])
        self.assertFalse(lux.decode_luxpower_rtu_frame(bad_rtu)["crc16_valid"])

        siemens = load_module_from_path("wb_s7", "vendor-drivers/siemens_s7_scada.py")
        raw_db = struct.pack(">ffHHB", 12.0, 10.0, 600, 3, 0x03)
        dec = siemens.decode_siemens_db10(raw_db, db_number=10)
        self.assertAlmostEqual(dec["hydro_flow_m3_s"], 12.0, places=2)
        self.assertTrue(dec["breaker_closed"] and dec["grid_synchronized"])

    def test_cli_rejects_traversal_and_scada_health_clean(self) -> None:
        proc = subprocess.run(
            [sys.executable, "scripts/wirebus_cli.py", "run", "../etc/passwd"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(proc.returncode, 2)

        scada = subprocess.run(
            [sys.executable, "scripts/scada_health_check.py"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(scada.returncode, 0)
        self.assertNotIn("Default Grafana/InfluxDB credentials", scada.stdout)

    def test_modules_28_29_30_physics_and_ml_invariants(self) -> None:
        m28 = load_module_from_path("wb_mod28", "modules/28-energy-markets-bess-stacking/energy_markets_suite.py")
        bess = m28.solve_bess_revenue_stacking(power_mw=10.0, duration_h=4.0)
        self.assertGreater(bess["total_daily_profit_usd"], 1_000.0)
        self.assertGreater(bess["ancillary_reg_profit_usd_day"], 0.0)

        m29 = load_module_from_path("wb_mod29", "modules/29-district-heating-thermal-storage/district_heating_suite.py")
        dhn = m29.simulate_district_heating_network(demand_mwth=8.5)
        self.assertGreater(dhn["industrial_hp_cop"], 2.5)
        self.assertGreater(dhn["annual_co2_abated_tonnes"], 0.0)

        m30 = load_module_from_path("wb_mod30", "modules/30-energy-ai-forecasting-diagnostics/energy_ai_forecasting_suite.py")
        ai = m30.run_probabilistic_forecast_and_fault_detection()
        self.assertGreaterEqual(ai["empirical_80pct_coverage"], 50.0)
        self.assertEqual(ai["fault_recall_pct"], 100.0)

    def test_module_31_modern_protocols_and_connect_cli(self) -> None:
        m31 = load_module_from_path("wb_mod31", "modules/31-modern-protocols-connectivity/modern_connectivity_suite.py")

        # 1. DNP3 IEEE 1815 CRC-16 valid frame & tamper rejection
        frame = m31.build_dnp3_link_frame(dest=10, src=1)
        self.assertTrue(m31.verify_dnp3_frame(frame)["valid"])
        tampered = frame[:-1] + bytes([frame[-1] ^ 0x01])
        self.assertFalse(m31.verify_dnp3_frame(tampered)["valid"])

        # 2. LoRaWAN CayenneLPP binary encode/decode round-trip
        lpp_raw = m31.encode_cayenne_lpp(temp_c=31.4, bus_voltage_v=52.84, inverter_current_a=18.25)
        decoded = m31.decode_cayenne_lpp(lpp_raw)
        self.assertAlmostEqual(decoded["channels"][1]["value"], 31.4, places=1)
        self.assertAlmostEqual(decoded["channels"][2]["value"], 52.84, places=2)
        self.assertAlmostEqual(decoded["channels"][3]["value"], 18.25, places=2)

        # 3. IEEE 2030.5 LFDI (40 hex chars) & SFDI (12 decimal digits)
        lfdi, sfdi = m31.compute_ieee2030_5_lfdi_sfdi("WIREBUS-TEST-CERT")
        self.assertEqual(len(lfdi), 40)
        self.assertEqual(len(sfdi), 12)
        self.assertTrue(sfdi.isdigit())

        # 4. WireBus Connect CLI discover, bridge-demo, frameworks, ports, and protocols JSON outputs
        for subcmd in (
            ["discover", "--json"],
            ["bridge-demo", "--json"],
            ["frameworks", "--json"],
            ["ports", "--json"],
            ["protocols", "--json"],
        ):
            proc = subprocess.run(
                [sys.executable, "scripts/wirebus_connect.py", *subcmd],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"wirebus_connect {subcmd} failed: {proc.stderr}")
            payload = json.loads(proc.stdout)
            self.assertIsInstance(payload, dict)

    def test_universal_bus_live_mqtt_hart_iec104_mbus_and_ports(self) -> None:
        bus = load_module_from_path("wb_bus", "scripts/wirebus_bus.py")

        # 1. HART 7 FSK XOR checksum validation & single-bit tamper rejection
        hart_pkt = bus.build_hart_cmd3_response(loop_current_ma=12.40, pv_value=48.60)
        hart_dec = bus.decode_hart_frame(hart_pkt)
        self.assertTrue(hart_dec["valid"])
        self.assertAlmostEqual(hart_dec["loop_current_ma"], 12.40, places=2)
        self.assertAlmostEqual(hart_dec["pv"]["value"], 48.60, places=2)
        bad_hart = hart_pkt[:-1] + bytes([hart_pkt[-1] ^ 0x01])
        self.assertFalse(bus.decode_hart_frame(bad_hart)["valid"])

        # 2. IEC 60870-5-104 APCI/ASDU & M-Bus EN 13757 checksum + tamper check
        iec_pkt = bus.build_iec104_i_frame(ioa=1001, value=48.60)
        iec_dec = bus.decode_iec104_i_frame(iec_pkt)
        self.assertTrue(iec_dec["valid"])
        self.assertEqual(iec_dec["ioa"], 1001)
        self.assertAlmostEqual(iec_dec["value"], 48.60, places=2)

        mbus_pkt = bus.build_mbus_long_frame(address=1, control=0x08, ci_field=0x72, user_data=b"\x04\x03\x10\x20")
        self.assertTrue(bus.decode_mbus_long_frame(mbus_pkt)["valid"])
        bad_mbus = mbus_pkt[:-2] + bytes([mbus_pkt[-2] ^ 0x01, 0x16])
        self.assertFalse(bus.decode_mbus_long_frame(bad_mbus)["valid"])

        # 3. Live localhost MQTT 3.1.1 broker test via wirebus_cli.py run 27 --publish mqtt://...
        mqtt_received: list[bytes] = []
        mqtt_srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        mqtt_srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        mqtt_srv.bind(("127.0.0.1", 0))
        mqtt_port = mqtt_srv.getsockname()[1]
        mqtt_srv.listen(2)
        mqtt_srv.settimeout(10.0)

        def _mini_mqtt_broker() -> None:
            try:
                conn, _ = mqtt_srv.accept()
                with conn:
                    conn.settimeout(5.0)
                    _ = conn.recv(4096)  # CONNECT
                    conn.sendall(b"\x20\x02\x00\x00")  # CONNACK OK
                    chunks = bytearray()
                    while True:
                        chunk = conn.recv(4096)
                        if not chunk:
                            break
                        chunks.extend(chunk)
                        if b"\xe0\x00" in chunks:
                            break
                    mqtt_received.append(bytes(chunks))
            finally:
                mqtt_srv.close()

        t_mqtt = threading.Thread(target=_mini_mqtt_broker, daemon=True)
        t_mqtt.start()
        proc_mqtt = subprocess.run(
            [
                sys.executable,
                "scripts/wirebus_cli.py",
                "run",
                "27",
                "--protocol",
                "mqtt",
                "--publish",
                f"mqtt://127.0.0.1:{mqtt_port}/wirebus/home",
                "--json",
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        t_mqtt.join(timeout=5.0)
        self.assertEqual(proc_mqtt.returncode, 0, f"MQTT live publish failed: {proc_mqtt.stderr}")
        self.assertTrue(mqtt_received, "Mini MQTT broker did not receive PUBLISH packet")
        self.assertIn(b"wirebus/home", mqtt_received[0])

        # 4. Live localhost UDP HART-IP test via wirebus_connect.py send driver:victron
        udp_received: list[bytes] = []
        udp_srv = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udp_srv.bind(("127.0.0.1", 0))
        udp_port = udp_srv.getsockname()[1]
        udp_srv.settimeout(10.0)

        def _udp_rx() -> None:
            try:
                data, _ = udp_srv.recvfrom(4096)
                udp_received.append(data)
            finally:
                udp_srv.close()

        t_udp = threading.Thread(target=_udp_rx, daemon=True)
        t_udp.start()
        proc_hart = subprocess.run(
            [
                sys.executable,
                "scripts/wirebus_connect.py",
                "send",
                "driver:victron",
                "--protocol",
                "hart-ip",
                "--endpoint",
                f"hart-ip://127.0.0.1:{udp_port}",
                "--json",
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        t_udp.join(timeout=5.0)
        self.assertEqual(proc_hart.returncode, 0, f"HART-IP live send failed: {proc_hart.stderr}")
        self.assertTrue(udp_received and udp_received[0][0] == 0x01)

        # 5. All 5 vendor drivers execute & encode Sparkplug B, and unsafe serial/unix paths are blocked
        drv_res = bus.execute_and_publish("drivers", protocol="sparkplugb", endpoint="dry-run", dry_run=True)
        self.assertEqual(drv_res["succeeded"], 5)
        with self.assertRaises(ValueError):
            bus.send_over_endpoint("serial:///etc/passwd", b"blocked")
        with self.assertRaises(ValueError):
            bus.send_over_endpoint("unix:///etc/wirebus.sock", b"blocked")

        # 6. Live Module-to-Module / Driver-to-Module routing over TCP, UDP & AF_UNIX sockets
        r_tcp = bus.route_between_targets("01", "03", protocol="iec104", connection_type="rj45-ethernet", port_uri="loopback://tcp")
        self.assertTrue(r_tcp["ok"])
        self.assertTrue(r_tcp["decoded_ingress"]["valid"])
        self.assertEqual(r_tcp["decoded_ingress"]["ioa"], 1001)

        r_udp = bus.route_between_targets("19", "06", protocol="hart-ip", connection_type="hart-4-20ma", port_uri="loopback://udp")
        self.assertTrue(r_udp["ok"])
        self.assertTrue(r_udp["decoded_ingress"]["valid"])

        r_unix = bus.route_between_targets("29", "06", protocol="mbus", connection_type="rj12-p1-mbus", port_uri="loopback://unix")
        self.assertTrue(r_unix["ok"])
        self.assertTrue(r_unix["decoded_ingress"]["checksum_valid"])

        # 7. Direct Module 31 --connect ... --to ... CLI routing + saved config/connections.json
        m31_route = subprocess.run(
            [
                sys.executable,
                "modules/31-modern-protocols-connectivity/modern_connectivity_suite.py",
                "--connect",
                "driver:victron",
                "--to",
                "27",
                "--protocol",
                "modbus-rtu",
                "--connection-type",
                "rs485",
                "--port",
                "loopback://tcp",
                "--json",
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        self.assertEqual(m31_route.returncode, 0, f"Module 31 direct route failed: {m31_route.stderr}")
        m31_payload = json.loads(m31_route.stdout)
        self.assertTrue(m31_payload["ok"])
        self.assertTrue(m31_payload["decoded_ingress"]["crc16_valid"])

        saved_cfg = bus.load_connections()
        self.assertGreaterEqual(len(saved_cfg.get("routes", [])), 6)

    def test_localhost_workbench_auth_security_headers_and_run(self) -> None:
        wb = load_module_from_path("wb_workbench", "scripts/wirebus_workbench.py")
        test_token = "test_ephemeral_token_0123456789abcdef"
        srv = wb.create_server(port=0, token=test_token)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            # 1. Unauthenticated /api/modules must fail closed with 401
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/api/modules", timeout=5)
            self.assertEqual(ctx.exception.code, 401)

            # 2. Authenticated /api/modules returns all 31 modules + security headers
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/modules",
                headers={"Authorization": f"Bearer {test_token}"},
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                self.assertEqual(resp.headers.get("X-Frame-Options"), "DENY")
                self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")
                mods = json.loads(resp.read().decode("utf-8"))["modules"]
                self.assertEqual(len(mods), 31)

            # 3. Authenticated /api/run executes allow-listed module and returns JSON
            run_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/run",
                data=json.dumps({"module": "28-energy-markets-bess-stacking"}).encode("utf-8"),
                method="POST",
                headers={
                    "Authorization": f"Bearer {test_token}",
                    "Content-Type": "application/json",
                },
            )
            with urllib.request.urlopen(run_req, timeout=15) as run_resp:
                body = json.loads(run_resp.read().decode("utf-8"))
                self.assertEqual(body["module"], "28-energy-markets-bess-stacking")
                self.assertGreater(body["data"]["total_daily_profit_usd"], 0.0)

            # 4. Disallowed / traversal module ID returns 400
            bad_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/run",
                data=json.dumps({"module": "../etc/passwd"}).encode("utf-8"),
                method="POST",
                headers={
                    "Authorization": f"Bearer {test_token}",
                    "Content-Type": "application/json",
                },
            )
            with self.assertRaises(urllib.error.HTTPError) as bad_ctx:
                urllib.request.urlopen(bad_req, timeout=5)
            self.assertEqual(bad_ctx.exception.code, 400)

            # 5. Workbench serves allow-listed module SVG logo and rejects traversal
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/logo/01-solar-pv", timeout=5) as logo_resp:
                self.assertIn("image/svg+xml", logo_resp.headers.get("Content-Type", ""))
                self.assertIn(b"<svg", logo_resp.read(256))
            with self.assertRaises(urllib.error.HTTPError) as bad_logo:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/api/logo/../etc/passwd", timeout=5)
            self.assertEqual(bad_logo.exception.code, 404)

            # 6. Studio GUI assets, unified /api/catalog (47 items), inherited script logo, driver /api/run, /api/ports & SSRF-protected /api/publish
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as home_resp:
                self.assertIn(b"WireBus Studio", home_resp.read())
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/studio.js", timeout=5) as js_resp:
                self.assertIn("javascript", js_resp.headers.get("Content-Type", ""))
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/script-logo/pvlib_irradiance", timeout=5) as sl_resp:
                self.assertEqual(sl_resp.status, 200)

            cat_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/catalog",
                headers={"Authorization": f"Bearer {test_token}"},
            )
            with urllib.request.urlopen(cat_req, timeout=5) as cat_resp:
                cat = json.loads(cat_resp.read().decode("utf-8"))
                self.assertEqual(cat["counts"]["modules"], 31)
                self.assertEqual(cat["counts"]["examples"], 12)
                self.assertEqual(cat["counts"]["drivers"], 5)

            drv_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/run",
                data=json.dumps({"target": "victron_vrm_bridge", "kind": "driver"}).encode("utf-8"),
                method="POST",
                headers={"Authorization": f"Bearer {test_token}", "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(drv_req, timeout=15) as drv_resp:
                drv_body = json.loads(drv_resp.read().decode("utf-8"))
                self.assertTrue(drv_body["data"]["checksum_valid"])

            ports_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/ports",
                headers={"Authorization": f"Bearer {test_token}"},
            )
            with urllib.request.urlopen(ports_req, timeout=5) as ports_resp:
                pdata = json.loads(ports_resp.read().decode("utf-8"))
                self.assertIn("hart", pdata["protocols"])
                self.assertIn("mqtt", pdata["protocols"])

            pub_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/publish",
                data=json.dumps({"target": "27", "protocol": "hart-ip", "endpoint": "dry-run"}).encode("utf-8"),
                method="POST",
                headers={"Authorization": f"Bearer {test_token}", "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(pub_req, timeout=15) as pub_resp:
                pub_body = json.loads(pub_resp.read().decode("utf-8"))
                self.assertEqual(pub_body["succeeded"], 1)

            ssrf_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/publish",
                data=json.dumps({"target": "27", "protocol": "mqtt", "endpoint": "http://169.254.169.254/latest/meta-data/"}).encode("utf-8"),
                method="POST",
                headers={"Authorization": f"Bearer {test_token}", "Content-Type": "application/json"},
            )
            with self.assertRaises(urllib.error.HTTPError) as ssrf_ctx:
                urllib.request.urlopen(ssrf_req, timeout=5)
            self.assertEqual(ssrf_ctx.exception.code, 400)

            # 7. Studio /api/routes & /api/route-run live saved-route execution
            rt_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/routes",
                headers={"Authorization": f"Bearer {test_token}"},
            )
            with urllib.request.urlopen(rt_req, timeout=5) as rt_resp:
                rt_data = json.loads(rt_resp.read().decode("utf-8"))
                self.assertGreaterEqual(len(rt_data["routes"]), 6)
                self.assertIn("socketcan", rt_data["connection_types"])

            rrun_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/route-run",
                data=json.dumps({"route_id": "hydro-to-scada-hart-ip"}).encode("utf-8"),
                method="POST",
                headers={"Authorization": f"Bearer {test_token}", "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(rrun_req, timeout=20) as rrun_resp:
                rrun_body = json.loads(rrun_resp.read().decode("utf-8"))
                self.assertEqual(rrun_body["succeeded"], 1)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_module_and_script_logo_inheritance_registry(self) -> None:
        wl = load_module_from_path("wb_logos", "scripts/wirebus_logos.py")
        ok, summary = wl.audit_logos()
        self.assertTrue(ok, f"Logo audit failed: {summary}")
        self.assertEqual(summary["modules_total"], 31)
        self.assertEqual(summary["missing"], [])
        self.assertEqual(summary["scripts_inherited_upstream"], 13)
        self.assertGreaterEqual(summary["scripts_custom_functional"], 15)

        # Verify Continuum official upstream repo logo inheritance
        cont_logo = wl.resolve_logo("examples/continuum_wind_resource_assessment.py")
        self.assertIsNotNone(cont_logo)
        self.assertEqual(cont_logo["source"], "inherited_upstream")
        self.assertEqual(cont_logo["upstream_repo"], "One-Source-Energy-Solutions/Continuum")
        self.assertTrue((REPO_ROOT / cont_logo["logo_path"]).is_file())

        # Verify upstream inheritance metadata & custom functional fallback
        pvlib_logo = wl.resolve_logo("examples/pvlib_irradiance.py")
        self.assertIsNotNone(pvlib_logo)
        self.assertEqual(pvlib_logo["source"], "inherited_upstream")
        self.assertEqual(pvlib_logo["upstream_repo"], "pvlib/pvlib-python")
        self.assertTrue((REPO_ROOT / pvlib_logo["logo_path"]).is_file())

        bus_logo = wl.resolve_logo("scripts/wirebus_bus.py")
        self.assertIsNotNone(bus_logo)
        self.assertEqual(bus_logo["source"], "custom_functional")
        self.assertIn("<svg", (REPO_ROOT / bus_logo["logo_path"]).read_text(encoding="utf-8"))

        # Verify every module logo.svg is valid SVG with zero script tags
        for mod_dir in sorted(p for p in (REPO_ROOT / "modules").iterdir() if p.is_dir()):
            svg_text = (mod_dir / "logo.svg").read_text(encoding="utf-8")
            self.assertTrue(svg_text.lstrip().startswith("<svg"), f"Invalid SVG in {mod_dir.name}")
            self.assertNotIn("<script", svg_text.lower())

    def test_continuum_wind_resource_assessment_physics_and_exceedance(self) -> None:
        m02 = load_module_from_path("wb_mod02", "modules/02-wind-energy/wind_energy_suite.py")
        res = m02.simulate_wind_turbine_aep(rated_mw=5.0, ref_wind_ms=7.6, hub_height_m=90.0)
        cont = res["continuum_assessment"]
        self.assertEqual(cont["upstream_repo"], "One-Source-Energy-Solutions/Continuum")
        self.assertGreater(cont["mcp_long_term_analysis"]["r_squared"], 0.85)
        self.assertGreater(cont["wake_model"]["farm_wake_loss_pct"], 0.0)
        self.assertLess(cont["wake_model"]["farm_wake_loss_pct"], 25.0)
        exc20 = cont["iec_exceedance_monte_carlo"]["horizon_20yr"]
        self.assertGreater(exc20["P50_mwh"], exc20["P75_mwh"])
        self.assertGreater(exc20["P75_mwh"], exc20["P90_mwh"])
        self.assertGreater(exc20["P90_mwh"], exc20["P95_mwh"])
        self.assertGreater(exc20["P95_mwh"], exc20["P99_mwh"])

        # Verify standalone Continuum example & ERA5 0.25-deg grid snapping
        ex_proc = subprocess.run(
            [sys.executable, "examples/continuum_wind_resource_assessment.py", "--lat", "41.25", "--lon", "-104.82", "--json"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        self.assertEqual(ex_proc.returncode, 0, f"Continuum example failed: {ex_proc.stderr}")
        ex_data = json.loads(ex_proc.stdout)
        self.assertEqual(ex_data["era5_arco_node"]["snapped_lat"], 41.25)
        self.assertEqual(ex_data["era5_arco_node"]["snapped_lon_360"], 255.25)

    def test_v1_2_live_hardware_green_button_dsmr_open_data_and_iso(self) -> None:
        # 1. Live localhost Modbus TCP socket test for Luxpower driver (Issue #2)
        lux = load_module_from_path("wb_lux_live", "vendor-drivers/luxpower_cloud_client.py")
        sample_rtu = lux.build_sample_luxpower_rtu_frame()
        mb_resp = struct.pack(">HHH", 1, 0, len(sample_rtu) - 2) + sample_rtu[:-2]
        srv_mb = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv_mb.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv_mb.bind(("127.0.0.1", 0))
        mb_port = srv_mb.getsockname()[1]
        srv_mb.listen(1)
        srv_mb.settimeout(5.0)

        def _mb_srv() -> None:
            try:
                conn, _ = srv_mb.accept()
                with conn:
                    _ = conn.recv(256)
                    conn.sendall(mb_resp)
            finally:
                srv_mb.close()

        t_mb = threading.Thread(target=_mb_srv, daemon=True)
        t_mb.start()
        live_lux = lux.fetch_luxpower_telemetry(modbus_host="127.0.0.1", port=mb_port)
        t_mb.join(timeout=5.0)
        self.assertTrue(live_lux["crc16_valid"])
        self.assertTrue(str(live_lux["source_mode"]).startswith("live_modbus_tcp:"))

        # 2. Live localhost S7 TCP socket test for Siemens driver + security checks (Issue #2)
        s7 = load_module_from_path("wb_s7_live", "vendor-drivers/siemens_s7_scada.py")
        raw_s7 = struct.pack(">ffHHB", 15.2, 11.4, 720, 5, 0x03)
        srv_s7 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv_s7.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv_s7.bind(("127.0.0.1", 0))
        s7_port = srv_s7.getsockname()[1]
        srv_s7.listen(1)
        srv_s7.settimeout(5.0)

        def _s7_srv() -> None:
            try:
                conn, _ = srv_s7.accept()
                with conn:
                    _ = conn.recv(256)
                    conn.sendall(raw_s7)
            finally:
                srv_s7.close()

        t_s7 = threading.Thread(target=_s7_srv, daemon=True)
        t_s7.start()
        live_s7 = s7.read_siemens_plc_db(db_number=10, host="127.0.0.1", port=s7_port)
        t_s7.join(timeout=5.0)
        self.assertAlmostEqual(live_s7["hydro_flow_m3_s"], 15.2, places=1)

        vic = load_module_from_path("wb_vic_sec", "vendor-drivers/victron_vrm_bridge.py")
        with self.assertRaises(ValueError):
            vic.read_vedirect_serial("/etc/passwd")
        pyl = load_module_from_path("wb_pyl_sec", "vendor-drivers/pylontech_bms_reader.py")
        with self.assertRaises(ValueError):
            pyl.read_pylontech_socketcan("can0;id")
        sma = load_module_from_path("wb_sma_sec", "vendor-drivers/sma_fronius_drivers.py")
        with self.assertRaises(ValueError):
            sma.fetch_live_fronius_json("file:///etc/passwd")

        # 3. Module 27 Green Button ESPI XML & DSMR 5.0 P1 CRC-16 tamper check (Issue #3)
        m27 = load_module_from_path("wb_mod27_v12", "modules/27-home-energy-net-metering/home_energy_net_metering_suite.py")
        gb_rows = m27.load_green_button_xml(REPO_ROOT / "examples" / "sample_green_button_espi.xml")
        self.assertEqual(len(gb_rows), 24)
        gb_sim = m27.simulate_home_month(battery_kwh=13.5, interval_rows=gb_rows)
        self.assertGreater(gb_sim["smart_meter_obis"]["total_solar_generation_kwh"], 35.0)

        p1_raw = m27.build_sample_dsmr_p1_telegram()
        p1_ok = m27.parse_dsmr_p1_telegram(p1_raw)
        self.assertTrue(p1_ok["valid"])
        self.assertGreater(p1_ok["obis_1_8_0_total_import_kwh"], 7000.0)
        p1_bad = p1_raw.replace("004120.450", "004120.451")
        self.assertFalse(m27.parse_dsmr_p1_telegram(p1_bad)["valid"])

        # 4. Open Weather & Utility Tariff fetchers offline + SSRF allow-list (Issue #4)
        od = load_module_from_path("wb_opendata", "scripts/wirebus_open_data.py")
        self.assertGreater(od.fetch_pvgis_solar(offline=True)["annual_energy_kwh"], 5000.0)
        self.assertGreater(od.fetch_open_meteo_forecast(offline=True)["peak_ghi_w_m2"], 500.0)
        self.assertIn("E-TOU-C", od.fetch_openei_urdb_tariff("PG&E", offline=True)["tariff_name"])
        with self.assertRaises(ValueError):
            od._safe_https_get_json("https://evil.example.com/secret")

        # 5. Bootable ISO & Packer recipes exist (Issue #5)
        self.assertTrue((REPO_ROOT / "iso-builder" / "build-wirebus-iso.sh").is_file())
        self.assertTrue((REPO_ROOT / "iso-builder" / "wirebus.pkr.hcl").is_file())

    def test_release_manager_and_secret_scanner(self) -> None:
        rm = load_module_from_path("wb_release_mgr", "scripts/release_manager.py")
        self.assertEqual(rm.check_version_consistency(), [])

        vp = load_module_from_path("wb_verify_push", "scripts/verify_before_push.py")
        sec_ok, _ = vp.scan_tracked_for_secrets()
        self.assertTrue(sec_ok)


if __name__ == "__main__":
    unittest.main()
