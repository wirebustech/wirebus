#!/usr/bin/env python3
"""
WireBus Unified System Control & Module Orchestrator CLI
Commands:
  list                List all functional modules, example scripts, and vendor drivers
  run <target|all>    Execute a specific module (by prefix/name) or 'all' modules
  examples            Execute all reference scripts in examples/
  doctor              Inspect Python environment, scientific packages, and configs
  benchmark           Run timing benchmarks across all module suites
"""

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
MODULES_DIR = REPO_ROOT / "modules"
EXAMPLES_DIR = REPO_ROOT / "examples"
DRIVERS_DIR = REPO_ROOT / "vendor-drivers"
CONFIG_DIR = REPO_ROOT / "config"


def _is_within_directory(target: Path, allowed_dir: Path) -> bool:
    """Strictly verifies target resides inside allowed_dir (prevents prefix/traversal bypass)."""
    resolved_target = str(target.resolve())
    resolved_base = str(allowed_dir.resolve()) + os.sep
    return resolved_target.startswith(resolved_base)


def discover_modules() -> List[Dict[str, str]]:
    """Discovers runnable Python suite scripts across modules/."""
    discovered: List[Dict[str, str]] = []
    if not MODULES_DIR.is_dir():
        return discovered

    for mod_dir in sorted(MODULES_DIR.iterdir()):
        if not mod_dir.is_dir() or mod_dir.name.startswith("."):
            continue
        py_files = sorted(
            p for p in mod_dir.iterdir()
            if p.is_file() and p.suffix == ".py" and not p.name.startswith("_")
        )
        if py_files and _is_within_directory(py_files[0], MODULES_DIR):
            logo_file = mod_dir / "logo.svg"
            discovered.append({
                "id": mod_dir.name,
                "prefix": mod_dir.name.split("-", 1)[0],
                "script": str(py_files[0].resolve()),
                "rel_script": str(py_files[0].relative_to(REPO_ROOT)),
                "logo": str(logo_file.relative_to(REPO_ROOT)) if logo_file.is_file() else "",
            })
    return discovered


def discover_examples() -> List[Path]:
    """Discovers runnable reference scripts in examples/."""
    if not EXAMPLES_DIR.is_dir():
        return []
    return sorted(
        p.resolve()
        for p in EXAMPLES_DIR.iterdir()
        if p.is_file() and p.suffix == ".py" and not p.name.startswith("_") and _is_within_directory(p, EXAMPLES_DIR)
    )


def execute_python_script(script_path: Path, allowed_root: Path, timeout_sec: int = 30) -> Dict[str, Any]:
    """Executes an allow-listed repository Python script safely without shell interpolation."""
    if not _is_within_directory(script_path, allowed_root) or not script_path.is_file():
        return {"ok": False, "returncode": -1, "elapsed_ms": 0.0, "stdout": "", "stderr": "Blocked: path outside allow-listed root."}

    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            shell=False,
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "elapsed_ms": round(elapsed_ms, 2),
            "stdout": proc.stdout,
            "stderr": proc.stderr,
        }
    except subprocess.TimeoutExpired:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return {"ok": False, "returncode": 124, "elapsed_ms": round(elapsed_ms, 2), "stdout": "", "stderr": "Execution timed out."}


def cmd_list() -> int:
    modules = discover_modules()
    examples = discover_examples()
    drivers = sorted(
        p.name for p in DRIVERS_DIR.iterdir()
        if p.is_file() and p.suffix == ".py" and not p.name.startswith("_")
    ) if DRIVERS_DIR.is_dir() else []

    print(f"⚡ WireBus Functional Modules ({len(modules)}):")
    for m in modules:
        print(f"   ├─ [{m['prefix']}] {m['id']:<42} -> {m['rel_script']}")

    print(f"\n🧪 Reference Examples ({len(examples)}):")
    for ex in examples:
        print(f"   ├─ {ex.relative_to(REPO_ROOT)}")

    print(f"\n🏭 Vendor Drivers ({len(drivers)}):")
    for drv in drivers:
        print(f"   ├─ vendor-drivers/{drv}")
    return 0


