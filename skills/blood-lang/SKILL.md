---
name: blood-lang
description: Modular expert hub for building, reviewing, testing, migrating, and shipping bug-free Blood (blood-lang.org / anomalyco/blood) software. Make sure to use this skill whenever a task involves `.blood` files, `package.blood`, `workspace.blood`, `blood check`/`test`/`build`/`lint`/`rewrite`/`pkg`, `@derive`, Blood compiler diagnostics, or choosing Blood packages — even when the user asks casually without naming a sub-skill. Routes to focused Blood domain skills and enforces the compiler-gated zero-bug workflow pinned to anomalyco/blood v0.0.28.
---

# Blood Language Hub (v0.0.28)

Blood (`https://blood-lang.org/`, `anomalyco/blood`, MIT) is a zero-GC, zero-RC, memory-safe systems language with explicit call-site ownership (no lifetime parameters), typed services/effects (`needs`/`provide`), structured concurrency, built-in property/model testing, and native + WebAssembly compilation. It is **not** the separate `jkindrix/blood` research compiler.

> **Pre-alpha & honest boundaries (v0.0.28):** No backward compatibility exists before 1.0 (`blood rewrite --to X.Y.Z` migrates syntax). The ownership checker has known pre-alpha gaps. `std.crypto`, `std.hash` BLAKE3, `pkg/tls`, `pkg/bls`, `pkg/jwt`, `pkg/kzg`, `pkg/merkle`, `pkg/secp256k1`, and `sql.pg` are **unaudited — do not use them in production**. Windows `x86-64` is experimental in `0.x`.

## 1. Before Writing Code: Discover First, Never Guess

LLMs trained on Rust, Go, Swift, or Koka systematically hallucinate invalid Blood syntax (`let mut`, `as` casts, `/* */`, `u64::MAX`, `Option.Some { value }`, `blood.toml`, `|x|` closures). Check existing tools and packages before hand-rolling helpers:

1. If `blood` CLI is available, query live truth first:
   - `blood pkg search <keyword>` (offline catalog; note `blood pkg info` reads only `package.lock`/workspace)
   - `blood map --sig 'std.*<keyword>*'` and `blood show --docs <symbol>`
   - `blood guide <topic>` (`language`, `ownership`, `effects`, `concurrency`, `testing`, `bytes`, `ui`, `ffi`, `packages`, `perf`, `naming`, `style`, `traps`, `upgrading`)
2. Route to the exact specialist sub-skill(s) below so context stays lean and every invariant is applied.

## 2. Sub-Skill Router

Read [references/routing-matrix.md](references/routing-matrix.md) when a task spans multiple subsystems.

| Sub-Skill | Trigger When Building or Debugging |
|---|---|
| `blood-core-ownership` | `.blood` syntax, `pub`/`priv` visibility, zero-RC ownership, `mut`/`move`/`view`, `linear` types, generics (`?Discard`), `@derive`, `std.SoA`, brace closures, `str`/`[u8]`/`Bytes`/UTF-8, checked arithmetic |
| `blood-effects-testing` | `needs`/`provide`, custom `service`/`layer`, `fails`/`?`/`??`/`try`/`catch`, `defer`/`errdefer`, `requires`/`ensures`/`where` contracts, `MemFs`/`Clock.Test`, `std.Tape` property tests, `pkg/verify` model checking |
| `blood-concurrency-perf` | `std.tasks` (`scope`, `fork`, `all`, `race`, `race_ok`, `with_timeout`), `PoolTasks`/`Tasks.Deterministic`, `par_map`/`par_for_chunks_mut`, `Shared`/`Mutex`/`Atomic`/`Channel`/`WaitFlag`, `std.simd`, `@budget`, `blood profile`/`bench` |
| `blood-services-data` | `pkg/http` (HTTP/1.1, H2, H3, `@derive(http.Api)`, OpenAPI, SSE, WS), `pkg/grpc`/`bproto`, `pkg/quic`, `pkg/tls`/`tls.awslc`, `pkg/sql` (`sql.sqlite`/`bsqlite`/`sql.pg`), `redis`/`kv`, data formats (`arrow`/`parquet`/`gguf`/`csv`/`toml`/`yaml`/`xml`/`proto`/`cbor`/`msgpack`/`pdf`/`md`), `log`/`metrics`/`otel` |
| `blood-ui-terminal-media` | `pkg/ui` (`ui.app.run`, `Runner`, `ui.kit`, `ui.desktop`), `ui.web` (WASM browser), `ui.android`/`ui.ios`, `pkg/tui`/`terminal`/`vt`/`pty`, `gpu`/`shader`/`materials`/`motion`/`audio`/`image`/`svg`/`ffv1`/`flac`/`color` |
| `blood-agents-mcp` | `pkg/mcp` (`2026-07-28` modern + `2025-06-18`/`2025-11-25` handshake), `mcp.stdio`/`http`/`client`/`events`/`oauth`/`tasks`/`skills`/`testing`, `pkg/jsonrpc`, `pkg/grammar` constrained decoding |
| `blood-ffi-wasm-targets` | `extern service`, `@export`/`@c_fn`, `ffi` manifest blocks, `std.ffi.{Ptr,MutPtr,CStr}`, `std.Unsafe`, `abi.{C,Metal,Wgsl,Hlsl}`, `bind.Pack`, `objc`/`jni`, `wasm32-unknown-unknown`/`wasm32-wasip1`, Apple/Android/Linux/Windows `--target` builds |
| `blood-packages-ecosystem` | `package.blood`, `workspace.blood`, `caps`/`test_caps`/`grants`/`allow_ffi`/`allow_callbacks`, `blood pkg`, full 93-package & 24-app catalog, HashDoS/security review, Windows/WSL setup, `blood update`/`toolchain`/`rewrite --to` migrations |

