# Data Formats, Compression & Observability

Prefer first-party packages over hand-rolling parsers or codecs (check `blood pkg search <kw>` first).

## JSON (`std.json`, No `pkg add`)

- Struct codec: `@derive(std.Json)` (optional `@std.Json(omit_empty)`, `@std.Json(deny_unknown_fields)`). Rejects duplicate struct fields.
- Zero-alloc streaming walk: `std.json.Cursor.new(bytes)` + `.field(k)?` / `.next_elem()?` / `.as_str_raw()` (zero-copy) / `.as_str()` (owned unescaped). Strict RFC 8259, `MAX_DEPTH = 128`.
- Avoid DOM clone traps: use `Value.get_view(k)` / `Value.at_view(i)` instead of `Value.get(k)` / `Value.at(i)` (which clone the entire subtree!).
- Note duplicate JSON keys: last-key-wins on `DocNode.get` / `Value.get_view`; `@derive(std.Json)` rejects duplicates.

## Structured Data & ML Formats

| Need | Package | Authority / Status |
|---|---|---|
| Apache Arrow arrays, IPC, compute | `arrow` (early) | pure |
| Parquet columnar files | `parquet` (early) | pure |
| LLM GGUF headers, metadata, tensor tables | `gguf` (early) | pure |
| CSV / TSV | `csv` | pure |
| TOML (comment-preserving edit/format) | `toml` | pure |
| `.env` + TOML config (secrets redacted) | `config` | `Env`, `Fs` |
| YAML 1.2.2 | `yaml` (early) | pure |
| Streaming XML 1.0 | `xml` | pure |
| HTML entities / escaping | `html` (early) | pure |
| Markdown / GFM -> HTML or terminal | `md` | pure |
| Mermaid diagrams -> SVG | `mermaid` | pure |
| PDF read/split/merge/extract text | `pdf` | pure |
| Protobuf codec + codegen (`bproto`) | `proto`, `proto.gen` | pure |
| CBOR / MessagePack | `cbor`, `msgpack` (early) | pure |
| SemVer & requirements | `semver` (early) | pure |
| Money (exact decimal) / fractions / big uint | `decimal`, `rational`, `uint` (early) | pure |
| Regex, diff, fuzzy, syntax lex, Tree-sitter | `regex`, `diff` (`ffi`), `fuzzy`, `syntax`, `tree_sitter` (`Random`) | — |

## Compression & Archives

- Built into `std`: `std.compress.{gzip,deflate,zstd}`.
- Packages (all pure): `brotli`, `lz4` (early), `snappy` (early), `xz` (early, LZMA2), `tar` (USTAR/PAX/GNU), `zip`.

## Observability (`log`, `metrics`, `otel`)

- Logging: depend on `std.Log` service in libraries (never `dbg()` — fails `dbg_in_external`!). Wire sinks from `log` (`stderr`, file, or memory; `caps: [.Clock, .Env, .Fs, .Stdio]`). Use `std.Redacted` for secrets.
- Metrics: `metrics` (early, pure) for Prometheus counters, gauges, histograms.
- Tracing & OTLP: `otel` (early, `Clock`/`Env`/`Random`), `otel.http` (early, OTLP/HTTP + `std.Log` sink), `otel.grpc` (early, OTLP/gRPC). Note OTLP TLS inherits pre-alpha unaudited TLS caveats.

## Resilience Helpers

- Retries / backoff / jitter / 5-field cron: `schedule` (`Clock`).
- Bounded LRU/TinyLFU + TTL/TTI + single-flight: `cache` (early, pure) or `std.sync.SingleFlight`.
- Token-bucket / GCRA rate limiting: `ratelimit` (early, pure).
- Connection/resource pools: `pool` (pure).
