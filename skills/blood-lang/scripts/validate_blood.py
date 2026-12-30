#!/usr/bin/env python3
"""Static Blood (anomalyco/blood v0.0.28) bug, trap, and security linter.

Designed as an offline pre-flight gate before `blood check` / `blood lint` /
`blood test`, and to catch high-frequency LLM hallucinations (Rust/Go/Koka
syntax leaks, retired v0.0.x forms, v0.0.28 breaking removals, and security
policy violations) even when the `blood` CLI is not installed locally.

Zero third-party dependencies (Python 3.9+ stdlib only).
Exit codes:
  0 - no errors (warnings may still be printed)
  1 - one or more errors found
  2 - invalid usage or unreadable path
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


@dataclass
class Finding:
    severity: str  # "error" | "warning" | "info"
    rule: str
    file: str
    line: int
    message: str
    fix: str


def strip_line_comment(line: str) -> str:
    """Remove // comments outside double-quoted strings (heuristic)."""
    in_str = False
    escaped = False
    i = 0
    while i < len(line):
        ch = line[i]
        if in_str:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "/" and i + 1 < len(line) and line[i + 1] == "/":
                return line[:i]
        i += 1
    return line


def strip_strings(code: str) -> str:
    """Replace double-quoted string literal contents with empty quotes."""
    out: list[str] = []
    i = 0
    n = len(code)
    in_str = False
    escaped = False
    while i < n:
        ch = code[i]
        if in_str:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
                out.append('"')
        else:
            if ch == '"':
                in_str = True
                out.append('"')
            else:
                out.append(ch)
        i += 1
    return "".join(out)


def is_manifest(path: Path) -> bool:
    return path.name in {"package.blood", "workspace.blood"}


