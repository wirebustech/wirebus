#!/usr/bin/env python3
"""
WireBus GitHub Repository Features, Issues, Labels, Milestones & Projects Bootstrapper

Enables all GitHub functionalities (Issues, Wiki, Projects, Discussions, Topics) and
populates structured labels, milestones, initial roadmap issues, and a GitHub Project V2
board via official GitHub REST & GraphQL APIs using the admin's git credentials.

Usage:
  python3 scripts/setup_github_features.py
"""

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

OWNER = "wirebustech"
REPO = "wirebus"


def get_github_token() -> Optional[str]:
    """Reads GitHub token from GITHUB_TOKEN or git credential helper (never printed)."""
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


def gh_rest(method: str, path: str, token: str, payload: Optional[Dict[str, Any]] = None) -> Tuple[int, Any]:
    """Calls GitHub REST API v3 and returns (http_status, parsed_json)."""
    url = f"https://api.github.com{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "wirebus-github-bootstrapper",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            body = {"message": raw}
        return exc.code, body


def gh_graphql(token: str, query: str, variables: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    """Calls GitHub GraphQL API v4."""
    return gh_rest("POST", "/graphql", token, {"query": query, "variables": variables})


def enable_repo_features_and_topics(token: str) -> Dict[str, Any]:
    """Enables Issues, Wiki, Projects, Discussions, description, and topics."""
    st, repo = gh_rest(
        "PATCH",
        f"/repos/{OWNER}/{REPO}",
        token,
        {
            "description": "WireBus — Open-source energy systems Linux distribution: 30 active modules for solar PV, wind, microgrid OPF, resilience, TIMES-OS modeling, SCADA, and homeowner net metering.",
            "homepage": f"https://github.com/{OWNER}/{REPO}",
            "has_issues": True,
            "has_projects": True,
            "has_wiki": True,
            "has_discussions": True,
            "has_downloads": True,
            "allow_squash_merge": True,
            "allow_merge_commit": True,
            "allow_rebase_merge": True,
            "delete_branch_on_merge": True,
        },
    )
    print(f"[Repo Features] HTTP {st} | issues={repo.get('has_issues')} wiki={repo.get('has_wiki')} projects={repo.get('has_projects')} discussions={repo.get('has_discussions')}")

    topics = [
        "energy-systems",
        "renewable-energy",
        "microgrid",
        "solar-pv",
        "battery-storage",
        "net-metering",
        "scada",
        "modbus",
        "pypsa",
        "times-os",
        "energy-resilience",
        "lca",
        "virtual-power-plant",
        "linux-distribution",
        "open-source-energy",
    ]
    st_t, _ = gh_rest("PUT", f"/repos/{OWNER}/{REPO}/topics", token, {"names": topics})
    print(f"[Repo Topics]   HTTP {st_t} ({len(topics)} topics configured)")
    return repo


def ensure_labels(token: str) -> None:
    """Creates structured WireBus team labels idempotently."""
    labels = [
        ("module", "0e8a16", "Functional energy module under modules/"),
        ("vendor-driver", "1d76db", "Commercial inverter, BMS, PLC, or meter driver"),
        ("home-energy", "fbca04", "Homeowner consumption, solar & net-metering billing"),
        ("scada-ot", "d93f0b", "SCADA, Modbus, MQTT, Grafana, InfluxDB, or OT security"),
        ("resilience", "5319e7", "Grid resilience, outage survivability & N-k restoration"),
        ("release", "006b75", "Versioned release management & packaging"),
        ("security", "b60205", "Security hardening, OT/ICS controls & compliance"),
        ("priority:high", "e11d48", "High-priority milestone item"),
        ("v1.2-roadmap", "0284c7", "Scheduled for WireBus v1.2.0"),
        ("good-first-issue", "7057ff", "Well-scoped task for new WireBus contributors"),
    ]
    created = 0
    for name, color, desc in labels:
        st, _ = gh_rest("POST", f"/repos/{OWNER}/{REPO}/labels", token, {"name": name, "color": color, "description": desc})
        if st == 201:
            created += 1
    print(f"[Labels]        Ensured {len(labels)} team labels ({created} newly created)")


def ensure_milestones(token: str) -> Dict[str, int]:
    """Creates release milestones idempotently and returns title -> milestone number."""
    _, existing = gh_rest("GET", f"/repos/{OWNER}/{REPO}/milestones?state=all", token)
    ms_map: Dict[str, int] = {}
    if isinstance(existing, list):
        for m in existing:
            ms_map[m["title"]] = int(m["number"])

    desired = [
        ("v1.1.0 LTS", "closed", "30 active modules, homeowner net metering, hardware profiles, Workbench & governance"),
        ("v1.2.0 — Live Hardware & Open Data", "open", "Live serial/CAN/Modbus I/O flags, open weather/tariff fetchers & Green Button CSV/XML"),
        ("v1.3.0 — Bootable ISO & Multi-Site SCADA", "open", "Reproducible Ubuntu Noble live-build/Packer ISO image & multi-site SCADA federation"),
    ]
    for title, state, desc in desired:
        if title not in ms_map:
            st, body = gh_rest("POST", f"/repos/{OWNER}/{REPO}/milestones", token, {"title": title, "state": state, "description": desc})
            if st == 201 and "number" in body:
                ms_map[title] = int(body["number"])
    print(f"[Milestones]    Active map: {ms_map}")
    return ms_map


def ensure_seed_issues(token: str, ms_map: Dict[str, int]) -> List[Dict[str, Any]]:
    """Creates initial developer onboarding & roadmap issues idempotently."""
    _, existing = gh_rest("GET", f"/repos/{OWNER}/{REPO}/issues?state=all&per_page=100", token)
    existing_titles = {it["title"]: it for it in existing} if isinstance(existing, list) else {}

    seed_issues = [
        {
            "title": "docs(onboarding): Developer Workflow & Final Verification Gate Checklist",
            "labels": ["good-first-issue", "release"],
            "milestone": ms_map.get("v1.2.0 — Live Hardware & Open Data"),
            "body": (
                "Welcome to **WireBus**! Every developer contributing to this repository should:\n\n"
                "1. Run `make setup` to enable `.githooks/` (`pre-commit`, `commit-msg`, `pre-push`).\n"
                "2. Work on feature/fix branches (`feat/*`, `fix/*`, `docs/*`) using Conventional Commits.\n"
                "3. Run `make verify` (`python3 scripts/verify_before_push.py`) prior to opening a PR.\n"
                "4. Request administrator (`@wirebustech`) review via `CODEOWNERS`.\n\n"
                "See [`CONTRIBUTING.md`](https://github.com/wirebustech/wirebus/blob/main/CONTRIBUTING.md) for full details."
            ),
        },
        {
            "title": "feat(drivers): Add live --serial, --can, and --modbus-host I/O flags to vendor-drivers/",
            "labels": ["vendor-driver", "priority:high", "v1.2-roadmap"],
            "milestone": ms_map.get("v1.2.0 — Live Hardware & Open Data"),
            "body": (
                "Extend all 5 hardware vendor drivers (`victron_vrm_bridge.py`, `pylontech_bms_reader.py`, "
                "`siemens_s7_scada.py`, `luxpower_cloud_client.py`, `sma_fronius_drivers.py`) to optionally read live "
                "frames from `/dev/wirebus-vedirect`, `can0`, `/dev/wirebus-rs485`, or TCP Modbus endpoints while "
                "preserving offline sample decoding for CI."
            ),
        },
        {
            "title": "feat(home): Add Green Button XML & live DSMR P1 serial reader to Module 27",
            "labels": ["home-energy", "module", "v1.2-roadmap"],
            "milestone": ms_map.get("v1.2.0 — Live Hardware & Open Data"),
            "body": (
                "Expand `modules/27-home-energy-net-metering/home_energy_net_metering_suite.py` to support:\n"
                "- Utility Green Button ESPI XML exports (hardened XML parsing with DTD disabled)\n"
                "- Direct P1 telegram parsing from `/dev/wirebus-p1meter` (OBIS `1.8.1`, `1.8.2`, `2.8.1`, `2.8.2`)\n"
                "- Multi-month NEM rollover credit banking across 12-month true-up cycles."
            ),
        },
        {
            "title": "feat(data): Add open weather & tariff fetchers (PVGIS, Open-Meteo, OpenEI URDB)",
            "labels": ["module", "v1.2-roadmap", "good-first-issue"],
            "milestone": ms_map.get("v1.2.0 — Live Hardware & Open Data"),
            "body": (
                "Add a pluggable open-data fetcher utility under `scripts/` to retrieve real TMY irradiance/wind "
                "profiles (PVGIS / Open-Meteo) and real utility TOU rate schedules (OpenEI URDB) into local cached JSON "
                "for Modules 01, 02, 16, 21, and 27."
            ),
        },
        {
            "title": "feat(iso): Add reproducible Ubuntu 24.04 live-build / Packer bootable ISO recipe",
            "labels": ["release", "scada-ot"],
            "milestone": ms_map.get("v1.3.0 — Bootable ISO & Multi-Site SCADA"),
            "body": (
                "Create a reproducible `live-build` or Packer pipeline under `build-scripts/iso/` that packages "
                "WireBus v1.x LTS (all 30 modules, `ngspice`, `octave`, `kicad`, `qgis`, `udev`/SocketCAN hardware "
                "profiles, and hardened Docker telemetry stack) into a signed bootable ISO & QCOW2 VM image."
            ),
        },
    ]

    result_issues: List[Dict[str, Any]] = []
    created = 0
    for item in seed_issues:
        title = str(item["title"])
        if title in existing_titles:
            result_issues.append(existing_titles[title])
            continue
        payload: Dict[str, Any] = {
            "title": title,
            "body": item["body"],
            "labels": item["labels"],
        }
        if item.get("milestone"):
            payload["milestone"] = item["milestone"]
        st, body = gh_rest("POST", f"/repos/{OWNER}/{REPO}/issues", token, payload)
        if st == 201:
            created += 1
            result_issues.append(body)
        else:
            print(f"⚠️  Could not create issue '{title}': HTTP {st} {body.get('message', '')}")
    print(f"[Issues]        Ensured {len(result_issues)} roadmap/onboarding issues ({created} newly created)")
    return result_issues


def ensure_github_project_v2(token: str, repo_node_id: str, owner_node_id: str, issues: List[Dict[str, Any]]) -> None:
    """Creates a GitHub Project V2 board linked to wirebustech/wirebus and adds roadmap issues."""
    q_list = """
    query($owner: String!, $repo: String!) {
      repository(owner: $owner, name: $repo) {
        projectsV2(first: 10) { nodes { id title url } }
      }
    }
    """
    st, data = gh_graphql(token, q_list, {"owner": OWNER, "repo": REPO})
    if st != 200 or "errors" in data:
        print(f"[Projects V2]   Skipped/Unavailable (requires token 'project' scope): {data.get('errors') or data.get('message')}")
        return

    nodes = (((data.get("data") or {}).get("repository") or {}).get("projectsV2") or {}).get("nodes") or []
    proj_id = None
    proj_url = None
    for n in nodes:
        if "WireBus" in n.get("title", ""):
            proj_id = n["id"]
            proj_url = n["url"]
            break

    if not proj_id:
        m_create = """
        mutation($ownerId: ID!, $repoId: ID!, $title: String!) {
          createProjectV2(input: {ownerId: $ownerId, repositoryId: $repoId, title: $title}) {
            projectV2 { id title url }
          }
        }
        """
        st_c, c_data = gh_graphql(
            token,
            m_create,
            {"ownerId": owner_node_id, "repoId": repo_node_id, "title": "WireBus Engineering Roadmap & Releases"},
        )
        if st_c != 200 or "errors" in c_data:
            print(f"[Projects V2]   Could not create Project V2 (check PAT 'project' scope): {c_data.get('errors') or c_data.get('message')}")
            return
        p_obj = c_data["data"]["createProjectV2"]["projectV2"]
        proj_id = p_obj["id"]
        proj_url = p_obj["url"]

    # Add issues to the Project V2 board
    m_add = """
    mutation($projectId: ID!, $contentId: ID!) {
      addProjectV2ItemById(input: {projectId: $projectId, contentId: $contentId}) {
        item { id }
      }
    }
    """
    added = 0
    for iss in issues:
        node_id = iss.get("node_id")
        if node_id:
            st_a, a_data = gh_graphql(token, m_add, {"projectId": proj_id, "contentId": node_id})
            if st_a == 200 and "errors" not in a_data:
                added += 1
    print(f"[Projects V2]   Active board: {proj_url} ({added} issues linked)")


def main() -> int:
    token = get_github_token()
    if not token:
        print("❌ No GitHub credentials found.", file=sys.stderr)
        return 2

    repo = enable_repo_features_and_topics(token)
    ensure_labels(token)
    ms_map = ensure_milestones(token)
    issues = ensure_seed_issues(token, ms_map)

    repo_node_id = str(repo.get("node_id", ""))
    owner_node_id = str((repo.get("owner") or {}).get("node_id", ""))
    if repo_node_id and owner_node_id:
        ensure_github_project_v2(token, repo_node_id, owner_node_id, issues)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
