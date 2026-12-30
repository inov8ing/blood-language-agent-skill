#!/usr/bin/env python3
"""Validate all modular Blood skills for structural integrity and freshness.

Checks every directory under skills/:
  - valid YAML frontmatter with required `name` (kebab-case matching dir) and `description`
  - runs external `quick_validate.py` when present (via QUICK_VALIDATE_PATH env var or
    `~/.gemini/config/skills/skill-creator/scripts/quick_validate.py`), otherwise falls
    back to strict built-in YAML frontmatter validation (works in CI with zero deps)
  - SKILL.md <= 500 lines
  - every relative markdown link resolves on disk
  - hub routing table covers every sibling sub-skill
  - no TODO/TBD/FIXME/Lorem ipsum placeholders or hardcoded local user paths
"""
from __future__ import annotations

import importlib.util
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / "skills"


def find_quick_validate() -> Path | None:
    env_path = os.environ.get("QUICK_VALIDATE_PATH")
    candidates = [Path(env_path)] if env_path else []
    candidates.append(
        Path.home() / ".gemini" / "config" / "skills" / "skill-creator" / "scripts" / "quick_validate.py"
    )
    for path in candidates:
        if path.is_file():
            return path
    return None


def load_quick_validate():
    qv_path = find_quick_validate()
    if qv_path is None:
        return None
    spec = importlib.util.spec_from_file_location("quick_validate", qv_path)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.validate_skill


def builtin_validate_frontmatter(skill_dir: Path) -> tuple[bool, str]:
    text = (skill_dir / "SKILL.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    if not text.startswith("---\n"):
        return False, "missing opening YAML frontmatter delimiter"
    parts = text.split("---", 2)
    if len(parts) < 3:
        return False, "missing closing YAML frontmatter delimiter"
    fm_raw = parts[1].strip()
    try:
        import yaml  # type: ignore
    except ImportError:
        yaml = None

    if yaml is not None:
        try:
            data = yaml.safe_load(fm_raw)
        except Exception as exc:
            return False, f"invalid YAML frontmatter: {exc}"
        if not isinstance(data, dict):
            return False, "frontmatter must be a mapping"
        name = data.get("name")
        desc = data.get("description")
    else:
        name_m = re.search(r"^name:\s*(.+)$", fm_raw, re.MULTILINE)
        desc_m = re.search(r"^description:\s*(.+)$", fm_raw, re.MULTILINE)
        name = name_m.group(1).strip().strip('"\'') if name_m else None
        desc = desc_m.group(1).strip().strip('"\'') if desc_m else None
        if desc_m and not desc_m.group(1).strip().startswith(('"', "'")) and ": " in desc_m.group(1):
            return False, "unquoted ': ' in description scalar (invalid YAML)"

    if not name or not re.match(r"^[a-z0-9-]+$", str(name)):
        return False, f"invalid skill name: {name!r}"
    if name != skill_dir.name:
        return False, f"name {name!r} does not match directory {skill_dir.name!r}"
    if not desc or len(str(desc).strip()) < 20:
        return False, "description missing or too short"
    if len(str(desc)) > 1024:
        return False, f"description too long ({len(str(desc))} > 1024 chars)"
    return True, "ok"


def main() -> int:
    qv = load_quick_validate()
    mode = "quick_validate + built-in" if qv is not None else "built-in (portable CI mode)"
    print(f"Validator mode: {mode}\n")

    skill_dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())
    if not skill_dirs:
        print("ERROR: no skill directories found.", file=sys.stderr)
        return 1

    errors: list[str] = []
    warnings: list[str] = []
    link_re = re.compile(r"\[[^\]]+\]\(([^)#]+)(?:#[^)]*)?\)")
    placeholder_re = re.compile(r"\b(TBD|TODO|FIXME|Lorem ipsum)\b")
    local_path_re = re.compile(r"(C:\\Users\\|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/)")

    for sdir in skill_dirs:
        skill_md = sdir / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"{sdir.name}: missing SKILL.md")
            continue

        ok, msg = builtin_validate_frontmatter(sdir)
        if not ok:
            errors.append(f"{sdir.name}: frontmatter check failed: {msg}")
        if qv is not None:
            ok_qv, msg_qv = qv(sdir)
            if not ok_qv:
                errors.append(f"{sdir.name}: quick_validate failed: {msg_qv}")

        text = skill_md.read_text(encoding="utf-8")
        lines = text.splitlines()
        if len(lines) > 500:
            errors.append(f"{sdir.name}/SKILL.md: {len(lines)} lines (> 500 limit)")
        elif len(lines) > 300:
            warnings.append(f"{sdir.name}/SKILL.md: {len(lines)} lines (> 300 ideal target)")

        for md in sorted(sdir.rglob("*.md")):
            md_text = md.read_text(encoding="utf-8")
            rel = md.relative_to(ROOT)
            for match in link_re.finditer(md_text):
                target = match.group(1).strip()
                if target.startswith(("http://", "https://", "mailto:", "file://")):
                    continue
                resolved = (md.parent / target).resolve()
                if not resolved.exists():
                    errors.append(f"{rel}: broken link -> {target}")
            for line_no, line in enumerate(md_text.splitlines(), start=1):
                if placeholder_re.search(line):
                    errors.append(f"{rel}:{line_no}: placeholder marker found: {line.strip()[:80]}")
                if local_path_re.search(line):
                    errors.append(f"{rel}:{line_no}: hardcoded local user path found")

        ref_count = len(list((sdir / "references").glob("*.md"))) if (sdir / "references").is_dir() else 0
        print(f"OK  {sdir.name:28s} SKILL.md={len(lines):3d} lines  refs={ref_count}")

    hub_text = (SKILLS_DIR / "blood-lang" / "SKILL.md").read_text(encoding="utf-8")
    for sdir in skill_dirs:
        if sdir.name != "blood-lang" and f"`{sdir.name}`" not in hub_text:
            errors.append(f"blood-lang/SKILL.md: missing router entry for `{sdir.name}`")

    for w in warnings:
        print(f"WARN: {w}")
    if errors:
        print("\nFAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"\nALL {len(skill_dirs)} SKILLS VALIDATED CLEANLY.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
