#!/usr/bin/env python3
"""Read-only upstream drift checker for anomalyco/blood skills.

Compares local VERSION.txt against the latest GitHub release tag of
anomalyco/blood and lists migration files in releases/migrations/.
Never downloads or executes installers or modifies skill files.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

API_LATEST = "https://api.github.com/repos/anomalyco/blood/releases/latest"
API_MIGRATIONS = "https://api.github.com/repos/anomalyco/blood/contents/releases/migrations"


def fetch_json(url: str) -> object:
    req = urllib.request.Request(url, headers={"User-Agent": "blood-lang-skills-sync"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check if Blood skills match latest anomalyco/blood release.")
    parser.add_argument(
        "--version-file",
        default=str(Path(__file__).resolve().parents[3] / "VERSION.txt"),
        help="Path to VERSION.txt",
    )
    args = parser.parse_args(argv)

    vpath = Path(args.version_file)
    pinned = vpath.read_text(encoding="utf-8").strip() if vpath.is_file() else "unknown"

    try:
        latest = fetch_json(API_LATEST)
        migrations = fetch_json(API_MIGRATIONS)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"error: failed to query GitHub API: {exc}", file=sys.stderr)
        return 2

    tag = latest.get("tag_name", "unknown") if isinstance(latest, dict) else "unknown"
    published = latest.get("published_at", "") if isinstance(latest, dict) else ""
    mig_names = [m["name"] for m in migrations if isinstance(m, dict) and "name" in m] if isinstance(migrations, list) else []

    print(f"Pinned skill version : {pinned}")
    print(f"Latest Blood release : {tag} ({published})")
    print(f"Migrations available : {', '.join(mig_names) if mig_names else '(none)'}")

    if pinned == tag:
        print("STATUS: Up to date.")
        return 0
    print(f"STATUS: Drift detected ({pinned} -> {tag}). Review release notes & migrations before bumping.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
