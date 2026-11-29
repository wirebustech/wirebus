#!/usr/bin/env python3
"""
WireBus Engineering Studio — Secure Localhost GUI & API Server
==============================================================
Provides a modern high-level Web/Desktop Studio GUI bound strictly to 127.0.0.1
alongside the CLI for running all 31 functional modules, 11 example scripts,
5 vendor drivers, and the 24-protocol / 15-port universal communication bus.

Security Controls:
  - Strictly bound to 127.0.0.1 (never 0.0.0.0)
  - Ephemeral cryptographic bearer token (WIREBUS_WORKBENCH_TOKEN or secrets.token_urlsafe)
  - Strict Content-Security-Policy with per-request nonce, X-Frame-Options: DENY, nosniff
  - Per-IP sliding-window rate limiting on all endpoints
  - Strict allow-list dispatch (no shell interpolation, no arbitrary paths)
  - SSRF guard on /api/publish (permits only dry-run, 127.0.0.1/localhost, or /dev/wirebus-*)
  - 100% DOM-safe frontend (gui/studio.js uses createElement/textContent only)
"""

import argparse
import hmac
import importlib.util
import json
import logging
import os
import secrets
import subprocess
import sys
import time
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.wirebus_cli import (  # noqa: E402
    DRIVERS_DIR,
    EXAMPLES_DIR,
    MODULES_DIR,
    _is_within_directory,
    discover_examples,
    discover_modules,
)

GUI_DIR = REPO_ROOT / "gui"
ASSETS_DIR = REPO_ROOT / "assets"
LOGOS_DIR = ASSETS_DIR / "logos"
LOGO_REGISTRY_PATH = LOGOS_DIR / "logo_registry.json"

logging.basicConfig(level=logging.INFO, format="[WireBus Workbench] %(message)s")

RATE_WINDOW_SEC = 60.0
RATE_MAX_REQUESTS = 180

MODULE_DOMAIN_MAP: Dict[str, str] = {
    "01": "renewables", "02": "renewables", "04": "renewables", "09": "renewables",
    "17": "renewables", "19": "renewables", "22": "renewables", "25": "renewables",
    "03": "grid_comms", "06": "grid_comms", "07": "grid_comms", "08": "grid_comms",
    "10": "grid_comms", "20": "grid_comms", "21": "grid_comms", "26": "grid_comms", "31": "grid_comms",
    "05": "home_ev", "11": "home_ev", "23": "home_ev", "27": "home_ev", "29": "home_ev",
    "12": "ai_markets", "13": "ai_markets", "14": "ai_markets", "15": "ai_markets",
    "16": "ai_markets", "18": "ai_markets", "24": "ai_markets", "28": "ai_markets", "30": "ai_markets",
}


