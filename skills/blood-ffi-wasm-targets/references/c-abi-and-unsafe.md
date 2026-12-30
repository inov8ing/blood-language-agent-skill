# C ABI, `extern service`, `@export`, `std.Unsafe`, `abi.C` & `bind.Pack`

## Manifest `ffi:` Block

- Required for `extern service`, `@export`/`@c_fn`, or `std.os.Libc` (`Ffi {}` if `Libc` only).
- `symbols: [...]`: exact names or trailing `*` (list Obj-C selectors/classes, `"_Block_copy"` for `@objc_block`, `"@indirect"` — not matched by `*`!).
- Platform `Link`s (`common`, `macos`, `linux`, `windows`): `c_sources`, `include_dirs`, `c_flags`, `libs`, `lib_dirs`, `frameworks`, `ld_flags`.
- External deps need `Dep { allow_ffi: true }` (or root `Grant { via, source, allow_ffi: true }`) and exact `allow_callbacks: [...]` for `@export`/`@c_fn`. With `allow_ffi`, root `main`/tests may `provide` a **direct** dep's C service (not transitive deps, not `test_deps`, not `std.os.Libc`, not `@indirect`, not closures/forks).
- Prebuilt archives: `Ffi.archives: [Archive { target, url, sha256 }]` (`https://` `.tar.gz`/`.zip`, 64-hex SHA-256, verified into `v1/pkgs/native/<sha256>/`, no symlinks/`..`; blocked by `--offline`/`--frozen`/`BLOOD_OFFLINE=1`).
- `ld_flags` limits: `-pthread`, `-L<dir>` (no space; `vendor/lib` or system), `-Wl,-rpath,<dir>` (system only on Linux; macOS allows `@loader_path/lib`; Linux `$ORIGIN` refused). Windows: `-Wl,/SUBSYSTEM:WINDOWS`, `-Wl,/DELAYLOAD:<name>.dll` (bare ASCII <=64B).

## Importing C (`extern service`)

- `extern service S { fn op(p: T) -> R = "c_symbol" }`. Mark `shareable extern service` for thread-safe C callable from workers.
- Slices `x: [T]` / `mut x: [T]` pass `(ptr, size_t)`. Prefix with `@ptr` (or `Option<[T]>`) for flat `T *` (`.None` = `NULL`).
- Flat `@repr(C)` structs/tagged enums: `s: S` -> `const S *`, `mut s: S` -> `S *`, `move s: S` -> by value. `@repr(transparent)` passes by value unless `mut`.
- Scalar out-params: `mut x: T` passes non-null `T *` (no `std.Unsafe`) for ints, floats, `bool`, and fieldless `@repr(uN|iN)`/`@repr(C, uN|iN)` enums. Use `Option<MutPtr<T>>` for nullable `T *`.
- `std.ffi.CStr`: static `c"..."`; `from_str`/`from_bytes` need `std.mem.Arena` and fail `Malformed` on interior NUL.
- `fails { std.os.Errno }`: `< 0` converts to errno.
- `std.ffi.{Ptr, MutPtr}`: `raw`/`null`/`is_null` are safe; `from_raw`/`read`/`write`/arith need `std.Unsafe` (local `ffi` only).
- Opaque handles: `@repr(transparent) pub struct H { priv raw: u64 }` (`NULL`/`nil` traps `assertion_failed`; wrap in `Option<H>`).
- `@indirect fn op(fp: u64, ...)`: provide beside/inside `std.Unsafe` (`0` traps; wasm32 traps if `> u32.MAX`).
- `@objc_block("once"|"repeatable")`: linear 64-bit Darwin heap block; release via `objc.block_release`/`once_block_release`. Captures copyable (`"once"` may move owned; no borrows/`mut`/`linear`/atomics/align>16).

## Exporting to C (`@export`, `@c_fn`)

- `@export("f") pub fn f(s: [u8], mut e: [u8]) -> i32`: non-generic, no `fails`, `needs` only non-`@indirect` `extern service`s.
- `(NULL, 0)` is empty slice; `(NULL, n>0)` traps; `mut` slices must be disjoint. `NULL` for `CStr`/`Ptr`/`MutPtr`/struct traps on entry (use `Option<Ptr<T>>` for nullable).
- `@c_fn("sym", signal_safe: true)`: lowers traps to `@llvm.trap()`/`unreachable` (no unwind/firewall); forbids `provide`, task scopes, and `@budget`.
- State across calls via `std.hot` opaque `u64` (no `std.Unsafe`): `try_box_new` (thread-pinned) / `try_box_new_shared` (`Portable`), `try_with_box`/`try_with_box_mut`, `try_box_drop` (`try_box_into_inner` for `linear` `T`).

## `abi.C`, `bind.Pack` & `--emit`

```blood
@repr(C) @derive(abi.C, Copy)
pub struct Quad {
    rect: simd<f32, 4>
    color: u32
}
```

- `abi.C.c_decl(Option<Quad>.None)` -> C11; `abi.c_header("TYPES_H", [d1, d2])`. Also `@derive(abi.Metal, abi.Wgsl, abi.Hlsl)` (`pkg/abi`).
- `@derive(bind.Pack)`: canonical varints + ZigZag binary packing (`pack`, `reader`, `unpack`, `finished`).
- `blood build PKG --emit cdylib --emit-header out.h -o lib.so` (shared lib, hidden rt).
- `blood build PKG --emit staticlib --target ios-arm64 -o lib.a` (Apple arm64/sim + Linux ELF only; `--rt-prefix NAME` avoids symbol clashes when linking 2+ staticlibs!).
- `blood build app.tick --dev --emit dylib --state-type app.State -o t.dylib` (hot reload paired with `--export-rt` host).
- Workspace-only interop packages: `objc` (Objective-C), `jni` (early, Java Native Interface).
