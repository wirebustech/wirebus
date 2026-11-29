#!/usr/bin/env python3
"""
WireBus Secure Localhost Engineering Workbench Server
Serves an interactive browser UI and JSON API bound strictly to 127.0.0.1 for running
any of the 30 allow-listed WireBus functional modules live.

Security Controls:
  - Strictly bound to 127.0.0.1 (never 0.0.0.0)
  - Ephemeral cryptographic bearer token (WIREBUS_WORKBENCH_TOKEN or secrets.token_urlsafe)
  - Strict Content-Security-Policy with per-request nonce, X-Frame-Options: DENY, nosniff
  - Per-IP sliding-window rate limiting on API endpoints
  - Strict allow-list module dispatch (no shell interpolation, no arbitrary paths)
  - DOM-safe frontend (textContent / createElement only; zero innerHTML / eval)
"""

import argparse
import hmac
import json
import logging
import os
import secrets
import sys
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.wirebus_cli import MODULES_DIR, _is_within_directory, discover_modules  # noqa: E402

logging.basicConfig(level=logging.INFO, format="[WireBus Workbench] %(message)s")

RATE_WINDOW_SEC = 60.0
RATE_MAX_REQUESTS = 60


def resolve_workbench_token() -> str:
    """Resolves workbench API token from environment or generates a secure ephemeral token."""
    env_tok = os.getenv("WIREBUS_WORKBENCH_TOKEN", "").strip()
    if env_tok and len(env_tok) >= 16:
        return env_tok
    logging.warning("Generating ephemeral session token (instance-isolated). Set WIREBUS_WORKBENCH_TOKEN for persistence.")
    return secrets.token_urlsafe(32)


