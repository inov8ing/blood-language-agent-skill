---
name: blood-services-data
description: "Expert guide for building networked services, databases, data pipelines, and observability in Blood (v0.0.28): `pkg/http` (HTTP/1.1, HTTP/2, `http.h3`, `@derive(http.Api)`, OpenAPI, SSE, WebSockets, `Client.Stub`, `Call.Loopback`), `pkg/grpc` + `bproto`, `pkg/quic`, `pkg/tls`/`tls.awslc`, `pkg/sql` (`sql.sqlite`/`bsqlite`, `sql.pg`), `redis`, `kv`, data formats (`arrow`, `parquet`, `gguf`, `csv`, `toml`, `yaml`, `xml`, `md`, `pdf`, `proto`, `cbor`, `msgpack`, `semver`), compression (`brotli`, `lz4`, `snappy`, `xz`, `tar`, `zip`), and `log`/`metrics`/`otel`. Use whenever building APIs, clients, databases, parsers, or telemetry in Blood."
---

# Blood Services, Databases, Data Formats & Observability (v0.0.28)

> **Unaudited crypto & TLS warning:** `pkg/tls`, `pkg/tls/io`, `pkg/tls/awslc`, `pkg/http/tls`, `pkg/jwt`, `sql.pg`, and WebSocket handshakes (via `std.crypto`) are **early pre-alpha and unaudited**. Terminate production TLS with Caddy, nginx, HAProxy, or Cloudflare — and **never** use removed `crypto.openssl`/`tls.openssl` (replaced by `crypto.awslc`/`tls.awslc` in v0.0.28).

## Progressive Disclosure

- Read [references/http-grpc-tls.md](references/http-grpc-tls.md) for `http.Client`, `@derive(http.Api)`, `Loopback`/`Stub`, signal-safe shutdown, HTTP/1.1 + HTTP/2 streaming limits, `grpc`/`bproto` clients/servers, `quic`/`http.h3`, and `tls.awslc`.
- Read [references/sql-and-storage.md](references/sql-and-storage.md) for `sql"..."` bound queries, `@derive(sql.Row)`/`Table`/`Patch`/`Params`, transactions & `InTx` savepoint poisoning rules, `sql.sqlite`/`bsqlite`/`sql.pg`, `sql.migrate`, `batch`, `ReadOnly`/`QueryBudget`/`SlowLog`, `redis`, and `kv`.
- Read [references/data-formats-and-obs.md](references/data-formats-and-obs.md) for JSON (`Cursor` vs DOM), `arrow`/`parquet`/`gguf`, text/config formats, compression/archives, and `log`/`metrics`/`otel`.

## Critical Bug & Security Guardrails

1. **Test without sockets:** use `http.Client.Stub(.empty())` + `http.ClientStubCtrl`, `http.Call.Loopback`, `sql.sqlite.Memory`, and `sql.Recorder`.
2. **Traps crash the whole server (`101`, skips `defer`):** inside HTTP/gRPC handlers, replace `+`/`v[i]` on untrusted input with `checked_add`, `get_view`, and typed `fails` errors (mapped via `http.Status`).
3. **Zero SQL injection:** interpolate values directly via `sql"... $val ..."` (sent as bound params!). Validate dynamic table/column names with `sql.ident(name)` and `IN` clauses with `sql.list(xs)`. **Never** pass user input to `sql.frag` or `sql.unsafe_raw`!
4. **Prevent HashDoS in services:** `sql.load_many` and `std.Map`/`Set`/`OrderedMap` use unseeded hashes — pass `std.crypto.SipKey.random()` via `sql.load_many_with_key` and use `std.SecureMap` for untrusted request keys. (`pkg/http` intentionally never puts request headers in a map.)
5. **Bind safely:** `http.serve` and `http.listen` bind `127.0.0.1` only; containers require `http.ANY_ADDR`. `http.Client` refuses cleartext `http://` and private IPs unless explicitly opted in (`allow_http: true`, `allow_private_ips: true`).
6. **PgBouncer & SQLite durability:** set `stmt_cache: sql.StmtCache.Off` behind PgBouncer tx/stmt pooling; run `sql.sqlite.Sqlite.pragma_exec("synchronous = FULL")` if SQLite commits must survive power loss.
7. **Always prefer canonical brace closures** (`{ mut tx: sql.Tx => ... }`) even if an upstream README snippet still shows legacy pipe syntax (`|mut tx|`).
