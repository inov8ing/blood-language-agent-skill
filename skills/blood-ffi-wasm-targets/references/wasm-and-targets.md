# WebAssembly & Cross-Compile Target Matrix (`v0.0.28`)

## Target Matrix (`--target` Short Name or Triple)

| Short Name | Canonical LLVM Triple | Outputs (`--emit`) | Status |
|---|---|---|---|
| `macos-arm64` | `aarch64-apple-darwin` | `exe`, `cdylib`, `staticlib`, `dylib`, `ir` | CI tested (macOS 15.0 floor) |
| `macos-x64` | `x86_64-apple-darwin` | `exe`, `cdylib`, `dylib`, `ir` | Cross-compile only (no `staticlib`) |
| `linux-x64` | `x86_64-unknown-linux-gnu` | `exe`, `cdylib`, `staticlib`, `dylib`, `ir` | CI tested (glibc 2.27+) |
| `linux-arm64` | `aarch64-unknown-linux-gnu` | `exe`, `cdylib`, `staticlib`, `dylib`, `ir` | Release CI (QEMU-smoked) |
| *(triple only)* | `x86_64-unknown-linux-musl` / `aarch64-unknown-linux-musl` | `exe`, `staticlib`, `ir` | Needs `musl-dev` or `BLOOD_MUSL_SYSROOT` |
| `windows-x64` | `x86_64-pc-windows-msvc` | `exe`, `cdylib`, `dylib`, `ir` | **Experimental** (CI tested) |
| `windows-arm64` | `aarch64-pc-windows-msvc` | `exe`, `cdylib`, `dylib`, `ir` | **Experimental**, cross-compile only |
| `wasm32-unknown` (`wasm32`) | `wasm32-unknown-unknown` | `exe`, `cdylib`, `ir` | CI tested; needs `wasm-ld` |
| `wasm32-wasi` (`wasi`, `wasip1`) | `wasm32-wasip1` | `exe`, `cdylib`, `ir` | Cross-compile; `Stdio` I/O only |
| `ios-arm64` / `ios-sim-arm64` | `arm64-apple-ios17.4[-simulator]` | `staticlib`, `ir` | macOS + Xcode SDK |
| `maccatalyst-arm64` | `arm64-apple-ios17.4-macabi` | `staticlib`, `ir` | macOS + Xcode SDK |
| `tvos-arm64` / `tvos-sim-arm64` | `arm64-apple-tvos17.4[-simulator]` | `staticlib`, `ir` | macOS + Xcode SDK |
| `visionos-arm64` / `visionos-sim-arm64` | `arm64-apple-xros1.1[-simulator]` | `staticlib`, `ir` | macOS + Xcode SDK |
| `watchos-arm64` / `watchos-sim-arm64` | `arm64-apple-watchos{26.0,10.4-simulator}` | `staticlib`, `ir` | macOS + Xcode SDK |
| `android-arm64` (`android`, `android<N>=28+`) | `aarch64-unknown-linux-android28` | `exe`, `cdylib`, `dylib`, `ir` | Android NDK API 28+ (no `staticlib`) |

Environment overrides: `BLOOD_CC`, `BLOOD_WASM_LD`, `BLOOD_MUSL_SYSROOT`, `BLOOD_IOS_SDK`, `BLOOD_XROS_SIMULATOR_SDK`, `ANDROID_NDK_HOME` / `ANDROID_HOME`, `MACOSX_DEPLOYMENT_TARGET` (>= `14.4`).

## WebAssembly (`wasm32`) Rules

```sh
blood build app.main --target wasm32-wasip1 -o app.wasm
blood build lib --target wasm32-unknown-unknown --emit cdylib -o lib.wasm  # auto adds --export-memory
```

- Needs `wasm32`-capable Clang and `wasm-ld` (`$BLOOD_WASM_LD`). SIMD128 defaults **on** (`BLOOD_CPU=no-simd128` or `generic` disables).
- `wasm32-unknown-unknown`: freestanding; host imports via `extern service` + `ffi.symbols` + `common: Link { ld_flags: ["--allow-undefined"] }` (`--export-memory`, `-L<dir>` allowed; `-pthread`/`-rpath` are native-only).
- Single-threaded (`Tasks.width() == 1`; `PoolTasks` inline). Never wait on `Channel.recv` expecting another task to run — use `recv_timeout`!
- JS interop:
  - `u32`: `x >>> 0`; `u64`: `BigInt`. Refresh typed-array views after `memory.grow`!
  - Scratch alloc: `e.blood_alloc(n, 16) >>> 0` (`0` = OOM), `e.blood_free(p, n)`.
  - Run `__wasm_call_ctors()` once if exported.
  - `bool` crossing: `0`/`1` on exports/1-leaf records; low byte `!= 0` on imports/callbacks/`mut`.
- **Trap poisoning:** after any trap, framed exports, `main`, `blood_alloc`, and `blood_free` reject re-entry. **Discard the Wasm instance** on any escaping trap or host-import throw!
