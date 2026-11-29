#!/usr/bin/env python3
"""
WireBus GitHub Administrator Governance & Release Publisher Utility
Configures GitHub Branch Protection on `main` (requiring PR review + administrator
CODEOWNERS approval + passing Final Verification Gate CI check) and publishes
GitHub Releases for `releases/vX.Y.Z/` using Git's configured credential helper.

Usage:
  python3 scripts/configure_github_governance.py status
  python3 scripts/configure_github_governance.py protect-main
  python3 scripts/configure_github_governance.py publish-release v1.1.0
"""

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
OWNER = "wirebustech"
REPO = "wirebus"


def get_github_token() -> Optional[str]:
    """Obtains GitHub token via environment or git credential helper (never logged)."""
    env_tok = os.getenv("GITHUB_TOKEN", "").strip()
    if env_tok:
        return env_tok
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    proc = subprocess.run(
        ["git", "credential", "fill"],
        input="protocol=https\nhost=github.com\n\n",
        text=True,
        capture_output=True,
        env=env,
        shell=False,
        check=False,
    )
    for line in proc.stdout.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1].strip()
    return None


def github_api(method: str, endpoint: str, token: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Executes an authenticated GitHub REST API v3 request."""
    url = f"https://api.github.com{endpoint}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "wirebus-governance-cli",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else {"status": resp.status}


def cmd_protect_main(token: str) -> int:
    """Applies administrator branch protection on `main` requiring CI + PR reviews."""
    payload: Dict[str, Any] = {
        "required_status_checks": {
            "strict": True,
            "contexts": ["Final Verification Gate"],
        },
        "enforce_admins": False,
        "required_pull_request_reviews": {
            "dismiss_stale_reviews": True,
            "require_code_owner_reviews": True,
            "required_approving_review_count": 1,
        },
        "restrictions": None,
        "required_linear_history": False,
        "allow_force_pushes": False,
        "allow_deletions": False,
    }
    try:
        res = github_api("PUT", f"/repos/{OWNER}/{REPO}/branches/main/protection", token, payload)
        print(f"✅ Branch protection configured on {OWNER}/{REPO}:main (URL: {res.get('url', 'ok')})")
        return 0
    except urllib.error.HTTPError as exc:
        err = exc.read().decode("utf-8", errors="replace")
        print(f"⚠️  GitHub API returned HTTP {exc.code}: {err}", file=sys.stderr)
        return 1


def cmd_publish_release(token: str, tag: str) -> int:
    """Publishes or updates a GitHub Release from releases/<tag>/RELEASE_NOTES.md."""
    notes_path = REPO_ROOT / "releases" / tag / "RELEASE_NOTES.md"
    if not notes_path.is_file():
        print(f"❌ Missing release notes file: {notes_path}", file=sys.stderr)
        return 2
    body = notes_path.read_text(encoding="utf-8")
    payload = {
        "tag_name": tag,
        "target_commitish": "main",
        "name": f"WireBus {tag} LTS",
        "body": body,
        "draft": False,
        "prerelease": False,
    }
    try:
        res = github_api("POST", f"/repos/{OWNER}/{REPO}/releases", token, payload)
        print(f"✅ Published GitHub Release {tag}: {res.get('html_url')}")
        return 0
    except urllib.error.HTTPError as exc:
        err = exc.read().decode("utf-8", errors="replace")
        print(f"⚠️  GitHub Release API returned HTTP {exc.code}: {err}", file=sys.stderr)
        return 1


def cmd_status(token: str) -> int:
    """Checks current repository visibility, default branch, and published releases."""
    try:
        repo_info = github_api("GET", f"/repos/{OWNER}/{REPO}", token)
        releases = github_api("GET", f"/repos/{OWNER}/{REPO}/releases", token)
        print(f"📦 Repository: {repo_info.get('full_name')} (private={repo_info.get('private')}, default={repo_info.get('default_branch')})")
        if isinstance(releases, list):
            print(f"🏷️  Published Releases ({len(releases)}): {[r.get('tag_name') for r in releases]}")
        return 0
    except urllib.error.HTTPError as exc:
        print(f"⚠️  GitHub API HTTP {exc.code}", file=sys.stderr)
        return 1


def main() -> int:
    """CLI entry point for GitHub repository governance."""
    parser = argparse.ArgumentParser(description="WireBus GitHub Branch Protection & Release Publisher")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="Inspect GitHub repo & release status")
    sub.add_parser("protect-main", help="Apply branch protection & CODEOWNERS review gate on main")
    p_rel = sub.add_parser("publish-release", help="Publish a GitHub Release from releases/<tag>/")
    p_rel.add_argument("tag", help="Release tag (e.g., v1.1.0)")

    args = parser.parse_args()
    token = get_github_token()
    if not token:
        print("❌ No GitHub credentials found. Set GITHUB_TOKEN or configure git credentials.", file=sys.stderr)
        return 2

    if args.command == "status":
        return cmd_status(token)
    if args.command == "protect-main":
        return cmd_protect_main(token)
    if args.command == "publish-release":
        return cmd_publish_release(token, args.tag)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