def _load_bus_module() -> Any:
    bus_path = REPO_ROOT / "scripts" / "wirebus_bus.py"
    spec = importlib.util.spec_from_file_location("wirebus_bus_studio", str(bus_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {bus_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def resolve_workbench_token() -> str:
    """Resolves workbench API token from environment or generates a secure ephemeral token."""
    env_tok = os.getenv("WIREBUS_WORKBENCH_TOKEN", "").strip()
    if env_tok and len(env_tok) >= 16:
        return env_tok
    logging.warning("Generating ephemeral session token (instance-isolated). Set WIREBUS_WORKBENCH_TOKEN for persistence.")
    return secrets.token_urlsafe(32)


def build_workbench_html(nonce: str, token: str) -> bytes:
    """Renders gui/index.html with per-request CSP nonce and localhost session token."""
    template_path = GUI_DIR / "index.html"
    raw_html = template_path.read_text(encoding="utf-8")
    rendered = raw_html.replace("__CSP_NONCE__", nonce).replace("__AUTH_TOKEN_JSON__", json.dumps(token))
    return rendered.encode("utf-8")


def _is_safe_publish_endpoint(endpoint: str) -> bool:
    """Restricts GUI endpoints to dry-run, loopback://, localhost/127.0.0.1, can://, unix:///tmp/, or /dev/wirebus-* (prevents SSRF)."""
    ep = endpoint.strip()
    if ep in ("", "dry-run", "stdout"):
        return True
    parsed = urllib.parse.urlparse(ep)
    scheme = parsed.scheme.lower()
    if scheme == "loopback":
        return (parsed.hostname or parsed.path.lstrip("/") or "tcp").lower() in ("tcp", "udp", "unix")
    if scheme == "can":
        iface = (parsed.hostname or parsed.path.lstrip("/") or "").strip()
        return bool(iface) and len(iface) <= 15 and all(c.isalnum() or c in "-_" for c in iface)
    if scheme == "unix":
        return parsed.path.startswith("/tmp/") or parsed.path.startswith("/run/wirebus/")
    if scheme in ("serial", "rs485", "rs422", "rs232", "hart"):
        return parsed.path.startswith("/dev/wirebus-")
    if scheme in ("mqtt", "mosquitto", "tcp", "udp", "hart-ip", "http", "https"):
        return (parsed.hostname or "").lower() in ("127.0.0.1", "localhost", "::1")
    return False


class WireBusWorkbenchServer(ThreadingHTTPServer):
    """HTTP server carrying auth token, unified catalog allow-lists, logo maps, and rate limits."""

    def __init__(self, server_address: Any, handler_cls: Any, auth_token: str) -> None:
        super().__init__(server_address, handler_cls)
        self.auth_token = auth_token
        self.modules = discover_modules()
        self.module_map: Dict[str, Dict[str, str]] = {m["id"]: m for m in self.modules}
        self.example_map: Dict[str, Path] = {p.stem: p for p in discover_examples()}
        self.driver_map: Dict[str, Path] = {
            p.stem: p.resolve()
            for p in sorted(DRIVERS_DIR.iterdir())
            if p.is_file() and p.suffix == ".py" and p.name != "vendor_registry.py" and _is_within_directory(p, DRIVERS_DIR)
        } if DRIVERS_DIR.is_dir() else {}
        self.logo_registry: Dict[str, Any] = (
            json.loads(LOGO_REGISTRY_PATH.read_text(encoding="utf-8"))
            if LOGO_REGISTRY_PATH.is_file()
            else {"modules": {}, "scripts": {}}
        )
        self.script_logo_map: Dict[str, Path] = {}
        for rel_script, meta in self.logo_registry.get("scripts", {}).items():
            stem = Path(rel_script).stem
            lp = (REPO_ROOT / str(meta.get("logo_path", ""))).resolve()
            if lp.is_file() and _is_within_directory(lp, LOGOS_DIR):
                self.script_logo_map[stem] = lp
        self.rate_log: Dict[str, List[float]] = {}

    def build_unified_catalog(self) -> Dict[str, Any]:
        """Builds unified Studio catalog across all 31 modules, 11 examples, and 5 vendor drivers."""
        items: List[Dict[str, Any]] = []
        mod_reg = self.logo_registry.get("modules", {})
        scr_reg = self.logo_registry.get("scripts", {})

        for m in self.modules:
            mid = m["id"]
            prefix = m["prefix"]
            rm = mod_reg.get(mid, {})
            items.append({
                "key": f"module:{mid}",
                "kind": "module",
                "id": mid,
                "prefix": prefix,
                "title": rm.get("title") or mid.replace("-", " ").title(),
                "subtitle": rm.get("subtitle") or mid,
                "domain": MODULE_DOMAIN_MAP.get(prefix, "grid_comms"),
                "script": m["rel_script"],
                "logo_url": f"/api/logo/{mid}",
                "logo_source": "module_custom",
                "upstream_repo": "",
                "bus_target": prefix,
                "cli_command": f"python3 scripts/wirebus_cli.py run {prefix}",
            })

        for stem, path in self.example_map.items():
            rel = str(path.relative_to(REPO_ROOT))
            rs = scr_reg.get(rel, {})
            items.append({
                "key": f"example:{stem}",
                "kind": "example",
                "id": stem,
                "prefix": "EX",
                "title": stem.replace("_", " ").title(),
                "subtitle": rs.get("upstream_repo") or "Reference Example Script",
                "domain": "renewables",
                "script": rel,
                "logo_url": f"/api/script-logo/{stem}" if stem in self.script_logo_map else "/api/asset/wirebus_icon.svg",
                "logo_source": rs.get("source", "custom_functional"),
                "upstream_repo": rs.get("upstream_repo", ""),
                "bus_target": f"example:{stem}",
                "cli_command": f"python3 {rel}",
            })

        for stem, path in self.driver_map.items():
            rel = str(path.relative_to(REPO_ROOT))
            rs = scr_reg.get(rel, {})
            items.append({
                "key": f"driver:{stem}",
                "kind": "driver",
                "id": stem,
                "prefix": "DRV",
                "title": stem.replace("_", " ").title(),
                "subtitle": rs.get("upstream_repo") or "Commercial Vendor Protocol Driver",
                "domain": "grid_comms",
                "script": rel,
                "logo_url": f"/api/script-logo/{stem}" if stem in self.script_logo_map else "/api/asset/wirebus_icon.svg",
                "logo_source": rs.get("source", "custom_functional"),
                "upstream_repo": rs.get("upstream_repo", ""),
                "bus_target": f"driver:{stem}",
                "cli_command": f"python3 {rel} --json",
            })

        return {
            "counts": {
                "modules": len(self.modules),
                "examples": len(self.example_map),
                "drivers": len(self.driver_map),
            },
            "items": items,
        }


class WorkbenchHandler(BaseHTTPRequestHandler):
    """Hardened HTTP handler for WireBus Engineering Studio (GET/POST only)."""

    server: WireBusWorkbenchServer

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        logging.info("%s - %s", self.client_address[0], format % args)

    def _send_security_headers(self, nonce: Optional[str] = None) -> None:
        csp = (
            f"default-src 'self'; script-src 'self' 'nonce-{nonce}'; style-src 'self'; "
            "img-src 'self' data:; frame-ancestors 'none'; object-src 'none'; base-uri 'none';"
            if nonce
            else "default-src 'none'; frame-ancestors 'none';"
        )
        self.send_header("Content-Security-Policy", csp)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")

    def _check_rate_limit(self) -> bool:
        now = time.monotonic()
        ip = self.client_address[0]
        hits = [ts for ts in self.server.rate_log.get(ip, []) if now - ts < RATE_WINDOW_SEC]
        if len(hits) >= RATE_MAX_REQUESTS:
            self.server.rate_log[ip] = hits
            return False
        hits.append(now)
        self.server.rate_log[ip] = hits
        return True

    def _check_auth(self) -> bool:
        auth = self.headers.get("Authorization", "")
        expected = f"Bearer {self.server.auth_token}"
        return hmac.compare_digest(auth, expected)

    def _send_json(self, status: int, body: Dict[str, Any]) -> None:
        raw = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self._send_security_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_bytes(self, content_type: str, data: bytes, sandbox_svg: bool = False) -> None:
        self.send_response(HTTPStatus.OK)
        if sandbox_svg:
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; sandbox;")
        else:
            self._send_security_headers()
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802
        if not self._check_rate_limit():
            self._send_json(HTTPStatus.TOO_MANY_REQUESTS, {"error": "Rate limit exceeded"})
            return

        if self.path == "/":
            nonce = secrets.token_urlsafe(16)
            body = build_workbench_html(nonce, self.server.auth_token)
            self.send_response(HTTPStatus.OK)
            self._send_security_headers(nonce=nonce)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/studio.css":
            self._send_bytes("text/css; charset=utf-8", (GUI_DIR / "studio.css").read_bytes())
            return

        if self.path == "/studio.js":
            self._send_bytes("application/javascript; charset=utf-8", (GUI_DIR / "studio.js").read_bytes())
            return

        if self.path == "/api/asset/wirebus_icon.svg":
            self._send_bytes("image/svg+xml; charset=utf-8", (ASSETS_DIR / "wirebus_icon.svg").read_bytes(), sandbox_svg=True)
            return

        if self.path == "/api/health":
            self._send_json(
                HTTPStatus.OK,
                {
                    "status": "ok",
                    "version": "1.1.0",
                    "modules": len(self.server.modules),
                    "examples": len(self.server.example_map),
                    "drivers": len(self.server.driver_map),
                },
            )
            return

        if self.path == "/api/modules":
            if not self._check_auth():
                self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Unauthorized"})
                return
            mods = [
                {
                    "id": m["id"],
                    "prefix": m["prefix"],
                    "script": m["rel_script"],
                    "logo_url": f"/api/logo/{m['id']}",
                }
                for m in self.server.modules
            ]
            self._send_json(HTTPStatus.OK, {"modules": mods})
            return

        if self.path == "/api/catalog":
            if not self._check_auth():
                self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Unauthorized"})
                return
            self._send_json(HTTPStatus.OK, self.server.build_unified_catalog())
            return

        if self.path == "/api/ports":
            if not self._check_auth():
                self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Unauthorized"})
                return
            bus = _load_bus_module()
            self._send_json(
                HTTPStatus.OK,
                {
                    "protocols": bus.SUPPORTED_PROTOCOLS,
                    "connection_types": bus.CONNECTION_TYPES,
                    "live_ports": bus.scan_live_ports(),
                },
            )
            return

        if self.path == "/api/routes":
            if not self._check_auth():
                self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Unauthorized"})
                return
            bus = _load_bus_module()
            cfg = bus.load_connections()
            self._send_json(
                HTTPStatus.OK,
                {
                    "routes": cfg.get("routes", []),
                    "protocols": bus.SUPPORTED_PROTOCOLS,
                    "connection_types": bus.CONNECTION_TYPES,
                },
            )
            return

        if self.path.startswith("/api/logo/"):
            mod_id = self.path[len("/api/logo/") :].strip()
            if mod_id not in self.server.module_map:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Logo not found"})
                return
            logo_path = (MODULES_DIR / mod_id / "logo.svg").resolve()
            if not _is_within_directory(logo_path, MODULES_DIR) or not logo_path.is_file():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Logo file missing"})
                return
            self._send_bytes("image/svg+xml; charset=utf-8", logo_path.read_bytes(), sandbox_svg=True)
            return

        if self.path.startswith("/api/script-logo/"):
            stem = self.path[len("/api/script-logo/") :].strip()
            logo_path_opt = self.server.script_logo_map.get(stem)
            if logo_path_opt is None or not _is_within_directory(logo_path_opt, LOGOS_DIR) or not logo_path_opt.is_file():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Script logo not found"})
                return
            ext = logo_path_opt.suffix.lower()
            ctype_map = {".svg": "image/svg+xml; charset=utf-8", ".png": "image/png", ".jpg": "image/jpeg"}
            self._send_bytes(ctype_map.get(ext, "application/octet-stream"), logo_path_opt.read_bytes(), sandbox_svg=(ext == ".svg"))
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def _read_json_body(self) -> Optional[Dict[str, Any]]:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 4096:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid payload size"})
                return None
            parsed = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(parsed, dict):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "JSON object required"})
                return None
            return parsed
        except (ValueError, UnicodeDecodeError):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Malformed JSON request"})
            return None

    def do_POST(self) -> None:  # noqa: N802
        if not self._check_rate_limit():
            self._send_json(HTTPStatus.TOO_MANY_REQUESTS, {"error": "Rate limit exceeded"})
            return
        if self.path not in ("/api/run", "/api/publish", "/api/routes", "/api/route-run"):
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
            return
        if not self._check_auth():
            self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Unauthorized"})
            return

        req_body = self._read_json_body()
        if req_body is None:
            return

        if self.path == "/api/routes":
            route_id = str(req_body.get("id", "")).strip()
            source = str(req_body.get("source", "")).strip()
            destination = str(req_body.get("destination", "")).strip()
            protocol = str(req_body.get("protocol", "mqtt")).strip().lower()
            conn_type = str(req_body.get("connection_type", "rj45-ethernet")).strip()
            port_uri = str(req_body.get("port_uri", "loopback://tcp")).strip() or "loopback://tcp"
            baudrate = int(req_body.get("baudrate", 9600))
            if not _is_safe_publish_endpoint(port_uri):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Disallowed port_uri (must be loopback://, localhost, can://, unix:///tmp/, or /dev/wirebus-*)"})
                return
            bus = _load_bus_module()
            try:
                saved = bus.save_connection_profile(
                    route_id=route_id,
                    source=source,
                    destination=destination,
                    protocol=protocol,
                    connection_type=conn_type,
                    port_uri=port_uri,
                    baudrate=baudrate,
                    description=str(req_body.get("description", "")).strip(),
                )
            except (ValueError, OSError) as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return
            self._send_json(HTTPStatus.OK, {"saved": saved})
            return

        if self.path == "/api/route-run":
            bus = _load_bus_module()
            route_id = str(req_body.get("route_id", "")).strip()
            try:
                if route_id:
                    res = bus.run_saved_connection(route_id)
                else:
                    source = str(req_body.get("source", "")).strip()
                    destination = str(req_body.get("destination", "")).strip()
                    protocol = str(req_body.get("protocol", "mqtt")).strip().lower()
                    conn_type = str(req_body.get("connection_type", "rj45-ethernet")).strip()
                    port_uri = str(req_body.get("port_uri", "loopback://tcp")).strip() or "loopback://tcp"
                    baudrate = int(req_body.get("baudrate", 9600))
                    if not _is_safe_publish_endpoint(port_uri):
                        self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Disallowed port_uri for SSRF protection"})
                        return
                    res = bus.route_between_targets(
                        source=source,
                        destination=destination,
                        protocol=protocol,
                        connection_type=conn_type,
                        port_uri=port_uri,
                        baudrate=baudrate,
                    )
            except (ValueError, OSError) as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return
            self._send_json(HTTPStatus.OK, res)
            return

        if self.path == "/api/publish":
            target = str(req_body.get("target", "")).strip()
            protocol = str(req_body.get("protocol", "mqtt")).strip().lower()
            endpoint = str(req_body.get("endpoint", "dry-run")).strip() or "dry-run"
            baudrate = int(req_body.get("baudrate", 9600))
            if not _is_safe_publish_endpoint(endpoint):
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": "Endpoint restricted to dry-run, localhost/127.0.0.1, or /dev/wirebus-* for security"},
                )
                return
            bus = _load_bus_module()
            if protocol not in bus.SUPPORTED_PROTOCOLS:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": f"Unsupported protocol: {protocol}"})
                return
            try:
                res = bus.execute_and_publish(
                    target=target,
                    protocol=protocol,
                    endpoint=endpoint,
                    baudrate=baudrate,
                    dry_run=(endpoint == "dry-run"),
                )
            except (ValueError, OSError) as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return
            self._send_json(HTTPStatus.OK, res)
            return

        # POST /api/run (supports module, example, or vendor driver via strict allow-lists)
        kind = str(req_body.get("kind", "module")).strip().lower()
        target_id = str(req_body.get("module") or req_body.get("target") or "").strip()

        script_path: Optional[Path] = None
        allowed_root: Optional[Path] = None
        use_json_flag = True

        if kind == "module" and target_id in self.server.module_map:
            script_path = Path(self.server.module_map[target_id]["script"]).resolve()
            allowed_root = MODULES_DIR
            use_json_flag = True
        elif kind == "driver" and target_id in self.server.driver_map:
            script_path = self.server.driver_map[target_id].resolve()
            allowed_root = DRIVERS_DIR
            use_json_flag = True
        elif kind == "example" and target_id in self.server.example_map:
            script_path = self.server.example_map[target_id].resolve()
            allowed_root = EXAMPLES_DIR
            use_json_flag = False
        else:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Unknown or disallowed target ID"})
            return

        if not _is_within_directory(script_path, allowed_root):
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Disallowed script path"})
            return

        cmd = [sys.executable, str(script_path)] + (["--json"] if use_json_flag else [])
        t0 = time.perf_counter()
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=30,
                shell=False,
                check=False,
            )
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        except subprocess.TimeoutExpired:
            self._send_json(HTTPStatus.GATEWAY_TIMEOUT, {"error": "Execution timed out"})
            return

        if proc.returncode != 0:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "Target execution failed"})
            return

        try:
            parsed_out: Any = json.loads(proc.stdout) if use_json_flag else {"raw_output": proc.stdout.strip()}
        except json.JSONDecodeError:
            parsed_out = {"raw_output": proc.stdout.strip()}

        self._send_json(
            HTTPStatus.OK,
            {"module": target_id, "kind": kind, "elapsed_ms": elapsed_ms, "data": parsed_out},
        )


def create_server(port: int = 8765, token: Optional[str] = None) -> WireBusWorkbenchServer:
    """Creates a localhost-only (127.0.0.1) WireBusWorkbenchServer instance."""
    resolved_token = token or resolve_workbench_token()
    return WireBusWorkbenchServer(("127.0.0.1", port), WorkbenchHandler, resolved_token)


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entry point for WireBus Engineering Studio (localhost GUI)."""
    parser = argparse.ArgumentParser(description="WireBus Engineering Studio — Secure Localhost GUI (127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Localhost port (default: 8765)")
    parser.add_argument("--open", action="store_true", help="Automatically open Studio in the default web browser")
    args = parser.parse_args(argv)

    srv = create_server(port=args.port)
    url = f"http://127.0.0.1:{args.port}/"
    logging.info("Serving WireBus Engineering Studio on %s (31 modules, 11 examples, 5 drivers ready)", url)
    if args.open:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        logging.info("Shutting down WireBus Studio.")
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