def check_blood_source(path: Path, text: str) -> list[Finding]:
    findings: list[Finding] = []
    fp = str(path)
    manifest = is_manifest(path)
    lines = text.splitlines()

    if manifest:
        return check_manifest(path, text, lines)

    for idx, raw in enumerate(lines, start=1):
        # Block comment check must inspect raw line (before stripping //).
        if "/*" in strip_strings(strip_line_comment(raw)):
            findings.append(
                Finding(
                    "error",
                    "block_comment",
                    fp,
                    idx,
                    "Blood refuses `/* ... */` block comments.",
                    "Replace with `//` line comments (or `///` doc comments above definitions).",
                )
            )

        code = strip_line_comment(raw)
        nostr = strip_strings(code)
        stripped = nostr.strip()
        if not stripped:
            continue

        # 1. Hard syntax errors / retired syntax
        if re.match(r"^namespace\s+[^;]+;\s*$", stripped):
            findings.append(
                Finding(
                    "warning",
                    "namespace_semicolon",
                    fp,
                    idx,
                    "Trailing semicolon on `namespace` declaration.",
                    "Remove `;` (or run `blood rewrite --pass namespace-semicolon --apply`).",
                )
            )

        if re.search(r"\blet\s+(assert\s+)?mut\b", nostr):
            findings.append(
                Finding(
                    "error",
                    "let_mut",
                    fp,
                    idx,
                    "`let mut` / `let assert mut` is rejected with `old_syntax` in Blood.",
                    "Write `let x: T = ...`; `let` bindings are mutable by default until borrowed.",
                )
            )

        if re.search(r"\b(copy)\s+(struct|enum)\b", nostr):
            findings.append(
                Finding(
                    "error",
                    "copy_keyword",
                    fp,
                    idx,
                    "`copy struct` / `copy enum` is obsolete syntax.",
                    "Write `@derive(Copy)` above `pub struct` / `pub enum`.",
                )
            )

        if re.search(r"\brecur\s*\(", nostr):
            findings.append(
                Finding(
                    "error",
                    "retired_recur",
                    fp,
                    idx,
                    "`recur(...)` is retired and `recur` is a reserved keyword.",
                    "Use `loop (i: u64 = 0) { ... continue(i + 1) }`.",
                )
            )

        if re.search(r"\bregion\s*\{", nostr):
            findings.append(
                Finding(
                    "error",
                    "retired_region",
                    fp,
                    idx,
                    "`region { ... }` is retired and `region` is a reserved keyword.",
                    "Write `provide { std.mem.Arena } { ... }`.",
                )
            )

        if re.search(r"\bas\s+(u8|u16|u32|u64|i8|i16|i32|i64|f32|f64|usize|isize|bool|str)\b", nostr):
            findings.append(
                Finding(
                    "error",
                    "as_cast",
                    fp,
                    idx,
                    "Blood has no `as` cast operator (and no `usize`/`isize`).",
                    "Use explicit conversion methods such as `.to_u64()`, `.to_i64()`, `.to_u8()`, `.to_f64()`.",
                )
            )

        if re.search(r"\b(usize|isize)\b", nostr):
            findings.append(
                Finding(
                    "error",
                    "rust_size_type",
                    fp,
                    idx,
                    "Blood has no `usize` or `isize` primitive type.",
                    "Use `u64` (indexes/lengths) or `i64` (or `std.ffi.CSize` at C ABI boundaries).",
                )
            )

        if re.search(r"\b(String|Substring)\b", nostr):
            findings.append(
                Finding(
                    "warning",
                    "non_blood_string_type",
                    fp,
                    idx,
                    "`String` / `Substring` are not Blood's core text types (unless user-defined).",
                    "Use `str` (owned UTF-8, 24B inline <=23B), `view str` (borrowed slice), or `std.bytes.Bytes`.",
                )
            )

        if re.search(r"[A-Za-z_][A-Za-z0-9_]*::[A-Za-z_]", nostr):
            findings.append(
                Finding(
                    "error",
                    "rust_double_colon",
                    fp,
                    idx,
                    "Rust `::` path separator is invalid in Blood.",
                    "Use `.` for qualification (e.g., `std.u64.MAX`, `Map.new()`, `Option.Some(x)`).",
                )
            )

        if re.search(r"b'([^'\\]|\\.)'", code):
            findings.append(
                Finding(
                    "error",
                    "byte_char_literal",
                    fp,
                    idx,
                    "`b'x'` byte-character literals do not exist in Blood.",
                    "Use a plain char literal in a typed `u8` slot (e.g., `let c: u8 = '\\n'`; values <= 127).",
                )
            )

        if "[:]" in nostr:
            findings.append(
                Finding(
                    "error",
                    "empty_map_literal",
                    fp,
                    idx,
                    "`[:]` is refused in Blood.",
                    "Use `Map.new()` (or `Map.new<K, V>()` when context doesn't fix types).",
                )
            )

        if re.search(r"@derive\([^)]*\b(std\.)?Clone\b", nostr):
            findings.append(
                Finding(
                    "error",
                    "derive_clone",
                    fp,
                    idx,
                    "`@derive(Clone)` is refused (`derive_attr`): `Clone` is structural.",
                    "Remove `Clone` from `@derive(...)`; `.clone()` is derived automatically when fields are `Clone`.",
                )
            )

        if re.search(
            r"\bimpl\b[^\{]*\b(std\.)?(Clone|Copy|Discard|Storable|Portable|Shareable)\s+for\b",
            nostr,
        ):
            findings.append(
                Finding(
                    "error",
                    "manual_structural_marker_impl",
                    fp,
                    idx,
                    "Explicit `impl` for structural marker traits (`Clone`, `Copy`, `Discard`, `Storable`, `Portable`, `Shareable`) is refused.",
                    "Remove the `impl` block (use `@derive(Copy)` for Copy, or fix non-conforming fields).",
                )
            )

        if re.search(r"\bdyn\s+[A-Z]", nostr):
            findings.append(
                Finding(
                    "error",
                    "dyn_trait_object",
                    fp,
                    idx,
                    "Trait objects (`dyn Trait`) are not supported (`unsupported_type`).",
                    "Use an `enum`, generic `<T: Trait>`, or a `service` with `layer` implementations.",
                )
            )

        if re.search(r"\b(Option\.Some|Result\.Ok|Result\.Err)\s*\{\s*(value|error)\s*:", nostr):
            findings.append(
                Finding(
                    "warning",
                    "verbose_single_field_variant",
                    fp,
                    idx,
                    "Verbose single-field named variant syntax.",
                    "Prefer Rule P′ shorthand: `.Some(x)`, `.Ok(x)`, `.Err(e)` (or `Option.Some(x)`).",
                )
            )

        # Bare Some( / Ok( / Err( in expression context (skip match/is/let-destructure patterns).
        is_pattern_line = bool(
            re.search(r"\b(is|match)\b", nostr)
            or re.search(r"=>", nostr)
            or re.match(r"^\s*let\s+(\.[A-Z]|Some\s*\(|Ok\s*\(|Err\s*\(|None\b)", nostr)
        )
        expr_rhs = nostr.split("=", 1)[1] if re.match(r"^\s*let\s+[a-z_]", nostr) and "=" in nostr else nostr
        if not is_pattern_line:
            if re.search(r"(?<![.\w])(Some|Ok|Err)\s*\(", expr_rhs):
                findings.append(
                    Finding(
                        "error",
                        "bare_variant_expr",
                        fp,
                        idx,
                        "Bare `Some(...)` / `Ok(...)` / `Err(...)` is refused as an expression (`unbound_name`).",
                        "Use leading-dot `.Some(x)` / `.Ok(x)` / `.Err(e)` or `Option.Some(x)` / `Result.Ok(x)`.",
                    )
                )
            if re.search(r"(?<![.\w])None(?![\w(])", expr_rhs) and not re.search(
                r"\b(fn|struct|enum|const)\b", nostr
            ):
                findings.append(
                    Finding(
                        "warning",
                        "bare_none_expr",
                        fp,
                        idx,
                        "Bare `None` fails `unbound_name` in expression position.",
                        "Write `.None` (or `Option.None` / `Option<T>.None`).",
                    )
                )

        # v0.0.28 removed OpenSSL packages
        if re.search(r"\b(crypto|tls)\.openssl\b", nostr):
            findings.append(
                Finding(
                    "error",
                    "removed_openssl_v0028",
                    fp,
                    idx,
                    "`crypto.openssl` / `tls.openssl` were removed in Blood v0.0.28.",
                    "Replace with `crypto.awslc` / `tls.awslc` (`allow_ffi: true`; `tls.awslc` needs `caps: [.Fs, .Random]`).",
                )
            )

        # Retired/non-existent std collection methods
        if re.search(r"\.append\s*\(", nostr) and not re.search(
            r"(headers|Headers|meta|Meta|out|buf|b)\s*\.append\(", nostr
        ):
            findings.append(
                Finding(
                    "warning",
                    "check_append_method",
                    fp,
                    idx,
                    "`Vec.append` is retired (other types like `ClientHeaders.append` still exist).",
                    "If receiver is `Vec`, use `Vec.append_move(mut v, move more)`, `append_copy`, or `append_cloned`.",
                )
            )

        if re.search(r"\.(first|last)\s*\(\s*\)", nostr):
            findings.append(
                Finding(
                    "warning",
                    "nonexistent_vec_first_last",
                    fp,
                    idx,
                    "`Vec` has no `.first()` or `.last()` method.",
                    "Use `v.get_view(0)` (`Option<view T>`), `v.get_cloned(0)`, or index with a length check.",
                )
            )

        if re.search(r"\.copy\s*\(\s*\)", nostr):
            findings.append(
                Finding(
                    "error",
                    "retired_copy_method",
                    fp,
                    idx,
                    "`.copy()` is retired (`dot_call`).",
                    "Use `.clone()` (owners), `.to_owned()` (views), or omit on `std.Copy` values.",
                )
            )

        # Legacy pipe closures / fn types
        if re.search(r"\|\s*(mut\s+|move\s+)?[a-z_][a-zA-Z0-9_]*(\s*:\s*[^|]+)?\s*\|", nostr):
            if "||" not in nostr or re.search(r"\|[a-zA-Z_][^|]*\|", nostr):
                findings.append(
                    Finding(
                        "warning",
                        "legacy_pipe_closure",
                        fp,
                        idx,
                        "Legacy pipe closure syntax (`|x| ...` or `|A| -> B`).",
                        "Prefer canonical v0.0.17+ brace closures `{ x => ... }`, `retry() { ... }`, and arrow types `A -> B`.",
                    )
                )

        # Unparenthesized trailing brace closure in header
        if re.match(r"^(if|while|for|match)\s+[a-zA-Z_][a-zA-Z0-9_.]*\s*\{\s*[a-zA-Z_][a-zA-Z0-9_,\s]*=>", stripped):
            findings.append(
                Finding(
                    "error",
                    "unparen_header_closure",
                    fp,
                    idx,
                    "Unparenthesized trailing brace closure in `if`/`while`/`for`/`match` header.",
                    "Parenthesize the call or closure: `if (xs.any { x => x > 0 }) { ... }` or `if xs.any({ x => x > 0 }) { ... }`.",
                )
            )

        # Bare top-level fn / struct / enum missing pub/priv
        if re.match(r"^(fn|struct|enum|service|layer|trait)\s+", nostr) and not raw.startswith((" ", "\t")):
            findings.append(
                Finding(
                    "warning",
                    "bare_visibility",
                    fp,
                    idx,
                    "Top-level item omits explicit `pub` or `priv` visibility.",
                    "Write `pub` on exported items (and `pub struct` fields) or `priv` on internal helpers to avoid `unwired_export`.",
                )
            )

        # Security & FFI guardrails
        if re.search(r"\bstd\.Unsafe\b", nostr):
            findings.append(
                Finding(
                    "warning",
                    "unsafe_capability",
                    fp,
                    idx,
                    "Uses `std.Unsafe` (banned by default under least-privilege policy and disallowed in fetched packages).",
                    "Eliminate unsafe pointer ops, or isolate strictly inside a local `ffi`-declared package with documented invariants.",
                )
            )

        if re.search(r"\bstd\.os\.(print|eprint|exit)\b", nostr):
            findings.append(
                Finding(
                    "warning",
                    "os_libc_ffi",
                    fp,
                    idx,
                    "`std.os.print`/`eprint`/`exit` requires `std.os.Libc` (FFI) and `exit` skips `defer`.",
                    "Use `std.sys.Stdio.write_out` / `eprintln` (in `Host`) and return `u8` from `pub fn main() -> u8`.",
                )
            )

        if re.search(r"\b(std\.)?(Map|Set|OrderedMap)\.new\b", nostr):
            findings.append(
                Finding(
                    "info",
                    "unseeded_map_hashdos",
                    fp,
                    idx,
                    "`Map`/`Set`/`OrderedMap` use a deterministic unseeded hash (not HashDoS-safe).",
                    "For untrusted/external keys, use `std.SecureMap<K, V>` (`needs { std.sys.Random }`) or `std.BTreeMap` in `caps: []`.",
                )
            )

        if re.search(r"\b(sql\.unsafe_raw|sql\.frag)\s*\(", nostr):
            findings.append(
                Finding(
                    "warning",
                    "sql_raw_fragment",
                    fp,
                    idx,
                    "`sql.frag`/`sql.unsafe_raw` splice raw SQL text directly (never pass user input).",
                    "Pass dynamic values via `$param` interpolation, `sql.list(xs)`, or `sql.ident(name)`.",
                )
            )

        if re.search(r"\bneeds\s*\{[^}]*\}\s*->\s*", nostr) or re.search(r"\bfails\s*\{[^}]*\}\s*->\s*", nostr):
            findings.append(
                Finding(
                    "error",
                    "clause_before_return",
                    fp,
                    idx,
                    "`needs` / `fails` must appear after `-> ReturnType`.",
                    "Write `fn f(x: T) -> U needs { S } fails { E } { ... }`.",
                )
            )

        if re.search(r"\b(s|msg|line|text|name|input)\.len\b(?!\s*\()", nostr) and not re.search(
            r"\bst\.len\b", nostr
        ):
            findings.append(
                Finding(
                    "info",
                    "len_field_form",
                    fp,
                    idx,
                    "Legacy `.len` field access on possible `str`/slice/Vec.",
                    "Prefer `.len()` method call (note: `std.sys.Stat.len` is a genuine field).",
                )
            )

        if re.search(r"\b(if|match|for|while)\b", nostr) and re.search(r"\bmatch\s+move\b", nostr):
            findings.append(
                Finding(
                    "info",
                    "match_move_note",
                    fp,
                    idx,
                    "Review `match move`: on implicitly recursive enums it deep-clones tails (O(N^2)), and non-Copy `Result` can still borrow.",
                    "Use `Box<T>` + `.take()` or a `Vec` index arena for recursive lists; copy `Copy` fields before moving.",
                )
            )

    return findings


