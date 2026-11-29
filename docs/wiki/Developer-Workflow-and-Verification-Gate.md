# Developer Workflow & Final Verification Gate

WireBus enforces a two-tier quality gate (local Git hooks + GitHub Actions Branch Protection) so multi-developer teams can merge safely into `main`.

## 1. Developer Setup

```bash
git clone https://github.com/wirebustech/wirebus.git
cd wirebus
make setup   # Activates .githooks/pre-commit, commit-msg, and pre-push
```

## 2. Branching & Conventional Commits

1. Branch off `main` (`feat/<topic>`, `fix/<topic>`, `docs/<topic>`).
2. Write Conventional Commits (`feat(mod27): ...`, `fix(mod07): ...`).
3. Run the **Final Verification Gate** locally before pushing:
   ```bash
   make verify
   ```

## 3. Administrator Merge & Release Control

- `main` is protected by GitHub Branch Protection requiring:
  - Passing **`Final Verification Gate`** CI check (Python 3.11 & 3.13)
  - Pull Request approval from **`CODEOWNERS` (`@wirebustech`)**
- Creating and pushing an annotated semver tag (`v1.2.0`) triggers `.github/workflows/release.yml` and `.github/workflows/packages.yml`, publishing the verified release archive, SHA256 checksums, and GHCR container package automatically.
