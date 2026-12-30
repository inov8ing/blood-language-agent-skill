# HTTP/1.1, HTTP/2, HTTP/3, gRPC & TLS 1.3

## HTTP Client (`pkg/http`)

- Manifest needs `Dep { name: "http", source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }` plus printed `Grant`s (`schedule`, `tls`, `tls.io`). Check `blood pkg add http` output first!
- `http.Client.Host` for `main` (brings net, DNS, certs, task pool); helpers declare `needs { http.Client }`. Use `ClientFetch` for single requests without a task pool, or `Client.Reactor(cfg)` for streaming + keep-alive pooling.
- Defaults reject cleartext `http://` (`RequestError.Insecure`) and private/loopback IPs (`RequestError.PrivateAddress`) unless opted in (`allow_http: true`, `allow_private_ips: true`). `ClientFetch` is single-hop and dials IPv4 only; use `execute_with_redirects` / `execute_with_retry` for redirects/retries.
- Timeouts & caps: `with_timeout(http.ClientTimeout { total_ms: 5_000 })`, `with_max_response_bytes(64 * 1024)` (default 8 MiB). Check non-UTF-8 headers via `headers.get_bytes`.
- Close linear `Client.open` / `HttpStream` with `defer http.HttpStream.close(move s)`.
- Test double: `provide { http.Client.Stub(.empty()) }` + `http.ClientStubCtrl.on_get("/path", 200, json)`.

## HTTP Server (`@derive(http.Api)`)

```blood
@derive(std.Json, Eq, Show)
pub struct Note { pub id: u64, pub text: str }

@derive(std.Json)
pub struct Note.Draft { pub text: str }

@derive(http.Api)
pub service Notes {
    @http.get(path: "/notes/{id}")
    fn get(id: u64) -> Note fails { std.NotFound }

    @http.post(path: "/notes", status: 201)
    @http.body(note)
    fn add(note: Note.Draft) -> Note
}
```

- Typed `fails` map automatically via `http.Status` (`std.NotFound` -> 404, `std.Malformed`/`Overflow` -> 400, `IoError` -> 500, invalid JSON body -> 422). Implement `http.Status` for custom error types.
- Test without sockets: `provide { Notes.Memory, Notes.Http.App, http.Call.Loopback }` + `Notes.Http.Client { base: "http://local" }`.
- Graceful shutdown: `http.listen(8080)` (or `http.listen_on(http.ANY_ADDR, 8080)` in containers) + `std.sys.Signals.open([.Int, .Term])` + `http.serve_on_signals(...)` (`drain_ms` default 5s).
- Head defaults: 8 KiB (`Config.max_head`), 32 headers (`Config.max_headers`), 1 MiB decoded body. Cookies default `HttpOnly; Secure; SameSite=Lax; Path=/`; signed cookies use keyed BLAKE3 + `std.crypto.ct_eq`.
- SSE: `sse_writer` sanitizes line breaks for `text/event-stream` and Datastar frames.
- **Traps exit the entire process (status `101`)**, even on `WorkerPool`, skipping `defer` and drain! Guard all untrusted inputs with checked math & `get_view`.

## HTTP/2 & HTTP/3 / QUIC

- H2 defaults to `.Buffered` (256 streams, 1 MiB/body, 8 MiB/dir); opt into full-duplex streaming via `H2Config.streaming()`. ALPN `h2` required for TLS; `H2Policy { allow_http: true }` for h2c prior knowledge.
- `http.accept_tls(move fd, server, config, deadline)` returns `Negotiated.Http1` or `.Http2`.
- `http.h3` (early) layers over `quic` (early, ngtcp2 + OpenSSL FFI).

## gRPC (`pkg/grpc` + `apps/bproto`)

- Generate code: `bproto generate --grpc --proto-path schema --out src/generated v1/service.proto` (verify with `bproto check`). `bproto` is a generator, not a runtime dep (`deps`: `proto`, `grpc`).
- Client: `grpc.ChannelConfig.cleartext("127.0.0.1", port)?.with_private_ips()` (or `.tls(host, port, roots)` — requires explicit `tls.TrustStore`, never system store, no insecure-skip-verify!). `defer Client.close(move client)`.
- Server: implement generated `<Service>Server`, pass `<Service>Dispatcher` to `grpc.ServerConnection.new(move socket, move dispatcher)`, loop `conn.poll(...)`, call `conn.close()`.
- Streaming receivers (`grpc.Receiver<T, D>`) are affine with a private channel nonce: always `defer receiver.close(mut ch)`. Combinators (`for_each`, `fold`, `find`) fail `ReceiverMismatch { call, limit }` on wrong channel — release/recover explicitly.
- Server hooks are **synchronous** on `ServerConnection.poll` — never block! Clean per-call state inside `rpc_<method>_close(ctx, end)` (`Finished`, `Failed`, `Cancelled`).
- Default envelope cap: 4 MiB each direction; receive queue 64 msgs / 8 MiB; `ServerSink` 64 msgs. `grpc/web.blood` gives pure gRPC-Web binary/Base64 codecs (bring your own HTTP/1.1 transport).
- Note: one `Channel` = one H2 connection, no built-in retry/pooling/health/reflection.

## TLS 1.3 (`pkg/tls`, `pkg/tls/io`, `pkg/tls/awslc`)

- v0.0.28 **removed `tls.openssl` and `crypto.openssl`**. Use `tls.awslc` (`allow_ffi: true, caps: [.Fs, .Random]`, `tls.awslc.Sys`, `tls.awslc.Live`; note `RsaPssPss*` unsupported) or pure-Blood `pkg/tls` (TLS 1.3 only, no revocation/OCSP/CRL check).
- Reminder: ALL Blood crypto/TLS is **pre-alpha and unaudited**; CI constant-time checks exclude `arm64`, `--dev`, and Argon2. Never store real secrets in `--dev` builds or terminate untrusted internet TLS directly in Blood for production.
