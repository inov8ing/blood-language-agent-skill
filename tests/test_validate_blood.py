#!/usr/bin/env python3
"""Zero-dependency regression tests for validate_blood.py, blood_gate.py, and eval definitions."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "blood-lang" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import validate_blood  # noqa: E402


class ValidateBloodTests(unittest.TestCase):
    def test_clean_v0028_program_has_zero_errors_and_warnings(self) -> None:
        source = """namespace shop.cart

@derive(Copy, Eq)
pub struct Pair {
    pub left: u64
    pub right: u64
}

pub fn first_positive(items: Vec<Pair>) -> Option<view Pair> {
    let n: u64 = items.len()
    loop (i: u64 = 0) {
        if i >= n { break .None }
        if items.get_view(i) is .Some(p) && p.left > 0 { break .Some(p) }
        continue(i + 1)
    }
}
"""
        findings = validate_blood.check_blood_source(Path("cart.blood"), source)
        errors = [f for f in findings if f.severity == "error"]
        warnings = [f for f in findings if f.severity == "warning"]
        self.assertEqual(errors, [], f"unexpected errors: {errors}")
        self.assertEqual(warnings, [], f"unexpected warnings: {warnings}")

    def test_catches_all_major_hallucinations_and_v0028_removals(self) -> None:
        source = """/* block comment */
namespace bad;
@derive(Clone, Copy)
struct S { x: usize }
impl std.Clone for S {}
fn f(x: u64) needs { std.sys.Fs } -> u64 {
    let mut i = x as u64
    let m = std::u64::MAX
    let c: u8 = b'a'
    let e = [:]
    let _ = crypto.openssl.Live
    let _ = Some(1)
    let _ = i.copy()
    let d: dyn Shape = 0
    if items.any { u => u > 0 } {
        region { recur(1) }
    }
    0
}
"""
        findings = validate_blood.check_blood_source(Path("bad.blood"), source)
        rules = {f.rule for f in findings}
        expected = {
            "block_comment",
            "namespace_semicolon",
            "derive_clone",
            "rust_size_type",
            "bare_visibility",
            "manual_structural_marker_impl",
            "clause_before_return",
            "let_mut",
            "as_cast",
            "rust_double_colon",
            "byte_char_literal",
            "empty_map_literal",
            "removed_openssl_v0028",
            "bare_variant_expr",
            "retired_copy_method",
            "dyn_trait_object",
            "unparen_header_closure",
            "retired_region",
            "retired_recur",
        }
        missing = expected - rules
        self.assertEqual(missing, set(), f"missing expected rules: {missing}")

    def test_manifest_checks_openssl_allow_ffi_and_missing_caps(self) -> None:
        manifest = """Package {
    name: "demo"
    deps: [
        Dep { name: "tls.openssl", source: .Blood }
        Dep { name: "tls.awslc", source: .Blood, allow_ffi: true }
    ]
}
"""
        findings = validate_blood.check_blood_source(Path("package.blood"), manifest)
        rules = {f.rule for f in findings}
        self.assertIn("removed_openssl_v0028", rules)
        self.assertIn("allow_ffi_trusted_native", rules)
        self.assertIn("unaudited_crypto_tls_dep", rules)
        self.assertIn("manifest_missing_caps", rules)

    def test_detects_wrong_blood_toml_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "blood.toml").write_text('name = "bad"\n', encoding="utf-8")
            findings = validate_blood.check_non_blood_files(tmp_path)
            self.assertEqual([f.rule for f in findings], ["wrong_manifest_name"])

    def test_blood_gate_reports_unverified_when_cli_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "ok.blood"
            src.write_text("namespace ok\n\npub fn add(a: u64, b: u64) -> u64 { a + b }\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SCRIPTS / "blood_gate.py"), str(src)],
                text=True,
                capture_output=True,
            )
            # Exit 3 if blood is absent (CI default), or 0/1 if blood is installed.
            self.assertIn(proc.returncode, {0, 1, 3})
            if proc.returncode == 3:
                self.assertIn("UNVERIFIED", proc.stderr)

    def test_no_pep701_backslashes_in_fstring_expressions(self) -> None:
        """Guard Python 3.9-3.11 compatibility: no backslashes inside f-string {...}."""
        offenders: list[str] = []
        for py in sorted(ROOT.rglob("*.py")):
            if "__pycache__" in py.parts or "blood-lang-workspace" in py.parts:
                continue
            src = py.read_text(encoding="utf-8")
            # Walk AST-free tokenizer-safe scan for f-string literal expressions containing '\'
            # Works across Python 3.9-3.13 without relying on host PEP 701 lexer behavior.
            for lineno, line in enumerate(src.splitlines(), start=1):
                if 'f"' in line or "f'" in line:
                    start = 0
                    while start < len(line):
                        idx = line.find('f"', start)
                        q = '"'
                        alt = line.find("f'", start)
                        if alt != -1 and (idx == -1 or alt < idx):
                            idx, q = alt, "'"
                        if idx == -1:
                            break
                        if idx > 0 and (line[idx - 1].isalnum() or line[idx - 1] == "_"):
                            start = idx + 2
                            continue
                        depth = 0
                        i = idx + 2
                        while i < len(line):
                            ch = line[i]
                            if ch == "\\" and depth == 0:
                                i += 2
                                continue
                            if ch == q and depth == 0:
                                break
                            if ch == "{":
                                if i + 1 < len(line) and line[i + 1] == "{":
                                    i += 2
                                    continue
                                depth += 1
                            elif ch == "}" and depth > 0:
                                depth -= 1
                            elif ch == "\\" and depth > 0:
                                offenders.append(f"{py.relative_to(ROOT)}:{lineno}: backslash in f-string expr")
                                break
                            i += 1
                        start = i + 1
        self.assertEqual(offenders, [], f"Python 3.11 incompatible f-strings: {offenders}")

    def test_eval_json_files_are_valid(self) -> None:
        evals_path = ROOT / "skills" / "blood-lang" / "evals" / "evals.json"
        triggers_path = ROOT / "skills" / "blood-lang" / "evals" / "trigger_evals.json"
        evals = json.loads(evals_path.read_text(encoding="utf-8"))
        triggers = json.loads(triggers_path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(evals["evals"]), 4)
        self.assertEqual(len(triggers), 20)
        self.assertEqual(sum(1 for t in triggers if t["should_trigger"]), 10)
        self.assertEqual(sum(1 for t in triggers if not t["should_trigger"]), 10)


if __name__ == "__main__":
    unittest.main()
