# Contributing to WireBus

Welcome to **WireBus**! This guide defines our team workflow, branching strategy, versioning rules, and mandatory **Final Verification Gate** so multiple developers can collaborate safely and efficiently.

---

## 1. One-Time Developer Onboarding

```bash
git clone https://github.com/wirebustech/wirebus.git
cd wirebus

# Activate repository-managed Git hooks (.githooks/pre-commit, commit-msg, pre-push)
make setup
# or: bash scripts/setup_dev_hooks.sh
```

---

## 2. Branching & Release Model

| Branch Pattern | Purpose | Merge Gate |
|---|---|---|
| `main` | Protected stable LTS release line (`v1.1.x`) | PR + **Final Verification Gate** CI + Administrator (`CODEOWNERS`) approval |
| `release/vX.Y` | Release stabilization & backport maintenance branch | PR + CI + Administrator approval |
| `feat/<short-name>` | New modules, drivers, or major enhancements | Branches from `main`, PR into `main` |
| `fix/<short-name>` | Bug fixes, solver corrections, security patches | Branches from `main`, PR into `main` |
| `docs/<short-name>` | Documentation, release notes, or catalog updates | Branches from `main`, PR into `main` |

---

## 3. Conventional Commits (Enforced by Hook & CI)

Every commit message and Pull Request title must follow [Conventional Commits](https://www.conventionalcommits.org/):

```text
<type>(optional-scope): <concise imperative summary>
```

Allowed types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `release`.

Examples:
- `feat(mod27): add green-button CSV interval parser`
- `fix(mod07): include cable reactance in 3-phase feeder drop`
- `release(v1.2.0): bump version and publish release manifest`

---

## 4. Mandatory Final Verification Gate (Before Commit & Push)

No commit or push should be submitted to the administrator until the local **Final Verification Gate** passes cleanly:

```bash
# Fast pre-commit check (runs automatically on `git commit`)
make verify-fast

# Full Final Verification Gate (runs automatically on `git push` and in GitHub Actions CI)
make verify
# or: python3 scripts/verify_before_push.py
```

The Final Verification Gate enforces:
1. Zero leaked secrets, PATs, private keys, or `.env` files in tracked files
2. Version consistency (`VERSION`, `pyproject.toml`, `build-scripts/`, `releases/vX.Y.Z/`)
3. Shell script syntax (`bash -n`)
4. SCADA, Mosquitto, Grafana & Docker config audit (`0` errors, `0` advisories)
5. Frontend JS syntax (`node --check website/app.js gui/studio.js`)
6. Static type checking (`mypy` with `0` errors across all Python files)
7. Full regression suite (`tests/` — all 31 modules `--json`, physics invariants, protocol checksums, logo inheritance, and localhost Studio GUI security tests)

---

## 5. Adding a New Functional Module

1. Create `modules/NN-<slug>/README.md` and `modules/NN-<slug>/<name>_suite.py`.
2. Support `--json` CLI output returning a clean JSON dictionary and pass `mypy` with 0 errors.
3. Add upstream GitHub repositories to `config/github_module_catalog.json` and `docs/RENEWABLE_SUITE.md`.
4. Add unit/physics invariant tests in `tests/test_wirebus_suite.py`.
5. Run `make verify` and open a Pull Request using `.github/PULL_REQUEST_TEMPLATE.md`.

---

## 6. Administrator Release Process

```bash
# 1. Bump version & scaffold releases/vX.Y.Z/
python3 scripts/release_manager.py bump minor   # or patch / major

# 2. Update CHANGELOG.md and releases/vX.Y.Z/RELEASE_NOTES.md
# 3. Run full Final Verification Gate
make verify

# 4. Commit, tag, and push (triggers .github/workflows/release.yml)
git tag -a v1.2.0 -m "WireBus v1.2.0 LTS"
git push origin main --tags
```
