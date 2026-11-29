# WireBus Releases Directory

This directory organizes **WireBus** into dedicated versioned release sections so teams, administrators, and downstream integrators can track every milestone, inspect release manifests, and audit upgrades cleanly.

## Release Channels & Lifecycle Matrix

| Version | Channel / Branch | Status | Modules | Release Date | Directory |
|---|---|---|---|---|---|
| **v1.2.0** | `main` / `v1.2.0` | **Current Stable (LTS)** | 31 Active Modules + Studio GUI + ISO Builder | 2026-11-29 | [`releases/v1.2.0/`](v1.2.0/RELEASE_NOTES.md) |
| **v1.1.0** | Tag `v1.1.0` | Previous Stable LTS | 31 Active Modules | 2026-11-28 | [`releases/v1.1.0/`](v1.1.0/RELEASE_NOTES.md) |
| **v1.0.0** | Tag `v1.0.0` | Archived Baseline | 14 Core Modules | 2026-10-07 | [`releases/v1.0.0/`](v1.0.0/RELEASE_NOTES.md) |

## Versioning Policy (SemVer 2.0.0)

- **`MAJOR` (`X.0.0`)**: Breaking CLI/schema changes or major OS base transitions.
- **`MINOR` (`1.X.0`)**: New functional modules, new vendor drivers, hardware profiles, or non-breaking feature expansions.
- **`PATCH` (`1.1.X`)**: Bug fixes, physics/solver accuracy updates, security patches, and documentation fixes.

## Release Workflow for Administrators

```bash
# 1. Verify version alignment across VERSION, pyproject.toml, build-scripts, and assets
python3 scripts/release_manager.py check

# 2. Run the mandatory Final Verification Gate before committing/tagging
python3 scripts/verify_before_push.py

# 3. Bump to a new release version (auto-scaffolds releases/vX.Y.Z/)
python3 scripts/release_manager.py bump minor   # or patch / major

# 4. Tag and push to trigger .github/workflows/release.yml
git tag -a v1.1.0 -m "WireBus v1.1.0 LTS"
git push origin main --tags
```
