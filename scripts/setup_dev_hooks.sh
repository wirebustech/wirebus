#!/usr/bin/env bash
# WireBus Developer Onboarding — Activates repository-managed Git verification hooks
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "${SCRIPT_DIR}")"

chmod +x "${REPO_DIR}/.githooks/pre-commit" "${REPO_DIR}/.githooks/commit-msg" "${REPO_DIR}/.githooks/pre-push"
git -C "${REPO_DIR}" config core.hooksPath .githooks

echo "✅ [WireBus Dev Setup] Activated .githooks/ (pre-commit, commit-msg, pre-push)."
echo "   Run 'python3 scripts/verify_before_push.py' anytime to execute the full verification gate."
