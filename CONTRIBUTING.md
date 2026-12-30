# Contributing

Thanks for helping keep this modular Blood Agent Skills pack accurate, lean, and bug-free!

## Principles

1. **Ground every claim in upstream Blood.** Verify syntax, error codes, package names, and migrations against the pinned tag in `VERSION.txt` (`anomalyco/blood`). Do not guess from Rust, Go, Swift, or Koka.
2. **Preserve progressive disclosure.** Keep every `SKILL.md` under 500 lines (aim for 20–120 lines) and push deep API tables and guides into `references/`. Keep metadata `description` crisp, YAML-quoted when it contains `: `, and non-overlapping with sibling skills.
3. **Never weaken security guardrails.** Keep `std.Unsafe` opt-in/isolated, `caps:` explicit, `std.SecureMap` guidance intact, and pre-alpha crypto/TLS warnings prominent.
4. **Honest verification.** Distinguish static checks (`validate_blood.py`) from live compiler execution (`blood_gate.py`). Never mark uncompiled code as verified.

## Local Verification (Required Before PRs)

```sh
# 1. Validate all 9 skills (frontmatter, links, line limits, router table, placeholders)
python tools/validate_skills.py

# 2. Run zero-dependency unit & regression tests (scripts, validator rules, gate behavior)
python -m unittest discover -s tests -v

# 3. Check upstream Blood release drift
python skills/blood-lang/scripts/sync_upstream.py
```

On Windows PowerShell 5.1/7, the exact same commands work verbatim.

## Updating for a New Blood Release (`v0.0.x`)

1. Run `python skills/blood-lang/scripts/sync_upstream.py` to detect the new tag and check `releases/migrations/to-<next>.blood`.
2. Inspect the release diff for removed/renamed packages, new diagnostics, and syntax changes.
3. Update `VERSION.txt`, affected `references/` docs, `skills/blood-lang/scripts/validate_blood.py` rules (with matching positive/negative tests in `tests/test_validate_blood.py`), and `CHANGELOG.md`.
4. Run `tools/validate_skills.py` and `python -m unittest discover -s tests -v`.
5. If `blood` CLI is available, run `blood_gate.py` against sample projects and record the actual result in your PR description.

## Pull Request Checklist

- [ ] No hardcoded local paths, secrets, tokens, or `.blood/` build caches.
- [ ] `python tools/validate_skills.py` passes cleanly.
- [ ] `python -m unittest discover -s tests -v` passes on Python 3.9+.
- [ ] Any new Blood syntax/API rule cites the matching `anomalyco/blood` version.
- [ ] `CHANGELOG.md` updated under `[Unreleased]`.