def _load_bus_module() -> Any:
    bus_path = REPO_ROOT / "scripts" / "wirebus_bus.py"
    spec = importlib.util.spec_from_file_location("wirebus_bus_mod", str(bus_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {bus_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cmd_run(
    target: str,
    quiet: bool = False,
    json_out: bool = False,
    publish: Optional[str] = None,
    protocol: str = "mqtt",
    baudrate: int = 9600,
    dry_run: bool = False,
) -> int:
    if publish:
        bus = _load_bus_module()
        try:
            tx_summary = bus.execute_and_publish(
                target=target,
                protocol=protocol,
                endpoint=publish,
                baudrate=baudrate,
                dry_run=dry_run,
            )
        except ValueError as exc:
            print(f"❌ {exc}", file=sys.stderr)
            return 2
        if json_out:
            print(json.dumps(tx_summary, indent=2))
        else:
            print(f"📡 [WireBus Universal Bus] Dispatched {tx_summary['succeeded']}/{tx_summary['total_targets']} target(s) via {protocol} -> {publish}")
            for d in tx_summary["dispatches"]:
                badge = "✅" if d.get("ok") else "❌"
                print(f"   ├─ {badge} {d['target']} ({d.get('payload_bytes', 0)} B)")
        return 0 if tx_summary["succeeded"] == tx_summary["total_targets"] else 1

    modules = discover_modules()
    if target.lower() == "all":
        selected = modules
    else:
        selected = [m for m in modules if m["id"] == target or m["prefix"] == target or target in m["id"]]

    if not selected:
        print(f"❌ No module matched '{target}'. Run 'wirebus_cli.py list' to see valid modules.", file=sys.stderr)
        return 2

    summary = []
    failures = 0
    for mod in selected:
        res = execute_python_script(Path(mod["script"]), MODULES_DIR)
        if not res["ok"]:
            failures += 1
        summary.append({
            "module": mod["id"],
            "script": mod["rel_script"],
            "ok": res["ok"],
            "returncode": res["returncode"],
            "elapsed_ms": res["elapsed_ms"],
        })
        if not json_out:
            badge = "✅" if res["ok"] else "❌"
            print(f"{badge} [{mod['id']}] ({res['elapsed_ms']:.1f} ms)")
            if not quiet and res["stdout"]:
                for line in str(res["stdout"]).rstrip().splitlines():
                    print(f"   {line}")
            if not res["ok"] and res["stderr"]:
                for line in str(res["stderr"]).rstrip().splitlines():
                    print(f"   [stderr] {line}", file=sys.stderr)

    if json_out:
        print(json.dumps({"total": len(summary), "failed": failures, "results": summary}, indent=2))
    else:
        print(f"\nSummary: {len(summary) - failures}/{len(summary)} modules passed.")
    return 1 if failures else 0


def cmd_drivers(
    target: str = "drivers",
    json_out: bool = False,
    publish: Optional[str] = None,
    protocol: str = "mqtt",
    baudrate: int = 9600,
    dry_run: bool = False,
) -> int:
    bus = _load_bus_module()
    resolved_target = "drivers" if target in ("all", "drivers") else f"driver:{target}"
    tx_summary = bus.execute_and_publish(
        target=resolved_target,
        protocol=protocol,
        endpoint=publish or "dry-run",
        baudrate=baudrate,
        dry_run=(dry_run or not publish),
    )
    if json_out:
        print(json.dumps(tx_summary, indent=2))
    else:
        mode = f"via {protocol} -> {publish}" if publish else "(local validation)"
        print(f"🏭 [WireBus Vendor Drivers] Executed {tx_summary['succeeded']}/{tx_summary['total_targets']} driver(s) {mode}")
        for d in tx_summary["dispatches"]:
            badge = "✅" if d.get("ok") else "❌"
            print(f"   ├─ {badge} {d['target']} ({d.get('payload_bytes', 0)} B)")
    return 0 if tx_summary["succeeded"] == tx_summary["total_targets"] else 1


def cmd_examples(quiet: bool = False) -> int:
    examples = discover_examples()
    failures = 0
    for ex in examples:
        res = execute_python_script(ex, EXAMPLES_DIR)
        if not res["ok"]:
            failures += 1
        badge = "✅" if res["ok"] else "❌"
        print(f"{badge} {ex.relative_to(REPO_ROOT)} ({res['elapsed_ms']:.1f} ms)")
        if not quiet and res["stdout"]:
            for line in str(res["stdout"]).rstrip().splitlines():
                print(f"   {line}")
        if not res["ok"] and res["stderr"]:
            print(f"   [stderr] {res['stderr']}", file=sys.stderr)
    print(f"\nSummary: {len(examples) - failures}/{len(examples)} example scripts passed.")
    return 1 if failures else 0


def cmd_doctor() -> int:
    print("🩺 [WireBus System Doctor] Running Environment & Dependency Diagnostics...")
    print(f"   ├─ Python Runtime: {sys.version.split()[0]} ({sys.executable})")
    print(f"   ├─ Repository Root: {REPO_ROOT}")
    print(f"   └─ Modules Found:   {len(discover_modules())} | Examples Found: {len(discover_examples())}")

    packages = [
        ("numpy", "Core Numerical"),
        ("pandas", "DataFrames"),
        ("scipy", "HiGHS LP & Scientific"),
        ("pvlib", "Solar PV"),
        ("pypsa", "Microgrid / RESILIENT"),
        ("pandapower", "Power Flow"),
        ("pybamm", "Battery Electrochemistry"),
        ("duckdb", "Energy Analytics SQL"),
        ("pymodbus", "SCADA Modbus"),
        ("codecarbon", "Carbon Tracking"),
    ]
    print("\n📦 [Energy Python Library Status]:")
    installed_count = 0
    for pkg, desc in packages:
        present = importlib.util.find_spec(pkg) is not None
        if present:
            installed_count += 1
        state = "installed ✅" if present else "fallback mode ℹ️"
        print(f"   ├─ {pkg:<14} ({desc:<22}): {state}")

    print(f"\n📊 Libraries available in active interpreter: {installed_count}/{len(packages)} (all modules support offline physics fallbacks)")
    return 0


def cmd_benchmark() -> int:
    modules = discover_modules()
    print(f"⏱️  [WireBus Benchmark] Timing all {len(modules)} functional module suites...\n")
    print(f"{'Module':<44} | {'Status':<8} | {'Elapsed (ms)':>12}")
    print("-" * 70)
    total_ms = 0.0
    failures = 0
    for mod in modules:
        res = execute_python_script(Path(mod["script"]), MODULES_DIR)
        total_ms += float(res["elapsed_ms"])
        if not res["ok"]:
            failures += 1
        status = "PASS" if res["ok"] else "FAIL"
        print(f"{mod['id']:<44} | {status:<8} | {float(res['elapsed_ms']):>12.2f}")
    print("-" * 70)
    print(f"{'TOTAL':<44} | {len(modules) - failures}/{len(modules):<6} | {total_ms:>12.2f}")
    return 1 if failures else 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="WireBus Unified System & Module Orchestrator CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="List modules, examples, and vendor drivers")

    p_run = sub.add_parser("run", help="Run a specific module or 'all' (optionally publish over any protocol/port)")
    p_run.add_argument("target", help="Module prefix (e.g. 15), module name, 'all', 'drivers', 'examples', or 'everything'")
    p_run.add_argument("--quiet", action="store_true", help="Suppress individual module stdout")
    p_run.add_argument("--json", action="store_true", help="Output machine-readable JSON summary")
    p_run.add_argument("--publish", default=None, help="Endpoint URI (mqtt://, tcp://, udp://, hart-ip://, http://, serial:///dev/..., rs485:///dev/..., hart:///dev/..., dry-run)")
    p_run.add_argument("--protocol", default="mqtt", help="Wire protocol (mqtt, sparkplugb, hart, hart-ip, modbus-tcp, modbus-rtu, iec104, mbus, dnp3, influxdb, cloudevents, otlp, mcp, etc.)")
    p_run.add_argument("--baud", type=int, default=9600, help="Serial/RS-485/RS-422/RS-232/HART baud rate")
    p_run.add_argument("--dry-run", action="store_true", help="Encode frames without opening external sockets/ports")

    p_drv = sub.add_parser("drivers", help="Run and optionally publish vendor drivers (victron, pylontech, luxpower, siemens, sma)")
    p_drv.add_argument("target", nargs="?", default="all", help="Driver name substring or 'all'")
    p_drv.add_argument("--json", action="store_true", help="Output JSON summary")
    p_drv.add_argument("--publish", default=None, help="Endpoint URI (mqtt://, tcp://, udp://, serial:///dev/..., etc.)")
    p_drv.add_argument("--protocol", default="mqtt", help="Target wire protocol")
    p_drv.add_argument("--baud", type=int, default=9600, help="Serial baud rate")
    p_drv.add_argument("--dry-run", action="store_true", help="Encode only without transmitting")

    p_ex = sub.add_parser("examples", help="Run all reference scripts in examples/")
    p_ex.add_argument("--quiet", action="store_true", help="Suppress individual script stdout")

    sub.add_parser("doctor", help="Check Python environment and installed energy libraries")
    sub.add_parser("benchmark", help="Benchmark execution time across all module suites")

    p_gui = sub.add_parser("gui", help="Launch WireBus Engineering Studio modern localhost GUI")
    p_gui.add_argument("--port", type=int, default=8765, help="Localhost port (default: 8765)")
    p_gui.add_argument("--open", action="store_true", help="Open Studio automatically in browser")

    args = parser.parse_args(argv)
    if args.command == "list":
        return cmd_list()
    if args.command == "run":
        return cmd_run(
            args.target,
            quiet=args.quiet,
            json_out=args.json,
            publish=args.publish,
            protocol=args.protocol,
            baudrate=args.baud,
            dry_run=args.dry_run,
        )
    if args.command == "drivers":
        return cmd_drivers(
            target=args.target,
            json_out=args.json,
            publish=args.publish,
            protocol=args.protocol,
            baudrate=args.baud,
            dry_run=args.dry_run,
        )
    if args.command == "examples":
        return cmd_examples(quiet=args.quiet)
    if args.command == "doctor":
        return cmd_doctor()
    if args.command == "benchmark":
        return cmd_benchmark()
    if args.command == "gui":
        wb_path = REPO_ROOT / "scripts" / "wirebus_workbench.py"
        spec = importlib.util.spec_from_file_location("wirebus_wb_cli", str(wb_path))
        if spec is None or spec.loader is None:
            print("❌ Unable to load scripts/wirebus_workbench.py", file=sys.stderr)
            return 1
        wb = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wb)
        gui_argv = ["--port", str(args.port)] + (["--open"] if args.open else [])
        return int(wb.main(gui_argv))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
