# Services, Layers & Dependency Injection

## Signatures & Naming

- Return type first: `fn read_cfg(p: str) -> Config needs { std.sys.Fs } fails { std.sys.IoError, Malformed }`.
- `needs { ... }` accepts **services** or **composite layers** (expanded recursively) — never concrete layers, values, or plain functions (`effect_kind_mismatch`).
- Layer naming: `Service.Impl` (`UpperCamel`, e.g., `std.sys.Clock.Fixed`, `Store.Memory`, `Store.Live`). Single-primary-service/backend packages may use flat `Impl` (`blas.Ref`, `sql.sqlite.Memory`). Generated adapters own their target (`ApiTodos.Http.App`).
- Composite layer: `pub layer Quiet = { std.sys.Clock.Fixed, Greeter.Plain }`.
- Default layer: `pub service Greeter default Greeter.Plain { fn greet(name: str) -> str; }`.

## Who Can Wire `provide`?

- **Capability roots:** non-private, non-generic, parameterless top-level `main` (or `<ns>.main` in root package), `test` blocks, and needs-free local-`ffi` `@export`/`@c_fn` roots.
- Default auto-wiring in `main` covers only non-zero-op services whose default layer is non-generic, stateless, parameterless, infallible, has no `defer`/`errdefer`, and stays within `caps` (never `Unsafe`, never `std.mem.Arena`).
- Helpers calling `provide` for a host service MUST declare that service in `needs` (or else `service_wiring`).
- `provide { std.sys.Host }` is roots-only and charges capabilities lazily per member actually demanded (`Fs`, `Clock`, `Process`, `Net`, `Unix`, `Dns`, `Poll`, `Signals`, `Env`, `Stdio`, `Tty`, `Random`, `TlsRoots` — excludes `std.os.Libc` and `std.tasks.*`).

## Ordering & Middleware Stacking

- Write single-service layers bare: `provide { std.sys.Clock.Fixed }` (use `Service = Layer` only to disambiguate multiple services).
- Inside one `provide { ... }`, Blood topologically sorts distinct-service dependencies in any order and drops stateful layers in **reverse (LIFO)** construction order.
- Same-service wrapping layers (`layer S.Wrap: S needs { S }`) chain left-to-right above the non-wrapping base regardless of base position: `provide { S.Live, S.Auth, S.Log }` places `S.Log` innermost (closest to the body) — no nested `provide` needed!

## Forwarding Layers (`..`)

```blood
pub layer Store.Audit: Store needs { Store, std.Log } {
    fn put(k: str, move v: Vec<u8>) fails { StoreError } {
        std.Log.info("put $k")
        Store.put(k, move v)?
    }
    ..
}
```

- Trailing `..` forwards every omitted non-`priv` op (even with default bodies) to the outer `S`, never `priv` ops.
- Target must be one nonempty, non-foreign Blood service also in `needs` (`extern service` rejected with `layer_service_mismatch`; multiple targets with `..` rejected too).
- Never add undeclared `needs` on a `trait` `impl` (use service ops or pass dependencies explicitly).

## Stateful Layers

- Constructor params: `view` or `move` only (`mut` fails `layer_captures_borrow`).
- May declare `fails { ... }`, bind ordered `let` steps, and register `defer` / `errdefer` cleanup (each a **single direct non-generic call**, no blocks or nested call args; `errdefer` cannot fail).
- Linear state rules: `provide` auto-releases untaken `std.sync.{Shared, Mutex}` fields (for non-linear `T`), while `Channel`, `Sink`, and other linear types **require explicit `defer` taking them by `move`**. `Shared<Mutex<linear T>>` needs `defer` calling `Shared.release_mutex_with`.
- Layer ops may narrow or omit the service op's `fails` row, never widen it.