## 3. Core Zero-Bug Rules (Read Before Editing Any `.blood` File)

Read [references/syntax-quickref.md](references/syntax-quickref.md) for exact `std` signatures and [references/errors-and-traps.md](references/errors-and-traps.md) when decoding diagnostics or avoiding silent clones.

- **Explicit visibility:** `pub` on exported items/fields, `priv` on hidden ones (never leave new helpers bare; binary packages flag test-only bare/pub helpers with `unwired_export`).
- **No Rustisms:** `let x: u64 = 0` is already mutable (`let mut` is rejected); no `/* */` comments; no `as` casts (use `.to_u64()`); no `::` paths; no `Clone` in `@derive` or `impl std.Clone`; no `dyn Trait`; no `b'x'` byte chars; no `[:]`; no `blood.toml`.
- **Canonical v0.0.17+ forms:** brace closures `{ x => x.ok }` and `A -> B` (`retry() { ... }` for 0-arg; parenthesize inside `if`/`while`/`for`/`match` headers); `.Some(x)`/`.None`/`.Ok(x)`/`.Err(e)` expressions (never bare `Some(x)`); `continue(i + 1)` not `recur`; `provide { std.mem.Arena }` not `region`.
- **Least-privilege security:** never use `std.Unsafe` in normal app code; keep `needs` minimal (avoid widening to `std.os.Libc` or `Host` in libraries); use `std.SecureMap` for untrusted keys (`std.Map`/`Set`/`OrderedMap` are unseeded); treat `allow_ffi: true` as trusted native code, not a sandbox; delete any `.blood/` folder from an untrusted repo.
- **v0.0.28 delta:** `crypto.openssl` and `tls.openssl` were removed — use `crypto.awslc` and `tls.awslc` (`allow_ffi: true`). `ui.Input.Wheel` added defaulted `notch` and `page` bools.

## 4. Mandatory Compiler-Gated Workflow

Never claim Blood code compiles or is bug-free without running the actual gate (or reporting the exact blocker if `blood` is absent):

1. **Static pre-flight (always works, even offline without `blood`):**
   ```sh
   python scripts/validate_blood.py <path-or-dir>
   ```
   Catches banned Rustisms, retired v0.0.x forms, `openssl` removals, `let mut`, `as` casts, `/* */`, unseeded-map risks, `std.Unsafe`/FFI policy flags, and `package.blood` issues.
2. **Compiler gate (when `blood` CLI is installed):**
   ```sh
   python scripts/blood_gate.py <path-or-dir> [--entry pkg.main] [--build] [--target TRIPLE]
   ```
   Runs `blood --json check` → `blood --json lint` → `blood test` (exit `2` = zero matched tests, not a pass!) → optional `blood build`. Fix the **root** error first (`callee_facts` errors cascade).
3. **Without `blood` installed (e.g., fresh Windows host without WSL/toolchain):**
   Run `validate_blood.py`, verify every API symbol against `references/` or `anomalyco/blood` docs, and clearly state that live compiler/test execution is **unverified**. Do not auto-run remote installers without user confirmation.

## 5. Toolchain Quick Install & Drift Check

- **macOS 15+ arm64 / Linux x86-64-v3 / Linux arm64:** download and inspect `install.sh` from `https://blood-lang.org/install.sh` (or `anomalyco/blood` Releases + `SHA256SUMS.txt`). Requires Clang 16+.
- **Windows 10/11 x86-64 (experimental):** requires Clang 16+, `lld-link`, MSVC C++ Build Tools, Windows SDK (or use WSL2 Linux for full UI/browser parity). Run `install.ps1` in PowerShell 5.1/7.
- **Check version drift** (read-only GitHub release check):
  ```sh
  python scripts/sync_upstream.py
  ```

## Bundled Scripts & References

- `scripts/validate_blood.py` — static Blood syntax/trap/security linter (stdlib Python 3, zero deps)
- `scripts/blood_gate.py` — cross-platform `check` → `lint` → `test` → `build` runner with JSON parsing
- `scripts/sync_upstream.py` — checks `anomalyco/blood` latest tag against pinned `v0.0.28`
- `references/routing-matrix.md` — multi-domain orchestration matrix
- `references/syntax-quickref.md` — exact v0.0.28 syntax & `std` signatures
- `references/errors-and-traps.md` — checker codes, CLI JSON shapes, runtime traps, silent clones
