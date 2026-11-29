#!/usr/bin/env python3
"""
WireBus Physics, Billing, Protocol & Security Regression Test Suite
Run via: pytest -v tests/  (or python3 -m unittest discover -s tests -v)
"""

import importlib.util
import json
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
    """Validates all 27 functional modules, physics invariants, billing, and protocols."""

    def test_all_30_modules_emit_valid_json(self) -> None:
        mod_dirs = sorted(p for p in (REPO_ROOT / "modules").iterdir() if p.is_dir())
        self.assertEqual(len(mod_dirs), 30, "Expected 30 functional module directories")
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

            # 2. Authenticated /api/modules returns all 30 modules + security headers
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/modules",
                headers={"Authorization": f"Bearer {test_token}"},
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                self.assertEqual(resp.headers.get("X-Frame-Options"), "DENY")
                self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")
                mods = json.loads(resp.read().decode("utf-8"))["modules"]
                self.assertEqual(len(mods), 30)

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
        finally:
            srv.shutdown()
            srv.server_close()

    def test_release_manager_and_secret_scanner(self) -> None:
        rm = load_module_from_path("wb_release_mgr", "scripts/release_manager.py")
        self.assertEqual(rm.check_version_consistency(), [])

        vp = load_module_from_path("wb_verify_push", "scripts/verify_before_push.py")
        sec_ok, _ = vp.scan_tracked_for_secrets()
        self.assertTrue(sec_ok)


if __name__ == "__main__":
    unittest.main()
