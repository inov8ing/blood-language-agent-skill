# Security Policy

## Scope

This repository distributes **AI agent skill documentation and zero-dependency Python 3 verification scripts** for the [Blood](https://blood-lang.org/) programming language (`anomalyco/blood`).

In scope:
- Prompt-injection, deceptive instructions, or unsafe commands inside any `SKILL.md`, `references/*.md`, or template.
- Arbitrary code execution, path traversal, or unsafe subprocess/network behavior in `skills/blood-lang/scripts/*.py`, `tools/*.py`, or `evals/*.py`.
- Security guidance errors that could cause coding agents to introduce vulnerabilities (e.g., HashDoS, SQL injection, unsafe `allow_ffi`/`std.Unsafe` defaults, or misleading crypto/TLS safety claims).

For vulnerabilities in the **Blood compiler, standard library, or official packages**, report them privately through [anomalyco/blood Security Advisories](https://github.com/anomalyco/blood/security/advisories/new) — do not open public issues for compiler or TLS flaws.

## Reporting a Vulnerability

Please report security issues privately using **GitHub Security Advisories** on this repository (`Security` → `Advisories` → `Report a vulnerability`). Do not post exploits publicly. Include:
- Affected file(s) and commit SHA.
- Reproduction steps or minimal prompt/input.
- Expected vs actual impact.

## Trust Boundaries Enforced by These Skills

- **No auto-installers or telemetry:** `sync_upstream.py` only performs read-only requests to GitHub's public API and never executes downloaded code. `validate_blood.py` runs purely offline. `blood_gate.py` invokes only an already-installed `blood` binary on explicit user targets.
- **Least-privilege Blood defaults:** skills ban `std.Unsafe` in standard app code, require explicit `caps:` in `package.blood`, treat `allow_ffi: true` as trusted native code (not a sandbox), require `std.SecureMap` for untrusted keys, prohibit passing untrusted input to `sql.frag`/`sql.unsafe_raw`, and warn users never to reuse `.blood/` caches from untrusted repositories.
- **Honest pre-alpha crypto/TLS disclosures:** `std.crypto`, `std.hash` BLAKE3, `pkg/tls`, `tls.io`, `tls.awslc`, `http.tls`, `pkg/jwt`, `pkg/bls`, `pkg/kzg`, `pkg/merkle`, `pkg/secp256k1`, and `sql.pg` are unaudited. Do not use them directly for production secrets or internet-facing TLS.
