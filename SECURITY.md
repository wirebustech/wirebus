# Security Policy

## Supported Versions

| Version | Supported |
|---|---|
| **v1.1.x (LTS)** | ✅ Actively supported with security updates |
| **v1.0.x** | ❌ Archived (upgrade to `v1.1.x`) |

## Reporting a Vulnerability

Please **do not** open a public GitHub issue for security vulnerabilities affecting OT/SCADA integrations, the local Workbench server, Docker configs, or authentication/credential handling.

Instead, report vulnerabilities privately via GitHub Security Advisories on [`wirebustech/wirebus`](https://github.com/wirebustech/wirebus/security/advisories) or contact the repository administrators directly.

## Security Baselines Enforced in WireBus

- **Zero Hardcoded Secrets:** `config/docker-compose.yml` requires external `.env` secrets (`config/.env.example`), and `scripts/verify_before_push.py` blocks tracked `.env` files, PATs, and private keys.
- **Localhost-Only Services by Default:** Both Docker telemetry ports and `scripts/wirebus_workbench.py` bind to `127.0.0.1` by default.
- **Strict Workbench Controls:** Ephemeral cryptographic Bearer auth (`secrets.token_urlsafe(32)`), CSP with per-request nonces, `X-Frame-Options: DENY`, `nosniff`, per-IP rate limiting, allow-listed module execution (`shell=False`), and DOM-safe frontend rendering.
- **Least-Privilege Hardware Interfaces:** `config/linux-hardware/` sets `0660` (`dialout`) permissions and hardened `systemd` sandboxing (`ProtectSystem=strict`, `NoNewPrivileges=true`).
