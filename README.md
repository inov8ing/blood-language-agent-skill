# Blood Language Agent Skills

[![CI](https://github.com/inov8ing/blood-language-agent-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/inov8ing/blood-language-agent-skill/actions/workflows/ci.yml)
![Blood v0.0.28](https://img.shields.io/badge/Blood-v0.0.28-b91c1c)
![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-2563eb)
![License: MIT](https://img.shields.io/badge/License-MIT-16a34a)

A modular, progressive-disclosure, compiler-gated **Agent Skills** suite that turns coding agents (Antigravity, Claude Code, OpenCode, and any `SKILL.md`-compatible host) into grounded specialists for the **[Blood](https://blood-lang.org/)** systems programming language ([`anomalyco/blood`](https://github.com/anomalyco/blood), MIT).

> **Important status & disclaimers**
> - **Pinned to `anomalyco/blood` `v0.0.28`** (not the separate `jkindrix/blood` research compiler). See [`VERSION.txt`](VERSION.txt).
> - **Pre-alpha:** Blood has no backward compatibility before 1.0, and Windows `x86-64` is experimental.
> - **Unaudited crypto/TLS:** `std.crypto`, `std.hash` BLAKE3, `pkg/tls`, `tls.io`, `tls.awslc`, `http.tls`, `pkg/jwt`, `pkg/bls`, `pkg/kzg`, `pkg/merkle`, `pkg/secp256k1`, and `sql.pg` are unaudited — **do not use them in production**.
> - This is an independent community repository, not officially affiliated with or endorsed by Anomaly.

---

## Why This Exists

LLMs trained heavily on Rust, Go, Swift, and Koka systematically hallucinate invalid Blood syntax (`let mut`, `as` casts, `/* */` comments, `u64::MAX`, `Option.Some { value }`, `@derive(Clone)`, `blood.toml`, `crypto.openssl`, hand-rolled parsers instead of `pkg/http`, `pkg/sql`, or `pkg/mcp`).

This repository splits Blood `v0.0.28` knowledge into **1 lean hub router + 8 focused sub-skills** with **22 on-demand reference guides** and **3 zero-dependency verification scripts**, keeping agent context lean while eliminating common bugs and enforcing least-privilege security defaults.

## Architecture

```mermaid
flowchart TD
    Hub["blood-lang (Hub Router + Scripts)"]
    Hub --> Core["blood-core-ownership"]
    Hub --> Effects["blood-effects-testing"]
    Hub --> Conc["blood-concurrency-perf"]
    Hub --> Svc["blood-services-data"]
    Hub --> UI["blood-ui-terminal-media"]
    Hub --> MCP["blood-agents-mcp"]
    Hub --> FFI["blood-ffi-wasm-targets"]
    Hub --> Pkg["blood-packages-ecosystem"]
```

| Skill | Responsibility |
|---|---|
| [`skills/blood-lang/`](skills/blood-lang/SKILL.md) | Hub router, core zero-bug rules, v0.0.28 quick reference, diagnostics/traps, and verification scripts |
| [`skills/blood-core-ownership/`](skills/blood-core-ownership/SKILL.md) | Syntax, `pub`/`priv`, zero-RC ownership, `mut`/`move`/`view`, `linear`, `?Discard`, `@derive`, `std.SoA`, brace closures, `Bytes`/`str`, checked arithmetic |
| [`skills/blood-effects-testing/`](skills/blood-effects-testing/SKILL.md) | `needs`/`provide`, `service`/`layer`, `fails`/`?`/`catch`, `defer`/`errdefer`, contracts, `MemFs`/`Clock.Test`, `std.Tape`, `pkg/verify` |
| [`skills/blood-concurrency-perf/`](skills/blood-concurrency-perf/SKILL.md) | `std.tasks` (`scope`/`fork`/`all`/`race`/`race_ok`), `PoolTasks`/`Deterministic`, `Shared`/`Mutex`/`Atomic`/`Channel`, `std.simd`, `@budget`, profiling/bench |
| [`skills/blood-services-data/`](skills/blood-services-data/SKILL.md) | `http` (1.1/2/3, `@derive(http.Api)`), `grpc`/`bproto`, `quic`, `tls.awslc`, `sql` (`sqlite`/`pg`), `redis`/`kv`, 17+ data formats, `log`/`metrics`/`otel` |
| [`skills/blood-ui-terminal-media/`](skills/blood-ui-terminal-media/SKILL.md) | `ui` (desktop/iOS/Android/`ui.web`), `tui`/`terminal`/`vt`/`pty`, `gpu`/`shader`/`materials`/`motion`/`audio`/`image`/`svg`/`ffv1`/`flac` |
| [`skills/blood-agents-mcp/`](skills/blood-agents-mcp/SKILL.md) | Sans-I/O `pkg/mcp` (`2026-07-28` + `2025-*`), `mcp.stdio`/`http`/`client`/`events`/`oauth`/`tasks`/`skills`/`testing`, `jsonrpc`, `grammar` |
| [`skills/blood-ffi-wasm-targets/`](skills/blood-ffi-wasm-targets/SKILL.md) | `extern service`, `@export`/`@c_fn`, `ffi`, `std.Unsafe`, `abi.{C,Metal,Wgsl,Hlsl}`, `bind.Pack`, `objc`/`jni`, WASM32/WASI, full target matrix |
| [`skills/blood-packages-ecosystem/`](skills/blood-packages-ecosystem/SKILL.md) | `package.blood`/`workspace.blood`, `caps`/`grants`/`allow_ffi`, full 93-package & 24-app catalog, security policy, Windows/WSL, `blood rewrite` |

## Quick Install

Clone this repository and copy the folders under `skills/` into your coding agent's skills directory:

```sh
git clone https://github.com/inov8ing/blood-language-agent-skill.git
cd blood-language-agent-skill
```

**macOS / Linux (Claude Code / OpenCode / Agent Skills hosts):**
```sh
cp -r skills/* ~/.claude/skills/      # or ~/.opencode/skills/
```

**Windows PowerShell (Antigravity):**
```powershell
Copy-Item -Recurse skills\* "$env:USERPROFILE\.gemini\config\skills\"
```

## Verification Tooling (Zero External Dependencies)

```sh
# 1. Offline static hallucination, trap & security linter (works without blood CLI)
python skills/blood-lang/scripts/validate_blood.py path/to/project

# 2. Compiler-gated loop: validate -> check -> lint -> test -> optional build
#    Exits 3 with honest UNVERIFIED status if `blood` is not installed
python skills/blood-lang/scripts/blood_gate.py path/to/project [--entry app.main] [--build]

# 3. Check upstream anomalyco/blood release drift (read-only GitHub API query)
python skills/blood-lang/scripts/sync_upstream.py

# 4. Validate the skill pack itself & run regression tests
python tools/validate_skills.py
python -m unittest discover -s tests -v
```

## Benchmark Snapshot (Iteration 1)

Full breakdown and methodology limitations: [`docs/benchmarks/iteration-1.md`](docs/benchmarks/iteration-1.md).

| Metric | With Skill | Without Skill | Delta |
|---|---:|---:|---:|
| Assertion Pass Rate (4 multi-domain evals) | **100% (28/28)** | **50% (14/28)** | **+50 pp (`+0.50`)** |
| Static Errors (`validate_blood.py`) | **0** | **125** | **-125 errors** |
| Output Size (`eval-0` HTTP+SQL / `eval-1` MCP) | **8.6 KB / 5.7 KB** | 37.0 KB / 33.5 KB | **4.3× / 5.9× leaner** |

*(Note: live `blood` compiler execution was unverified on the Windows evaluation host because `blood` CLI was not installed.)*

## Repository Structure

```text
blood-language-agent-skill/
├── .github/                  # CI workflow (Ubuntu + Windows, py3.11/3.13), issue/PR templates
├── docs/benchmarks/          # Reproducible benchmark summary & methodology notes
├── evals/                    # Objective rubric grader (grade_outputs.py)
├── skills/                   # 9 portable Agent Skills (1 hub + 8 domain modules)
├── tests/                    # Zero-dependency unittest regression suite
├── tools/                    # Portable skill-pack validator (validate_skills.py)
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE                   # MIT
├── SECURITY.md
└── VERSION.txt               # Pinned anomalyco/blood release (v0.0.28)
```

## Updating & Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`SECURITY.md`](SECURITY.md). Pull requests and drift reports for new `anomalyco/blood` releases are welcome.

## License

[MIT](LICENSE) — © 2026 inov8ing. Technical language facts derived from [`anomalyco/blood`](https://github.com/anomalyco/blood) (MIT).
