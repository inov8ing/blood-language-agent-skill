# Blood MCP Dual-Era Reference (`pkg/mcp` & Siblings)

Pinned to `anomalyco/blood` `v0.0.28` (`pkg/mcp/README.md`).

## Package Suite (All Marked `early`)

| Package | Authority | Purpose |
|---|---|---|
| `mcp` | pure (`caps: []`) | Sans-I/O `Session`, `Catalog`, `Tool`, `Schema`, `Event`, `CachePolicy`, `input_required` |
| `mcp.stdio` | `Stdio` | Newline-delimited JSON-RPC `Runner` (`write_out_no_sigpipe`), `Inbox`, `pump_stdin` |
| `mcp.http` | `Clock`, `Fs`, `Net`, `Process`, `Random`, `Scheduler` | HTTP transport (inherits unaudited Blood TLS caveat!) |
| `mcp.client` | pure | Client core + `listen_subscriptions`, `decode_subscription_*` |
| `mcp.events` | pure | `io.modelcontextprotocol/events` extension |
| `mcp.tasks` | pure | `io.modelcontextprotocol/tasks` extension |
| `mcp.skills` | pure | `io.modelcontextprotocol/skills` extension |
| `mcp.oauth` | pure | OAuth helpers |
| `mcp.process` | `Clock`, `Process` | Process launcher transport |
| `mcp.testing` | pure | Protocol & session test harnesses |
| `jsonrpc` | pure | JSON-RPC 2.0 foundation (`DEFAULT_MAX_PAYLOAD_BYTES = 16 MiB`) |
| `grammar` | `ffi` | Constrains LLM output to JSON Schema, regex, or EBNF grammar |

## Dual-Era Protocol Matrix

| Feature | Modern Era (`2026-07-28`, default) | Handshake Era (`2025-06-18`, `2025-11-25`) |
|---|---|---|
| Lifecycle | Stateless, handshake-free; uses `server/discover` | `Uninitialized -> Initializing -> Ready` via `initialize` |
| Required `_meta` | `params._meta["io.modelcontextprotocol/protocolVersion"]` + `clientCapabilities` | None |
| Removed methods | `initialize`, `ping`, `logging/setLevel`, `resources/subscribe`, `resources/unsubscribe` return `-32601` | Supported (except `2026-07-28` negotiates down to `2025-11-25` in `initialize`) |
| Unknown version | `ERROR_UNSUPPORTED_PROTOCOL_VERSION` (`-32022`) with `data.supported` | Negotiates to `2025-11-25` |
| Result envelope | `"resultType": "complete"`, `_meta["io.modelcontextprotocol/serverInfo"]`, `ttlMs` + `cacheScope` on cacheables | Standard JSON-RPC result |
| `resources/read` missing | Auto-translated from `-32002` to `-32602` (`ERR_INVALID_PARAMS`) | `-32002` |
| `subscriptions/listen` | Opt-in via `UnhandledRequestPolicy.Forward` + `modern_subscriptions = true` / `resource_subscriptions = true` | Legacy `resources/subscribe` |
| `input_required` (SEP-2322) | Single-shot `reply_input_required` (`ElicitForm`, `ElicitUrl`, `Other`); no hidden retry loop | N/A |

## Minimal `mcp.stdio` Server (v0.0.28)

```blood
namespace greet

@derive(std.Json)
@std.Json(deny_unknown_fields)
pub struct GreetArgs {
    pub name: str
}

pub fn main() -> u8 needs { std.sys.Stdio } {
    try {
        let schema = mcp.Schema.parse(
            r#"{"type":"object","properties":{"name":{"type":"string"}},"required":["name"]}"#,
        )?
        let catalog = mcp.Catalog.new(
            tools: [mcp.Tool.new("greet", "Say hello.", move schema)],
        )?
        let session = mcp.Session.new(mcp.Session.Config.new("greet", "0.1.0"), move catalog)?
        let runner = mcp.stdio.Runner.new()
        while runner.next(mut session)? is .Some(event) {
            match move event {
                .CallTool(call) => {
                    let out = match try call.decode<GreetArgs>() {
                        .Ok(args) => mcp.Tool.Result.text("Hello, ${args.name}!"),
                        .Err(bad) => mcp.Tool.Result.error(bad.format()),
                    }
                    let _ = session.reply_tool(call.id, move out)
                }
                _ => ()
            }
        }
        0
    } catch {
        mcp.Error { message, .. } => { std.sys.Stdio.eprintln("greet: $message"); 1 }
        mcp.stdio.Error { message, .. } => { std.sys.Stdio.eprintln("greet: $message"); 1 }
    }
}
```

## Limits, Framing & Backpressure

- Inbound max line length: `session.max_message_bytes()` (default 16 MiB); `LineFramer` drops overlong lines in O(1) memory until `\n`, strips `\r`, skips blank lines.
- `id: null` and JSON-RPC batches rejected with `-32600`; invalid UTF-8 / lone UTF-16 surrogates rejected with `-32700`.
- Outbound limits: `max_id_bytes` (1 KiB), `max_progress_token_bytes` (1 KiB), `max_cursor_bytes` (64 KiB), `max_outbound_messages` (256), `max_outbound_bytes` (16 MiB), `max_in_flight` (64). `0` fails `Session.new` with `InvalidConfig`.
- When outbound queue fills: `log`, `log_call`, `notify_progress` drop (`false`); `list_changed` coalesces per `ListKind`; **replies are never dropped**.
- Async unsolicited notifications over stdio without widening `caps: [.Stdio]`: pair bounded `mcp.stdio.Inbox` + `sink` thread calling `mcp.stdio.pump_stdin(sink)` + `Sink.release(move sink)` + `runner.next_from(mut session, inbox)` + `Waker.wake()`. (Note: `std.sys.Thread` has no `detach`, so joining waits for stdin EOF.)
- JSON nesting cap matches `std.json.MAX_DEPTH` (`128`); deeper wrapped results fail `-32603`.
