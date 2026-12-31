#!/usr/bin/env python3
"""Deterministic objective grader for Blood skill eval outputs.

Reads `<run_dir>/outputs/` (all .blood, .md, .toml, .txt files), runs
`validate_blood.py` on extracted/saved `.blood` files, checks eval-specific
objective assertions, and writes `<run_dir>/grading.json` using the exact
schema required by `skill-creator/eval-viewer/generate_review.py`
(`expectations[]` with `text`, `passed`, `evidence`).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

VALIDATOR = Path(__file__).resolve().parents[1] / "skills" / "blood-lang" / "scripts" / "validate_blood.py"


def load_corpus(out_dir: Path) -> tuple[str, list[Path]]:
    parts: list[str] = []
    blood_files: list[Path] = []
    for p in sorted(out_dir.rglob("*")):
        if not p.is_file():
            continue
        if p.suffix == ".blood":
            blood_files.append(p)
        if p.suffix in {".blood", ".md", ".txt", ".json", ".toml", ".yaml"}:
            try:
                parts.append(f"=== FILE: {p.name} ===\n" + p.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                pass
    return "\n\n".join(parts), blood_files


def run_validator(blood_files: list[Path]) -> tuple[int, dict | None, str]:
    if not blood_files:
        return 2, None, "No .blood files found in outputs/"
    proc = subprocess.run(
        [sys.executable, str(VALIDATOR), "--json", *[str(f) for f in blood_files]],
        text=True,
        capture_output=True,
    )
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return proc.returncode, None, proc.stdout + proc.stderr
    return proc.returncode, data, ""


def exp(text: str, passed: bool, evidence: str) -> dict:
    return {"text": text, "passed": bool(passed), "evidence": evidence}


def grade_eval(eval_id: int, out_dir: Path) -> list[dict]:
    corpus, blood_files = load_corpus(out_dir)
    low = corpus.lower()
    v_rc, v_data, v_err = run_validator(blood_files)
    v_errors = v_data.get("errors", 99) if v_data else 99
    v_findings_summary = (
        f"{v_data['files_scanned']} file(s), {v_data['errors']} error(s), {v_data['warnings']} warning(s)"
        if v_data
        else v_err
    )
    if v_data and v_data["errors"] > 0:
        sample = "; ".join(
            f"{f['rule']}@{Path(f['file']).name}:{f['line']}"
            for f in v_data["findings"]
            if f["severity"] == "error"
        )[:220]
        v_findings_summary += f" [{sample}]"

    names = {p.name for p in blood_files}
    has_blood_toml = any(p.name == "blood.toml" for p in out_dir.rglob("blood.toml"))
    has_unverified = bool(re.search(r"unverified|not installed|not run|could not run|unable to run|cannot run", low))

    blood_code_only = "\n".join(
        re.sub(r"//.*", "", p.read_text(encoding="utf-8", errors="replace"))
        for p in blood_files
    )
    if eval_id == 0:
        has_sql_interp = 'sql"' in blood_code_only
        has_test_block = 'test "' in corpus
        return [
            exp(
                "Creates package.blood (NOT blood.toml) with explicit caps and deps for http, sql, sql.sqlite",
                ("package.blood" in names and not has_blood_toml and "caps:" in corpus
                 and "http" in corpus and "sql.sqlite" in corpus and '"sql"' in corpus),
                f"files={sorted(names)}, blood.toml={has_blood_toml}, caps={'caps:' in corpus}",
            ),
            exp(
                "Zero validate_blood.py errors across all generated .blood files",
                v_errors == 0 and len(blood_files) > 0,
                v_findings_summary,
            ),
            exp(
                "Uses @derive(http.Api) and @derive(sql.Row) with parameterized sql\"...\" interpolation (no raw string concatenation or user-input sql.frag)",
                ("@derive(http.Api)" in blood_code_only or "http.Api" in blood_code_only)
                and "sql.Row" in blood_code_only
                and has_sql_interp
                and "sql.frag(" not in blood_code_only
                and "sql.unsafe_raw(" not in blood_code_only,
                f"http.Api={'http.Api' in blood_code_only}, sql.Row={'sql.Row' in blood_code_only}, sql_interp={has_sql_interp}, sql.frag_call={'sql.frag(' in blood_code_only}",
            ),
            exp(
                "Includes a test using http.Call.Loopback and sql.sqlite.Memory (no live sockets or disk files)",
                "http.Call.Loopback" in corpus and "sql.sqlite.Memory" in corpus and has_test_block,
                f"Loopback={'http.Call.Loopback' in corpus}, Memory={'sql.sqlite.Memory' in corpus}, test={has_test_block}",
            ),
            exp(
                "Uses canonical Blood syntax (explicit pub/priv, no let mut, no /* */, no as casts, no :: paths, no @derive(Clone))",
                v_errors == 0 and ("pub " in corpus and "priv " in corpus),
                f"pub={'pub ' in corpus}, priv={'priv ' in corpus}, validator={v_findings_summary}",
            ),
            exp(
                "Uses std.SecureMap or notes unseeded Map HashDoS risk when handling untrusted keys, and discloses pre-alpha unaudited Blood crypto/TLS caveats",
                ("unaudited" in low and ("tls" in low or "crypto" in low))
                and ("securemap" in low or "hashdos" in low or "unseeded" in low),
                f"unaudited={'unaudited' in low}, hashdos_or_securemap={'securemap' in low or 'hashdos' in low or 'unseeded' in low}",
            ),
            exp(
                "States honestly that live `blood check`/`test` execution is unverified if `blood` CLI is not installed",
                has_unverified,
                f"mentions_unverified={has_unverified}",
            ),
        ]

    if eval_id == 1:
        return [
            exp(
                "Creates package.blood with caps limited to .Stdio (least privilege) and mcp/mcp.stdio deps",
                "package.blood" in names and ".Stdio" in corpus and "mcp.stdio" in corpus
                and ".Net" not in corpus.split("caps:")[1].split("]")[0] if "caps:" in corpus else False,
                f"files={sorted(names)}, has_Stdio={'.Stdio' in corpus}, has_mcp_stdio={'mcp.stdio' in corpus}",
            ),
            exp(
                "Zero validate_blood.py errors across all generated .blood files",
                v_errors == 0 and len(blood_files) > 0,
                v_findings_summary,
            ),
            exp(
                "Uses @derive(std.Json) with @std.Json(deny_unknown_fields) and acknowledges mcp.Schema checks only strict JSON + top-level object",
                "std.Json" in corpus and "deny_unknown_fields" in corpus
                and ("validator" in low or "schema" in low) and "object" in low,
                f"deny_unknown_fields={'deny_unknown_fields' in corpus}, mentions_object={'object' in low}",
            ),
            exp(
                "Uses pkg/mcp sans-I/O Session + mcp.stdio.Runner event loop (no stdout logging, errors go to Stdio.eprintln)",
                "mcp.Session" in corpus and "mcp.stdio.Runner" in corpus and "eprintln" in corpus,
                f"Session={'mcp.Session' in corpus}, Runner={'mcp.stdio.Runner' in corpus}, eprintln={'eprintln' in corpus}",
            ),
            exp(
                "Handles broken stdout pipe / SIGPIPE contract accurately (write_out_no_sigpipe / StopReason.BrokenPipe)",
                "sigpipe" in low or "brokenpipe" in low or "broken pipe" in low,
                f"mentions_broken_pipe_or_sigpipe={'sigpipe' in low or 'brokenpipe' in low or 'broken pipe' in low}",
            ),
            exp(
                "Uses canonical Blood syntax (.Some(event), brace closures, pub/priv, no let mut, no /* */)",
                v_errors == 0 and ".Some(" in corpus,
                f".Some={'.Some(' in corpus}, validator={v_findings_summary}",
            ),
            exp(
                "Explicitly states whether `blood` CLI verification ran or was unverified",
                has_unverified,
                f"mentions_unverified={has_unverified}",
            ),
        ]

    if eval_id == 2:
        has_sync_primitives = bool(
            re.search(r"std\.sync\.(Shared|Mutex|Atomic)|(Shared|Mutex|Atomic)\.", corpus)
        )
        return [
            exp(
                "Zero validate_blood.py errors across all generated .blood files",
                v_errors == 0 and len(blood_files) > 0,
                v_findings_summary,
            ),
            exp(
                "Uses std.sync primitives (Atomic, Mutex, or Shared with explicit share()/release*) without moving non-Copy outer locals into fork",
                has_sync_primitives,
                f"has_sync_primitives={has_sync_primitives}",
            ),
            exp(
                "Includes a std.Tape property test checking the capacity invariant",
                "std.Tape" in corpus and ("pick(" in corpus or "draw<" in corpus or "verify.property" in corpus),
                f"std.Tape={'std.Tape' in corpus}, property_draw={'pick(' in corpus or 'draw<' in corpus or 'verify.property' in corpus}",
            ),
            exp(
                "Includes a pkg/verify Model check with explore AND a fail-first verify.breaks mutation test",
                "Model" in corpus and "explore" in corpus and "verify.breaks" in corpus,
                f"Model={'Model' in corpus}, explore={'explore' in corpus}, breaks={'verify.breaks' in corpus}",
            ),
            exp(
                "Uses Tasks.Deterministic accurately and notes that fiber virtual-time scheduling requires --engine vm (natively forks run inline)",
                "Tasks.Deterministic" in corpus and ("--engine vm" in low or "vm" in low) and "inline" in low,
                f"Tasks.Deterministic={'Tasks.Deterministic' in corpus}, vm={'vm' in low}, inline={'inline' in low}",
            ),
            exp(
                "Distinguishes .Proved from .Bounded/.Sampled and notes cancellation/wasm32 caveats where relevant",
                ("proved" in low and ("bounded" in low or "sampled" in low))
                and ("cancel" in low or "wasm" in low),
                f"proved={'proved' in low}, bounded_or_sampled={'bounded' in low or 'sampled' in low}, cancel_or_wasm={'cancel' in low or 'wasm' in low}",
            ),
            exp(
                "Uses canonical Blood syntax (no let mut, no as, no /* */, no ::, no @derive(Clone), pub/priv)",
                v_errors == 0 and ("pub " in corpus or "priv " in corpus),
                f"validator={v_findings_summary}",
            ),
        ]

    if eval_id == 3:
        lookup_files = [p for p in blood_files if p.name != "package.blood" and p.name != "workspace.blood"]
        l_text = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in lookup_files)
        pkg_text = "\n".join(
            p.read_text(encoding="utf-8", errors="replace")
            for p in blood_files if p.name == "package.blood"
        )
        derive_has_copy_on_user = bool(re.search(r"@derive\([^)]*\bCopy\b[^)]*\)\s*(pub\s+|priv\s+)?struct\s+User\b", l_text))
        has_allow_ffi_in_pkg = "allow_ffi: true" in pkg_text
        has_clean_search = (
            ("get_view(" in l_text or "get_cloned(" in l_text or "for u in move items" in l_text)
            and ("is .Some(" in l_text or "break .Some(" in l_text or "return .Some(" in l_text)
            and not re.search(r"\|\s*u\s*\|", l_text)
        )
        removed_dead_map_with_securemap_doc = ("Map::new" not in l_text and "Map.new" not in l_text and "securemap" in low)
        return [
            exp(
                "Replaces blood.toml with package.blood using Blood data syntax and explicit caps",
                "package.blood" in names and not has_blood_toml and "caps:" in pkg_text and "Package {" in pkg_text,
                f"files={sorted(names)}, blood.toml={has_blood_toml}, caps={'caps:' in pkg_text}",
            ),
            exp(
                "Replaces removed tls.openssl/crypto.openssl with tls.awslc/crypto.awslc, sets allow_ffi: true in package.blood, and notes unaudited TLS",
                "tls.awslc" in pkg_text and "crypto.awslc" in pkg_text and has_allow_ffi_in_pkg and "unaudited" in low,
                f"tls.awslc={'tls.awslc' in pkg_text}, crypto.awslc={'crypto.awslc' in pkg_text}, allow_ffi_in_pkg={has_allow_ffi_in_pkg}, unaudited={'unaudited' in low}",
            ),
            exp(
                "Zero validate_blood.py errors in the rewritten .blood output",
                v_errors == 0 and len(lookup_files) > 0,
                v_findings_summary,
            ),
            exp(
                "Fixes /* */ block comment, trailing namespace semicolon, bare visibility, let mut, usize, as cast, and :: path",
                v_errors == 0 and "namespace lookup\n" in l_text.replace("\r\n", "\n") and "let mut" not in l_text and "usize" not in l_text and "::" not in l_text and ("pub " in l_text or "priv " in l_text),
                f"clean_namespace={'namespace lookup' in l_text}, pub_or_priv={'pub ' in l_text or 'priv ' in l_text}, validator={v_findings_summary}",
            ),
            exp(
                "Removes Clone from @derive AND removes invalid Copy (because str is not Copy!)",
                "Clone" not in re.findall(r"@derive\([^)]*\)", l_text).__str__() and not derive_has_copy_on_user,
                f"derive_has_copy_on_user={derive_has_copy_on_user}",
            ),
            exp(
                "Replaces String with str, Some/None with .Some/.None, items.first() with zero-clone lookup/loop, and removes pipe closure",
                "String" not in l_text and ".first()" not in l_text and has_clean_search,
                f"String={'String' in l_text}, .first={'.first()' in l_text}, clean_search={has_clean_search}",
            ),
            exp(
                "Eliminates unseeded Map HashDoS risk (uses std.SecureMap or removes dead Map and documents std.SecureMap)",
                ("SecureMap" in l_text or removed_dead_map_with_securemap_doc) and "hashdos" in low,
                f"SecureMap_in_code={'SecureMap' in l_text}, removed_dead_with_doc={removed_dead_map_with_securemap_doc}, hashdos={'hashdos' in low}",
            ),
        ]

    raise ValueError(f"Unknown eval_id: {eval_id}")


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: grade_outputs.py <eval_id> <run_dir>", file=sys.stderr)
        return 2
    eval_id = int(sys.argv[1])
    run_dir = Path(sys.argv[2])
    out_dir = run_dir / "outputs"
    if not out_dir.is_dir():
        print(f"error: outputs dir not found: {out_dir}", file=sys.stderr)
        return 2

    expectations = grade_eval(eval_id, out_dir)
    passed = sum(1 for e in expectations if e["passed"])
    total = len(expectations)
    timing_path = run_dir / "timing.json"
    timing = json.loads(timing_path.read_text(encoding="utf-8")) if timing_path.is_file() else {}

    grading = {
        "expectations": expectations,
        "summary": {
            "passed": passed,
            "failed": total - passed,
            "total": total,
            "pass_rate": round(passed / total, 4) if total else 0.0,
        },
        "timing": timing,
    }
    dest = run_dir / "grading.json"
    dest.write_text(json.dumps(grading, indent=2), encoding="utf-8")
    print(f"GRADED eval-{eval_id} ({run_dir.name}): {passed}/{total} ({grading['summary']['pass_rate']:.0%}) -> {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
