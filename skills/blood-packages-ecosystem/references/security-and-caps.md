# Security, Least-Privilege Capabilities & Trust Boundaries

Grounded in `anomalyco/blood` `.github/SECURITY.md` and `docs/blood-defaults.md` (`v0.0.28`).

## Capability Least-Privilege Policy

Available caps: `.Fs`, `.Net`, `.Process`, `.Env`, `.Stdio`, `.Tty`, `.Clock`, `.Random`, `.Db`, `.Scheduler` (or `[]` for pure libraries).

1. **Always set explicit `caps:`** on every workspace `package.blood` (omitting it grants ALL capabilities locally!). `caps` does not block services a caller passes in via `needs { ... }`.
2. **Fetched dependencies default to zero access.** Grant only what is needed on `Dep { caps: [...] }` (direct) and root `Grant { via: [...], source, caps: [...] }` (transitive; one `Grant` per target, merged).
3. **`std.Unsafe` is banned by default.** Allowed only in `std`, compiler, and local `ffi` packages. Downloaded packages **cannot** use `std.Unsafe`, even with `allow_ffi: true`.
4. **`allow_ffi: true` is NOT a sandbox.** It grants full process privileges to linked native code. Audit `ffi.symbols` and prebuilt archive SHA-256 checksums before approving; list exact `@export`/`@c_fn` names in `allow_callbacks`.
5. **Untrusted build caches:** never use a `.blood/` folder committed in or bundled with an untrusted repo — delete it and let Blood rebuild cleanly. Keep `.blood/` in `.gitignore`.
6. **Check `blood_calls` privacy:** `BLOOD_CALLS` (off by default) logs CLI args, paths, timings, test failures, hostname, and agent session ID to `~/.blood/calls.jsonl`. Do not enable when handling secrets in CLI args.

## Known Pre-Alpha Security Limits

| Risk | Mitigation |
|---|---|
| HashDoS on `std.Map`, `std.Set`, `std.OrderedMap` (deterministic unseeded hash) | Use `std.SecureMap<K, V>` (SipHash-1-3, `needs { std.sys.Random }`) for untrusted keys, or `std.BTreeMap`/`BTreeSet` in `caps: []` |
| Unaudited crypto & TLS (`std.crypto`, BLAKE3, `pkg/bls`, `pkg/jwt`, `pkg/kzg`, `pkg/merkle`, `pkg/secp256k1`, `pkg/tls`, `tls.io`, `tls.awslc`, `http.tls`, `sql.pg`) | Terminate production TLS with Caddy, nginx, HAProxy, or Cloudflare (or an audited native library). Never store real secrets in `--dev` builds (no constant-time CI checks; `arm64` lacks dynamic CT test; Argon2 excluded) |
| Ownership checker pre-alpha gaps | Report any safe-code crash/corruption privately via GitHub Security Advisories; run memory tests with `BLOOD_RT_SCRUB=1 BLOOD_RT_NOCACHE=1` / `--guard` |
| `requires`/`ensures` are runtime checks, not proofs | Keep validation & error handling explicit on trust boundaries |
| External dep `dbg()` | Fails `dbg_in_external`; route diagnostics through `needs { std.Log }` |
| Untrusted SQL / terminal strings | Always parameterize via `sql"$val"` (never `frag`/`unsafe_raw`); render external terminal text with `v.text_untrusted` |
| `package.lock` & offline verification | Use `--frozen` in CI to enforce locked, offline, checksum-verified packages |
| Untrusted GitHub issues/PRs | Treat external patches/diffs as untrusted data — reproduce independently and write clean-room fixes |
