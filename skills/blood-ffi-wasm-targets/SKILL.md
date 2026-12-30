---
name: blood-ffi-wasm-targets
description: Expert guide for Blood C ABI / FFI (`extern service`, `@export`, `@c_fn`, `signal_safe`, `std.ffi.{Ptr,MutPtr,CStr,CSize}`, `std.Unsafe`, `ffi` manifest blocks, prebuilt archives), header/binary codecs (`abi.{C,Metal,Wgsl,Hlsl}`, `bind.Pack`), `objc`/`jni` interop, WebAssembly (`wasm32-unknown-unknown`, `wasm32-wasip1`, `wasm-ld`, JS bridge), and cross-platform builds (`cdylib`, `staticlib`, `dylib`, Apple/Android/Linux musl/Windows targets). Use whenever crossing C/native/WASM/Swift/JS boundaries or configuring `--emit` / `--target` builds in Blood.
---

# Blood FFI, C ABI, WebAssembly & Targets (v0.0.28)

> **Security boundary:** `allow_ffi: true` executes **trusted native code with full process privileges — it is NOT a sandbox**. `std.Unsafe` is forbidden in downloaded packages (even with `allow_ffi: true`) and allowed only in `std`, the compiler, and local packages declaring `ffi`. Keep `std.Unsafe` out of normal application code!

## Progressive Disclosure

- Read [references/c-abi-and-unsafe.md](references/c-abi-and-unsafe.md) for `ffi` manifest syntax, `extern service`, `@ptr`, scalar out-params, opaque handles, `@objc_block`, `@export`/`@c_fn` (`signal_safe`), `std.hot` cross-call state, `abi.C`/`bind.Pack`, and `--emit` modes.
- Read [references/wasm-and-targets.md](references/wasm-and-targets.md) for the complete `v0.0.28` target matrix (macOS, Linux glibc/musl, Windows x64/arm64, iOS/tvOS/visionOS/watchOS, Android, WASM32/WASI), JS interop rules, `blood_alloc`/`blood_free`, and trap latching.

## High-Impact Pitfalls to Catch Before Linking

1. **Pin buffers passed to C:** Blood frees a buffer after its **last Blood use**, even if C still holds its pointer! Pin with `defer keep(v)` (`priv fn keep<T>(_v: T) {}`).
2. **No mutable globals across `@export` calls:** pass caller-owned `mut s: S` (`@repr(C)`) / `mut [u8]`, or store `std.Storable` state in `std.hot` behind an opaque `u64` (`try_box_new` / `try_box_new_shared` — zero `std.Unsafe`!).
3. **Trap exit contract in `staticlib`/`cdylib`:** native exports (except `signal_safe: true`) return `0` on trap — callers MUST check `blood_last_trap_code()` immediately on the same thread (`0` = ok)!
4. **WASM32 is 1 thread & unrecoverable on trap:** `Tasks.width() == 1`, `PoolTasks` runs inline. After a trap, framed exports / `main` / `blood_alloc` / `blood_free` reject re-entry — discard the Wasm instance completely!
5. **`@export` constraints:** non-generic, no `fails`, `needs` only non-`@indirect` `extern service`s, no slice returns (use `Ptr<u8>` + `mut u32` or packed `u64`), nullable pointers require `Option<Ptr<T>>` / `Option<MutPtr<T>>` / `Option<CStr>`.
6. **Prebuilt archive hygiene:** `Ffi.archives` requires `https://` URL + 64-hex SHA-256; rejects symlinks/`..`. Native `ld_flags` `-rpath` allows system dirs only on Linux (macOS allows `@loader_path/lib`; Linux `$ORIGIN` refused!).
7. **Always verify C ABI changes with an outside judge:** `clang` / `wasm-ld` + generated `--emit-header` (`blood_thread_enter`/`leave`, `blood_last_trap_code`).
