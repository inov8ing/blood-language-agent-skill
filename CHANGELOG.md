# Changelog

All notable changes to this project will be documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this repository tracks pinned releases of [`anomalyco/blood`](https://github.com/anomalyco/blood) via `VERSION.txt`.

## [0.1.0] - 2026-12-30

Pinned to **`anomalyco/blood` `v0.0.28`**.

### Added
- **Modular 9-skill architecture** (1 hub router + 8 progressive-disclosure domain sub-skills, 22 reference documents):
  - `blood-lang` — hub router, zero-bug core workflow, v0.0.28 quick reference, diagnostics/traps lookup, and eval definitions.
  - `blood-core-ownership` — zero-RC ownership, `mut`/`move`/`view`, `linear`, `?Discard`, `@derive`, `std.SoA`, brace closures, `Bytes`/`str`, checked arithmetic.
  - `blood-effects-testing` — `needs`/`provide`, `service`/`layer`, `fails`/`?`/`catch`, `defer`/`errdefer`, contracts, test doubles, `std.Tape`, `pkg/verify`.
  - `blood-concurrency-perf` — `std.tasks`, `PoolTasks`/`Tasks.Deterministic`, `Shared`/`Mutex`/`Atomic`/`Channel`, `std.simd`, `@budget`, profiling/bench.
  - `blood-services-data` — `http` (1.1/2/3, `@derive(http.Api)`), `grpc`/`bproto`, `quic`, `tls.awslc`, `sql` (`sqlite`/`pg`), `redis`/`kv`, data/archive formats, `log`/`metrics`/`otel`.
  - `blood-ui-terminal-media` — `ui` (desktop/iOS/Android/`ui.web`), `tui`/`terminal`/`vt`/`pty`, `gpu`/`shader`/`materials`/`motion`/`audio`/`image`/`svg`/`ffv1`/`flac`.
  - `blood-agents-mcp` — sans-I/O `pkg/mcp` (`2026-07-28` + `2025-*`), `mcp.*` siblings, `jsonrpc`, `grammar`.
  - `blood-ffi-wasm-targets` — `extern service`, `@export`/`@c_fn`, `ffi`, `std.Unsafe`, `abi.{C,Metal,Wgsl,Hlsl}`, `bind.Pack`, `objc`/`jni`, WASM32/WASI, full target matrix.
  - `blood-packages-ecosystem` — `package.blood`/`workspace.blood`, `caps`/`grants`/`allow_ffi`, full 93-package & 24-app catalog, security policy, Windows/WSL, `blood rewrite`.
- **Deterministic zero-dependency Python 3 tooling:**
  - `skills/blood-lang/scripts/validate_blood.py` (offline static bug, hallucination, v0.0.28 migration & security linter).
  - `skills/blood-lang/scripts/blood_gate.py` (cross-platform `validate` → `check` → `lint` → `test` → `build` runner with honest exit-`3` `UNVERIFIED` status when `blood` is absent).
  - `skills/blood-lang/scripts/sync_upstream.py` (read-only `anomalyco/blood` drift monitor).
  - `tools/validate_skills.py` (frontmatter, link, line-budget, placeholder, and router checker).
  - `evals/grade_outputs.py` (objective rubric grader).
- **A/B Benchmark (`docs/benchmarks/iteration-1.md`):** 4 realistic multi-domain evals (`with_skill`: 100% pass rate, 0 static errors vs `without_skill`: 50% pass rate, 125 static errors).
- **Open-source scaffolding:** MIT `LICENSE`, `CONTRIBUTING.md`, `SECURITY.md`, GitHub Actions CI (`ubuntu-latest` + `windows-latest`), issue/PR templates, and `unittest` regression suite (`tests/test_validate_blood.py`).
