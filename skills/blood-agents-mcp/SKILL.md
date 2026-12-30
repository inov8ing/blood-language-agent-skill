---
name: blood-agents-mcp
description: "Expert guide for building AI agent tooling and Model Context Protocol (MCP) servers and clients in Blood (v0.0.28): pure sans-I/O `pkg/mcp` supporting dual-era `2026-07-28` modern stateless and `2025-06-18`/`2025-11-25` handshake specs, `mcp.stdio`, `mcp.http`, `mcp.client`, `mcp.events`, `mcp.oauth`, `mcp.process`, `mcp.skills`, `mcp.tasks`, `mcp.testing`, `pkg/jsonrpc`, and `pkg/grammar` constrained LLM decoding. Use whenever building MCP servers, clients, tool extensions, or structured-output agent harnesses in Blood."
---

# Blood AI Agents & MCP (v0.0.28)

Blood ships a **pure, zero-`unsafe`, sans-I/O MCP core (`pkg/mcp`, `caps: []`)** layered on `pkg/jsonrpc`, supporting both the modern stateless **`2026-07-28`** spec and legacy handshake **`2025-06-18` / `2025-11-25`** specs. Because `mcp.Session` yields typed `mcp.Event` values instead of erasing effects behind callbacks, tool handlers keep arbitrary `needs`, `fails`, mutable state, and `std.mem.Arena`!

## Progressive Disclosure

- Read [references/mcp-dual-era-guide.md](references/mcp-dual-era-guide.md) for the complete dual-era protocol matrix, `input_required` (SEP-2322), `subscriptions/listen`, caching scopes (`.Private` vs `.Public`), framing/depth limits, broken-pipe/SIGPIPE safety, sibling packages, and a minimal stdio server template.

## Non-Negotiable MCP Safety & Correctness Rules

1. **Validate tool inputs strictly:** `mcp.Schema` checks strict JSON syntax and top-level `"type": "object"` only — **there is no built-in JSON Schema validator**. Validate arguments with `@derive(std.Json)` + `@std.Json(deny_unknown_fields)` and domain checks in every handler.
2. **Never write logs to stdout:** `mcp.stdio.Runner` owns stdout (`write_out_no_sigpipe`, returning `StopReason.BrokenPipe` cleanly without `SIGPIPE`). Never print debug output to stdout or ship `dbg()` in fetched packages — send diagnostics via `session.log` / `session.log_call` or `Stdio.eprintln`.
3. **Default cache scope to `.Private`:** `2026-07-28` cacheable replies (`server/discover`, `*/list`, `resources/read`) default to `ttl: .None` (`ttlMs: 0`) and `.Private`. Only set `.Public` when responses contain **zero user-specific data**.
4. **URL-mode elicitation safety:** `input_required` URL targets allow `https://` or loopback `http://` only (no userinfo, spaces, or control chars). Never echo opaque `requestState` in error messages.
5. **Respect excluded legacy features:** do NOT design around deprecated HTTP+SSE, JSON-RPC batching (rejected `-32600`), `sampling`, `roots`, or `2025-11-25` experimental core tasks (use `pkg/mcp/tasks` extension instead).
6. **Prevent HashDoS on arguments:** prompt arguments use `Vec<(str, str)>` specifically to avoid unseeded-map HashDoS; use `std.SecureMap` if indexing tool inputs by attacker-controlled keys.
7. **Test with `mcp.testing`:** drive protocol conformance and edge cases using `pkg/mcp/testing` and `tools/mcp-conformance` patterns before exposing a server to agents.
