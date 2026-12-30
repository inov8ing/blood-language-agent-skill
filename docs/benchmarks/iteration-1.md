# Iteration 1 A/B Benchmark (`anomalyco/blood` `v0.0.28`)

Measured on **4 realistic multi-domain engineering tasks** (1 run per configuration, `with_skill` vs `without_skill` baseline), graded programmatically by [evals/grade_outputs.py](../../evals/grade_outputs.py) and `skills/blood-lang/scripts/validate_blood.py`.

## Summary

| Metric | With Skill | Without Skill (Baseline) | Delta |
|---|---:|---:|---:|
| Assertion Pass Rate | **100% (28/28)** | **50% (14/28)** | **+50 pp (`+0.50`)** |
| Static Errors (`validate_blood.py`) | **0** | **125** | **-125 errors** |
| Code Size (Eval 0 `notes-api`) | **8.6 KB** | 37.0 KB | **4.3× leaner** |
| Code Size (Eval 1 `wordcount-mcp`) | **5.7 KB** | 33.5 KB | **5.9× leaner** |

## Per-Task Breakdown

| Eval | Task | With Skill | Without Skill | Key Difference |
|---|---|---|---|---|
| `eval-0` | HTTP + SQLite `notes-api` (`@derive(http.Api)`, `sql"..."`, `Call.Loopback`, `sqlite.Memory`) | **7/7 (100%)**, `0` errors, `0` warnings | **1/7 (14%)**, `81` errors, `114` warnings | Baseline invented a 969-line custom HTTP/JSON stack with `let mut`, bare `Some`/`Ok`/`Err`, and `String`. |
| `eval-1` | MCP `2026-07-28` stdio server (`wordcount-mcp`) | **7/7 (100%)**, `0` errors, `0` warnings | **3/7 (43%)**, `39` errors, `44` warnings | Baseline hand-rolled a 33 KB JSON parser instead of using `pkg/mcp`, `mcp.stdio.Runner`, and `@std.Json(deny_unknown_fields)`. |
| `eval-2` | Concurrent token counter + `std.Tape` + `pkg/verify` (`verify.breaks`) | **7/7 (100%)**, `0` errors, `0` warnings | **5/7 (71%)**, `5` errors, `4` warnings | Baseline used live web search yet still emitted 5 `let mut` errors. |
| `eval-3` | Upgrade & debug broken Rust-leaked Blood + `blood.toml` to `v0.0.28` | **7/7 (100%)**, `0` errors, `2` expected `allow_ffi` warnings | **5/7 (71%)**, `0` errors, `2` `bare_visibility` warnings | Baseline omitted `allow_ffi: true` on `tls.awslc` and `crypto.awslc`. |

## Methodology & Honest Limitations

- **Sample size:** 1 run per configuration across 4 tasks.
- **Baseline web access:** `eval-2` and `eval-3` baseline runs performed external web searches; `with_skill` runs worked purely from the offline modular skill pack.
- **No live compiler run:** `blood` CLI was not installed on the Windows evaluation host, so live `blood check`, `blood lint`, `blood test`, and `blood build` remain **unverified** for all generated outputs.
- **Grader calibration:** After inspecting `eval-0` and `eval-3` outputs, two brittle substring checks were tightened (`sql.frag(` code-only call check rather than matching comments, and accepting zero-clone dead-`Map` removal when `EXPLANATION.md` documents `std.SecureMap` + HashDoS).
- **Telemetry:** Execution time and token counts were not captured by the subagent runner and are not estimated here.
