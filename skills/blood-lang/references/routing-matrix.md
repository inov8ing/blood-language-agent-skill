# Blood Skill Routing Matrix

Use this matrix to load **only** the sub-skills a task actually needs. Keeping irrelevant sub-skills unloaded prevents context bloat and preserves accuracy.

## Single-Domain Tasks

| User Goal | Load |
|---|---|
| Write/refactor pure Blood structs, enums, generics, ownership, slices, UTF-8 text, math | `blood-core-ownership` |
| Design services/layers, error enums, `defer`/`errdefer`, contracts, property tests, model checks | `blood-effects-testing` |
| Parallelize CPU work, spawn async tasks, timeouts, channels, atomics, SIMD, profiling, `@budget` | `blood-concurrency-perf` |
| Build REST/HTTP/2/3 server or client, gRPC/protobuf, SQL/SQLite/Postgres, Redis, KV, parsers, OTEL | `blood-services-data` |
| Build desktop GUI, iOS/Android/WebAssembly UI, terminal TUI/PTY app, shaders, audio, video, images | `blood-ui-terminal-media` |
| Build an MCP server/client (`2026-07-28` or `2025-*`), JSON-RPC service, grammar-constrained LLM output | `blood-agents-mcp` |
| Bind C/Obj-C/Java libraries, export `.so`/`.dylib`/`.dll`/`.a` + header, compile WASM32, cross-compile | `blood-ffi-wasm-targets` |
| Create/audit `package.blood` or `workspace.blood`, grant caps, find packages, security audit, upgrade `0.0.x`, Windows/WSL setup | `blood-packages-ecosystem` |

## Multi-Domain Recipes (Load in Order)

| Project Type | Sub-Skill Combination |
|---|---|
| Production CLI tool (`csv`/`toml`/`regex` + tests) | `blood-packages-ecosystem` → `blood-core-ownership` → `blood-effects-testing` → `blood-services-data` |
| Hardened HTTP + SQL microservice | `blood-packages-ecosystem` → `blood-services-data` → `blood-effects-testing` → `blood-concurrency-perf` |
| MCP stdio/HTTP agent tool server | `blood-agents-mcp` → `blood-effects-testing` → `blood-packages-ecosystem` |
| Cross-platform native + web UI app | `blood-ui-terminal-media` → `blood-core-ownership` → `blood-ffi-wasm-targets` (for WASM/platform targets) |
| High-throughput parser / codec / SIMD engine | `blood-core-ownership` → `blood-concurrency-perf` → `blood-effects-testing` (differential + `@budget`) |
| Embedded Blood library called from C / Swift / JS | `blood-ffi-wasm-targets` → `blood-core-ownership` → `blood-packages-ecosystem` |
| Concurrent state machine / distributed protocol | `blood-concurrency-perf` → `blood-effects-testing` (`pkg/verify` `Model` + `linearizable` + `breaks`) |
| Upgrading a pre-alpha Blood repo to v0.0.28 | `blood-packages-ecosystem` → `blood-lang` (`validate_blood.py` + `blood_gate.py`) |

## Cross-Cutting Verification Rule

Every project, regardless of domain, closes with:
1. `python skills/blood-lang/scripts/validate_blood.py <project>` (static trap & security scan)
2. `python skills/blood-lang/scripts/blood_gate.py <project> [--build]` (live compiler gate when `blood` is installed)
3. Explicit disclosure of any unaudited dependency (`std.crypto`, `pkg/tls`, `pkg/jwt`, `sql.pg`) or unverified target (experimental Windows `x86-64`, arm64 dynamic constant-time gap).
