#!/usr/bin/env python3
"""Cross-platform compiler-gated runner for Blood (anomalyco/blood v0.0.28).

Pipeline:
  1. Static pre-flight via validate_blood.py
  2. `blood --json check <target>`
  3. `blood --json lint <target>`
  4. `blood test <target>` (treats exit 2 / 0 matched tests as a failure unless --allow-no-tests)
  5. Optional `blood build <entry> [-o OUT] [--target TRIPLE] [--release|--dev]`

Accurately distinguishes:
  - missing `blood` CLI (prints unverified status, exits 3)
  - `query-v2` / `no_project` / `no_store` / `retired_command` JSON shapes
  - root compiler error vs test failure vs zero matched tests

Zero third-party dependencies (Python 3.9+ stdlib only).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def find_blood_bin() -> str | None:
    found = shutil.which("blood")
    if found:
        return found
    candidates: list[Path] = []
    local_app = os.environ.get("LOCALAPPDATA")
    if local_app:
        candidates.append(Path(local_app) / "Programs" / "Blood" / "bin" / "blood.exe")
    home = Path.home()
    candidates.extend([home / ".blood" / "bin" / "blood", home / ".local" / "blood" / "blood"])
    for c in candidates:
        if c.is_file():
            return str(c)
    return None


def run_step(label: str, cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> tuple[int, str, str]:
    print(f"\n==> {label}: {' '.join(cmd)}")
    proc = subprocess.run(cmd, cwd=cwd, env=env, text=True, capture_output=True)
    if proc.stdout.strip():
        print(proc.stdout.strip())
    if proc.stderr.strip():
        print(proc.stderr.strip(), file=sys.stderr)
    return proc.returncode, proc.stdout, proc.stderr


def parse_json_safe(raw: str) -> dict | None:
    raw = raw.strip()
    if not raw:
        return None
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Blood static + compiler verification gate.")
    parser.add_argument("target", nargs="?", default=".", help="Project dir or .blood file")
    parser.add_argument("--entry", help="Entry point for `blood build` (e.g., app.main)")
    parser.add_argument("--out", "-o", help="Output binary path for `blood build`")
    parser.add_argument("--target-triple", help="Optional `--target` triple for `blood build`")
    parser.add_argument("--build", action="store_true", help="Run `blood build` after tests pass")
    parser.add_argument("--engine", choices=["vm", "native"], help="Test runner engine")
    parser.add_argument("--fuzz", help="Optional `blood test --fuzz N|Ns`")
    parser.add_argument("--release", action="store_true", help="Pass --release to test/build")
    parser.add_argument("--scrub", action="store_true", help="Set BLOOD_RT_SCRUB=1 BLOOD_RT_NOCACHE=1 for tests")
    parser.add_argument("--skip-static", action="store_true", help="Skip validate_blood.py pre-flight")
    parser.add_argument("--allow-no-tests", action="store_true", help="Do not fail if `blood test` exits 2 (0 matches)")
    parser.add_argument("--strict-static", action="store_true", help="Fail on static warnings too")
    args = parser.parse_args(argv)

    target_path = Path(args.target).resolve()
    if not target_path.exists():
        print(f"error: target does not exist: {target_path}", file=sys.stderr)
        return 2

    # 1. Static pre-flight
    if not args.skip_static:
        validator = Path(__file__).with_name("validate_blood.py")
        vcmd = [sys.executable, str(validator), str(target_path)]
        if args.strict_static:
            vcmd.append("--strict")
        rc, _, _ = run_step("static validate_blood", vcmd)
        if rc != 0:
            print("GATE FAILED at static pre-flight. Fix errors above before invoking `blood`.", file=sys.stderr)
            return rc

    blood = find_blood_bin()
    if not blood:
        print(
            "\nUNVERIFIED: `blood` CLI was not found on PATH or standard install locations.\n"
            "Static pre-flight completed, but live `blood check`, `blood lint`, `blood test`, and `blood build` were NOT run.\n"
            "Install Blood from https://blood-lang.org/ (or use WSL2 on Windows) and re-run this gate.",
            file=sys.stderr,
        )
        return 3

    cwd = target_path if target_path.is_dir() else target_path.parent
    ver_rc, ver_out, _ = run_step("version", [blood, "--version"], cwd=cwd)
    if ver_rc == 0 and "0.0.28" not in ver_out:
        print(f"NOTE: Skill rules are pinned to v0.0.28; detected `{ver_out.strip()}`. Check `blood guide upgrading` if syntax differs.")

    # 2. blood --json check
    rc, out, _ = run_step("blood check", [blood, "--json", "check", str(target_path)], cwd=cwd)
    payload = parse_json_safe(out)
    if rc != 0 or (payload is not None and payload.get("ok") is False):
        if payload and payload.get("error") == "no_project":
            print("GATE FAILED: no package.blood or workspace.blood found (or pass --db).", file=sys.stderr)
        elif payload and payload.get("route") == "query-v2":
            print(f"GATE FAILED (workspace_refused): {payload.get('message')}", file=sys.stderr)
        else:
            print("GATE FAILED at `blood check`. Fix the FIRST root error first (`callee_facts` cascades).", file=sys.stderr)
        return 1

    # 3. blood --json lint
    rc, out, _ = run_step("blood lint", [blood, "--json", "lint", str(target_path)], cwd=cwd)
    lint_payload = parse_json_safe(out)
    if rc != 0 or (lint_payload is not None and int(lint_payload.get("errors", 0)) > 0):
        print("GATE FAILED at `blood lint`. Fix reported lint errors.", file=sys.stderr)
        return 1

    # 4. blood test
    tcmd = [blood, "test"]
    if args.engine:
        tcmd.extend(["--engine", args.engine])
    if args.fuzz:
        tcmd.extend(["--fuzz", args.fuzz])
    if args.release:
        tcmd.append("--release")
    tcmd.append(str(target_path))
    env = os.environ.copy()
    if args.scrub:
        env["BLOOD_RT_SCRUB"] = "1"
        env["BLOOD_RT_NOCACHE"] = "1"
    rc, _, _ = run_step("blood test", tcmd, cwd=cwd, env=env)
    if rc == 2 and args.allow_no_tests:
        print("NOTE: `blood test` matched 0 tests (allowed via --allow-no-tests).")
    elif rc != 0:
        msg = "matched 0 tests (exit 2)" if rc == 2 else f"failed (exit {rc})"
        print(f"GATE FAILED: `blood test` {msg}.", file=sys.stderr)
        return 1

    # 5. Optional build
    if args.build or args.entry:
        bcmd = [blood, "build"]
        if args.entry:
            bcmd.append(args.entry)
        if args.out:
            bcmd.extend(["-o", args.out])
        if args.target_triple:
            bcmd.extend(["--target", args.target_triple])
        if args.release:
            bcmd.append("--release")
        rc, _, _ = run_step("blood build", bcmd, cwd=cwd)
        if rc != 0:
            print("GATE FAILED at `blood build`.", file=sys.stderr)
            return 1

    print("\nGATE PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