def check_manifest(path: Path, text: str, lines: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    fp = str(path)
    for idx, raw in enumerate(lines, start=1):
        code = strip_line_comment(raw)
        if "/*" in strip_strings(code):
            findings.append(
                Finding("error", "block_comment", fp, idx, "Block comments are refused.", "Use `//` lines.")
            )
        if re.search(r"\b(crypto|tls)\.openssl\b", code) or re.search(
            r'name\s*:\s*"(crypto|tls)\.openssl"', code
        ):
            findings.append(
                Finding(
                    "error",
                    "removed_openssl_v0028",
                    fp,
                    idx,
                    "`crypto.openssl` / `tls.openssl` were removed in Blood v0.0.28.",
                    "Replace with `crypto.awslc` / `tls.awslc` (`allow_ffi: true`).",
                )
            )
        if re.search(r"allow_ffi\s*:\s*true", code):
            findings.append(
                Finding(
                    "warning",
                    "allow_ffi_trusted_native",
                    fp,
                    idx,
                    "`allow_ffi: true` executes trusted native code with full process privileges (not a sandbox).",
                    "Verify the package's `ffi.symbols` and prebuilt archive SHA-256 before enabling.",
                )
            )
        if re.search(r'name\s*:\s*"(tls|tls\.io|tls\.awslc|http\.tls|jwt|bls|kzg|secp256k1|sql\.pg)"', code):
            findings.append(
                Finding(
                    "info",
                    "unaudited_crypto_tls_dep",
                    fp,
                    idx,
                    "Dependency uses Blood's pre-alpha unaudited cryptography/TLS stack.",
                    "Do not use directly in production; terminate TLS with Caddy/nginx/HAProxy/Cloudflare or an audited native library.",
                )
            )
    if path.name == "package.blood" and "caps:" not in text:
        findings.append(
            Finding(
                "info",
                "manifest_missing_caps",
                fp,
                1,
                "`package.blood` omits `caps:` (workspace members get ALL capabilities when omitted).",
                "Set explicit least-privilege `caps: [...]` (e.g., `caps: []` for pure libraries).",
            )
        )
    return findings


def check_non_blood_files(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for bad in ("blood.toml",):
        candidate = root / bad
        if candidate.exists():
            findings.append(
                Finding(
                    "error",
                    "wrong_manifest_name",
                    str(candidate),
                    1,
                    "`blood.toml` is not a valid Blood manifest.",
                    "Use `package.blood` (`Package { name: \"...\" }`) and `workspace.blood`.",
                )
            )
    return findings


def iter_blood_files(targets: Iterable[Path]) -> list[Path]:
    files: list[Path] = []
    for target in targets:
        if target.is_file():
            if target.suffix == ".blood":
                files.append(target)
        elif target.is_dir():
            for p in sorted(target.rglob("*.blood")):
                if ".blood" in p.parts[:-1] or "target" in p.parts:
                    continue
                files.append(p)
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Static Blood v0.0.28 bug/hallucination linter.")
    parser.add_argument("paths", nargs="+", help=".blood files or directories to scan")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as failures (exit 1)",
    )
    args = parser.parse_args(argv)

    targets = [Path(p) for p in args.paths]
    for t in targets:
        if not t.exists():
            print(f"error: path not found: {t}", file=sys.stderr)
            return 2

    findings: list[Finding] = []
    for t in targets:
        if t.is_dir():
            findings.extend(check_non_blood_files(t))
    files = iter_blood_files(targets)
    if not files and not findings:
        print("error: no .blood files found", file=sys.stderr)
        return 2

    for f in files:
        try:
            text = f.read_text(encoding="utf-8")
        except OSError as exc:
            print(f"error: cannot read {f}: {exc}", file=sys.stderr)
            return 2
        findings.extend(check_blood_source(f, text))

    errors = sum(1 for x in findings if x.severity == "error")
    warnings = sum(1 for x in findings if x.severity == "warning")
    infos = sum(1 for x in findings if x.severity == "info")

    if args.json:
        print(
            json.dumps(
                {
                    "schema_version": 1,
                    "files_scanned": len(files),
                    "errors": errors,
                    "warnings": warnings,
                    "info": infos,
                    "ok": errors == 0 and (not args.strict or warnings == 0),
                    "findings": [asdict(x) for x in findings],
                },
                indent=2,
            )
        )
    else:
        for item in findings:
            print(f"[{item.severity.upper()}] {item.file}:{item.line} ({item.rule}) {item.message}")
            print(f"  fix: {item.fix}")
        print(
            f"\nScanned {len(files)} file(s): {errors} error(s), {warnings} warning(s), {infos} info note(s)."
        )

    if errors > 0 or (args.strict and warnings > 0):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
