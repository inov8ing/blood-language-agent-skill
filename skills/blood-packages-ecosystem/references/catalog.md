# Complete Verified Blood v0.0.28 Ecosystem Catalog

Search offline with `blood pkg search <kw>`, preview with `blood pkg add <name> --dry-run`, inspect via `blood map '<name>.*' --docs`.

> **Unaudited crypto/TLS:** `std.crypto`, BLAKE3 in `std.hash`, `bls`, `kzg`, `merkle`, `secp256k1`, `tls`, `tls.io`, `tls.awslc`, `http.tls`, `jwt`, and `sql.pg` are pre-alpha and unaudited — **not for production**.

## Already in `std` (No `pkg add`)

`std.Arena`, `std.BTreeMap`/`BTreeSet`, `std.OrderedMap`, `std.Redacted`, `std.SecureMap`, `std.SlotMap`, `std.Tape`, `std.VecDeque`, `std.bytes`, `std.cli` (`@derive(cli.Command)`), `std.compress.{gzip,deflate,zstd}`, `std.crypto` (unaudited), `std.enc.{hex_str,base64_str}`, `std.ffi`, `std.hash`, `std.hot`, `std.io`, `std.json` (`@derive(std.Json)`, `Cursor`), `std.Log`, `std.mime`, `std.num`, `std.os`, `std.path`, `std.perf`, `std.rand`, `std.sim.{NetEnv,SimClock}`, `std.simd`, `std.soa` (`@derive(std.SoA)`), `std.sort`, `std.sync.{Atomic,Channel,Mutex,Shared,SingleFlight,WaitFlag}`, `std.sys.*`, `std.tasks`, `std.r#test.TempDir`, `std.text`, `std.time`, `std.unicode`, `std.url`, `std.uuid`.

## First-Party `pkg/` Packages (93 Directories)

- **Data formats:** `arrow` (early, pure), `cbor` (early, pure), `config` (`Env`/`Fs`), `csv` (pure), `gguf` (early, pure), `html` (early, pure), `md` (pure), `mermaid` (pure), `msgpack` (early, pure), `parquet` (early, pure), `pdf` (pure), `proto` & `proto.gen` (pure), `semver` (early, pure), `toml` (pure), `xml` (pure), `yaml` (early, pure).
- **Compression & archives:** `brotli` (pure), `lz4` (early, pure), `snappy` (early, pure), `tar` (pure), `xz` (early, pure), `zip` (pure).
- **Databases:** `bsqlite` (`Clock`,`Fs`,`Random`,`Stdio`), `bsqlite.cabi` (workspace-only, +`ffi`), `kv` (`Fs`), `pg` (`Clock`,`Fs`,`Net`,`Random`), `redis` (early, `Clock`,`Fs`,`Net`,`Random`), `sql` (`Clock`), `sql.sqlite` (`Clock`,`Fs`,`Random`,`Stdio`), `sql.pg` (`Clock`,`Fs`,`Net`,`Random`).
- **Networking:** `grpc` (`Clock`,`Fs`,`Net`,`Process`,`Random`,`Scheduler`), `http` (`Clock`,`Fs`,`Net`,`Process`,`Random`,`Scheduler`), `http.h3` (early, +`ffi` via dep), `http.tls`, `jsonrpc` (early, pure), `jwt` (early, pure), `mcp` (early, pure), `mcp.{client,events,oauth,skills,tasks,testing}` (early, pure), `mcp.http` (early, net caps), `mcp.process` (early, `Clock`,`Process`), `mcp.stdio` (early, `Stdio`), `noise` (pure — check `pkg/noise/README.md`), `quic` (early, `Clock`,`Fs`,`Net`,`ffi`), `tls` (`Fs`), `tls.io` (`Fs`,`Net`), `tls.awslc` (early, `Fs`,`Random`,`ffi`).
- **Text & search:** `ansi` (pure), `diff` (`ffi`), `fuzzy` (pure), `grammar` (`ffi`), `regex` (pure), `syntax` (pure), `text.font` (early, pure), `tree_sitter` (`Random`).
- **Collections & numbers:** `bitmap` (early, pure), `blas` (early, pure), `blas.cblas` (early, `ffi`), `cache` (early, pure), `decimal` (early, pure), `graph` (early, pure), `kmeans` (`Scheduler`), `math` & `math.tex` (pure), `pool` (pure), `ratelimit` (early, pure), `rational` (early, pure), `schedule` (`Clock`), `sketch` (early, pure), `trie` (early, pure), `uint` (early, pure).
- **Cryptography:** `bls` (early, `ffi`), `crypto` (early, pure), `crypto.awslc` (early, `ffi`), `kzg` (early, `ffi`), `merkle` (early, pure), `secp256k1` (early, `ffi`).
- **Interfaces:** `ui` (`ffi`), `ui.app` (`ffi` via dep), `ui.desktop` (`ffi`), `ui.terminal` (net caps + `ffi`), `ui.android` (`ffi` via dep), `ui.web` (pure), `ui.{authority,doc,handoff,render_plan,tokens}` (pure), `tui` (`Env`,`ffi`), `terminal` (`Env`,`ffi`), `vt` (pure), `pty` (`ffi`).
- **Graphics, audio & time:** `audio`, `audio.sfx`, `color`, `ffv1` (early), `flac` (early), `gpu`, `image`, `image.cabi` (`ffi`), `materials`, `motion`, `noise`, `shader`, `svg`, `timeline` (all pure except `image.cabi`); `time` (`Fs`).
- **Systems & testing:** `abi` (pure), `binfmt` (pure), `blood_core` (pure), `git` (early, `Env`,`Fs`), `git.config` (early, pure), `jni` (early, workspace-only, `ffi`), `log` (`Clock`,`Env`,`Fs`,`Stdio`), `lua` (early, pure, sandboxed Lua 5.1), `metrics` (early, pure), `objc` (workspace-only, `ffi`), `otel` (early, `Clock`,`Env`,`Random`), `otel.grpc` & `otel.http` (early, net caps), `verify` (pure), `walk` (`Env`,`Fs`,`ffi`), `watch` (`Clock`,`Env`,`Fs`,`ffi`), `watch.cabi` (workspace-only, +`ffi`).

*(Note: `pkg/core` and `pkg/blood_core` appear in the repo; confirm exact package name via `blood pkg search`.)*

## Reference CLI Tools in `anomalyco/blood/apps/` (24 Apps)

Real production-style Blood codebases you can study: `bawk2`, `bbat`, `bbench`, `bcsv`, `bdev` (`blood-dev`), `bdiff`, `bdu`, `bfd`, `bfzf`, `bgrep`, `bhash`, `bjq`, `blood-loc`, `blood-sd`, `blood-tools`, `bmd`, `bpm`, `bproto` (Protobuf/gRPC codegen), `bsed`, `bsort`, `bsqlite`, `bterm`, `btoml`, `bwc`.

## Reference Examples in `anomalyco/blood/examples/`

`c-host` (C embedding Blood), `c-library` (Blood calling C), `easyracer` (concurrency scenarios 1–15), `llm-gateway`.