def build_workbench_html(nonce: str, token: str) -> bytes:
    """Renders the localhost-only WireBus Workbench UI using safe DOM methods only."""
    # Token is injected only into the same-origin localhost page rendered on 127.0.0.1
    # TODO(security): For multi-user deployments, replace ephemeral token with OAuth2/OIDC + HttpOnly Secure cookies.
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>WireBus Local Engineering Workbench</title>
  <style nonce="{nonce}">
    body {{ font-family: system-ui, -apple-system, sans-serif; background: #0b1120; color: #e2e8f0; margin: 0; padding: 24px; }}
    .wrap {{ max-width: 1120px; margin: 0 auto; }}
    h1 {{ color: #38bdf8; margin-bottom: 6px; }}
    .sub {{ color: #94a3b8; margin-bottom: 20px; }}
    .grid {{ display: grid; grid-template-columns: 340px 1fr; gap: 20px; }}
    .panel {{ background: #111827; border: 1px solid #1e293b; border-radius: 10px; padding: 16px; }}
    .mod-list {{ max-height: 70vh; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; }}
    button.mod-btn {{ display: flex; align-items: center; gap: 10px; text-align: left; background: #1e293b; color: #f8fafc; border: 1px solid #334155; border-radius: 6px; padding: 8px 10px; cursor: pointer; font-family: monospace; }}
    button.mod-btn:hover {{ border-color: #38bdf8; }}
    img.mod-logo {{ width: 28px; height: 28px; border-radius: 6px; flex-shrink: 0; }}
    pre {{ background: #020617; color: #86efac; padding: 14px; border-radius: 8px; overflow-x: auto; font-size: 13px; min-height: 360px; }}
    .status {{ font-size: 13px; color: #fbbf24; margin-bottom: 10px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>WireBus Local Engineering Workbench</h1>
    <p class="sub">Localhost-only (127.0.0.1) runner across all 31 WireBus functional energy modules.</p>
    <div class="grid">
      <div class="panel">
        <div class="status" id="mod-count">Loading modules...</div>
        <div class="mod-list" id="mod-list"></div>
      </div>
      <div class="panel">
        <div class="status" id="run-status">Select any module on the left to run live JSON computation.</div>
        <pre id="json-output">{{}}</pre>
      </div>
    </div>
  </div>
  <script nonce="{nonce}">
    const AUTH_TOKEN = {json.dumps(token)};
    const modListEl = document.getElementById('mod-list');
    const modCountEl = document.getElementById('mod-count');
    const runStatusEl = document.getElementById('run-status');
    const jsonOutEl = document.getElementById('json-output');

    async function loadModules() {{
      const resp = await fetch('/api/modules', {{ headers: {{ 'Authorization': 'Bearer ' + AUTH_TOKEN }} }});
      if (!resp.ok) {{ modCountEl.textContent = 'Failed to load modules.'; return; }}
      const data = await resp.json();
      modCountEl.textContent = 'Available Modules: ' + String(data.modules.length);
      modListEl.replaceChildren();
      data.modules.forEach((m) => {{
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'mod-btn';
        if (m.logo_url) {{
          const img = document.createElement('img');
          img.src = m.logo_url;
          img.alt = m.id;
          img.className = 'mod-logo';
          btn.appendChild(img);
        }}
        const lbl = document.createElement('span');
        lbl.textContent = '[' + m.prefix + '] ' + m.id;
        btn.appendChild(lbl);
        btn.addEventListener('click', () => runModule(m.id));
        modListEl.appendChild(btn);
      }});
    }}

    async function runModule(modId) {{
      runStatusEl.textContent = 'Running ' + modId + ' ...';
      const resp = await fetch('/api/run', {{
        method: 'POST',
        headers: {{
          'Content-Type': 'application/json',
          'Authorization': 'Bearer ' + AUTH_TOKEN
        }},
        body: JSON.stringify({{ module: modId }})
      }});
      const payload = await resp.json();
      if (!resp.ok) {{
        runStatusEl.textContent = 'Error: ' + String(payload.error || resp.status);
        jsonOutEl.textContent = JSON.stringify(payload, null, 2);
        return;
      }}
      runStatusEl.textContent = 'Completed ' + modId + ' in ' + String(payload.elapsed_ms) + ' ms';
      jsonOutEl.textContent = JSON.stringify(payload.data, null, 2);
    }}

    loadModules();
  </script>
</body>
</html>
"""
    return html.encode("utf-8")


class WireBusWorkbenchServer(ThreadingHTTPServer):
    """HTTP server carrying ephemeral auth token, module allow-list, and rate-limit state."""

    def __init__(self, server_address: Any, handler_cls: Any, auth_token: str) -> None:
        super().__init__(server_address, handler_cls)
        self.auth_token = auth_token
        self.modules = discover_modules()
        self.module_map: Dict[str, Dict[str, str]] = {m["id"]: m for m in self.modules}
        self.rate_log: Dict[str, List[float]] = {}


class WorkbenchHandler(BaseHTTPRequestHandler):
    """Hardened HTTP handler for WireBus Workbench (GET/POST only)."""

    server: WireBusWorkbenchServer

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        logging.info("%s - %s", self.client_address[0], format % args)

    def _send_security_headers(self, nonce: Optional[str] = None) -> None:
        csp = (
            f"default-src 'self'; script-src 'nonce-{nonce}'; style-src 'nonce-{nonce}'; "
            "frame-ancestors 'none'; object-src 'none'; base-uri 'none';"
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

        if self.path == "/api/health":
            self._send_json(HTTPStatus.OK, {"status": "ok", "modules": len(self.server.modules)})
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

        if self.path.startswith("/api/logo/"):
            mod_id = self.path[len("/api/logo/") :].strip()
            if mod_id not in self.server.module_map:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Logo not found"})
                return
            logo_path = (MODULES_DIR / mod_id / "logo.svg").resolve()
            if not _is_within_directory(logo_path, MODULES_DIR) or not logo_path.is_file():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Logo file missing"})
                return
            raw_svg = logo_path.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; sandbox;")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
            self.send_header("Content-Length", str(len(raw_svg)))
            self.end_headers()
            self.wfile.write(raw_svg)
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def do_POST(self) -> None:  # noqa: N802
        if not self._check_rate_limit():
            self._send_json(HTTPStatus.TOO_MANY_REQUESTS, {"error": "Rate limit exceeded"})
            return
        if self.path != "/api/run":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
            return
        if not self._check_auth():
            self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Unauthorized"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 4096:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid payload size"})
                return
            req_body = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Malformed JSON request"})
            return

        mod_id = str(req_body.get("module", "")).strip()
        if mod_id not in self.server.module_map:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Unknown or disallowed module ID"})
            return

        script_path = Path(self.server.module_map[mod_id]["script"]).resolve()
        if not _is_within_directory(script_path, MODULES_DIR):
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Disallowed module path"})
            return
        # Execute allow-listed module with --json
        import subprocess
        t0 = time.perf_counter()
        try:
            proc = subprocess.run(
                [sys.executable, str(script_path), "--json"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=30,
                shell=False,
                check=False,
            )
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        except subprocess.TimeoutExpired:
            self._send_json(HTTPStatus.GATEWAY_TIMEOUT, {"error": "Module execution timed out"})
            return

        if proc.returncode != 0:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "Module execution failed"})
            return

        try:
            parsed = json.loads(proc.stdout)
        except json.JSONDecodeError:
            parsed = {"raw_output": proc.stdout.strip()}

        self._send_json(HTTPStatus.OK, {"module": mod_id, "elapsed_ms": elapsed_ms, "data": parsed})


def create_server(port: int = 8765, token: Optional[str] = None) -> WireBusWorkbenchServer:
    """Creates a localhost-only (127.0.0.1) WireBusWorkbenchServer instance."""
    resolved_token = token or resolve_workbench_token()
    return WireBusWorkbenchServer(("127.0.0.1", port), WorkbenchHandler, resolved_token)


def main() -> None:
    """CLI entry point for the WireBus Local Engineering Workbench."""
    parser = argparse.ArgumentParser(description="WireBus Secure Localhost Workbench (127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Localhost port (default: 8765)")
    args = parser.parse_args()

    srv = create_server(port=args.port)
    logging.info("Serving WireBus Workbench on http://127.0.0.1:%d (30 modules ready)", args.port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        logging.info("Shutting down workbench.")
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
